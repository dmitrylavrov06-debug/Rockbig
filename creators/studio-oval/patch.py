"""Build the optional full-length graphic on top of installed Studio files."""
from pathlib import Path
import sys,hashlib,re
src,out=map(Path,sys.argv[1:])
pkg=Path(__file__).resolve().parent
def asset(name):return (pkg/name).read_text()
def edit(name,*known):
    global file,s
    file=name
    p=src/name
    if not p.is_file() or p.is_symlink() or (known and hashlib.sha256(p.read_bytes()).hexdigest() not in known):
        sys.exit('Не поддерживается версия '+name+'. Нужен редактор с функцией «Чужой баннер».')
    s=p.read_text()
def sub(a,b,n=1):
    global s
    if s.count(a)!=n:sys.exit('Несовместимая версия '+file+' ('+a[:44]+')')
    s=s.replace(a,b)
def save():
    p=out/file
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s)
edit('public/cut/r50fx.js','7a83b8f2732073ae74050fe02202505c7924e296c381f40dfd7c3e6316bf73c3','80e4df769e7b6d5f8188569f555c8a7e6b90c48efb287611b1b49d378ad10ee6')
sub('  const fx={video,areas',asset('graph.js')+'  const fx={video,areas')
save()
(out/'public/cut/orbit.png').write_bytes((pkg/'orbit.png').read_bytes())
edit('public/cut/render.js','65445f1ee95dbfc264e53f7f8b54c672d0b059b7923fa9dcb551b0107ac72188','8809e7c978184d955dc7e6dbbf4804774679bc94ce6303033215da49f53145c6','91fcceb61800be2a4c5e67bc8bf159b3a63305d90047ca21823be7c4b41e8426','5a04b7e94612ac42154d40300dc7ddd773d3a25afef2b24363de155524d41e58')
sub("'r50fx.js'","'r50fx.js?v=orbit1'")
sub(' const [engine,overlay]',""" const orbit=mask?.orbit===true
 if(orbit){vertical=false;header=null;lower=false;position=0;scale=.76;start=0}
 const [engine,overlay]""")
sub("asset('overlay.mp4')","asset(orbit?'orbit.png':'overlay.mp4')")
sub("ff.FS.writeFile('banner.mp4',","ff.FS.writeFile(orbit?'orbit.png':'banner.mp4',")
sub('const w=header?', 'const w=orbit?720:header?')
sub(',h=header?', ',h=orbit?1280:header?')
sub('duration,start,w,h,y,bh,lower','duration,start,w,h,y,bh,lower,orbit')
sub(' let graph=[',""" let graph=orbit?[fx.video,fx.layout,'[composed]null'+speechFilter+'[out]',fx.audio].join(';'):[""")
sub(' const code=ff.exec(', """ if(orbit){
  graph+=';'+picture+'null[timeline];'+fx.sticker
  picture='[branded]'
 }
 const code=ff.exec(""")
sub("'-i','input','-i','banner.mp4',","'-i','input','-i',orbit?'orbit.png':'banner.mp4',")
save()

edit('server.mjs')
sub('JSON.stringify(r50Region(payload.mask))','JSON.stringify({...r50Region(payload.mask),orbit:payload.mask?.orbit===true})',2)
sub('duration, lower, y, bh }),','duration, lower, y, bh, pause: input.orbit!==true }),')
sub('/client.js?v=hold2','/client.js?v=orbit1')
sub('".jpg": "image/jpeg"','".png": "image/png", ".jpg": "image/jpeg"')
save()
edit('link-render.py','b5b1980b1b8eae8e9c6098bf0870130f6446ad32202272a76aa56866cea2309e','ca1bdb98b9f2c4be4e76de75e1878ebfd1b557187fbb49fe0258af280567fc46')
sub('def render(overlay,source',"""def settings():
    return json.loads(Path('mask.json').read_text()) if Path('mask.json').exists() else {}

def render(overlay,source""")
sub("    mask=json.loads(Path('mask.json').read_text()) if Path('mask.json').exists() else {}","    mask=settings()")
sub('    graph=[\n      f\'[clean]',"""    orbit=fx.get('orbit',False)
    if orbit:
        w,h=720,1280
        lower=False
        start,y,bh=0,0,440
    graph=[fx['layout'],fx['audio']] if orbit else [
      f'[clean]""")
sub('    add(overlay)',"""    if orbit:
        cmd+=['-threads','1','-protocol_whitelist','file','-i',str(Path(overlay).with_name('orbit.png'))]
    else: add(overlay)""")
