'use client'
import {AnalysisCards,emptyCards,frames,extraTime} from './analysis-cards'
import {useEffect,useRef,useState} from 'react'
import {Clapperboard,Download,Upload,Scissors,Film,Play,Pause,MoveVertical,Clock3,Volume2,RotateCcw,Smartphone,Check,ArrowLeftRight} from 'lucide-react'
import './mobile-editor.css'
import {autoMode,autoStyle,rememberMode} from './auto-style'
import {ShareVideo} from './share-video'
import {SeriesEditor} from './series-editor'
import {SubtitleOption} from './subtitle-option'
import {LinkEditor} from './link-editor'

type Source={file:File,url:string}
const ad=4.4
const blank={width:0,height:0,duration:0}
const clamp=(x:number,low:number,high:number)=>Math.max(low,Math.min(high,x))
const tenth=(x:number)=>Math.round(x*10)/10
const floor=(x:number)=>Math.floor(x*10+.00001)/10
function time(x:number){
 const n=Math.round(x*10)
 return Math.floor(n/600)+':'+String(Math.floor(n/10)%60).padStart(2,'0')+'.'+n%10
}
export default function Editor({en,visible}:{en:boolean,visible:boolean}){
 const [subtitles,toggleSubtitles]=useState(false)
 const [quiet,setQuiet]=useState(false)
 const [series,setSeries]=useState(()=>{try{return sessionStorage.getItem('r50-series')==='on'}catch{return false}})
 const [seriesUrl,setSeriesUrl]=useState('')
 const [big,setBig]=useState<File>(),[seriesLocked,seriesLock]=useState(false)
 useEffect(()=>{if(series)setBig(undefined)},[series])
 function split(on:boolean,file?:File,link=''){
  setSeriesUrl(link)
  pause();setSeries(on);setBig(file);setError('');setMeta(blank);setSource(undefined);pendingFile.current=false
  try{if(on)sessionStorage.setItem('r50-series','on');else sessionStorage.removeItem('r50-series')}catch{}
 }
 const [automatic,setAutomatic]=useState(autoMode)
 const pendingFile=useRef(false),saveNext=useRef(false),save=useRef<HTMLAnchorElement>(null)
 function mode(next:boolean){
  if(series)split(false)
  pendingFile.current=!!(source&&next&&meta.width);saveNext.current=false;pause()
  setAutomatic(next);rememberMode(next);setError('')
 }
 const [draft,change]=useState(emptyCards)
 const t=(ru:string,eng:string)=>en?eng:ru
 const [source,setSource]=useState<Source>(),[meta,setMeta]=useState(blank)
 const [result,setResult]=useState<Source>(),[error,setError]=useState(''),[hover,setHover]=useState(false)
 const [stage,setStage]=useState({name:'',percent:0})
 const [start,setStart]=useState(0),[position,setPosition]=useState(.45),[scale,setScale]=useState(.76),[volume,setVolume]=useState(.12)
 const [from,setFrom]=useState(0),[to,setTo]=useState(0),[vertical,setVertical]=useState(false)
 const [panel,choose]=useState(0),[playing,play]=useState(false),[clock,tick]=useState(0)
 const worker=useRef<Worker|null>(null),video=useRef<HTMLVideoElement>(null),box=useRef<HTMLDivElement>(null)
 const voice=useRef<HTMLAudioElement>(null),drag=useRef<{id:number,y:number,pos:number}|null>(null)
 const [linked,linkLock]=useState(false)
 const active=stage.percent>0
 useEffect(()=>{
  if(visible&&automatic&&source&&meta.width&&pendingFile.current&&!active&&!result){
   pendingFile.current=false
   render()
  }
 },[visible,automatic,source,meta.width,active,result])
 useEffect(()=>{
  if(result&&visible&&saveNext.current&&save.current){saveNext.current=false;save.current.click()}
 },[result,visible])
 const ratio=vertical?9/16:meta.width/(meta.height||1)
 const maxWidth=Math.max(.01,Math.min(.98,Math.floor(120/ratio)/100))
 const bw=Math.min(scale,maxWidth)
 const inWindow=clock>=from+start-.025&&clock<=from+start+ad
 const length=to-from
 const latest=floor(Math.max(0,length-ad))
 const pause=()=>{
  video.current?.pause()
  voice.current?.pause()
  play(false)
 }
 useEffect(()=>()=>{worker.current?.terminate();if(source)URL.revokeObjectURL(source.url)},[source])
 useEffect(()=>()=>{if(result)URL.revokeObjectURL(result.url)},[result])
 useEffect(()=>{
  if(!visible){pause();box.current?.querySelectorAll('video,audio').forEach(el=>(el as HTMLMediaElement).pause())}
 },[visible])
 useEffect(()=>{
  if(!active)return
  function warn(e:BeforeUnloadEvent){e.preventDefault();e.returnValue=''}
  window.addEventListener('beforeunload',warn)
  return ()=>window.removeEventListener('beforeunload',warn)
 },[active])
 function pick(file?:File){
  if(active||!file)return
  setError('')
  if(file.size>200*1024*1024)return split(true,file)
  if(file.size===0)return setError(t('Выбери непустое видео до 200 МБ.','Choose a non-empty video up to 200 MB.'))
  pause();setMeta(blank);setResult(undefined);choose(0);setVertical(false)
  pendingFile.current=automatic;change(emptyCards);setSource({file,url:URL.createObjectURL(file)})
 }
 function frame(at:number){
  pause()
  if(video.current)video.current.currentTime=at
  tick(at)
 }
 function seek(at:number){
  const v=clamp(tenth(at),0,latest)
  setStart(v)
  frame(from+v+.5)
 }
 function trim(a:number,b:number){
  setFrom(a);setTo(b)
  setStart(clamp(tenth(from+start-a),0,floor(b-a-ad)))
  frame(a===from?Math.max(a,b-.15):a)
 }
 function defaults(w:number,d:number){
  const s=floor(Math.min(d-ad,d*.74))
  setFrom(0);setTo(d);setStart(s);setVertical(false);setPosition(.45);setScale(w>1 ? .49 : .76);setVolume(.12)
  frame(s+.5)
 }
 async function preview(){
  const v=video.current,a=voice.current
  if(!v||!a||active)return
  if(playing){pause();return}
  setError('')
  box.current?.querySelector<HTMLAudioElement>('.downloads audio')?.pause()
  v.currentTime=from+start
  v.volume=volume
  a.currentTime=0
  tick(v.currentTime)
  play(true)
  try{await Promise.all([v.play(),a.play()])}
  catch(e){if((e as Error).name!=='AbortError'){pause();setError(t('Не удалось запустить предпросмотр со звуком. Проверь файл и подключение.','Preview failed. Check the video and connection.'))}}
 }
 function stop(){worker.current?.terminate();worker.current=null;setStage({name:'',percent:0})}
 function fit(next:boolean){
  if(next===vertical)return
  pause();setVertical(next)
  setScale(next||meta.width<=meta.height ? .76 : .49)
 }
 function render(){
  if(!source||!meta.width||worker.current)return
  pause()
  setError('')
  if(!window.Worker||!window.DecompressionStream)return setError(t('Для монтажа открой эту страницу в свежей версии Chrome или Safari.','Use a recent version of Chrome or Safari.'))
  let w:Worker
  try{w=new Worker('/cut/render.js?v=speech1')}catch{return setError(t('Не удалось запустить редактор. Попробуй Chrome.','Editing unavailable. Try Chrome.'))}
  worker.current=w
  setStage({name:'Запускаем редактор',percent:1})
  w.onerror=()=>{if(worker.current===w){stop();setError(t('Не удалось запустить редактор. Попробуй файл меньшего размера.','The editor could not start. Try a smaller video.'))}}
  w.onmessage=({data})=>{
   if(worker.current!==w)return
   if(data.error){stop();setError(t(data.error,data.error.includes('несколько озвучек')?'Multiple audio tracks. Upload the file with only its original audio track.':'Export failed. Try a shorter MP4 file or update your browser.'))}
   else if(data.result){
    stop()
    const file=new File([data.result],'RAKETKA50.mp4',{type:'video/mp4'})
    setQuiet(!!data.quiet);saveNext.current=automatic;setResult({file,url:URL.createObjectURL(file)})
    if(box.current?.offsetWidth)box.current.scrollIntoView({block:'start'})
   }else setStage(data)
  }
  try{w.postMessage(automatic?{subtitles,...autoStyle(),file:source.file,...meta,from:0,duration:meta.duration,start:floor(Math.min(meta.duration-ad,meta.duration*.74)),position:.76,scale:.76,volume:.12,vertical:false}:{subtitles,cards:frames(draft,en),file:source.file,...meta,from,duration:length,start,position,scale:bw,volume,vertical})}catch{stop();setError(t('Не удалось подготовить оформление. Попробуй ещё раз.','Could not prepare the layout. Try again.'))}
 }
 const percent=(x:number)=>Math.round(100*x)+'%'
 function slider(label:string,value:number,min:number,max:number,step:number,change:(n:number)=>void){
  return <label className="cutRange"><span>{label}</span><b>{step===.1?time(value):percent(value)}</b>
   <input type="range" aria-label={label} min={min} max={max} step={step} disabled={max<=min} value={value} onChange={e=>change(+e.target.value)}/>
  </label>
 }
 const presets=(names:string[],values:number[],value:number,change:(v:number)=>void)=><div className="cutPresets">{names.map((name,i)=><button key={name} aria-pressed={Math.abs(values[i]-value)<.005} onClick={()=>change(values[i])}>{name}</button>)}</div>
 const modes=[t('Время','Timing'),t('Вставка','Banner'),t('Обрезка','Trim'),t('Звук','Audio')]
 const icons=[Clock3,MoveVertical,Scissors,Volume2]
 return <div className="editor" ref={box} data-rendering={active||seriesLocked||undefined}>
 <div className="row editorTitle"><b><Clapperboard size={20}/>{t('Монтаж','Editor')}</b>
 {!automatic&&meta.width>0&&!active&&!result?<button className="cutReset" onClick={()=>{change(emptyCards);defaults(meta.width/meta.height,meta.duration)}}><RotateCcw size={16}/>{t('Сбросить','Reset')}</button>:<small>{series?'9:16 · Full HD':source?t('MP4 · до 720p','MP4 · up to 720p'):t('MP4 · до 1080p','MP4 · up to 1080p')}</small>}</div>
 {!linked&&!result&&!active&&!seriesLocked&&<div className="autoMode">
 <div className="modeChoice" role="group" aria-label={t('Режим монтажа','Editing mode')}>
 <button type="button" aria-pressed={!series&&automatic} onClick={()=>mode(true)}>{t('Авто','Auto')}</button>
 {!source&&<button type="button" aria-pressed={series} onClick={()=>split(true)}>{t('Нарезка','Split')}</button>}
 <button type="button" aria-pressed={!series&&!automatic} onClick={()=>mode(false)}>{t('Вручную','Manual')}</button>
 </div>
 {!series&&<SubtitleOption en={en} subtitles={subtitles} toggleSubtitles={toggleSubtitles}/>}
 {!series&&automatic&&<small>{t('Вставь ссылку или выбери файл. Сайт сам смонтирует ролик и начнёт скачивание.','Paste a link or choose a file to start editing and downloading automatically.')}</small>}
 </div>}
 {series?<SeriesEditor subtitles={subtitles} toggleSubtitles={toggleSubtitles} initialUrl={seriesUrl} initial={big} en={en} visible={visible} lock={seriesLock}/>:<>
 {!source&&<LinkEditor subtitles={subtitles} split={link=>split(true,undefined,link)} automatic={automatic} en={en} visible={visible} lock={linkLock}/>}
 {linked?null:result?<div className="ready">
 <video key={result.url} controls playsInline src={result.url} onLoadedMetadata={e=>e.currentTarget.currentTime=automatic||draft.intro.trim()?0:start+.5}/>
 <div className="row cutDone"><b><Check size={17}/>{t('Готово','Ready')}</b><small>{time(automatic?meta.duration:length+extraTime(draft))} · {(result.file.size/1048576).toFixed(1)} {t('МБ','MB')}</small></div>
 <a ref={save} className="primary" href={result.url} download={result.file.name}><Download size={18}/>{t('Скачать видео','Download video')}</a>
 {quiet&&<small>{t('Речь не найдена. Видео сохранено без субтитров.','No speech detected. Video saved without subtitles.')}</small>}
 <ShareVideo key={result.url} en={en} file={result.file} topic={automatic?'':draft.intro||draft.outro}/>
 {automatic&&<button className="account" onClick={()=>{pendingFile.current=true;setResult(undefined)}}>{t('Другой стиль','Another style')}</button>}
 <div className="row"><button onClick={()=>{if(automatic)mode(false);setResult(undefined);setError('')}}>{t('Изменить монтаж','Edit again')}</button><button onClick={()=>{setResult(undefined);change(emptyCards);setSource(undefined);setMeta(blank);setError('')}}>{t('Новое видео','New video')}</button></div></div>:
 <><label className={'drop '+(hover?'over':'')+(source?' compact':'')} onDragOver={e=>{e.preventDefault();setHover(true)}} onDragLeave={()=>setHover(false)} onDrop={e=>{e.preventDefault();setHover(false);pick(e.dataTransfer.files[0])}}>
 <input type="file" accept="video/mp4,video/quicktime,video/webm,.mov,.m4v" disabled={active} onChange={e=>{pick(e.target.files?.[0]);e.target.value=''}}/>
 {source?<ArrowLeftRight size={17}/>:<Upload size={27}/>}<b>{source?source.file.name:t('Выбрать видео','Choose a video')}</b>
 <small>{source?t('Заменить','Replace'):t('MP4, MOV или WebM · до 2 ГБ','MP4, MOV or WebM · up to 2 GB')}</small>
 </label>
 {!source&&<p className="editNote">{automatic?t('До 3 мин и 200 МБ — монтаж на устройстве. Для длинных видео выбери «Нарезка».','Up to 3 min and 200 MB on this device. Use Split for longer videos.'):t('Выбери ролик от 4,4 секунды до 3 минут. Настрой вставку и скачай MP4. Для больших файлов откроется «Нарезка».','Choose a 4.4–180 second clip. Adjust the banner and download the MP4. Larger files open in Split.')}</p>}
 {source&&<>
 <div className="cutStage" hidden={automatic}>
 <div className="cutPreview" style={{aspectRatio:meta.width?ratio:'9 / 16',width:meta.width?'min(100%, '+(ratio*36)+'dvh)':'110px'}}>
 <video key={source.url} ref={video} playsInline preload="auto" src={source.url}
  onTimeUpdate={e=>{const v=e.currentTarget;tick(v.currentTime);if(playing&&v.currentTime>=from+start+ad)pause()}}
  onEnded={pause} onPause={()=>{voice.current?.pause();play(false)}}
  onError={()=>{pause();setMeta(blank);setError(t('Видео не открывается. Выбери MP4 (H.264).','Unable to open video. Choose an H.264 MP4.'))}}
  onLoadedMetadata={e=>{
   const v=e.currentTarget
   if(Number.isFinite(v.duration)&&v.duration>180)return split(true,source.file)
   if(!Number.isFinite(v.duration)||v.duration<ad||!v.videoWidth||!v.videoHeight)return setError(t('Подходит видео от 4,4 секунды до 3 минут.','Choose a video between 4.4 seconds and 3 minutes.'))
   if(meta.width){if(!automatic)seek(start);return}
   setMeta({duration:v.duration,width:v.videoWidth,height:v.videoHeight})
   defaults(v.videoWidth/v.videoHeight,v.duration)
   requestAnimationFrame(()=>{if(box.current?.offsetWidth)box.current.scrollIntoView({block:'start',behavior:'instant'})})
  }}/>
 {meta.width>0&&(panel!==2||inWindow||playing)&&<img src="/cut/banner.jpg" draggable={false} alt={t('Перетащи вставку вверх или вниз','Drag the banner up or down')} style={{width:bw*100+'%',top:position*(1-bw*ratio/2.6)*100+'%'}}
  onPointerDown={e=>{if(active||!e.isPrimary)return;pause();e.currentTarget.setPointerCapture(e.pointerId);drag.current={id:e.pointerId,y:e.clientY,pos:position}}}
  onPointerMove={e=>{const d=drag.current;if(!d||d.id!==e.pointerId)return
   const el=e.currentTarget
   const range=Math.max(1,el.parentElement!.clientHeight-el.clientHeight)
   setPosition(clamp(d.pos+(e.clientY-d.y)/range,0,1))}}
  onLostPointerCapture={()=>{drag.current=null}}/>}
 </div>
 {meta.width>0&&<small>{time(Math.max(0,clock-from))} / {time(length)}</small>}
 </div>
 <audio preload="metadata" ref={voice} onEnded={pause} src="/cut/R50-Take2.mp3"/>
 {automatic&&meta.width>0&&!active&&<button className="primary" onClick={render}>{t('Смонтировать и скачать','Edit and download')}</button>}
 {!automatic&&meta.width>0&&!active&&<>
 <div className="cutToolbar">
 <button onClick={preview}>{playing?<Pause size={17}/>:<Play size={17}/>} {playing?t('Пауза','Pause'):t('Просмотр 4,4 с','Preview 4.4 s')}</button>
 <div className="cutFit"><button aria-pressed={!vertical} onClick={()=>fit(false)}>{t('Исходный','Original')}</button><button aria-pressed={vertical} onClick={()=>fit(true)}><Smartphone size={14}/>9:16</button></div>
 </div>
 <div className="cutTabs">{modes.map((title,i)=>{const Icon=icons[i];return <button key={title} aria-pressed={panel===i} onClick={()=>{if(i!==2&&!inWindow)seek(start);else pause();choose(i)}}><Icon size={17}/>{title}</button>})}</div>
 <div className="cutControls">
 {panel===0&&<>
 {slider(t('Начало вставки','Banner starts at'),start,0,latest,.1,seek)}
 {latest>0?presets([t('Начало','Start'),t('Середина','Middle'),t('Конец','End')],[0,tenth(latest/2),latest],start,seek):<small>{t('Вставка занимает весь фрагмент.','The banner fills this clip.')}</small>}
 </>}
 {panel===1&&<>
 {presets([t('Сверху','Top'),t('Центр','Center'),t('Снизу','Bottom')],[.08,.5,.84],position,setPosition)}
 {slider(t('Размер вставки','Banner size'),bw,Math.min(.25,maxWidth),maxWidth,.01,setScale)}
 <small>{t('Перетащи вставку пальцем вверх или вниз.','Drag the banner up or down on the video.')}</small>
 </>}
 {panel===2&&<>
 {slider(t('Начало видео','Trim start'),from,0,floor(to-ad),.1,v=>trim(v,to))}
 {slider(t('Конец видео','Trim end'),to,tenth(from+ad),meta.duration,.1,v=>trim(from,v))}
 <small>{t('Длительность','Duration')} · {time(length)} · {t('минимум 4,4 с','4.4 s minimum')}</small>
 </>}
 {panel===3&&<>
 {slider(t('Звук видео под озвучкой','Original audio under voice'),volume,0,1,.01,v=>{pause();setVolume(v)})}
 {presets([t('Только голос','Voice only'),t('Тише','Quiet'),'100%'],[0,.12,1],volume,v=>{pause();setVolume(v)})}
 </>}
 </div>
 <AnalysisCards draft={draft} change={change} en={en}/>
 <div className="cutExport"><button className="primary" onClick={render}><Scissors size={18}/>{t('Смонтировать','Export')} · {time(length+extraTime(draft))}</button></div></>}
 {active&&<div className="cutProgress" role="status"><div className="row"><b>{en?(stage.name==='Распознаём речь'?'Transcribing speech':stage.percent<7?'Preparing editor':'Rendering video'):stage.name}</b><b>{stage.percent}%</b></div><progress max={100} value={stage.percent}/><small>{t('Оставь вкладку открытой до окончания монтажа.','Keep this tab open until rendering finishes.')}</small><button className="account" onClick={stop}>{t('Отменить монтаж','Cancel export')}</button></div>}
 </>}
 </>}
 {error&&<p className="hint" role="alert">{error}</p>}
 </>}
 <details className="downloads" open={!source&&!linked&&!series}><summary><Film size={18}/>{t('Материалы Ракетка50','Ракетка50 assets')}</summary>
 <img src="/cut/banner.jpg" alt="Ракетка50 · Сигналы в Telegram"/>
 <a download href="/cut/R50-Take2-Green.mp4"><Download size={17}/>{t('Вставка на зелёном фоне · MP4','Green screen banner · MP4')}</a>
 <a download href="/cut/R50-Take2.mp3"><Download size={17}/>{t('Озвучка · MP3','Voice-over · MP3')}</a>
 <audio controls onPlay={pause} preload="none" src="/cut/R50-Take2.mp3"/>
 <small>{t('Используй только разрешённые материалы. Укажи, что это реклама, и проверь, разрешена ли она на площадке и в твоей стране.','Use licensed materials only. Disclose the ad and check local laws and platform rules.')}</small></details>
 <small className="codec">FFmpeg · <a href="/cut/license.txt" target="_blank" rel="noreferrer">GPL</a> · <a href="https://github.com/ffmpegwasm/ffmpeg.wasm" target="_blank" rel="noreferrer">{t('Исходный код','Source code')}</a></small>
 </div>
}
