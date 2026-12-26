// @ffmpeg/core 0.12.10, GPL-2.0-or-later. See license.txt and https://github.com/ffmpegwasm/ffmpeg.wasm
importScripts('ffmpeg-core.js','r50fx.js')
const stage=(name,percent)=>postMessage({name,percent})
async function asset(path){
 const response=await fetch('/cut/'+path)
 if(!response.ok)throw Error('Материалы не загрузились. Проверь подключение и повтори попытку.')
 return response
}
async function render({mask,subtitles=false,cards={},header,lower=false,file,width,height,duration,start,position,scale,volume,from=0,vertical=false}){
 stage('Загружаем редактор',2)
 const [engine,overlay]=await Promise.all([asset('engine.bin'),asset('overlay.mp4')])
 const stream=engine.body.pipeThrough(new DecompressionStream('gzip'))
 const wasmBinary=await new Response(stream).arrayBuffer()
 const ff=await createFFmpegCore({wasmBinary})
 stage('Подготавливаем видео',6)
 ff.FS.writeFile('input',new Uint8Array(await file.arrayBuffer()),{canOwn:true})
 ff.FS.writeFile('banner.mp4',new Uint8Array(await overlay.arrayBuffer()))
 const logs=[]
 ff.setLogger(({message})=>{logs.push(message);if(logs.length>20)logs.shift()})
 ff.ffprobe('-v','error','-protocol_whitelist','file','-select_streams','a','-show_entries','stream=index:stream_disposition=original,dub,visual_impaired:stream_tags=handler_name,title','-of','json','-o','audio.txt','input')
 const tracks=JSON.parse(ff.FS.readFile('audio.txt',{encoding:'utf8'})).streams||[]
 const audio=tracks.length>0
 let track=0
 if(tracks.length>1){
  const options=tracks.map(({disposition:d={},tags:t={}},i)=>{
   const name=[t.title,t.handler_name].join(' ')
   return {i,dub:d.dub||d.visual_impaired||/\bdubbed\b|дубляж|автоперевод/i.test(name),original:d.original||/\boriginal\b|оригинал/i.test(name)}
  }).filter(t=>!t.dub)
  const original=options.find(t=>t.original)
  if(!original&&options.length!==1)throw Error('В файле несколько озвучек. Загрузи видео с одной оригинальной дорожкой.')
  track=(original||options[0]).i
 }
 ff.reset()
 let raw=new Uint8Array()
 if(!mask||mask.mode==='auto'){
  stage('Проверяем баннеры',6)
  if(ff.exec('-v','error','-protocol_whitelist','file','-ss',from.toFixed(3),'-t',duration.toFixed(3),'-i','input',
    '-map','0:v:0','-an','-vf','fps=3,scale=192:108:flags=area,format=gray','-f','rawvideo','scan.gray')===0){
   raw=ff.FS.readFile('scan.gray');ff.FS.unlink('scan.gray')
  }
  ff.reset()
 }
 const fx=R50FX.build({width,height,duration,start,mask,offset:from,audio:audio?'0:a:'+track:null},raw)
 const even=n=>Math.max(2,Math.round(n/2)*2)
 // Center-crop the source before resizing to match object-fit: cover.
 if(vertical){
  const short=2*Math.floor(Math.min(width/9,height/16)/2)
  if(!short)throw Error('Слишком маленькое видео.')
  width=short*9;height=short*16
 }
 const crop=vertical?'crop='+width+':'+height+',':''
 const ratio=Math.min(1,1280/Math.max(width,height),720/Math.min(width,height))
 const w=header?(width>=720?720:540):even(width*ratio),h=header?(width>=720?1280:960):even(height*ratio)
 const inputs=[]
 let layout='[clean]'+crop+'scale='+w+':'+h+':flags=lanczos,setsar=1,unsharp=5:5:0.3:3:3:0,format=yuv420p[base]'
 if(header){
  ff.FS.writeFile('header.rgb',Uint8Array.from(atob(header),c=>c.charCodeAt(0)))
  inputs.push('-f','rawvideo','-pixel_format','rgb24','-video_size','540x64','-framerate','30','-i','header.rgb')
  // Keep the permanent strip above the image, even with legacy lower=true.
  const left=even(w*.08),strip=w-2*left,head=even(strip*64/540)
  const top=even(h*.127),bar=even(h*.005),videoY=top+head+bar+even(h*.008)
  const available=h-videoY-even(h*.035)
  if(lower)position=.24
  layout=[
   '[clean]split[fill][subject]',
   '[fill]scale=54:96:force_original_aspect_ratio=increase,crop=54:96,boxblur=6:2,eq=brightness=-0.16:saturation=1.25,scale='+w+':'+h+':flags=fast_bilinear,setsar=1,format=yuv420p[bg]',
   '[subject]scale='+w+':'+available+':flags=lanczos:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,unsharp=5:5:0.3:3:3:0[fg]',
   "[bg][fg]overlay=(W-w)/2:'max("+videoY+",(H-h)/2)':shortest=1[clip]",
   '[2:v]split[brand][swatch]',
   '[brand]scale='+strip+':'+head+',setsar=1,pad='+strip+':'+(head+bar)+':0:0:color=0x121219,loop=loop='+Math.ceil(duration*30)+':size=1:start=0,settb=1/30,setpts=N[tag]',
   '[swatch]crop=4:4:0:0,scale='+strip+':'+bar+',setsar=1[line]',
   "[tag][line]overlay=x='W*(min(t/"+duration+",1)-1)':y="+head+":eval=frame[tagged]",
   '[clip][tagged]overlay='+left+':'+top+':shortest=1,format=yuv420p[base]'
  ].join(';')
 }
 const bw=even(Math.min(w*scale, h*1.2)),bh=even(bw*400/1040)
 const y=2*Math.round((h-bh)*position/2)
 const inputDuration=duration
 let speechFilter=''
 let quiet=subtitles&&!audio
 if(subtitles&&audio){
  stage('Распознаём речь',7)
  const result=ff.exec('-v','error','-protocol_whitelist','file','-ss',from.toFixed(3),'-i','input',
   '-map','0:a:'+track,'-t',duration.toFixed(3),'-vn','-ac','1','-ar','16000','-c:a','aac','-b:a','28k','speech.m4a')
  if(result!==0)throw Error('Не удалось извлечь звук для субтитров.')
  const bytes=ff.FS.readFile('speech.m4a')
  ff.FS.unlink('speech.m4a')
  ff.reset()
  let binary=''
  for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192))
  const res=await fetch('/api/speech',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({audio:btoa(binary),duration,start,w,h,y,bh,lower})})
  if(!res.ok)throw Error('Не удалось распознать речь. Повтори попытку или отключи субтитры.')
  const {script}=await res.json()
  quiet=!script
  if(script){
   const font=await fetch('/api/speech/font')
   if(!font.ok)throw Error('Не загрузился шрифт субтитров.')
   ff.FS.mkdir('fonts')
   ff.FS.writeFile('fonts/Montserrat.ttf',new Uint8Array(await font.arrayBuffer()))
   ff.FS.writeFile('speech.ass',new TextEncoder().encode(script))
   speechFilter=',ass=filename=speech.ass:fontsdir=fonts'
  }
 }
 duration=fx.total
 let percent=7
 ff.setProgress(({time})=>{
  const next=Math.min(99,7+Math.floor(92*time/(duration*1e6)))
  if(next>percent){percent=next;stage('Монтируем ролик',percent)}
 })
 let graph=[
  fx.video,layout,
  '[1:v]split[image][mask]',
  '[image]crop=1040:400:0:0[rgb]',
  '[mask]crop=1040:400:0:400,extractplanes=y[alpha]',
  '[rgb][alpha]alphamerge,scale='+bw+':'+bh+',format=yuva420p,'+fx.ad+'[ad]',
  '[base]'+fx.freeze+'[held]',
  '[held][ad]overlay=(W-w)/2:'+y+':eof_action=pass:repeatlast=0'+fx.enable+speechFilter+'[out]',
  fx.audio
 ].join(';')
 const frames=['intro','outro'].filter(key=>cards[key])
 let picture='[out]',sound='[sound]'
 if(frames.length){
  const segments=['[body]']
  graph+=';[out]trim=duration='+duration+',setpts=PTS-STARTPTS[body]'
  for(const [i,key] of frames.entries()){
   const rgb=Uint8Array.from(atob(cards[key]),c=>c.charCodeAt(0))
   if(rgb.length!==576*216*3)throw Error('Не удалось прочитать титры.')
   ff.FS.writeFile(key+'.rgb',rgb)
   inputs.push('-f','rawvideo','-pixel_format','rgb24','-video_size','576x216','-framerate','30','-i',key+'.rgb')
   graph+=';['+(2+i)+':v]scale='+w+':'+h+':force_original_aspect_ratio=decrease,pad='+w+':'+h+':(ow-iw)/2:(oh-ih)/2:color=0x111116,setsar=1,format=yuv420p,loop=loop=119:size=1:start=0,setpts=N/(30*TB)['+key+']'
   segments.splice(key==='intro'?0:segments.length,0,'['+key+']')
  }
  const lead=cards.intro?4000:0
  graph+=';'+segments.join('')+'concat=n='+segments.length+':v=1:a=0[final];[sound]atrim=duration='+duration+',adelay='+lead+'|'+lead+',apad[full]'
  picture='[final]';sound='[full]'
  duration+=4*frames.length
 }
 stage('Монтируем ролик',7)
 const code=ff.exec('-loglevel','warning','-protocol_whitelist','file','-threads','1','-ss',from.toFixed(3),'-t',inputDuration.toFixed(3),'-i','input','-i','banner.mp4',...inputs,'-filter_complex',graph,'-map',picture,'-map',sound,'-t',duration.toFixed(3),'-c:v','libx264','-preset','ultrafast','-crf','21','-maxrate',Math.min(6000,Math.floor(350000/duration))+'k','-bufsize','4000k','-pix_fmt','yuv420p','-threads','1','-c:a','aac','-b:a','128k','-movflags','+faststart','result.mp4')
 if(code!==0){console.error(logs);throw Error('Не удалось собрать видео. Попробуй более короткий файл MP4 с кодеком H.264.')}
 const result=ff.FS.readFile('result.mp4')
 if(result.length<1500)throw Error('Не удалось прочитать видеодорожку.')
 postMessage({quiet,masks:fx.areas.length,result:result.buffer},[result.buffer])
}
// Re-encode the finished MP4 only. Do not run the editor, insert another
// banner, trim, or upload the file. Check both input and output durations.
async function compactExport(file){
 stage('Читаем MP4',1)
 const engine=await asset('engine.bin')
 const stream=engine.body.pipeThrough(new DecompressionStream('gzip'))
 const ff=await createFFmpegCore({wasmBinary:await new Response(stream).arrayBuffer()})
 ff.FS.writeFile('source.mp4',new Uint8Array(await file.arrayBuffer()),{canOwn:true})
 const probe=path=>{
  const out=path+'.json'
  ff.ffprobe('-v','error','-protocol_whitelist','file','-f','mov','-select_streams','v:0','-show_entries','stream=duration,width,height:format=duration','-of','json','-o',out,path)
  const info=JSON.parse(ff.FS.readFile(out,{encoding:'utf8'}))
  ff.reset()
  const v=info.streams[0],seconds=Number(v.duration||info.format.duration)
  if(!Number.isFinite(seconds)||seconds<=0)throw Error('duration')
  return {seconds,width:v.width,height:v.height}
 }
 const input=probe('source.mp4')
 const d=input.seconds
 // Reserve room for AAC and the MP4 container. Keep the original aspect ratio.
 const rate=Math.max(160,Math.min(2500,Math.floor(158000/d)-112))
 let last=2
 ff.setProgress(({time})=>{
  const n=Math.min(99,Math.floor(100*time/(d*1e6)))
  if(n>last){last=n;stage('Готовим копию',n)}
 })
 const args=['-v','error','-protocol_whitelist','file','-threads','1','-f','mov','-i','source.mp4',
  '-map','0:v:0','-map','0:a:0?','-map_metadata','-1',
  '-vf',"fps=30,scale=w='min(iw,1280)':h='min(ih,1280)':force_original_aspect_ratio=decrease:force_divisible_by=2:flags=fast_bilinear,setsar=1",
  '-threads','1','-c:v','libx264','-preset','ultrafast','-crf','24','-maxrate',rate+'k','-bufsize',rate+'k',
  '-pix_fmt','yuv420p','-c:a','aac','-ac','2','-ar','48000','-b:a','96k','-movflags','+faststart','mobile.mp4']
 if(ff.exec(...args)!==0)throw Error('compact')
 ff.reset()
 ff.FS.unlink('source.mp4')
 const out=probe('mobile.mp4')
 if(Math.abs(out.seconds-d)>.25)throw Error('length')
 const bytes=ff.FS.readFile('mobile.mp4')
 postMessage({result:bytes.buffer},[bytes.buffer])
}
self.onmessage=e=>(e.data.task==='compact'?compactExport(e.data.file):render(e.data)).catch(err=>{console.error(err);postMessage({error:/[а-яё]/i.test(err.message)?err.message:'Не удалось запустить монтаж. Открой сайт в свежей версии Chrome или Safari и повтори попытку.'})})
