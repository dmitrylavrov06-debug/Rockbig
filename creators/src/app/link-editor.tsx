import {AnalysisCards,emptyCards,frames} from './analysis-cards'
import {useState,useRef,useEffect} from 'react'
import {Link2,Download,Scissors,Check,Copy} from 'lucide-react'
import {autoStyle} from './auto-style'
import {ShareVideo} from './share-video'
import {clipLink,youtubeLink} from '../video-link'

type Job={subtitles?:boolean,subtitleCount?:number,listening?:boolean,id:string,progress:number,state:string,error?:string,title?:string}
const key='r50-link-job'
function saved(){
 try{
  const id=sessionStorage.getItem(key)
  if(id&&/^[a-f0-9-]{36}$/.test(id))return {id,state:'running',progress:1}
 }catch{}
}
function remember(id?:string){
 try{if(id)sessionStorage.setItem(key,id);else sessionStorage.removeItem(key)}catch{}
}
export function LinkEditor({automatic,en,visible,lock,split,subtitles}:{subtitles:boolean,split:(link:string)=>void,automatic:boolean,en:boolean,visible:boolean,lock:(v:boolean)=>void}){
 const [draft,change]=useState(emptyCards)
 const t=(ru:string,eng:string)=>en?eng:ru
 const [value,set]=useState(''),[job,update]=useState<Job|undefined>(saved),[pending,wait]=useState(false),[error,show]=useState('')
 const auto=useRef(false),download=useRef<HTMLAnchorElement>(null),player=useRef<HTMLVideoElement>(null)
 const active=job?.state==='running',ready=job?.state==='ready'
 const path=job?'/api/link-edit/'+job.id:''
 const messages:Record<string,string>={
  url:t('Нужна ссылка на один ролик YouTube, Shorts или TikTok.','Paste a link to one YouTube video, Short or TikTok.'),
  limit:t('Видео больше 200 МБ. Выбери другой ролик.','Video is larger than 200 MB. Try a smaller video.'),
  duration:t('Нужен ролик от 4,4 секунды до 3 минут.','Choose a clip between 4.4 and 180 seconds.'),
  access:t('Скачивание недоступно. Загрузи свой исходный файл.','Download unavailable. Upload your original file.'),
  source:t('Площадка не отдала видео. Проверь ссылку или выбери файл на устройстве.','Video unavailable. Check the link or choose a file from your device.'),
  original:t('Не удалось получить оригинальную звуковую дорожку. Загрузи файл с нужной озвучкой с телефона.','Original audio is unavailable or unclear. Upload a file with the intended audio track.'),
  clean:t('Доступна только версия с водяным знаком. Выбери оригинал с телефона.','Only a watermarked copy is available. Upload your original.'),
  media:t('Не удалось прочитать ролик. Попробуй загрузить MP4.','Could not read video. Try uploading an MP4.'),
  encode:t('Не удалось собрать MP4. Выбери другой исходник.','Could not export MP4. Try another source.'),
  subtitles:t('Не удалось распознать речь. Попробуй ещё раз или отключи субтитры.','Transcription failed. Retry or turn off subtitles.'),
  setup:t('Импорт по ссылке не установлен на сервере.','Link import is not installed on the server.'),
  expired:t('Время хранения истекло. Запусти монтаж заново.','The file has expired. Start a new export.'),
  timeout:t('Обработка заняла больше 15 минут. Выбери более короткое видео.','Processing took over 15 minutes. Try a shorter clip.'),
  busy:t('Сервер занят. Повтори через минуту.','The server is busy. Retry in a minute.'),
  login:t('Войди в кабинет ещё раз.','Sign in again.'),
  network:t('Нет связи с сервером. Проверь интернет.','Could not connect. Check your connection.')
 }
 const sending=useRef(false)
 function pasted(raw:string){
  const text=raw.trim()
  set(text);show('')
  if(automatic&&clipLink(text))begin(text)
 }
 async function begin(raw=value,replace=false){
  const link=clipLink(raw)
  if(!link)return show('url')
  if((job&&!replace)||pending||sending.current)return
  sending.current=true
  show('');wait(true)
  try{
   const r=await fetch('/api/link-edit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(automatic?{link,subtitles,...autoStyle(link)}:{link,subtitles,cards:frames(draft,en)})})
   const data=await r.json()
   if(!r.ok||!data.id)return show(r.status===401?'login':r.status===429?'busy':data.error||'source')
   remember(data.id);auto.current=true
   update({id:data.id,state:'running',progress:1})
  }catch{show('network')}finally{sending.current=false;wait(false)}
 }
 async function reset(){
  if(!path)return
  wait(true)
  try{
   const r=await fetch(path+'/cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
   if(!r.ok&&r.status!==404)return show('network')
   auto.current=false;remember();update(undefined);change(emptyCards);show('');set('')
  }catch{show('network')}finally{wait(false)}
 }
 useEffect(()=>{
  lock(!!job||pending)
  return ()=>lock(false)
 },[!!job,pending])
 useEffect(()=>{
  if(!job||pending)return
  const id=job.id
  let done=false,timer:ReturnType<typeof setTimeout>
  async function poll(){
   try{
    const r=await fetch('/api/link-edit/'+id,{cache:'no-store'})
    const next=await r.json()
    if(done)return
    if(!r.ok||next.state==='error'){
     show(r.status===401?'login':next.error||'source');update(undefined);remember();return
    }
    show('');update({...next,id})
    timer=setTimeout(poll,next.state==='ready'?30000:1300)
   }catch{if(!done){show('network');timer=setTimeout(poll,4500)}}
  }
  poll()
  return ()=>{done=true;clearTimeout(timer)}
 },[job?.id,pending])
 useEffect(()=>{
  if(!visible)player.current?.pause()
  if(ready&&visible&&auto.current&&download.current){auto.current=false;download.current.click()}
 },[ready,visible])
 async function paste(){
  try{pasted(await navigator.clipboard.readText())}catch{document.getElementById('video-link')?.focus()}
 }
 return <section className="linkEdit">
 {ready?<div className="ready">
  <div className="cutDone"><b><Check size={18}/>{t('Ролик готов','Your video is ready')}</b></div>
  <video ref={player} src={path+'/preview'} playsInline controls preload="none"/>
  <a className="primary" ref={download} href={path+'/file'} download="RAKETKA50.mp4"><Download size={18}/>{t('Скачать MP4','Download MP4')}</a>
  <small>{t('Если загрузка не началась, нажми «Скачать MP4». Файл хранится 15 минут.','If the download did not start, tap Download MP4. The file expires in 15 minutes.')}</small>
  {job.subtitles&&!job.subtitleCount&&<small>{t('Речь не найдена. Видео сохранено без субтитров.','No speech detected. Video saved without subtitles.')}</small>}
  <ShareVideo key={job.id} en={en} path={path+'/file'} topic={(!automatic&&(draft.intro||draft.outro))||job.title||''}/>
  {automatic&&value&&<button className="account" disabled={pending} onClick={()=>begin(value,true)}>{t('Другой стиль','Another style')}</button>}
  <button className="account" disabled={pending} onClick={reset}>{t('Удалить и начать заново','Delete and start over')}</button>
 </div>:active?<div role="status" className="cutProgress">
  <div className="row"><b>{job.listening?t('Распознаём речь','Transcribing speech'):job.progress<14?t('Проверяем ссылку','Checking link'):job.progress<34?t('Загружаем видео','Downloading video'):t('Добавляем Ракетка50','Adding Ракетка50')}</b><b>{job.progress}%</b></div>
  <progress max="100" value={job.progress}/>
  <small>{t('Можно перейти в другой раздел. Вернись сюда за готовым MP4.','You can open another tab in the dashboard. Come back here for the MP4.')}</small>
  <button className="account" onClick={reset} disabled={pending}>{t('Отменить монтаж','Cancel export')}</button>
 </div>:<form onSubmit={e=>{e.preventDefault();begin()}}>
  <label htmlFor="video-link"><b><Link2 size={18}/>YouTube · Shorts · TikTok</b></label>
  <div className="linkField"><input id="video-link" type="text" inputMode="url" placeholder={t('Ссылка на видео','Video link')} autoCapitalize="none" spellCheck={false} autoComplete="off" value={value} maxLength={2048} disabled={pending} onPaste={e=>{
    const text=e.clipboardData.getData('text/plain')
    if(text&&automatic&&clipLink(text)){e.preventDefault();pasted(text)}
   }} onChange={e=>{
    const text=e.currentTarget.value
    if(automatic&&text.length-value.length>4&&clipLink(text))pasted(text)
    else {set(text);show('')}
   }}/>
   {navigator.clipboard?.readText&&<button type="button" aria-label={t('Вставить ссылку','Paste link')} onClick={paste} disabled={pending}><Copy size={18}/></button>}
  </div>
  {automatic?<small>{t('9:16 без обрезки · Размытый фон, логотип и Telegram-бот raketka50_bot, шкала времени и вставка с озвучкой.','9:16 · Full frame, matching background, logo and Telegram bot raketka50_bot, progress bar and voice-over.')}</small>:<>
  <small>{t('Вставка с голосом появится ближе к концу ролика. Сохраним исходные пропорции.','The voice-over and banner appear near the end. We keep the original aspect ratio.')}</small>
  <AnalysisCards draft={draft} change={change} en={en} disabled={pending}/></>}
  {(!automatic||value.trim())&&<button className="primary" disabled={pending||!value.trim()}><Scissors size={17}/>{pending?t('Запускаем…','Starting…'):t('Смонтировать и скачать','Edit and download')}</button>}
  <small>{t('От 4,4 с до 3 мин · до 200 МБ. Используй видео, которые тебе разрешено скачивать и редактировать. Встроенные логотипы останутся.','4.4–180 seconds · up to 200 MB. Only use videos you may download and edit. Embedded logos remain.')}</small>
 </form>}
 {error&&<p role="alert" className="hint">{messages[error]||messages.source}</p>}
 {(error==='duration'||error==='limit')&&youtubeLink(value)&&<button className="account" onClick={()=>split(youtubeLink(value))}><Scissors size={17}/>{t('Открыть ссылку в «Нарезке»','Open link in Split')}</button>}
 {!job&&<div className="orFile">{t('или загрузи файл','or upload a file')}</div>}
 </section>
}
