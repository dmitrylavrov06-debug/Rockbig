import {useEffect,useRef,useState} from 'react'
import {Copy,Link2,Archive,Check,Download,Film,Scissors,Upload} from 'lucide-react'
import {youtubeLink} from '../video-link'
import {cleanTopic} from './captions'
import {autoStyle} from './auto-style'
import {SubtitleOption,type SubtitleProps} from './subtitle-option'
import {ShareVideo} from './share-video'

type Job={subtitles?:boolean,subtitleCount?:number,listening?:boolean,id:string,youtube?:boolean,title?:string,importing?:boolean,bytes?:number,state:'upload'|'queued'|'running'|'ready'|'error',received:number,total:number,
 progress:number,done:number,plan:number[],seconds:number,error?:string,expires:number}
const root='/api/series'
const post=(data:unknown)=>({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
function format(n:number){
 const ticks=Math.round(n*10)
 return Math.floor(ticks/600)+':'+String(Math.floor(ticks/10)%60).padStart(2,'0')+(ticks%10?'.'+ticks%10:'')
}
const size=(n:number)=>Math.round(n/1048576*10)/10
const number=(i:number)=>String(i).padStart(3,'0')
async function request(url:string,options:RequestInit={}){
 const r=await fetch(url,{cache:'no-store',...options})
 const result=await r.json().catch(()=>({}))
 if(!r.ok&&!result.id)throw Error(r.status===404&&url===root?'setup':r.status===401?'login':r.status===413?'limit':result.error||'network')
 return result
}
export function SeriesEditor({en,visible,initial,initialUrl,lock,subtitles,toggleSubtitles}:SubtitleProps&{initialUrl:string,en:boolean,visible:boolean,initial?:File,lock:(v:boolean)=>void}){
 const t=(ru:string,eng:string)=>en?eng:ru
 const [byLink,via]=useState(!initial),[raw,setUrl]=useState(initialUrl)
 const link=byLink?youtubeLink(raw):''
 const [file,pick]=useState(initial),[seconds,choose]=useState(60),[duration,measure]=useState(0)
 const [job,update]=useState<Job>(),[busy,wait]=useState(false),[opening,open]=useState(true)
 const [error,show]=useState(''),[selected,select]=useState(1),[received,count]=useState(0)
 const controller=useRef<AbortController|null>(null),movie=useRef<HTMLVideoElement>(null)
 const [retry,refresh]=useState(0)
 const base=job?root+'/'+job.id:''
 const done=job?.done||0
 const finished=job?.state==='ready'||job?.state==='error'
 const messages:Record<string,string>={
  url:t('Вставь ссылку на одно видео YouTube или Shorts.','Paste a link to one YouTube video or Short.'),
  access:t('Нужен доступный ролик YouTube без ограничений. Закрытые видео и трансляции не поддерживаются.','Choose an available YouTube video. Private videos and live streams are unsupported.'),
  source:t('Не удалось получить видео с YouTube. Проверь ссылку или загрузи исходный файл.','Could not retrieve the YouTube video. Check the link or upload the source file.'),
  clean:t('Нет доступного формата. Загрузи исходный файл.','No supported format available. Upload the source file.'),
  clipboard:t('Вставь ссылку через меню клавиатуры.','Paste the link using the keyboard menu.'),
  subtitles:t('Не удалось распознать речь. Перезапусти нарезку или отключи субтитры.','Speech recognition failed. Retry or turn off subtitles.'),
  space:t('На сервере мало свободного места. Скачай готовые части и удали серию.','Server storage is low. Save available clips and delete the series.'),
  limit:t('Видео вместе со звуком превышает 2 ГБ. Выбери другой исходник.','Video and audio exceed 2 GB. Choose another source.'),
  duration:t('Выбери видео длиной от 4,4 секунды до 2 часов.','Choose a video between 4.4 seconds and 2 hours.'),
  original:t('Не удалось выбрать оригинальную озвучку. Загрузи файл с одной звуковой дорожкой.','Keep a single original audio track.'),
  media:t('Не удалось открыть видео. Попробуй MP4 с кодеком H.264.','Cannot read the video. Try H.264 MP4.'),
  busy:t('Очередь заполнена. Попробуй чуть позже.','The queue is full. Try again later.'),
  login:t('Войди в кабинет ещё раз.','Sign in again.'),
  expired:t('Срок хранения истёк. Выбери исходное видео заново.','Series expired. Select the source again.'),
  setup:t('Обнови серверный редактор.','Update the editor on the server.'),
  encode:t('Монтаж прервался. Сохрани готовые части и попробуй другой исходник.','Export stopped. Save any finished clips and try a different file.'),
  network:t('Проверь подключение.','Check your connection.')
 }
 useEffect(()=>{
  measure(0)
  if(!file)return
  const url=URL.createObjectURL(file),v=document.createElement('video')
  v.preload='metadata'
  v.onloadedmetadata=()=>{if(Number.isFinite(v.duration))measure(v.duration)}
  v.src=url
  return ()=>{v.onloadedmetadata=null;v.removeAttribute('src');v.load();URL.revokeObjectURL(url)}
 },[file])
 useEffect(()=>{
  lock(busy)
  return ()=>lock(false)
 },[busy])
 useEffect(()=>()=>controller.current?.abort(),[])
 useEffect(()=>{
  if(!visible)movie.current?.pause()
 },[visible])
 useEffect(()=>{
  if(!busy)return
  function warn(e:BeforeUnloadEvent){e.preventDefault();e.returnValue=''}
  window.addEventListener('beforeunload',warn)
  return ()=>window.removeEventListener('beforeunload',warn)
 },[busy])
 useEffect(()=>{
  if(busy)return
  let stop=false,timer:ReturnType<typeof setTimeout>
  async function poll(){
   try{
    const id=job?.id||(await request(root)).id
    if(stop||!id)return
    const next=await request(root+'/'+id)
    if(stop)return
    via(!!next.youtube);update(next);show('')
    timer=setTimeout(poll,next.state==='running'||next.state==='queued'?2000:20000)
   }catch(e){
    if(stop)return
    const msg=(e as Error).message
    show(msg)
    if(msg==='expired'){update(undefined);select(1)}
    else if(msg!=='login')timer=setTimeout(poll,5000)
   }finally{if(!stop)open(false)}
  }
  poll()
  return ()=>{stop=true;clearTimeout(timer)}
 },[job?.id,busy,retry])
 async function start(){
  if(busy||opening)return
  if(byLink){
   if(!link)return show('url')
   wait(true);show('');select(1)
   try{
    const {id}=await request(root,post({link,seconds,subtitles,...autoStyle(link)}))
    update(await request(root+'/'+id))
   }catch(e){show((e as Error).message)}
   finally{wait(false);refresh(n=>n+1)}
   return
  }
  if(!file)return
  if(!file.size)return show('media')
  if(file.size>2048*1048576)return show('limit')
  if(duration&&(duration<4.4||duration>7200.05))return show('duration')
  const abort=new AbortController()
  controller.current=abort
  const signal=abort.signal
  wait(true);show('');count(0);select(1)
  try{
   const {id}=await request(root,{...post({total:file.size,seconds,subtitles,...autoStyle()}),signal})
   const path=root+'/'+id
   const status=await request(path,{signal})
   update(status)
   if(status.received||status.state!=='upload'||status.total!==file.size)return
   let pos=0
   while(pos<file.size){
    const chunk=file.slice(pos,pos+768*1024)
    let sent=false
    for(let i=0;i<4&&!sent;i++){
     if(signal.aborted)return
     try{
      const out=await request(path+'/chunk/'+pos,{method:'POST',body:chunk,headers:{'Content-Type':'application/octet-stream'},signal})
      sent=out.received===pos+chunk.size
     }catch(e){
      if(signal.aborted)return
      if(['space','login','limit','expired'].includes((e as Error).message))throw e
     }
     if(!sent){
      await new Promise(resolve=>setTimeout(resolve,600*(i+1)))
      const state=await request(path,{signal}).catch(()=>null)
      sent=state?.received===pos+chunk.size
     }
    }
    if(!sent)throw Error('network')
    pos+=chunk.size;count(pos)
   }
   if(!signal.aborted){pick(undefined);update(await request(path,{signal}))}
  }catch(e){if(!signal.aborted)show((e as Error).message)}
  finally{if(controller.current===abort){controller.current=null;wait(false);refresh(n=>n+1)}}
 }
 async function reset(){
  if(!job)return
  if((done||busy||job.state==='running')&&!confirm(t('Остановить обработку и удалить серию с сервера?','Stop processing and delete this series from the server?')))return
  controller.current?.abort()
  try{
   await request(base+'/cancel',post({})).catch(e=>{if(e.message!=='expired')throw e})
   update(undefined);select(1);count(0);show('');refresh(n=>n+1)
  }catch{show('network')}
 }
 async function paste(){
  try{setUrl((await navigator.clipboard.readText()).trim().slice(0,2048));show('')}
  catch{document.getElementById('series-link')?.focus();show('clipboard')}
 }
 function chooseFile(f?:File){
  if(!f)return
  pick(f);show('');measure(0)
 }
 const problem=error||job?.error
 const title=Array.from(cleanTopic(job?.title||'')).slice(0,70).join('')
 const topic=(title?title+' · ':'')+t('Часть ','Part ')+selected
 const progress=busy?Math.floor(100*received/(file?.size||1)):job?.progress||0
 const estimate=duration?Math.ceil(duration/seconds):0
 return <section className="series" data-rendering={busy||undefined}>
 {!job&&!busy&&<>
 <div className="seriesIntro"><b><Film size={19}/>{t('Длинное видео для TikTok','Long video for TikTok')}</b>
 <small>{t('В каждой части будет вставка с озвучкой. Сохраним весь кадр, улучшим резкость и подготовим вертикальные MP4 в Full HD.','Full frame in 9:16 with a voice-over banner in every clip. The server applies filters and exports in Full HD.')}</small></div>
 <div className="seriesSource cutPresets" role="group" aria-label={t('Источник видео','Video source')}>
 <button type="button" aria-pressed={byLink} onClick={()=>{via(true);show('')}}><Link2 size={16}/>YouTube</button>
 <button type="button" aria-pressed={!byLink} onClick={()=>{via(false);show('')}}><Upload size={16}/>{t('Файл','File')}</button>
 </div>
 {byLink?<div className="seriesLink">
 <label htmlFor="series-link">{t('Ссылка на видео YouTube','YouTube video link')}</label>
 <div className="linkField"><input type="text" inputMode="url" id="series-link" placeholder="https://youtu.be/…" spellCheck={false} autoCapitalize="none" autoComplete="off" maxLength={2048} value={raw} onChange={e=>{setUrl(e.target.value);show('')}} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();start()}}}/>
 {navigator.clipboard?.readText&&<button type="button" aria-label={t('Вставить ссылку','Paste link')} onClick={paste}><Copy size={18}/></button>}</div>
 <small>{t('До 2 часов и 2 ГБ. Используй свои видео или материалы с разрешением на скачивание и монтаж.','Up to 2 hours and 2 GB. Use your own videos or clips you have permission to download and edit.')}</small>
 </div>:<>
 <label className={'drop'+(file?' compact':'')} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();chooseFile(e.dataTransfer.files[0])}}>
 <input type="file" accept="video/mp4,video/quicktime,video/webm,video/x-matroska,.mkv,.mov,.m4v" onChange={e=>{chooseFile(e.target.files?.[0]);e.target.value=''}}/>
 <Upload size={file?18:27}/><b>{file?.name||t('Выбрать длинное видео','Choose a long video')}</b>
 <small>{file?t('Заменить','Replace'):t('MP4, MOV, WebM, MKV · до 2 ГБ и 2 часов','MP4, MOV, WebM, MKV · up to 2 GB and 2 hours')}</small>
 </label>
 {file&&<small>{size(file.size)} {t('МБ','MB')} {duration?' · '+format(duration)+' · '+t('Частей — ','Clips — ')+estimate:''}</small>}
 </>}
 <b>{t('Максимальная длина части','Maximum clip length')}</b>
 <div className="cutPresets">{[30,60,90].map(n=><button key={n} aria-pressed={n===seconds} onClick={()=>choose(n)}>{n} {t('сек','sec')}</button>)}</div>
 <SubtitleOption en={en} subtitles={subtitles} toggleSubtitles={toggleSubtitles} series/>
 <small>{byLink?t('Готовые части можно отправлять в TikTok по одной, пока остальные монтируются.','Share finished clips to TikTok while the rest are rendering.'):t('Короткий остаток распределим между двумя последними частями. Файл отправится на сервер после нажатия кнопки.','A short tail is shared between the last two clips. The upload starts when you press the button.')}</small>
 <button className="primary" disabled={opening||(byLink?!raw.trim():!file)} onClick={start}><Scissors size={17}/>{byLink?t('Нарезать по ссылке','Split from link'):t('Загрузить и нарезать','Upload and split')}</button>
 </>}
 {(busy||job)&&<div className="seriesStatus" role="status">
 {title&&<span className="seriesName">{title}</span>}
 <div className="row"><b>{busy&&byLink?t('Запускаем нарезку','Starting'):busy?t('Загрузка видео','Uploading'):job?.state==='upload'?t('Загрузка прервана','Upload interrupted'):job?.state==='queued'?t('В очереди','Queued'):job?.state==='error'?t('Монтаж остановлен','Export stopped'):finished?t('Готово','Completed'):job?.importing?t('Загрузка с YouTube','Downloading from YouTube'):job?.listening?t('Распознаём речь','Transcribing speech'):job?.plan.length?t('Монтаж','Rendering'):t('Проверяем видео','Checking video')}</b>
 <b>{busy&&!byLink?progress+'%':job?.importing&&job.bytes?size(job.bytes)+t(' МБ',' MB'):job?.plan.length?done+' / '+job.plan.length:''}</b></div>
 {busy||job?.state==='running'?<progress max={100} value={job?.importing||busy&&byLink?undefined:progress}/>:null}
 {job?.subtitles&&job.state==='ready'&&<small>{job.subtitleCount?t('Частей с субтитрами — ','Clips with subtitles — ')+job.subtitleCount:t('Речь не найдена. Файлы сохранены без субтитров.','No speech detected. Clips saved without subtitles.')}</small>}
 <small>{busy&&byLink?t('Проверяем ссылку…','Checking link…'):busy?t('Оставь вкладку открытой до конца загрузки.','Keep this tab open until the upload finishes.'):job?.state==='upload'?t('Удали неполную загрузку и начни заново.','Delete the partial upload and start over.'):finished&&done?t('Серия доступна до ','Available until ')+new Date(job!.expires).toLocaleTimeString(en?'en-GB':'ru-RU',{hour:'2-digit',minute:'2-digit'})+t(' по местному времени.',' local time.'):!finished?t('Можно закрыть вкладку. Части появятся здесь по мере готовности.','You can close this tab. Clips appear here as they finish.'):''}</small>
 </div>}
 {problem&&<p role="alert" className="hint">{messages[problem]||messages.network}</p>}
 {!!done&&job&&<>
 {finished&&<a className="primary" href={base+'/zip'} download="RAKETKA50.zip"><Archive size={18}/>{t('Скачать все','Download all')} · ZIP</a>}
 <div className="seriesList">
 {job.plan.slice(0,done).map((duration,i)=><div key={i} className="seriesRow">
 <button aria-pressed={selected===i+1} onClick={()=>select(i+1)}><Check size={16}/>{t('Часть ','Part ')}{i+1}<small>{format(duration)}</small></button>
 <a href={base+'/file/'+(i+1)} download={'RAKETKA50-'+number(i+1)+'.mp4'} aria-label={t('Скачать часть ','Download part ')+(i+1)}><Download size={17}/> MP4</a>
 </div>)}
 </div>
 <div className="ready"><b>{t('Часть ','Part ')}{selected} · 1080 × 1920</b><video key={base+selected} ref={movie} playsInline controls preload="metadata" src={base+'/preview/'+selected}/></div>
 <ShareVideo key={base+selected} en={en} path={base+'/file/'+selected} filename={'RAKETKA50-'+number(selected)+'.mp4'} topic={topic}/>
 </>}
 {job&&<button className="account" onClick={reset}>{job.state==='error'&&!done?t('Выбрать другое видео','Choose another video'):busy||!finished?t('Отменить и удалить','Cancel and delete'):t('Удалить серию','Delete series')}</button>}
 </section>
}
