"""Patch installed R50 Studio files in a staging tree. Do not import site code."""
from pathlib import Path
import sys,re
src,out=map(Path,sys.argv[1:])
pkg=Path(__file__).resolve().parent
def asset(name):return (pkg/name).read_text()
def edit(name):
    global file,s
    file=name
    p=src/name
    if not p.is_file() or p.is_symlink():sys.exit('Не найден файл '+name)
    s=p.read_text()
def sub(a,b,n=1):
    global s
    if s.count(a)!=n:sys.exit('Другая версия '+file+' ('+a[:48]+'). Установка отменена.')
    s=s.replace(a,b)
def section(start,end,value):
    i=s.index(start)
    j=s.index(end,i+len(start))
    sub(s[i:j],value)
def save():
    p=out/file
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s)

edit('server.mjs')
orbit='orbit:payload.mask?.orbit' in s
region='JSON.stringify({...r50Region(payload.mask),orbit:payload.mask?.orbit===true})' if orbit else 'JSON.stringify(r50Region(payload.mask))'
sub(region,'JSON.stringify({...r50Region(payload.mask),fast:payload.mask?.fast===true'+(',orbit:payload.mask?.orbit===true' if orbit else '')+'})',2)
version='orbit1' if orbit else 'hold2'
sub('/client.js?v='+version,'/client.js?v=speed1')
save()

edit('link-render.py')
sub('def select_formats(info, platform, series=False):',"""def quick_export():
    p=Path('mask.json')
    return p.is_file() and json.loads(p.read_text()).get('fast') is True

def select_formats(info, platform, series=False):""")
sub('    def score(f):','    target=720 if quick_export() else 1080\n    def score(f):')
sub('return (short<=1080, min(1080,short), str(f.get(\'vcodec\')).startswith((\'h264\',\'avc\')), -abs(1080-short))',
"""if target==720:
            # Avoid a 360p stream when 1080p is the only HD rendition.
            return (short>=540, -abs(720-short), str(f.get('vcodec')).startswith(('h264','avc')), -short)
        return (short<=1080, min(1080,short), str(f.get('vcodec')).startswith(('h264','avc')), -abs(1080-short))""")
sub('    scale=min(1,1920/max(width,height),1080/min(width,height))',"""    fast=quick_export()
    scale=min(1,(1280 if fast else 1920)/max(width,height),(720 if fast else 1080)/min(width,height))""")
sub('w,h=(1080,1920) if part or width>720 else (720,1280)','w,h=(1080,1920) if not fast and (part or width>720) else (720,1280)')
sub("    graph.insert(0,fx['video'])","""    if fast:
        graph[0]=graph[0].replace('flags=lanczos','flags=bilinear').replace('hqdn3d=1.0:0.75:0:0,','').replace('unsharp=5:5:0.35:3:3:0','null').replace('scale='+str(w)+':'+str(h)+',setsar=1,format=yuv420p[bg]', 'scale='+str(w)+':'+str(h)+':flags=fast_bilinear,setsar=1,format=yuv420p[bg]')
    graph.insert(0,fx['video'])""")
sub("'-preset','veryfast','-crf','21'", "'-preset','superfast' if fast else 'veryfast','-crf',('27' if fx.get('orbit') else '26') if fast else '21'")
sub("str(min(7000,int(350000/d)))+'k','-bufsize','5000k'", "str(min((1300 if fx.get('orbit') else 2000) if fast else 7000,int(350000/d)))+'k','-bufsize','2600k' if fast else '5000k'")
save()
edit('public/cut/render.js')
sub('async function render({mask,','async function render({engineBlob,mask,')
sub(" const [engine,overlay]=await Promise.all([asset('engine.bin'),", """ const fast=mask?.fast===true
 const [engine,overlay]=await Promise.all([engineBlob?new Response(engineBlob):asset('engine.bin'),""")
