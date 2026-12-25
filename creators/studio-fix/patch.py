"""Patch only the two supported, checksummed dashboard builds. Run on staged files."""
from pathlib import Path
import sys,hashlib,shutil
src,out=map(Path,sys.argv[1:])
pkg=Path(__file__).resolve().parent
def content(name):return (pkg/name).read_text()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,old,new,count=1):
    if s.count(old)!=count:sys.exit('Несовместимая версия: '+old[:60])
    return s.replace(old,new)
def section(s,a,b,new):
    i=s.index(a);j=s.index(b,i+len(a))
    return s[:i]+new+s[j:]
pilot=(src/'autopilot/api.mjs').is_file()
hashes={'public/cut/render.js':'7aff1d6af9dbe36bf102294083109c4ec794330a125efea2ac44b4fdc3653254',
 'link-render.py':'dd95e169e45354762de6c146682c9b287db861f0af7a09b63fafdc50b620a7be',
 'server.mjs':'f9f9d10f7633de54a98206ad68764d3c873aab23d4a3791b127187e6b5e4b78e' if pilot else '1f9639f1718d2bbf4b8830ac620fe4cd153ed05b8d3def9a4f380d362b81153b',
 'public/client.js':'658552975a3efeb678966955475f176901f4e59fe40a942c6f1123d575edd2b5' if pilot else '3349d03baaf0ddb23ad9f3a3daba44c2ce818b4f362ab8c0932c24fa45f79270'}
if pilot:hashes.update({'autopilot/worker.py': '4b450b0b945e2dedbdb8ab6183756c225bccdce0322e04b6d0c6330358edd8f3', 'autopilot/api.mjs': '8c6fbb8dd42233f2fa8c2198a44efd9799355a9c4b0d8ad76ff7ac6d2cf2294f', 'autopilot/app.js': '475bd372e14aa2e884b658a43de458136a729b71f06af67e516b870e40fdd148', 'autopilot/index.html': '27214d8b82537a917ab5c1901cc469d208079a00413bd81be2ea0755a9985779'})
js=src/'public/client.js'
if not pilot and sha(js)=='1029f88f2b64a549433243911eac2d14917f6bb90d6b851caf361b890eb8e3b3':
    js=pkg/'base-client.js'
    if sha(js)!=hashes['public/client.js']:sys.exit('Неверная сборка клиента')
    del hashes['public/client.js']
for name,digest in hashes.items():
    if (src/name).is_symlink() or sha(src/name)!=digest:sys.exit('Другая версия '+name+'. Кабинет не изменён.')
