import {useEffect,useRef,useState} from 'react'
import {Check,Copy,RefreshCw,Share2} from 'lucide-react'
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
 const field=useRef<HTMLTextAreaElement>(null)
 const request=useRef<AbortController|null>(null),cached=useRef(file)
 const fallback=t('Скачай MP4 и выбери его из галереи в приложении. Подпись можно скопировать отдельно.','Download the MP4 and select it from your gallery. Copy the caption separately.')
 const [canShare,allow]=useState(()=>supported(file))
 const key=network+(en?'-en':'-ru')
 const variant=drafts[key]?.variant??0
 const text=drafts[key]?.text??caption(subject,network,variant,en)
 const app=network==='Shorts'?'YouTube':network==='Reels'?'Instagram':'TikTok'
 useEffect(()=>()=>{request.current?.abort();cached.current=undefined},[])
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
 async function share(){
  if(busy)return
  notify('');wait(true)
  const controller=new AbortController()
  request.current=controller
  try{
   let video=cached.current
   if(!video&&path){
    const response=await fetch(path,{signal:controller.signal,cache:'no-store'})
    if(response.status===404||response.status===401){
     notify(t('Срок хранения истёк или сеанс завершён. Используй уже скачанный MP4.','File or session expired. Use your downloaded MP4.'));return
    }
    if(!response.ok||!response.headers.get('content-type')?.startsWith('video/mp4'))throw Error('file')
    const blob=await response.blob()
    if(controller.signal.aborted||!blob.size)throw Error('file')
    video=new File([blob],filename,{type:'video/mp4'})
    cached.current=video
    if(navigator.userActivation&&!navigator.userActivation.isActive){
     ready(true);notify(t('Видео готово. Нажми «Поделиться» ещё раз.','Video ready. Tap Share again.'));return
    }
   }
   if(!video||!supported(video)){allow(false);return}
   const files=[video]
   const data=text.trim()?{files,text}:{files}
   const withText=navigator.canShare(data)
   try{
    await navigator.share(withText?data:{files})
    ready(false)
    notify(t('Заверши публикацию в приложении. Если подпись не появилась, вставь её вручную.','Finish posting in the app. Paste the caption if it was omitted.'))
   }catch(err){
    if((err as Error).name==='AbortError')return
    if((err as Error).name==='NotAllowedError'&&!prepared){
     ready(true);notify(t('Нажми «Поделиться» ещё раз или скачай MP4.','Tap Share again or download the MP4.'));return
    }
    notify(fallback)
   }
  }catch{
   if(!controller.signal.aborted)notify(t('Не удалось загрузить MP4 для отправки. Используй скачанный файл.','Could not prepare the MP4. Use the downloaded file.'))
  }finally{if(!controller.signal.aborted)wait(false)}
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
  {canShare?<><button type="button" className="primary sendVideo" onClick={share} disabled={busy}><Share2 size={18}/>{busy?t('Подготовка…','Preparing…'):t('Поделиться','Share')}</button>
   <small>{t('Выбери ','Choose ')}{app}{t(' в меню телефона. Скопируй подпись заранее, если приложение принимает только видео.',' in your share menu. Copy the caption first if the app accepts only video.')}</small></>:<small>{fallback}</small>}
  <small role="status" aria-live="polite">{note}</small>
 </section>
}