sub('1280/Math.max(width,height),720/Math.min(width,height)','(fast?960:1280)/Math.max(width,height),(fast?540:720)/Math.min(width,height)')
sub('width>=720?', '!fast&&width>=720?',2)
if orbit:
    sub('orbit?720:header?', 'orbit?(fast?540:720):header?')
    sub('orbit?1280:header?', 'orbit?(fast?960:1280):header?')
    sub(" const inputs=[]",""" if(fast&&orbit){
  // Resize the sheet once. Composite each frame at output resolution.
  fx.layout=fx.layout.replace('scale=696:584','scale=522:438').replace('scale=696:584','scale=522:438')
   .replace('pad=720:1280:12:472','pad=540:960:8:354')
   .replace('[1:v:0]format=rgba','[1:v:0]scale=540:1590,format=rgba')
   .replace('crop=720:1280','crop=540:960').replace('flags=lanczos','flags=bilinear')
  fx.sticker=fx.sticker.replace('crop=720:420:0:1280','crop=540:314:0:960')
   .replace('crop=720:420:0:1700','crop=540:314:0:1275').replaceAll('28+8*sin','21+6*sin')
 }
 const inputs=[]""")
sub(' const bw=even(Math.min(w*scale',""" if(fast)layout=layout.replaceAll('flags=lanczos','flags=bilinear').replaceAll('unsharp=5:5:0.3:3:3:0','null')
 const bw=even(Math.min(w*scale""")
sub("'-crf','21','-maxrate',Math.min(6000,Math.floor(350000/duration))+'k','-bufsize','4000k'", """'-crf',fast?'25':'21','-maxrate',Math.min(fast?2000:6000,Math.floor(350000/duration))+'k','-bufsize',fast?'2400k':'4000k'""")
save()

def transfer():
    if ' // A separate, opt-in copy.' not in s:
        section(' async function load(path,name,signal,onProgress=()=>{}){',' function can(file){',asset('load.js'))
        sub('return {load,send,can,explain}', 'return {load,send,can,explain,purge}')
        return
    section(' async function load(path,name,signal,onProgress=()=>{}){',' // A separate, opt-in copy.',asset('load.js'))
    sub('/cut/render.js?v=mobile1','/cut/render.js?v=speed1')
    sub('return {load,send,can,explain,controls,compact}', 'return {load,send,can,explain,controls,compact,purge}')

edit('public/client.js')
transfer()
sub('function Zf({en:e,visible:a}){',asset('cache.js')+""";
function Zf({en:e,visible:a}){
const [r50Fast,r50SetFast]=(0,V.useState)(()=>{try{return localStorage.getItem('r50-fast')!=='off'}catch{return true}})
function r50Speed(on){r50SetFast(on);try{localStorage.setItem('r50-fast',on?'on':'off')}catch{}}
""")
sub('(0,w.jsx)("r50-mask",{english:e?',"""!_n&&!J&&!da&&!p&&(0,w.jsxs)("div",{style:{padding:"10px 12px",marginTop:8,background:"#19191e",border:"1px solid #393940",borderRadius:12},children:[
 (0,w.jsxs)("label",{style:{display:"flex",alignItems:"center",gap:10,fontWeight:700,cursor:"pointer"},children:[
 (0,w.jsx)("input",{type:"checkbox",checked:r50Fast,onChange:T=>r50Speed(T.target.checked),style:{width:20,height:20,accentColor:"#ff4836"}}),
 y("Быстрый монтаж","Fast export")]}),
 (0,w.jsx)("small",{style:{display:"block",marginTop:5},children:r50Fast?y("Компактный MP4 · до 720p на сервере, до 540p на телефоне. Отключи для лучшей детализации.","Smaller MP4 · up to 720p on server, 540p on device. Turn off for more detail."):y("Стандартное качество · монтаж и отправка могут занять больше времени.","Standard quality · editing and sharing may take longer.")})
]}),(0,w.jsx)("r50-mask",{english:e?""")
for component in ['bx','Sx']:
    sub('function '+component+'({','function '+component+'({r50Fast,')
    sub('('+component+',{','('+component+',{r50Fast,')