sub("    if auto:\n        cmd+=", "    if auto and not orbit:\n        cmd+=")
sub('lower,start,y,bh,True)','lower,start,y,bh,not orbit)')
sub("    cmd+=['-filter_complex',';'.join(graph)", """    if orbit:
        graph.extend([picture+'null[timeline]',fx['sticker']])
        picture='[branded]'
    cmd+=['-filter_complex',';'.join(graph)""")
sub('plan=cuts(source[3],seconds,True)',"spot=settings().get('orbit') is not True\n        plan=cuts(source[3],seconds,spot)")
sub('round(end-start+4.4,3)','round(end-start+(4.4 if spot else 0),3)')
save()
if (src/'autopilot/api.mjs').exists():
    edit('autopilot/worker.py','345dcc07f16d2d38d7987d2004b2d77c8143994e1e89e81031acf58361fada78')
    sub('    captions=False',"""    orbit=fx.get('orbit',False)
    captions=False""")
    sub('pause=brand,','pause=brand and not orbit,')
    sub('start=t,y=840','start=t,y=0 if orbit else 840')
    sub("    if brand:\n        cmd+=INPUT", """    if orbit:
        cmd+=['-threads','1','-protocol_whitelist','file','-i',AD.with_name('orbit.png')]
        graph=[fx['video'],fx['layout'],'[composed]null[timeline]',fx['sticker'],'[branded]null[mix]',fx['audio']]
    elif brand:
        cmd+=INPUT""")
    save()
    edit('autopilot/api.mjs')
    sub('brand:st.settings.brand,index:0','brand:st.settings.brand,orbit:!!(st.settings.brand&&st.settings.orbit),index:0')
    sub('s.brand?4.4:0','s.brand&&!s.orbit?4.4:0')
    sub('mask:s.mask,index','mask:{...s.mask,orbit:!!s.orbit},index')
    sub('brand:!!v.brand,','brand:!!v.brand,orbit:!!v.brand&&v.orbit===true,')
    save()
    edit('autopilot/index.html')
    sub('<label class="check"><input type="checkbox" id="brand">Вставка Ракетка50 с паузой игры на 4,4 с</label>',
    '<label>Вставка Ракетка50<select id="brand"><option value="off">Без вставки</option><option value="spot">С озвучкой и паузой 4,4 с</option><option value="orbit">Весь ролик без озвучки · овал 9:16</option></select></label><small>В овале края кадра скрыты. Звук исходника сохраняется.</small>')
    sub('/autopilot/app.js"','/autopilot/app.js?v=orbit1"')
    save()
    edit('autopilot/app.js')
    sub("for(const k of ['watch','subs','brand'])","el('brand').value=s.settings.brand?(s.settings.orbit?'orbit':'spot'):'off'\n  for(const k of ['watch','subs'])")
    sub("a.brand?'с рекламой':''","a.orbit?'овальное видео · без озвучки':a.brand?'с рекламой':''")
    sub("brand:checked('brand')","brand:field('brand')!=='off',orbit:field('brand')==='orbit'")
    save()

edit('public/client.js')
# Keep the choice in the editor's state, including transitions from Auto to Split.
sub('function Zf({en:e,visible:a}){',"""function Zf({en:e,visible:a}){
const [orbit,setOrbit]=(0,V.useState)(()=>{try{return localStorage.getItem('r50-orbit')==='yes'}catch{return false}})
function changeOrbit(on){Ve();setOrbit(on);za(on?2:0);try{localStorage.setItem('r50-orbit',on?'yes':'no')}catch{}}
""")
sub('(0,w.jsx)("r50-mask",{english:e?',"""!_n&&!J&&!da&&!p&&(0,w.jsxs)("label",{style:{display:"block",margin:"12px 0",fontWeight:700},children:[
 y("Вставка Ракетка50","Raketka50 banner"),
 (0,w.jsxs)("select",{style:{display:"block",width:"100%",maxWidth:"100%",background:"#15151b",fontSize:16,color:"#fff",border:"1px solid #48484f",borderRadius:10,padding:11,margin:"6px 0"},value:orbit?"orbit":"spot",onChange:T=>changeOrbit(T.target.value==="orbit"),children:[
 (0,w.jsx)("option",{value:"spot",children:y("С озвучкой и паузой 4,4 с","Voice-over and 4.4 s pause")}),
 (0,w.jsx)("option",{value:"orbit",children:y("Весь ролик без озвучки","Full clip without voice-over")})]}),
 orbit&&(0,w.jsx)("small",{style:{display:"block",fontWeight:400},children:y("9:16 · Анимированный баннер сверху. Видео идёт со своим звуком. Овал скрывает края кадра.","9:16 · Animated banner above the video. Original audio continues. The oval hides the corners.")})]}),
 (0,w.jsx)("r50-mask",{english:e?""")
