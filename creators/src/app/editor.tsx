'use client'
import {useEffect,useRef,useState} from 'react'
import {Clapperboard,Download,Upload,Scissors,Film} from 'lucide-react'

type Source={file:File,url:string}
const duration=4.4
const round=(t:number)=>Math.floor(t*10)/10
const time=(s:number)=>Math.floor(s/60)+':'+(s%60).toFixed(1).padStart(4,'0').replace('.',',')
export default function Editor({en}:{en:boolean}){
 const t=(ru:string,eng:string)=>en?eng:ru
 const [source,setSource]=useState<Source>(),[meta,setMeta]=useState({width:0,height:0,duration:0})
 const [result,setResult]=useState(''),[error,setError]=useState(''),[hover,setHover]=useState(false)
 const [stage,setStage]=useState({name:'',percent:0})
 const [start,setStart]=useState(0),[position,setPosition]=useState(.45),[scale,setScale]=useState(.76),[volume,setVolume]=useState(.12)
 const worker=useRef<Worker|null>(null), video=useRef<HTMLVideoElement>(null), box=useRef<HTMLDivElement>(null)
 const active=stage.percent>0
 useEffect(()=>()=>{worker.current?.terminate();if(source)URL.revokeObjectURL(source.url)},[source])
 useEffect(()=>()=>{if(result)URL.revokeObjectURL(result)},[result])
 useEffect(()=>{
  if(!active)return
  function warn(e:BeforeUnloadEvent){e.preventDefault();e.returnValue=''}
  window.addEventListener('beforeunload',warn)
  return ()=>window.removeEventListener('beforeunload',warn)
 },[active])
 function pick(file?:File){
  if(active||!file)return
  setError('')
  if(file.size>200*1024*1024||file.size===0)return setError(t('Выбери непустое видео до 200 МБ.','Choose a non-empty video up to 200 MB.'))
  setMeta({width:0,height:0,duration:0});setResult('')
  setSource({file,url:URL.createObjectURL(file)})
 }
 function seek(t:number){
  setStart(t)
  if(video.current){video.current.pause();video.current.currentTime=t+.75}
 }
 function stop(){worker.current?.terminate();worker.current=null;setStage({name:'',percent:0})}
 function render(){
  if(!source||!meta.width||worker.current)return
  setError('')
  if(!window.Worker||!window.DecompressionStream)return setError(t('Для монтажа открой эту страницу в последней версии Chrome или Safari.','Open the editor in a recent version of Chrome or Safari.'))
  let w:Worker
  try{w=new Worker('/cut/render.js')}catch{return setError(t('Браузер не поддерживает монтаж. Открой сайт в Chrome.','Editing is unavailable in this browser. Try Chrome.'))}
  worker.current=w
  setStage({name:'Запускаем редактор',percent:1})
  w.onerror=()=>{stop();setError(t('Не удалось запустить редактор. Попробуй открыть сайт в Chrome или выбрать файл меньшего размера.','The editor could not start. Try Chrome or a smaller file.'))}
  w.onmessage=({data})=>{
   if(worker.current!==w)return
   if(data.error){stop();setError(t(data.error,'Export failed. Try a shorter MP4 file or update your browser.'))}
   else if(data.result){
    stop();setResult(URL.createObjectURL(new Blob([data.result],{type:'video/mp4'})))
    box.current?.scrollIntoView({block:'start'})
   }else setStage(data)
  }
  w.postMessage({file:source.file,...meta,start,position,scale,volume})
 }
 const max=round(Math.max(0,meta.duration-duration+.00001))
 const ratio=meta.width/(meta.height||1)
 const bw=Math.min(scale,1.2/ratio)
 return <div className="editor" ref={box} data-rendering={active||undefined}>
 <div className="row editorTitle"><b><Clapperboard size={19}/>{t('Автомонтаж','Auto editor')}</b><small>{t('MP4 · до 720p · 30 кадр/с','MP4 · up to 720p · 30 fps')}</small></div>
 {result?<div className="ready">
 <video key={result} controls playsInline src={result} onLoadedMetadata={e=>e.currentTarget.currentTime=start+.75}/>
 <a className="primary" href={result} download="RAKETKA50.mp4"><Download size={18}/>{t('Скачать готовое видео','Download edited video')}</a>
 <div className="row"><button onClick={()=>setResult('')}>{t('Изменить монтаж','Edit again')}</button><button onClick={()=>{setResult('');setSource(undefined);setMeta({width:0,height:0,duration:0})}}>{t('Новое видео','New video')}</button></div></div>:
 <><label className={'drop '+(hover?'over':'')+(source?' compact':'')} onDragOver={e=>{e.preventDefault();setHover(true)}} onDragLeave={()=>setHover(false)} onDrop={e=>{e.preventDefault();setHover(false);pick(e.dataTransfer.files[0])}}>
 <input type="file" accept="video/mp4,video/quicktime,video/webm,.mov,.m4v" disabled={active} onChange={e=>{pick(e.target.files?.[0]);e.target.value=''}}/>
 <Upload size={source?18:27}/><b>{source?source.file.name:t('Выбрать видео','Choose a video')}</b>
 <small>{source?t('Заменить','Replace'):t('MP4, MOV или WebM · до 200 МБ','MP4, MOV or WebM · up to 200 MB')}</small>
 </label>
 {!source&&<p className="editNote">{t('Выбери ролик от 4,4 секунды до 3 минут. Вставка с озвучкой появится поверх видео. Монтаж выполняется на устройстве.','Select a video between 4.4 seconds and 3 minutes. The editor adds the banner and voice-over on your device.')}</p>}
 {source&&<>
 <div className="cutPreview" style={{aspectRatio:meta.width?ratio:'9 / 16',width:meta.width?'min(100%, '+(ratio*31)+'dvh)':'100%'}}>
 <video key={source.url} ref={video} muted playsInline preload="auto" src={source.url} onError={()=>setError(t('Видео не открывается. Выбери файл MP4 (H.264).','Unable to open video. Select an H.264 MP4.'))} onLoadedMetadata={e=>{
  const v=e.currentTarget
  if(!Number.isFinite(v.duration)||v.duration<duration||v.duration>180||!v.videoWidth)return setError(t('Подходит видео от 4,4 секунды до 3 минут.','Choose a video between 4.4 seconds and 3 minutes.'))
  setMeta({duration:v.duration,width:v.videoWidth,height:v.videoHeight})
  if(meta.width){seek(start);return}
  setScale(v.videoWidth>v.videoHeight ? .49 : .76);setPosition(.45);setVolume(.12)
  seek(round(Math.min(v.duration-duration,v.duration*.74)))
 }}/>
 {meta.width>0&&<img src="/cut/banner.jpg" alt={t('Положение вставки','Banner position')} style={{width:bw*100+'%',top:position*(1-bw*ratio/2.6)*100+'%'}}/>}
 </div>
 {meta.width>0&&!active&&<>
 <div className="sliders">
 <label>{t('Начало вставки','Start time')} <b>{time(start)} {t('из','of')} {time(meta.duration)}</b><input type="range" min={0} max={max} step={.1} value={start} onChange={e=>seek(+e.target.value)}/></label>
 <label>{t('Положение','Position')} <b>{Math.round(position*100)}%</b><input type="range" min={0} max={1} step={.01} value={position} onChange={e=>setPosition(+e.target.value)}/></label>
 <details><summary>{t('Размер и звук','Size and sound')}</summary>
 <label>{t('Ширина вставки','Banner width')} <b>{Math.round(scale*100)}%</b><input type="range" min={.25} max={Math.min(.98,Math.floor(120/ratio)/100)} step={.01} value={scale} onChange={e=>setScale(+e.target.value)}/></label>
 <label>{t('Звук ролика под озвучкой','Original sound during voice-over')} <b>{Math.round(volume*100)}%</b><input type="range" min={0} max={1} step={.01} value={volume} onChange={e=>setVolume(+e.target.value)}/></label>
 </details></div>
 <button className="primary" onClick={render}><Scissors size={18}/>{t('Смонтировать видео','Render video')}</button></>}
 {active&&<div role="status"><div className="row"><b>{en?(stage.percent<7?'Preparing editor':'Rendering video'):stage.name}</b><b>{stage.percent}%</b></div><progress max={100} value={stage.percent}/><small>{t('Оставь вкладку открытой до окончания монтажа.','Keep this tab open until rendering finishes.')}</small><button className="account" onClick={stop}>{t('Отменить монтаж','Cancel export')}</button></div>}
 </>}
 </>}
 {error&&<p className="error" role="alert">{error}</p>}
 <details className="downloads" open={!source}><summary><Film size={18}/>{t('Материалы Ракетка50','Ракетка50 assets')}</summary>
 <img src="/cut/banner.jpg" alt="Ракетка50 · Сигналы в Telegram"/>
 <a download href="/cut/R50-Take2-Green.mp4"><Download size={17}/>{t('Вставка на зелёном фоне · MP4','Green screen banner · MP4')}</a>
 <a download href="/cut/R50-Take2.mp3"><Download size={17}/>{t('Озвучка · MP3','Voice-over · MP3')}</a>
 <audio controls preload="none" src="/cut/R50-Take2.mp3"/>
 <small>{t('Используй только разрешённые материалы. Укажи, что это реклама, и проверь, разрешена ли она на площадке и в твоей стране.','Use licensed materials only. Disclose the ad and check local laws and platform rules.')}</small></details>
 <small className="codec">FFmpeg · <a href="/cut/license.txt" target="_blank" rel="noreferrer">GPL</a> · <a href="https://github.com/ffmpegwasm/ffmpeg.wasm" target="_blank" rel="noreferrer">{t('Исходный код','Source code')}</a></small>
 </div>
}
