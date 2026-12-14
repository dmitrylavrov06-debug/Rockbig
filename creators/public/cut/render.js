// @ffmpeg/core 0.12.10, GPL-2.0-or-later. See license.txt and https://github.com/ffmpegwasm/ffmpeg.wasm
importScripts('ffmpeg-core.js')
const stage=(name,percent)=>postMessage({name,percent})
async function asset(path){
 const response=await fetch('/cut/'+path)
 if(!response.ok)throw Error('Материалы не загрузились. Проверь подключение и повтори попытку.')
 return response
}
async function render({file,width,height,duration,start,position,scale,volume,from=0,vertical=false}){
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
 ff.ffprobe('-v','error','-protocol_whitelist','file','-select_streams','a:0','-show_entries','stream=index','-of','csv=p=0','-o','audio.txt','input')
 const audio=ff.FS.readFile('audio.txt',{encoding:'utf8'}).trim().length>0
 ff.reset()
 let percent=7
 ff.setProgress(({time})=>{
  const next=Math.min(99,7+Math.floor(92*time/(duration*1e6)))
  if(next>percent){percent=next;stage('Монтируем ролик',percent)}
 })
 const even=n=>Math.max(2,Math.round(n/2)*2)
 // Center-crop the source before resizing to match object-fit: cover.
 if(vertical){
  const short=2*Math.floor(Math.min(width/9,height/16)/2)
  if(!short)throw Error('Слишком маленькое видео.')
  width=short*9;height=short*16
 }
 const crop=vertical?'crop='+width+':'+height+',':''
 const ratio=Math.min(1,1280/Math.max(width,height),720/Math.min(width,height))
 const w=even(width*ratio),h=even(height*ratio)
 const bw=even(Math.min(w*scale, h*1.2)),bh=even(bw*400/1040)
 const y=2*Math.round((h-bh)*position/2)
 const delay=Math.round(1000*start)
 const graph=[
  '[0:v:0]setpts=PTS-STARTPTS,fps=30,'+crop+'scale='+w+':'+h+':flags=fast_bilinear,setsar=1,format=yuv420p[base]',
  '[1:v]split[image][mask]',
  '[image]crop=1040:400:0:0[rgb]',
  '[mask]crop=1040:400:0:400,extractplanes=y[alpha]',
  '[rgb][alpha]alphamerge,scale='+bw+':'+bh+',format=yuva420p,setpts=PTS-STARTPTS+'+start+'/TB[ad]',
  '[base][ad]overlay=(W-w)/2:'+y+':eof_action=pass:repeatlast=0[out]',
  '[1:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,adelay='+delay+'|'+delay+'[voice]',
  audio?"[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,volume="+volume+":enable='between(t,"+start+","+(start+4.4)+")'[music];[music][voice]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95:level=0,apad[sound]":"[voice]apad[sound]"
 ].join(';')
 stage('Монтируем ролик',7)
 const code=ff.exec('-loglevel','warning','-protocol_whitelist','file','-threads','1','-ss',from.toFixed(3),'-t',duration.toFixed(3),'-i','input','-i','banner.mp4','-filter_complex',graph,'-map','[out]','-map','[sound]','-t',duration.toFixed(3),'-c:v','libx264','-preset','ultrafast','-crf','21','-pix_fmt','yuv420p','-threads','1','-c:a','aac','-b:a','160k','-movflags','+faststart','result.mp4')
 if(code!==0){console.error(logs);throw Error('Не удалось собрать видео. Попробуй более короткий файл MP4 с кодеком H.264.')}
 const result=ff.FS.readFile('result.mp4')
 if(result.length<1500)throw Error('Не удалось прочитать видеодорожку.')
 postMessage({result:result.buffer},[result.buffer])
}
self.onmessage=e=>render(e.data).catch(err=>{console.error(err);postMessage({error:/[а-яё]/i.test(err.message)?err.message:'Не удалось запустить монтаж. Открой сайт в свежей версии Chrome или Safari и повтори попытку.'})})