sub('function bx({en:e,','function bx({orbit,en:e,')
sub('function Sx({automatic:e,','function Sx({orbit,automatic:e,')
sub('(bx,{subtitles:t','(bx,{orbit,subtitles:t')
sub('(Sx,{subtitles:t','(Sx,{orbit,subtitles:t')
sub('mask:r50Mask(),subtitles:', 'mask:{...r50Mask(),orbit},subtitles:',6)
sub('et=h?Math.ceil(h/(S-4.4))','et=h?Math.ceil(h/(orbit?S:S-4.4))')
sub('ro((S?D.duration:uu+Rn(k))+4.4)','ro((S?D.duration:uu+Rn(k))+(orbit?0:4.4))')
sub('ro(uu+Rn(k)+4.4)','ro(uu+Rn(k)+(orbit?0:4.4))')
sub('S||k.intro.trim()?0:Ie+.5','orbit||S||k.intro.trim()?0:Ie+.5')
sub('r?"9:16 '+r'\xB7 Full HD"', 'orbit?"720 × 1280":r?"9:16 '+r'\xB7 Full HD"')
sub('/cut/render.js?v=hold2','/cut/render.js?v=orbit1')
for key,end in [('i','Full frame in 9:16 with a voice-over banner in every clip. The server applies filters and exports in Full HD.'),('n','progress bar and voice-over.'),('n','We keep the original aspect ratio.')]:
    j=s.index(end)+len(end)+2
    i=s.rindex('children:'+key+'("',0,j)+9
    assert s[j-2:j]=='")' and j-i<1400
    sub(s[i:j], 'orbit?'+key+'("720 × 1280 · Без пауз и дополнительного звука.","720 × 1280 · No pauses or added audio."):'+s[i:j])
# Manual mode previews the real track. The preview uses the same sprite and proportions.
sub('T.pause(),T.currentTime=C+Ie,E.currentTime=0','T.pause(),T.currentTime=orbit?C:C+Ie,E.currentTime=0')
sub('await E.play()}catch(Pe)', 'await (orbit?T:E).play()}catch(Pe)')
sub('He&&E.currentTime>=C+Ie+_t','He&&E.currentTime>=(orbit?Ne:C+Ie+_t)')
sub('className:"cutPreview",style:{aspectRatio:D.width?', 'className:"cutPreview",style:orbit?{aspectRatio:"9/16",width:"min(100%,20.25dvh)"}:{aspectRatio:D.width?')
sub('ref:at,playsInline:!0,preload:"auto"', 'ref:at,style:orbit?{position:"absolute",left:"1.667%",width:"96.666%",height:"45.625%",top:"36.875%",objectFit:"contain"}:void 0,playsInline:!0,preload:"auto"')
sub('D.width>0&&(Te!==2||ec||He)',"""orbit&&(0,w.jsx)("div",{style:{position:'absolute',inset:0,pointerEvents:'none',background:'url(/cut/orbit.png) center top / 100% auto no-repeat'},children:(0,w.jsx)("div",{style:{position:'absolute',top:(28+8*Math.sin(3*(Xt-C)))/12.8+'%',height:'32.8125%',width:'100%',background:'url(/cut/orbit.png) center '+(Math.floor(Math.max(0,Xt-C)/3)%2?'100%':'75.294%')+' / 100% auto no-repeat'}})}),
 !orbit&&D.width>0&&(Te!==2||ec||He)""")
sub('He?y("'+r'\u041F\u0430\u0443\u0437\u0430'+'","Pause"):y(', 'He?y("Пауза","Pause"):orbit?y("Просмотр","Preview"):y(')
sub('(0,w.jsxs)("div",{className:"cutFit"', '!orbit&&(0,w.jsxs)("div",{className:"cutFit"')
sub('(0,w.jsx)("div",{className:"cutTabs"', '!orbit&&(0,w.jsx)("div",{className:"cutTabs"')
for n in [0,1,3]:
    sub('Te==='+str(n)+'&&(0,w.', '!orbit&&Te==='+str(n)+'&&(0,w.')
sub('Te===2&&(0,w.', '(orbit||Te===2)&&(0,w.')
save()