out.mkdir(parents=True,exist_ok=True)
(out/'public/cut').mkdir(exist_ok=True,parents=True)
s=js.read_text()
s=section(s,'async function Uy(e,a,t,l){','var Gf=["TikTok"', '')
s=section(s,'(0,je.useEffect)(()=>(W.current=a,','function te(F,qe=se)',content('share-body.js'))
s=section(s,'async function ba(){if(x)return;m(""),S(!0)','return(0,de.jsxs)("section",{className:"postBox"',content('share-action.js'))
s=replace(s,'W.current=new File([F],u,{type:"video/mp4"}),y(F.name),h(!1)','''W.current=F.type==='video/mp4'?F:new File([F],u,{type:'video/mp4'}),y(F.name),h(!0)''')
s=replace(s,'[le,ue]=(0,je.useState)(()=>hx(a))','[le,ue]=(0,je.useState)(()=>typeof navigator.share==="function"&&typeof navigator.canShare==="function")')
s=replace(s,'className:"primary sendVideo",onClick:ba,disabled:x','className:"primary sendVideo",onClick:ba,disabled:x||pending')
s=section(s,'(0,de.jsx)(Dr,{size:18}),x?o(',']}),x&&t&&(0,de.jsx)("button"', '''(0,de.jsx)(Dr,{size:18}),pending?o("Подготовка MP4 · ","Preparing MP4 · ")+c+"%":x?o("Отправка…","Sharing…"):W.current?o("Поделиться","Share"):o("Повторить подготовку","Retry download")''')
s=replace(s,']}),x&&t&&(0,de.jsx)("button"',']}),pending&&t&&(0,de.jsx)("button"')
s=replace(s,'D.current?.abort(),S(!1),m("")','D.current?.abort(),setPending(false),k(true),m("")')
s=replace(s,'h.current=!1,c.current.click()','h.current=!1,c.current.href.startsWith("blob:")||typeof navigator.share!=="function"||typeof navigator.canShare!=="function"?c.current.click():c.current.dataset.r50Save=1')
s=replace(s,'preload:"metadata",src:te+"/preview/"','preload:"none",src:te+"/preview/"')
s=replace(s,'!_n&&!J&&!da&&!p&&(0,w.jsxs)("div",{className:"autoMode"', '(0,w.jsx)("r50-mask",{english:e?"yes":void 0,hidden:!!(_n||J||da||p)}),!_n&&!J&&!da&&!p&&(0,w.jsxs)("div",{className:"autoMode"')
s=replace(s,'seconds:S,subtitles:o,','seconds:S,mask:r50Mask(),subtitles:o,',2)
s=replace(s,'link:Y,subtitles:o,','link:Y,mask:r50Mask(),subtitles:o,',2)
s=replace(s,'T.postMessage(S?{subtitles:t,','T.postMessage(S?{mask:r50Mask(),subtitles:t,')
s=replace(s,'{subtitles:t,cards:zn(k,e),file:A.file','{mask:r50Mask(),subtitles:t,cards:zn(k,e),file:A.file')
s=replace(s,'T.currentTime=C+Ie,T.volume=na','T.pause(),T.currentTime=C+Ie')
s=replace(s,'await Promise.all([T.play(),E.play()])','await E.play()')
s=section(s,'Te===3&&(0,w.jsxs)(w.Fragment,{children:[fo(y(',']}),(0,w.jsx)(Un,{draft:k,change:U,en:e}', 'Te===3&&(0,w.jsx)("small",{children:y("Во время вставки видео и его звук ставятся на паузу на 4,4 с.","Video and audio pause for the 4.4 s spot.")})')
s=replace(s,'ro(S?D.duration:uu+Rn(k))','ro((S?D.duration:uu+Rn(k))+4.4)')
s=replace(s,'ro(uu+Rn(k))','ro(uu+Rn(k)+4.4)')
s=replace(s,'/cut/render.js?v=speech1','/cut/render.js?v=hold2')
s=replace(s,'et=h?Math.ceil(h/S):0','et=h?Math.ceil(h/(S-4.4)):0')
s=replace(s,'className:"seriesStatus",role:"status",children:[C&&','className:"seriesStatus",role:"status",children:[s?.masks>0&&(0,q.jsx)("small",{children:i("Областей с размытием · ","Blurred areas · ")+s.masks}),C&&')
s=replace(s,'g.subtitles&&!g.subtitleCount&&','g.masks>0&&(0,_.jsx)("small",{children:n("Областей с размытием · ","Blurred areas · ")+g.masks}),g.subtitles&&!g.subtitleCount&&')
s=replace(s,'o(!!E.quiet),c.current=S,le({file:Pe','o(!!E.quiet),c.current=S,le({masks:E.masks,file:Pe')
s=replace(s,'(0,w.jsxs)("a",{ref:s,className:"primary",href:J.url','J.masks>0&&(0,w.jsx)("small",{children:y("Областей с размытием · ","Blurred areas · ")+J.masks}),(0,w.jsxs)("a",{ref:s,className:"primary",href:J.url')
s=replace(s,'!x&&!p&&(0,de.jsxs)("small",{children:[o(', '(0,de.jsx)("div",{ref:mobileBox}),!x&&!p&&(0,de.jsxs)("small",{children:[o(')
(out/'public/client.js').write_text(content('transfer.js')+';\n'+content('mask-ui.js')+';\n'+s)
s=(src/'server.mjs').read_text()
s=replace(s,'plan.length <= 240','plan.length <= 282')
s=replace(s,'if (line === "listening") {','if (/^masks=[0-6]$/.test(line)) {job.masks=(job.masks||0)+Number(line.slice(6));continue;}\n      if (line === "listening") {',2)
s=replace(s,'subtitleCount: job.subtitleCount,','masks: job.masks, subtitleCount: job.subtitleCount,',2)
s=replace(s,'      writeFileSync2(join2(folder, "header.rgb")','      writeFileSync2(join2(folder,"mask.json"),JSON.stringify(r50Region(payload.mask)),{flag:"wx"});\n      writeFileSync2(join2(folder, "header.rgb")')
s=replace(s,'      for (const [key3, pixels] of frames)','      writeFileSync3(join3(folder,"mask.json"),JSON.stringify(r50Region(payload.mask)),{flag:"wx"});\n      for (const [key3, pixels] of frames)')
s=replace(s,'["input.mp4", "ready.mp4",','["mask.json", "input.mp4", "ready.mp4",')

s=replace(s,'  return sendFile(join3(job.path, "ready.mp4"),','  job.expires=Date.now()+15*60000;\n  return sendFile(join3(job.path, "ready.mp4"),')
s=replace(s,'    return sendFile(partPath(job, index),','    job.expires=Math.max(job.expires,Date.now()+15*60000);\n    return sendFile(partPath(job, index),')
s=replace(s,'<script src="/client.js"','<script src="/client.js?v=hold2"')
(out/'server.mjs').write_text(s+'\n'+content('region.js'))
for name in ['link-render.py','r50media.py','public/cut/render.js','public/cut/r50fx.js']:
    shutil.copyfile(pkg/Path(name).name,out/name)
if pilot:
    (out/'autopilot').mkdir(exist_ok=True)
    for name in ['worker.py','index.html','app.js','api.mjs']:
        data=content(name)
        if name=='app.js':data=content('transfer.js')+';\n'+content('mask-ui.js')+';\n'+data
        if name=='api.mjs':data+='\n'+content('region.js')
        (out/'autopilot'/name).write_text(data)