sub('mask:'+('{...r50Mask(),orbit}' if orbit else 'r50Mask()')+',subtitles:', 'mask:{...r50Mask(),'+('orbit,' if orbit else '')+'fast:r50Fast},subtitles:',6)
sub('T=new Worker("/cut/render.js?v='+version+'")','T=new Worker("/cut/render.js?v=speed1")')
sub('T.postMessage(S?{mask:', 'r50StartExport(T,S?{mask:')
sub('volume:na,vertical:O})}catch','volume:na,vertical:O},()=>Qa.current===T,()=>T.onerror())}catch')
sub('children:' + ('orbit?"720 × 1280":' if orbit else '')+'r?"9:16 '+r'\xB7 Full HD"', 'children:r50Fast?(A&&!r?"MP4 · ≤540p":"MP4 · ≤720p"):'+('orbit?"720 × 1280":' if orbit else '')+'r?"9:16 '+r'\xB7 Full HD"')
sub(r'W," \xB7 1080 \xD7 1920"', 'W," · MP4"')
j=s.index('Full frame in 9:16 with a voice-over banner')
i=s.rindex('children:',0,j)+9
sub(s[i:j], 'r50Fast?i("720 × 1280 · Компактные MP4 для отправки.","720 × 1280 · Smaller MP4s for sharing."):'+s[i:j])
sub('await fetch("/api/logout",','R50Transfer.purge();await fetch("/api/logout",')
sub('W.current=a;h(!!a);s(0)', 'W.current=a;h(!!a);s(0);setPending(false)')
save()

if (src/'autopilot/api.mjs').exists():
    edit('autopilot/api.mjs')
    sub('seconds:st.settings.seconds,subs:', 'seconds:st.settings.seconds,fast:st.settings.fast!==false,subs:')
    sub('seconds:v.seconds,subs:', 'seconds:v.seconds,fast:v.fast!==false,subs:')
    if orbit:
        sub('mask:{...s.mask,orbit:!!s.orbit}', 'mask:{...s.mask,fast:s.fast===true,orbit:!!s.orbit}')
    else:
        sub('mask:s.mask,index,seconds', 'mask:{...s.mask,fast:s.fast===true},index,seconds')
    save()
    edit('autopilot/index.html')
    sub('<label class="check"><input type="checkbox" id="subs">','<label class="check"><input type="checkbox" id="fast">Быстрый монтаж · компактный MP4, 720p</label>\n<label class="check"><input type="checkbox" id="subs">')
    sub('/autopilot/app.js'+('?v=orbit1' if orbit else '')+'"','/autopilot/app.js?v=speed1"')
    save()
    edit('autopilot/app.js')
    transfer()
    sub("el('searchOn').checked=s.settings.search","el('fast').checked=s.settings.fast!==false\n  el('searchOn').checked=s.settings.search")
    sub("limit:+field('limit'),watch:", "limit:+field('limit'),fast:checked('fast'),watch:")
    sub("a.seconds+' сек','30 FPS'", "a.seconds+' сек','30 FPS',a.fast!==false?'быстрый монтаж':''")
    sub("await request(action+'/'+id,{});await refresh()", "await request(action+'/'+id,{});if(action==='delete')R50Transfer.purge();await refresh()")
    save()
    edit('autopilot/worker.py')
    sub('    captions=False',"    fast=(mask or {}).get('fast') is True\n    captions=False")
    sub("    d=fx['total']", """    if fast:
        graph=[g.replace('scale=720:1280,setsar=1[bg]','scale=720:1280:flags=fast_bilinear,setsar=1[bg]').replace('flags=lanczos','flags=bilinear') for g in graph]
    d=fx['total']""")
    sub("'-preset','veryfast','-crf','22','-maxrate','4500k'", "'-preset','superfast' if fast else 'veryfast','-crf',('27' if fx.get('orbit') else '26') if fast else '22','-maxrate',('1300k' if fx.get('orbit') else '2000k') if fast else '4500k'")
    sub("'-bufsize','6000k'", "'-bufsize','2600k' if fast else '6000k'")
    save()
