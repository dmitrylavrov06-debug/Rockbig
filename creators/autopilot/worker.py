"""One isolated job at a time. No network, cookies or API tokens required."""
import array
import hashlib
import json
import math
import os
import statistics
import subprocess
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ROOT = Path.cwd()
FF = ['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-y', '-filter_threads','1',
      '-filter_complex_threads','1', '-max_alloc','100000000']
INPUT = ['-threads','1','-protocol_whitelist','file','-f','mov']
AD = BASE/'public/cut/overlay.mp4'


def write(name, obj):
    tmp = Path(name+'.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False))
    tmp.replace(name)


def run(cmd, timeout=480):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE, timeout=timeout).stdout


def plan(src, seconds):
    info = json.loads(run(['/usr/bin/ffprobe','-v','error','-protocol_whitelist','file','-f','mov',
        '-show_entries','format=duration:stream=codec_type,width,height','-of','json',src],30))
    streams = info['streams']
    video = next(s for s in streams if s['codec_type']=='video')
    duration = math.floor(float(info['format']['duration']))
    if not 15 <= duration <= 7200 or video['width']*video['height']>2560*1440:
        return {'error':'Нужен MP4 от 15 с до 2 ч, до 2560 × 1440.'}
    audio = any(s['codec_type']=='audio' for s in streams)
    length = min(duration, seconds)
    scores = []
    if audio:
        # Stream only 8 KiB/s of PCM. One value per second, even for two-hour streams.
        cmd=FF+INPUT+['-i',src,'-map','0:a:0','-vn','-ac','1','-ar','4000','-t',str(duration),'-f','s16le','-']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            try:
                while buf:=proc.stdout.read(8000):
                    samples=array.array('h',buf)
                    scores.append(math.log1p(sum(x*x for x in samples)/max(1,len(samples))))
            finally:
                if proc.stdout.readable(): proc.stdout.close()
            if proc.wait(): raise ValueError('audio')
    starts=[]
    if scores and max(scores)-min(scores) > .3:
        # Favour sustained reactions above the preceding local background.
        rank=[]
        for i,v in enumerate(scores):
            near = scores[max(i-1,0):i+2]
            baseline = statistics.median(scores[max(0,i-15):i+1])
            rank.append((sum(near)/len(near)+.6*(v-baseline),i))
        for _,i in sorted(rank,reverse=True):
            s=max(0,min(duration-length,i-round(.62*length)))
            if all(abs(s-prev)>=length for prev in starts): starts.append(s)
            if len(starts)>=10: break
    else:
        starts=list(range(0,duration-length+1,length))[:10]
    return dict(starts=starts,length=length,audio=audio)


def render(src,start,d,audio,brand,subs):
    t=round(d*.72,2)
    delay=round(t*1000)
    captions=False
    if subs and audio:
        write('status.json',{'step':'Распознаю речь'})
        run(FF+['-ss',str(start)]+INPUT+['-i',src,'-t',str(d),'-map','0:a:0','-vn',
             '-ac','1','-ar','16000','-c:a','aac','speech.m4a'])
        write('layout.json',dict(duration=d,w=720,h=1280,lower=False,start=t,y=840,bh=210))
        run([BASE.parent/'link-env/bin/python','-I',BASE/'link-render.py','--speech'])
        captions=Path('speech.ass').stat().st_size>0
    write('status.json',{'step':'Монтирую видео'})
    cmd=FF+['-ss',str(start)]+INPUT+['-i',src]
    # Blurred background and full game frame preserve the HUD and kill feed.
    graph=[
      '[0:v:0]setpts=PTS-STARTPTS,fps=30,split[front][back]',
      '[back]scale=90:160:force_original_aspect_ratio=increase,crop=90:160,boxblur=6:2,eq=brightness=-0.22:saturation=0.75,scale=720:1280,setsar=1[bg]',
      '[front]scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[game]',
      '[bg][game]overlay=(W-w)/2:(H-h)/2:shortest=1[v]']
    if audio:
        graph.append('[0:a:0]aresample=44100,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,apad[a]')
    else:
        graph.append('anullsrc=r=44100:cl=stereo[a]')
    if brand:
        cmd+=INPUT+['-i',AD]
        graph.extend(['[1:v:0]split[r][mask]','[r]crop=1040:400:0:0[col]',
         '[mask]crop=1040:400:0:400,extractplanes=y[alpha]',
         f'[col][alpha]alphamerge,scale=546:210,format=yuva420p,setpts=PTS-STARTPTS+{t}/TB[ad]',
         '[v][ad]overlay=(W-w)/2:840:eof_action=pass:repeatlast=0[mix]',
         f'[1:a:0]aresample=44100,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,adelay={delay}|{delay}[voice]',
         f"[a]volume=0.12:enable='between(t,{t},{t+4.4})'[duck]",
         '[duck][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[out]'])
    else:
        graph+=['[v]null[mix]','[a]anull[out]']
    effect='ass=filename=speech.ass:fontsdir='+str(BASE.parent/'subtitles/fonts') if captions else 'null'
    graph.append('[mix]'+effect+',format=yuv420p[final]')
    run(cmd+['-filter_complex',';'.join(graph),'-map','[final]','-map','[out]','-t',str(d),
        '-threads','1','-c:v','libx264','-preset','veryfast','-crf','22','-maxrate','4500k',
        '-bufsize','6000k','-c:a','aac','-b:a','128k','-movflags','+faststart','tmp.mp4'],900)
    actual=float(run(['/usr/bin/ffprobe','-v','error','-select_streams','v:0','-show_entries',
             'stream=duration','-of','csv=p=0','tmp.mp4'],20))
    if not math.isfinite(actual) or abs(actual-d)>.6: raise ValueError('short output')
    return captions


def process(task):
    src=ROOT/(task['id']+'.mp4')
    if not task.get('plan'):
        write('status.json',{'step':'Проверяю повторы'})
        with src.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        if digest in task['seen']: return {'duplicate':True,'error':'Этот исходник уже был в очереди.'}
        write('status.json',{'step':'Ищу пики звука'})
        return {**plan(src,task['seconds']),'digest':digest}
    p=task['plan']
    caps=render(src,p['starts'][task['index']],p['length'],p['audio'],task['brand'],task['subs'])
    Path('tmp.mp4').replace(task['clip']+'.mp4')
    return {'captions':caps}


def main():
    os.umask(0o077)
    while True:
        Path('heartbeat').touch()
        if Path('request.json').exists() and not Path('result.json').exists():
            task=json.loads(Path('request.json').read_text())
            if Path('started').exists():
                result={'error':'Обработка прервалась. Проверь память и повтори.'}
            else:
                Path('started').touch()
                try:
                    result=process(task)
                except Exception as exc:
                    print('Worker failure',type(exc).__name__,flush=True)
                    result={'error':'Ошибка обработки. Проверь MP4, аудио и установку субтитров.'}
            for name in ['speech.m4a','speech.ass','layout.json','tmp.mp4']:
                Path(name).unlink(missing_ok=True)
            write('result.json',dict(result,token=task['token']))
        time.sleep(2)


if __name__=='__main__': main()
