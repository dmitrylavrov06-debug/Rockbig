import {useEffect,useRef,useState} from 'react'
import {Check,Copy,RefreshCw,Share2} from 'lucide-react'
import {isMP4,shareFile,VideoError} from './share-file'
import {caption,cleanTopic,platforms,type Platform} from './captions'

type Props={en:boolean,filename?:string,file?:File,path?:string,topic?:string}
type Draft={text?:string,variant:number,topic?:string}
function supported(file?:File){
 try{
  return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&
   navigator.canShare({files:[file||new File(['mp4'],'RAKETKA50.mp4',{type:'video/mp4'})]})
 }catch{return false}
}
export function ShareVideo({en,file,path,topic='',filename='RAKETKA50.mp4'}:Props){
 const t=(ru:string,eng:string)=>en?eng:ru
 const [network,select]=useState<Platform>('TikTok')
 const [subject,edit]=useState(()=>cleanTopic(topic))
 const [drafts,save]=useState<Record<string,Draft>>({})
 const [note,notify]=useState(''),[busy,wait]=useState(false),[prepared,ready]=useState(false)
 const [percent,progress]=useState(0),[recover,offer]=useState(false),[picked,choose]=useState('')
 const picker=useRef<HTMLInputElement>(null)
 const field=useRef<HTMLTextAreaElement>(null)
 const request=useRef<AbortController|null>(null),cached=useRef(file)
 const fallback=t('Скачай MP4 и выбери его из галереи в приложении. Подпись можно скопировать отдельно.','Download the MP4 and select it from your gallery. Copy the caption separately.')
 const [canShare,allow]=useState(()=>supported(file))
 const key=network+(en?'-en':'-ru')
 const variant=drafts[key]?.variant??0
 const text=drafts[key]?.text??caption(subject,network,variant,en)
 const app=network==='Shorts'?'YouTube':network==='Reels'?'Instagram':'TikTok'
 useEffect(()=>{
  cached.current=file
  return ()=>{request.current?.abort();cached.current=undefined}
 },[file,path])
 function update(value?:string,index=variant){
  notify('');save(prev=>({...prev,[key]:{text:value,variant:index,topic:subject}}))
 }
 async function copy(){
  const area=field.current
  if(!area||!text.trim())return
  try{
   await navigator.clipboard.writeText(text)
  }catch{
   area.focus();area.select();area.setSelectionRange(0,text.length)
   try{if(!document.execCommand('copy'))throw Error()}catch{
    notify(t('Текст выделен. Выбери «Копировать».','Text selected. Choose Copy.'));return
   }
  }
  notify(t('Описание и хештеги скопированы.','Caption and hashtags copied.'))
 }
 async function useDownload(local?:File){
  if(!local||busy)return
  const controller=new AbortController()
  request.current=controller
  wait(true);progress(0)
  try{
   if(!await isMP4(local))throw Error()
   if(controller.signal.aborted)return
   cached.current=new File([local],filename,{type:'video/mp4'})
   choose(local.name);ready(false)
   notify(t('Файл выбран. Проверь имя и нажми «Поделиться».','Check the selected file name and tap Share.'))
  }catch{if(!controller.signal.aborted)notify(t('Выбери готовый файл MP4.','Select the exported MP4 file.'))}
  finally{if(!controller.signal.aborted)wait(false)}
 }
 async function share(){
  if(busy)return
  notify('');wait(true);progress(0)
  const controller=new AbortController()
  request.current=controller
  const signal=controller.signal
  try{
   let video=cached.current
   if(!video&&path){
    try{
     video=await shareFile(path,filename,signal,progress)
    }catch(err){
     if(signal.aborted)return
     const code=err instanceof VideoError?err.message:'network'
     offer(true)
     notify(code==='login'?t('Войди в кабинет снова или выбери скачанный MP4.','Sign in again or choose the downloaded MP4.'):
      code==='expired'?t('Файл больше не хранится на сервере. Выбери скачанный MP4.','The clip expired. Choose your downloaded MP4.'):
      code==='busy'?t('Сервер занят. Попробуй через минуту.','Server busy. Try again in a minute.'):
      code==='invalid'?t('Получен неполный или повреждённый MP4. Повтори попытку или выбери файл с телефона.','Incomplete or invalid MP4. Retry or choose the saved file.'):
      code==='size'?fallback:t('Загрузка прервалась. Проверь интернет и нажми «Поделиться» ещё раз или выбери скачанный MP4.','Transfer interrupted. Check your connection and tap Share again or choose a downloaded MP4.'))
     return
    }
    if(signal.aborted)return
    cached.current=video
    offer(false)
    if(navigator.userActivation&&!navigator.userActivation.isActive){
     ready(true);notify(t('Видео готово. Нажми «Поделиться» ещё раз.','Video ready. Tap Share again.'));return
    }
   }
   if(!video||!supported(video)){allow(false);return}
   const files=[video]
   let withText=false
   try{withText=!!text.trim()&&navigator.canShare({files,text})}catch{}
   try{
    await navigator.share(withText?{files,text}:{files})
    ready(false)
    notify(t('Заверши публикацию в приложении. Если подпись не появилась, вставь её вручную.','Finish posting in the app. Paste the caption if it was omitted.'))
   }catch(err){
    if((err as Error).name==='AbortError')return
    if((err as Error).name==='NotAllowedError'&&!prepared){
     ready(true);notify(t('Нажми «Поделиться» ещё раз или скачай MP4.','Tap Share again or download the MP4.'));return
    }
    notify(fallback)
   }
  }finally{if(!signal.aborted)wait(false)}
 }
 return <section className="postBox" aria-label={t('Подготовка публикации','Prepare a post')}>
  <b>{t('Описание и хештеги','Caption and hashtags')}</b>
  <div className="postNetworks" role="group" aria-label={t('Площадка','Platform')}>
   {platforms.map(p=><button type="button" key={p} disabled={busy} aria-pressed={network===p} onClick={()=>{select(p);notify('')}}>{p}</button>)}
  </div>
  <label className="postTopic">{t('Тема ролика','Clip topic')}
   <input type="text" maxLength={90} disabled={busy} placeholder={t('Например, финал матча','For example, a match final')} value={subject}
    onChange={e=>{edit(e.target.value);notify('')}}/>
  </label>
  {drafts[key]?.text!==undefined&&drafts[key].topic!==subject&&<small>{t('Сохранены твои правки. Нажми «Ещё вариант», чтобы заменить их подписью по новой теме.','Your edits are preserved. Tap Regenerate to replace them with a caption for the new topic.')}</small>}
  <textarea ref={field} aria-label={t('Описание и хештеги','Caption and hashtags')} rows={5} value={text} disabled={busy} maxLength={1500} onChange={e=>update(e.target.value)}/>
  <div className="postTools">
   <button type="button" disabled={busy} onClick={()=>update(undefined,(variant+1)%3)}><RefreshCw size={15}/>{t('Ещё вариант','Regenerate')}</button>
   <button type="button" disabled={busy||!text.trim()} onClick={copy}>{note===t('Описание и хештеги скопированы.','Caption and hashtags copied.')?<Check size={15}/>:<Copy size={15}/>}{t('Копировать','Copy')}</button>
  </div>
  {canShare?<><button type="button" className="primary sendVideo" onClick={share} disabled={busy}><Share2 size={18}/>{busy?t('Подготовка…','Preparing…')+(percent?' '+percent+'%':''):t('Поделиться','Share')}</button>
   {busy&&path&&<button type="button" className="account" onClick={()=>{request.current?.abort();wait(false);notify('')}}>{t('Отменить','Cancel')}</button>}
   {recover&&<><input hidden type="file" accept="video/mp4,.mp4" ref={picker} onChange={e=>{useDownload(e.target.files?.[0]);e.target.value=''}}/>
    <button type="button" className="account" disabled={busy} onClick={()=>picker.current?.click()}>{t('Выбрать скачанный MP4','Choose downloaded MP4')}</button>
    {picked&&<small style={{overflowWrap:'anywhere'}}>{picked}</small>}</>}
   {!busy&&!note&&<small>{t('Выбери ','Choose ')}{app}{t(' в меню телефона. Скопируй подпись заранее, если приложение принимает только видео.',' in your share menu. Copy the caption first if the app accepts only video.')}</small>}</>:<small>{fallback}</small>}
  <small role="status" aria-live="polite">{note}</small>
 </section>
}
