"""Isolated, one-job importer. No account cookies or user-specified download paths."""
import ipaddress
import json
import math
from pathlib import Path
import re
import resource
import socket
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

import runpy
media_graph=runpy.run_path(str(Path(__file__).resolve().with_name('r50media.py')))['graph']
from yt_dlp import YoutubeDL
from yt_dlp.extractor.tiktok import TikTokIE
from yt_dlp.utils import DownloadError
from yt_dlp.networking.exceptions import RequestError

LIMIT = 200 * 1024 * 1024
SERIES_LIMIT = 2 * 1024**3
HOSTS = ('youtube.com', 'youtu.be', 'googlevideo.com', 'ytimg.com', 'youtubei.googleapis.com',
         'youtube-nocookie.com', 'tiktok.com', 'tiktokv.com', 'tiktokcdn.com', 'tiktokcdn-us.com',
         'tiktokcdn-eu.com', 'tiktokv.us', 'tiktokcdn-us.net', 'tiktokcdn-eu.net',
         'byteoversea.com', 'ibytedtos.com', 'muscdn.com', 'bytefcdn-oversea.com')
LOOKUP = socket.getaddrinfo

class Stop(Exception):
    pass

def emit(value):
    print(value, flush=True)

def public_lookup(host, port, *args, **kwargs):
    # Check every destination, including HTTP redirects, before opening a socket.
    host = host.decode('ascii') if isinstance(host, bytes) else host
    if port not in (443, '443') or not isinstance(host, str) or not any(
            host == root or host.endswith('.'+root) for root in HOSTS):
        raise socket.gaierror('destination')
    records = LOOKUP(host, port, *args, **kwargs)
    for record in records:
        ip = ipaddress.ip_address(record[4][0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip, 'ipv4_mapped', None):
            raise socket.gaierror('destination')
    return records

class PublicTikTok(TikTokIE):
    @classmethod
    def ie_key(cls):
        return 'TikTok'

    def _parse_aweme_video_web(self, item, *args, **kwargs):
        permissions = item.get('downloadSetting')
        denied = any(x is False or x == 0 for x in (
            item.get('allowDownload'), item.get('downloadEnabled'),
            (item.get('video') or {}).get('allowDownload'),
            permissions.get('allowDownload') if isinstance(permissions, dict) else None))
        if denied or item.get('privateItem') or item.get('secret'):
            raise Stop('access')
        return super()._parse_aweme_video_web(item, *args, **kwargs)

class Quiet:
    def debug(self, message): pass
    def warning(self, message): pass
    def error(self, message): pass

def validate(link):
    if re.fullmatch(r'https://www\.youtube\.com/watch\?v=[a-zA-Z0-9_-]{11}', link):
        return 'Youtube'
    if re.fullmatch(r'https://www\.tiktok\.com/(?:@[a-zA-Z0-9_.]{1,32}|share)/video/\d{10,22}', link):
        return 'TikTok'
    if re.fullmatch(r'https://(?:(?:vm|vt)\.tiktok\.com/|www\.tiktok\.com/t/)[a-zA-Z0-9_-]{5,50}/', link):
        return 'TikTokVM'
    raise Stop('access')

def youtube_tracks(info, videos, audios):
    """Return only safe soundtracks. A video may keep its image even if its audio is dubbed."""
    def normalize(raw):
        code=str(raw or '').lower().replace('_','-')
        return '' if code in ('und','mul') else code

    def lang(f):
        return normalize(f.get('language'))

    def dubbed(f):
        return (lang(f).endswith('-desc') or f.get('language_preference') == -10
                or re.search(r'\b(dub(?:bed|bing)?|descriptive|audio description|дубляж|автоперевод)\b',
                             str(f.get('format_note') or ''),re.I))

    def original(f):
        # yt-dlp's YouTube extractor gives original audio 10 and the player default 5.
        return (f.get('language_preference') == 10 or f.get('is_original')
                or re.search(r'\b(original|оригинал)\b',str(f.get('format_note') or ''),re.I))

    tracks=[f for f in info['formats'] if f.get('acodec')!='none'
            and (f.get('acodec') or f.get('vcodec')=='none' or f.get('ext')=='mp4')]
    eligible=[f for f in tracks if not dubbed(f)]
    marked=[f for f in eligible if original(f)]
    if marked:
        # Don't let an unlabelled progressive MP4 or a retry override an explicit original.
        allowed=marked
    else:
        hints={normalize(c[:-5]) for c in (info.get('automatic_captions') or {}) if c.endswith('-orig')}
        source=normalize(info.get('original_language')) or (
            next(iter(hints)) if len(hints)==1 else '')
        languages={lang(f) for f in eligible if lang(f)}
        if source:
            allowed=[f for f in eligible if lang(f)==source]
            if not allowed:
                matches={v for v in languages if v.split('-')[0]==source.split('-')[0]}
                if len(matches)==1:
                    allowed=[f for f in eligible if lang(f) in matches]
                elif not languages and len(tracks)==len(eligible):
                    allowed=eligible
        elif len(languages)>1:
            raise Stop('original')
        elif languages:
            allowed=[f for f in eligible if lang(f)]
        elif len(tracks)==len(eligible):
            allowed=eligible
        else:
            allowed=[]
    audios=[f for f in audios if f in allowed]
    if not audios:
        videos=[f for f in videos if f in allowed]
        if not videos:
            raise Stop('original' if tracks else 'source')
    return videos,audios

def select_formats(info, platform, series=False):
    if (info.get('_type', 'video') != 'video' or info.get('is_live')
            or info.get('live_status') in ('is_live','is_upcoming','post_live')
            or info.get('availability') not in (None, 'public','unlisted')
            or info.get('age_limit', 0) and info['age_limit'] >= 18):
        raise Stop('access')
    if info.get('duration') and (info['duration'] < 4 or info['duration'] > (7201 if series else 181)):
        raise Stop('duration')
    videos, audios = [], []
    marked = False
    for f in info.get('formats') or []:
        if (f.get('has_drm') or f.get('fragments') or f.get('protocol') not in ('https',None)
                or not f.get('url','').startswith('https://')):
            continue
        if ('watermark' in str(f.get('format_note','')).lower() or f.get('has_watermark')
                or platform=='TikTok' and str(f.get('format_id','')).startswith('download')):
            marked = True
            continue
        if f.get('vcodec')=='none':
            if (f.get('ext') in ('mp4','m4a') or platform=='Youtube' and f.get('ext')=='webm') and f.get('acodec')!='none':
                audios.append(f)
        elif f.get('ext')=='mp4' and f.get('vcodec') not in ('bytevc2','images'):
            videos.append(f)
    if not videos:
        raise Stop('clean' if marked else 'source')
    def score(f):
        short = min(f.get('width') or 0, f.get('height') or 0)
        return (short<=1080, min(1080,short), str(f.get('vcodec')).startswith(('h264','avc')), -abs(1080-short))
    if platform=='Youtube':
        videos,audios=youtube_tracks(info,videos,audios)
    elif not audios and any(f.get('acodec')!='none' for f in videos):
        videos = [f for f in videos if f.get('acodec')!='none']
    if not videos: raise Stop('source')
    videos.sort(key=lambda f:(score(f),platform=='Youtube' and f.get('acodec')=='none' and bool(audios)),reverse=True)
    audios.sort(key=lambda f:f.get('abr') or 0,reverse=True)
    return videos, audios

def download(link,node,series=False):
    platform=validate(link)
    if series and platform!='Youtube': raise Stop('access')
    limit=SERIES_LIMIT if series else LIMIT
    downloaded=0
    last_report=-1
    def check(data):
        nonlocal last_report
        size=downloaded+(data.get('downloaded_bytes') or 0)
        if size>limit:
            raise Stop('limit')
        if series and size//1048576!=last_report:
            if shutil.disk_usage('.').free < 768*1024**2: raise Stop('space')
            last_report=size//1048576
            emit('bytes='+str(size))
    options=dict(quiet=True, logger=Quiet(), noprogress=True, no_warnings=True, noplaylist=True,
                 allowed_extractors=['^youtube$','^tiktok$','^vm[.]tiktok$'], cachedir=False,
                 js_runtimes={'node':{'path':node}}, remote_components=[], proxy='', geo_bypass=False,
                 socket_timeout=12, retries=1, extractor_retries=1, max_filesize=limit,
                 continuedl=False, nopart=True, progress_hooks=[check])
    with YoutubeDL(options) as ydl:
        ydl.add_info_extractor(PublicTikTok())
        if platform=='TikTokVM':
            target=ydl.extract_info(link,ie_key=platform,download=False,process=False)['url']
            u=urlsplit(target)
            link=f'{u.scheme}://{u.netloc}{u.path.rstrip("/")}'
            platform=validate(link)
            if platform!='TikTok':
                raise Stop('access')
        info=ydl.extract_info(link,ie_key=platform,download=False,process=False)
        videos,audios=select_formats(info,platform,series)
        title=info.get('title')
        if isinstance(title,str) and title.strip():
            emit('title='+json.dumps(title[:180],ensure_ascii=True))
        if not series: emit(14)
        else: emit('bytes=0')
        def get(formats,path):
            nonlocal downloaded
            too_big=True
            attempts=0
            for f in formats:
                if downloaded+(f.get('filesize') or (f.get('filesize_approx') if series else 0) or 0)>limit:
                    continue
                if attempts>=5: break
                attempts+=1
                too_big=False
                Path(path).unlink(missing_ok=True)
                headers={**(info.get('http_headers') or {}),**(f.get('http_headers') or {})}
                try:
                    ok,_=ydl.dl(path,{**f,'protocol':'https','http_headers':headers})
                except Stop:
                    raise
                except (RequestError,DownloadError,OSError):
                    continue
                if ok and Path(path).is_file() and Path(path).stat().st_size>100:
                    downloaded+=Path(path).stat().st_size
                    if downloaded>limit:
                        raise Stop('limit')
                    return f
            raise Stop('limit' if too_big else 'source')
        # Reserve the original audio bytes before choosing the best fitting picture.
        def get_audio():
            try:
                audio=get(audios,'audio.m4a')
            except Stop as error:
                if platform=='Youtube' and str(error)=='source':
                    raise Stop('original') from error
                raise
            if audio.get('ext')=='webm':
                Path('audio.m4a').rename('audio.webm')
        if series and audios:
            get_audio()
            get(videos,'input.mp4')
        else:
            chosen=get(videos,'input.mp4')
            if audios and (platform=='Youtube' or chosen.get('acodec')=='none'):
                get_audio()

def embedded_audio(streams):
    tracks=[s for s in streams if s.get('codec_type')=='audio']
    if not tracks:
        return 0
    candidates=[]
    for i,track in enumerate(tracks):
        flags=track.get('disposition') or {}
        tags=track.get('tags') or {}
        title=' '.join(str(tags.get(k,'')) for k in ('handler_name','title'))
        if flags.get('dub') or flags.get('visual_impaired') or re.search(r'\b(dubbed|дубляж|автоперевод)\b',title,re.I):
            continue
        if flags.get('original') or re.search(r'\b(original|оригинал)\b',title,re.I):
            return i
        candidates.append(i)
    if len(candidates)==1:
        return candidates[0]
    raise Stop('original')

def enhance(short):
    # Mild cleanup for small sources. Sharpen luminance only, before adding graphics.
    return ('hqdn3d=1.0:0.75:0:0,' if short<720 else '', 'unsharp=5:5:0.35:3:3:0')

def auto_layout(w,h,d,index,lower,short):
    clean,detail=enhance(short)
    # Keep the full picture inside a portrait canvas. Only the background is cropped.
    # Keep both halves of the branding away from the phone's controls.
    # Older clients alternate lower=True/False. Both use the same top slot.
    even=lambda n:2*math.floor(n/2+.5)
    left=even(w*.08)
    strip=w-left*2
    head=even(strip*64/540)
    top=even(h*.127)
    bar=even(h*.005)
    video_y=top+head+bar+even(h*.008)
    available=h-video_y-even(h*.035)
    repeats=math.ceil(d*30)
    return ';'.join([
        '[clean]split[fill][subject]',
        f'[fill]scale=54:96:force_original_aspect_ratio=increase,crop=54:96,boxblur=6:2,'
        f'eq=brightness=-0.16:saturation=1.25,scale={w}:{h},setsar=1,format=yuv420p[bg]',
        f'[subject]{clean}scale={w}:{available}:flags=lanczos:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,{detail}[fg]',
        f"[bg][fg]overlay=(W-w)/2:'max({video_y},(H-h)/2)':shortest=1[clip]",
        f'[{index}:v]split[brand][swatch]',
        f'[brand]scale={strip}:{head},setsar=1,pad={strip}:{head+bar}:0:0:color=0x121219,'
        f'loop=loop={repeats}:size=1:start=0,settb=1/30,setpts=N[tag]',
        f'[swatch]crop=4:4:0:0,scale={strip}:{bar},setsar=1[line]',
        f"[tag][line]overlay=x='W*(min(t/{d},1)-1)':y={head}:eval=frame[tagged]",
        f'[clip][tagged]overlay={left}:{top}:shortest=1,format=yuv420p[base]'])

def inspect_source(series):
    with open('input.mp4','rb') as source:
        container='matroska' if series and source.read(4)==bytes.fromhex('1a45dfa3') else 'mov'
    probe=subprocess.run(['/usr/bin/ffprobe','-v','error','-protocol_whitelist','file','-f',container,'-max_alloc','268435456',
        '-show_entries','stream=codec_type,width,height,duration:stream_side_data=rotation:stream_disposition=original,dub,visual_impaired:stream_tags=handler_name,title:format=duration',
        '-of','json','input.mp4'],capture_output=True,check=True,timeout=30)
    info=json.loads(probe.stdout)
    v=next((s for s in info['streams'] if s['codec_type']=='video'),None)
    if not v: raise Stop('media')
    width,height=v['width'],v['height']
    if min(width,height)<16 or max(width,height)>8192 or width*height>4096*2304: raise Stop('media')
    if any(abs(s.get('rotation',0))%180==90 for s in v.get('side_data_list',[])):
        width,height=height,width
    d=float(v.get('duration') or info['format']['duration'])
    maximum=7200 if series else 180
    if not math.isfinite(d) or d<4.4 or d>maximum+.05: raise Stop('duration')
    return info,width,height,min(d,maximum),container

def cuts(duration,seconds,with_spot=False):
    if seconds not in (30,60,90): raise Stop('duration')
    if with_spot: seconds=round((seconds-4.4)*30)/30
    # Distribute a short tail between the final two parts, on frame boundaries.
    starts=[round(i*seconds*30)/30 for i in range(max(1,math.ceil(duration/seconds-1e-8)))]
    if len(starts)>1 and duration-starts[-1]<min(15,seconds/2):
        starts[-1]=round((starts[-2]+duration)*15)/30
    return list(zip(starts,starts[1:]+[duration]))

# Subtitles are generated from the original track before mixing in the banner voice.
CAP_ROOT=Path(sys.prefix).parent/'subtitles'
_model=None

def recognize(samples):
    global _model
    if len(samples)<3200: return []
    import numpy as np
    audio=np.frombuffer(samples,dtype='<i2').astype('float32')/32768
    if np.max(np.abs(audio))<.001: return []
    if _model is None:
        from faster_whisper import WhisperModel
        _model=WhisperModel(str(CAP_ROOT/'base'),device='cpu',compute_type='int8',
                            cpu_threads=2,local_files_only=True)
    segments,_=_model.transcribe(audio,task='transcribe',beam_size=3,word_timestamps=True,
        condition_on_previous_text=False,vad_filter=True,vad_parameters={'min_silence_duration_ms':400})
    words=[]
    for seg in segments:
        if seg.no_speech_prob>.65 and seg.avg_logprob<-.6: continue
        for w in seg.words or ():
            if w.probability<.08: continue
            text=re.sub(r'[{}\\\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]','',w.word).strip().upper()
            if text:
                words.append((float(w.start),float(w.end),text[:50]))
    return words

def phrases(words,duration):
    # Keep fast phrases short and never leave the previous line up during a pause.
    groups=[]
    for start,end,text in words:
        start=max(0,start)
        if start>=duration or end<start: continue
        if groups:
            a,b,previous=groups[-1]
            joined=previous+('' if text.startswith(('-',',','.','!','?')) else ' ')+text
            if (start-b<.32 and end-a<=1.28 and len(joined)<=15 and len(previous.split())<3
                    and not previous.endswith(('.','!','?',',','…')) and (b-a<.48 or len(text)<4)
                    and text not in ('НА','С','ИЗ','В','К','О','ДО','ПО','ЗА','ДЛЯ','ОТ','У','БЕЗ')):
                groups[-1]=(a,max(b,end),joined)
                continue
        groups.append((start,end,text))
    for i,(a,b,text) in enumerate(groups):
        until=groups[i+1][0] if i+1<len(groups) else duration
        stop=min(until,duration,max(a+.34,min(b+.09,a+2.4)))
        if stop-a<.07: continue
        yield a,stop,text.rstrip(',.') or text

def ass_time(t):
    s,cs=divmod(round(t*100),100)
    return f'{s//3600}:{s//60%60:02}:{s%60:02}.{cs:02}'

def subtitle_script(words,duration,w,h,lower,ad_start,ad_y,ad_height,pause=False):
    # The site sample uses a 576 x 1024 canvas with the dialogue centered at y=860.
    unit=min(w/576,h/540)
    font=round(44*unit,2)
    base_y=round(h*(.787 if lower else .84))
    outline=round(2.65*unit,2)
    shadow=round(2.1*unit,2)
    rows=[f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Speech,Montserrat Black,{font},&H00FFFFFF,&H00FFFFFF,&H00000000,&H50000000,0,0,0,0,100,100,0,0,1,{outline},{shadow},5,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"""]
    for start,end,text in phrases(words,duration):
        y=base_y
        if start<ad_start+4.4 and end>ad_start and ad_y-font*.65<=y<=ad_y+ad_height+font*.65:
            y=round(max(font,ad_y-font*.82))
        size=min(font,round(.9*w/(max(1,len(text))*.88),2))
        if text.endswith('!'):
            prefix,space,emphasis=text.rpartition(' ')
            text=prefix+space+r'{\1c&H00EEFF&}'+emphasis
        tags=rf'{{\pos({w//2},{y})\fs{size}\fad(55,38)}}'
        intervals=[(start,end)]
        if pause:
            intervals=[(start,min(end,ad_start)),(max(start,ad_start)+4.4,end+4.4)]
        for a,b in intervals:
            if b-a>=.01: rows.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Speech,,0,0,0,,{tags}{text}')
    return '\n'.join(rows)+'\n' if len(rows)>1 else ''

def speech(path,container,index,offset,duration):
    result=subprocess.run(['/usr/bin/ffmpeg','-nostdin','-v','error','-threads','1','-max_alloc','268435456',
            '-protocol_whitelist','file','-f',container,'-ss',str(offset),'-i',path,'-t',str(duration),
            '-map',f'0:a:{index}','-vn','-ac','1','-ar','16000','-f','s16le','pipe:1'],
            capture_output=True,timeout=100,check=True)
    return recognize(result.stdout)

def local_subtitles():
    # The phone sends a bounded mono AAC clip, never a media URL or a filter string.
    spec=json.loads(Path('layout.json').read_text())
    d=spec['duration']
    words=speech('speech.m4a','mov',0,0,d)
    script=subtitle_script(words,d,spec['w'],spec['h'],spec['lower'],spec['start'],spec['y'],spec['bh'],spec.get('pause',True))
    Path('speech.ass').write_text(script,encoding='utf8')


def render(overlay,source,offset,d,part=0):
    info,width,height,_,container=source
    short=min(width,height)
    clean,detail=enhance(short)
    start=round(d*.74*30)/30
    scale=min(1,1920/max(width,height),1080/min(width,height))
    even=lambda x:max(2,int(x/2+.5)*2)
    w,h=even(width*scale),even(height*scale)
    auto=Path('header.rgb').is_file()
    lower=auto and Path('lower').exists()
    if auto:
        w,h=(1080,1920) if part or width>720 else (720,1280)
    bw=even(min(w*(.76 if auto or width<=height else .49),h*1.2))
    bh=even(bw/2.6)
    y=2*round((h-bh)*((.24 if lower else .76) if auto else .45)/2)
    audio=any(s['codec_type']=='audio' for s in info['streams'])
    track='audio.webm' if Path('audio.webm').exists() else 'audio.m4a'
    separate=Path(track).exists()
    index=0 if separate or not audio else embedded_audio(info['streams'])
    mask=json.loads(Path('mask.json').read_text()) if Path('mask.json').exists() else {}
    fx=media_graph('input.mp4',container,offset,d,start,
      f'{2 if separate else 0}:a:{index}' if audio or separate else None,True,mask,width,height)
    emit('masks='+str(len(fx['areas'])))
    graph=[
      f'[clean]{clean}scale={w}:{h}:flags=lanczos,setsar=1,{detail},format=yuv420p[base]',
      '[1:v:0]split[image][mask]','[image]crop=1040:400:0:0[rgb]',
      '[mask]crop=1040:400:0:400,extractplanes=y[alpha]',
      f"[rgb][alpha]alphamerge,scale={bw}:{bh},format=yuva420p,{fx['ad']}[ad]",
      f"[base]{fx['freeze']}[held]",
      f"[held][ad]overlay=(W-w)/2:{y}:eof_action=pass:repeatlast=0{fx['enable']}[composed]",
      fx['audio']]
    cmd=['/usr/bin/ffmpeg','-v','error','-nostdin','-progress','pipe:1','-filter_complex_threads','1']
    def add(path):
        cmd.extend(['-threads','1','-protocol_whitelist','file','-f','matroska' if path=='audio.webm' else 'mov','-i',str(path)])
    if part:
        cmd.extend(['-ss',str(offset),'-t',str(d),'-max_alloc','268435456','-threads','1',
                    '-protocol_whitelist','file','-f',container,'-i','input.mp4'])
    else:
        add('input.mp4')
    add(overlay)
    if separate:
        if part: cmd.extend(['-ss',str(offset),'-t',str(d)])
        add(track)
    if auto:
        cmd+=['-f','rawvideo','-pixel_format','rgb24','-video_size','540x64','-framerate','30','-i','header.rgb']
        graph[0]=auto_layout(w,h,d,3 if separate else 2,lower,short)
    graph.insert(0,fx['video'])
    effect='null'
    if Path('subtitles').exists():
        emit('listening')
        try:
            words=[]
            if audio or separate:
                words=speech(track if separate else 'input.mp4',
                    ('matroska' if track=='audio.webm' else 'mov') if separate else container,index,offset,d)
            script=subtitle_script(words,d,w,h,lower,start,y,bh,True)
            if script:
                Path('speech.ass').write_text(script,encoding='utf8')
                effect=f'ass=filename=speech.ass:fontsdir={CAP_ROOT}/fonts'
            emit('captioned' if script else 'quiet')
        except Exception as exc:
            raise Stop('subtitles') from exc
    graph.append(f'[composed]{effect}[out]')
    d=fx['total']
    cards=[key for key in ('intro','outro') if Path(key+'.rgb').is_file()]
    picture,sound='[out]','[sound]'
    if cards:
        segments=['[body]']
        graph.append(f'[out]trim=duration={d},setpts=PTS-STARTPTS[body]')
        for index,key in enumerate(cards,3 if separate else 2):
            cmd+=['-f','rawvideo','-pixel_format','rgb24','-video_size','576x216','-framerate','30','-i',key+'.rgb']
            graph.append(f'[{index}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,'
                         f'pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x111116,setsar=1,format=yuv420p,'
                         f'loop=loop=119:size=1:start=0,setpts=N/(30*TB)[{key}]')
            segments.insert(0 if key=='intro' else len(segments),f'[{key}]')
        graph.append(''.join(segments)+f'concat=n={len(segments)}:v=1:a=0[final]')
        delay=4000 if 'intro' in cards else 0
        graph.append(f'[sound]atrim=duration={d},adelay={delay}|{delay},apad[full]')
        picture,sound='[final]','[full]'
        d+=4*len(cards)
    cmd+=['-filter_complex',';'.join(graph),'-map',picture,'-map',sound,'-map_metadata','-1',
          '-t',str(d),'-c:v','libx264','-preset','veryfast','-crf','21','-threads','1','-pix_fmt','yuv420p',
          '-maxrate',str(min(7000,int(350000/d)))+'k','-bufsize','5000k','-c:a','aac','-b:a','128k',
          '-movflags','+faststart','ready.mp4']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as proc:
        for line in proc.stdout:
            if line.startswith('out_time_us=') and line[12:].strip().isdigit():
                elapsed=int(line[12:])/1000000
                emit(min(99,int(100*(offset+min(d,elapsed))/source[3])) if part else min(99,35+int(64*elapsed/d)))
        if proc.wait()!=0: raise Stop('encode')
    if part:
        Path('ready.mp4').rename(f'part-{part:03}.mp4')

def export(overlay,seconds=None):
    try:
        source=inspect_source(bool(seconds))
    except (ValueError,KeyError,subprocess.SubprocessError):
        raise Stop('media')
    if seconds:
        if not Path('header.rgb').is_file(): raise Stop('media')
        plan=cuts(source[3],seconds,True)
        emit('plan='+json.dumps([round(end-start+4.4,3) for start,end in plan]))
        for i,(start,end) in enumerate(plan,1):
            if shutil.disk_usage('.').free < 768*1024**2: raise Stop('space')
            render(overlay,source,start,end-start,i)
            emit(f'part={i}')
    else:
        emit(34)
        render(overlay,source,0,source[3])
    for f in ('speech.ass','subtitles','input.mp4','audio.m4a','audio.webm','intro.rgb','outro.rgb','header.rgb','lower'):
        Path(f).unlink(missing_ok=True)

def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    socket.getaddrinfo=public_lookup
    if sys.argv[1]=='--speech':
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,)*2)
        resource.setrlimit(resource.RLIMIT_FSIZE,(8*1024**2,)*2)
        return local_subtitles()
    if sys.argv[1]=='--youtube-series':
        # Keep the render memory limit separate from Node's JS runtime during extraction.
        resource.setrlimit(resource.RLIMIT_FSIZE,(SERIES_LIMIT,)*2)
        download(sys.argv[4],sys.argv[5],series=True)
        emit('imported')
    resource.setrlimit(resource.RLIMIT_FSIZE,(210*1024*1024,)*2)
    if sys.argv[1] in ('--series','--youtube-series'):
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,)*2)
        return export(sys.argv[2],int(sys.argv[3]))
    emit(3)
    if sys.argv[1]=='--check':
        # Exercise the full automatic layout inside the installer's disposable folder.
        Path('header.rgb').write_bytes(bytes([32,24,24])*(540*64))
        subprocess.run(['/usr/bin/ffmpeg','-nostdin','-v','error','-f','lavfi','-i',
            'color=black:size=270x480:duration=5','-threads','1','-c:v','libx264','input.mp4'],check=True)
    else:
        download(sys.argv[1],sys.argv[3])
    export(sys.argv[2])

if __name__=='__main__':
    try: main()
    except Stop as exc:
        emit(str(exc))
        sys.exit(1)
    except Exception:
        emit('source')
        sys.exit(1)
