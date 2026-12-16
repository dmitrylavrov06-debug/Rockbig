import {useEffect} from 'react'
import {Captions} from 'lucide-react'
export type SubtitleProps={subtitles:boolean,toggleSubtitles:(v:boolean)=>void}
export function SubtitleOption({en,subtitles,toggleSubtitles,series=false}:SubtitleProps&{en:boolean,series?:boolean}){
 const t=(ru:string,eng:string)=>en?eng:ru
 useEffect(()=>{
  if(!subtitles||!window.FontFace||!document.fonts||Array.from(document.fonts).some(f=>f.family==='Speech'))return
  const face=new FontFace('Speech','url(/api/speech/font)',{weight:'900'})
  document.fonts.add(face)
  face.load().catch(()=>document.fonts.delete(face))
 },[subtitles])
 const label=t('Автосубтитры','Auto subtitles')
 return <div className="subOption">
  <button type="button" role="switch" aria-label={label} aria-checked={subtitles} onClick={()=>toggleSubtitles(!subtitles)}>
   <Captions size={20}/><b>{label}</b><span aria-hidden="true"/>
  </button>
  {subtitles&&<>
   <div className="subSample" aria-hidden="true">{t('Вот это','What a')} <em>{t('момент!','moment!')}</em></div>
   <small>{series?t('Речь в каждой части появится на языке оригинала. Монтаж займёт больше времени.','Each clip gets subtitles in the original language. Rendering takes longer.'):
   t('Сохраним язык оригинала. Для файла с устройства на сервер отправится только звук выбранного фрагмента.','Subtitles stay in the original language. For local files, only audio from the selected clip goes to the server.')}</small>
  </>}
 </div>
}
