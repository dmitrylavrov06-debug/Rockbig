// A single export transfer for the current selection. No share call after an await.
globalThis.R50Transfer=(()=>{
 const MB=1024*1024, max=210*MB
 class Failure extends Error{}
 async function load(path,name,signal,onProgress=()=>{}){
  const chunks=[]
  let size=0,pos=0,attempt=0,alternate=false,unranged=false
  const preview=path.replace(/\/file(?=\/|$)/,'/preview').replace('/pilot/download/','/pilot/file/')
  do{
   signal.throwIfAborted()
   const c=new AbortController()
   const stop=()=>c.abort()
   let timer
   const arm=()=>{clearTimeout(timer);timer=setTimeout(stop,14000)}
   signal.addEventListener('abort',stop,{once:true})
   try{
    arm()
    const last=Math.min(pos+(pos?2*MB:512*1024),size||max)-1
    const response=await fetch(alternate?path:preview,{credentials:'same-origin',cache:'no-store',signal:c.signal,
      headers:unranged?{}:{Range:'bytes='+pos+'-'+last}})
    const status=response.status
    if(status===401||status===403)throw new Failure('login')
    if(status===404||status===410)throw new Failure('expired')
    if(status===409||status===429)throw new Failure('busy')
    if(status!==206&&status!==200)throw new Failure('network')
    const partial=status===206
    const length=Number(response.headers.get('content-length'))||0
    let expected=length,total=length
    if(partial){
     const range=/^bytes\s+(\d+)-(\d+)\/(\d+)$/i.exec(response.headers.get('content-range')||'')
     if(!range||+range[1]!==pos||+range[2]>=+range[3]||+range[2]<pos||+range[2]>last)throw new Failure('invalid')
     expected=+range[2]-pos+1;total=+range[3]
    }
    if(total>max||!Number.isSafeInteger(total))throw new Failure('size')
    if(size&&total&&size!==total)throw new Failure('invalid')
    const pieces=[]
    let n=0
    const reader=response.body?.getReader()
    if(reader){
     while(true){
      arm()
      const {value,done}=await reader.read()
      if(done)break
      n+=value.byteLength
      if(n>max||expected&&n>expected)throw new Failure('invalid')
      pieces.push(value)
      if(total)onProgress(Math.min(99,Math.floor(100*((partial?pos:0)+n)/total)))
     }
    }else{
     const bytes=await response.arrayBuffer();n=bytes.byteLength;pieces.push(bytes)
    }
    if(!n||n>max||expected&&expected!==n)throw new Failure('invalid')
    const blob=new Blob(pieces,{type:'video/mp4'})
    if((!partial||!pos)&&await blob.slice(4,8).text()!=='ftyp')throw new Failure('invalid')
    if(!partial){chunks.length=0;pos=0}
    size=total||n
    chunks.push(blob);pos+=n
    attempt=0
   }catch(error){
    signal.throwIfAborted()
    if(['login','expired','busy','size'].includes(error.message)||attempt++>=2)throw error
    alternate=!alternate
    if(error.message==='invalid'||attempt===2)unranged=true
   }finally{
    clearTimeout(timer);signal.removeEventListener('abort',stop);c.abort()
   }
  }while(!size||pos<size)
  signal.throwIfAborted()
  const file=new File(chunks,name,{type:'video/mp4',lastModified:Date.now()})
  if(!size||file.size!==size)throw new Failure('invalid')
  onProgress(100)
  return file
 }
 // A separate, opt-in copy. Never replace the file used by the preview or download.
 const sizeLabel=f=>(f.size/1000000).toFixed(1)
 const tooLarge=f=>/Android/i.test(navigator.userAgent)&&/Chrome\//i.test(navigator.userAgent)&&f.size>50*MB
 function compact(file,signal,progress){
  return new Promise((resolve,reject)=>{
   signal.throwIfAborted()
   if(file.size>max)throw new Failure('size')
   const w=new Worker('/cut/render.js?v=mobile1')
   let timer
   function finish(err,value){
    clearTimeout(timer)
    signal.removeEventListener('abort',abort)
    w.terminate()
    if(err)reject(err);else resolve(value)
   }
   function abort(){finish(signal.reason)}
   function arm(){
    clearTimeout(timer)
    timer=setTimeout(()=>finish(new Failure('compact')),180000)
   }
   signal.addEventListener('abort',abort,{once:true})
   w.onerror=w.onmessageerror=()=>finish(new Failure('compact'))
   w.onmessage=({data})=>{
    if(data.error)return finish(new Failure('compact'))
    if(data.result){
     const copy=new File([data.result],'RAKETKA50-mobile.mp4',{type:'video/mp4'})
     if(copy.size>48*MB||copy.size<1500)return finish(new Failure('compact'))
     return finish(null,copy)
    }
    arm();progress(data.percent)
   }
   arm()
   try{w.postMessage({task:'compact',file})}catch{finish(new Failure('compact'))}
  })
 }
 // One independent action for all existing export surfaces, including saved MP4s.
 const panels=new WeakMap()
 function controls(host,file,en=false){
  if(!host)return
  const old=panels.get(host)
  if(old?.file===file)return
  old?.dispose()
  if(!file)return
  const t=(a,b)=>en?b:a
  const btn=document.createElement('button'),note=document.createElement('small'),save=document.createElement('a')
  btn.type='button';btn.className='account btn'
  btn.style.cssText='display:block;width:100%;padding:10px;border-radius:10px;border:1px solid #53535c;background:#24242b;color:white;font:inherit;cursor:pointer'
  note.setAttribute('role','status')
  note.style.cssText='display:block;margin:6px 0;line-height:1.5;overflow-wrap:anywhere'
  save.style.cssText='color:inherit;text-decoration:underline'
  save.hidden=true
  let copy,ctrl,url,disposed=false
  const size=f=>sizeLabel(f)+t(' МБ',' MB')
  function labels(){
   btn.textContent=copy?t('Поделиться копией','Share smaller copy')+' · '+size(copy):t('Сделать лёгкую копию','Make smaller copy')
  }
  panels.set(host,{file,dispose(){
   disposed=true;ctrl?.abort()
   if(url)URL.revokeObjectURL(url)
   host.replaceChildren();panels.delete(host)
  }})
  host.replaceChildren(note,btn,save)
  labels()
  note.textContent=t('Оригинал','Original')+' · '+size(file)+'. '+(tooLarge(file)?
   t('Для отправки на Android сделай лёгкую копию.','Make a smaller copy for Android sharing.'):
   t('Если меню не открылось, попробуй копию без обрезки.','If sharing fails, try a smaller full-length copy.'))
  if(file.size>max){
   btn.hidden=true;btn.style.display='none'
   note.textContent=t('Открой сохранённый файл в галерее и отправь оттуда.','Share the saved file from your gallery.')
  }
  btn.onclick=async()=>{
   if(ctrl){ctrl.abort();return}
   if(copy){
    try{
     const sent=send(copy)
     btn.disabled=true
     note.textContent=t('Открываем меню телефона…','Opening share menu…')
     await sent
     if(!disposed)note.textContent=t('Заверши отправку в приложении.','Finish sharing in the app.')
    }catch(e){
     if(!disposed)note.textContent=explain(e,en,true)
    }finally{btn.disabled=false}
    return
   }
   ctrl=new AbortController()
   btn.textContent=t('Отменить','Cancel')
   note.textContent=t('Готовим копию на устройстве…','Preparing on this device…')
   try{
    const result=await compact(file,ctrl.signal,n=>{
     note.textContent=t('Сжимаем без обрезки · ','Compressing without trimming · ')+n+'%'
    })
    if(disposed||ctrl.signal.aborted)return
    copy=result
    url=URL.createObjectURL(copy)
    save.href=url;save.download=copy.name;save.hidden=false
    save.textContent=t('Скачать копию','Download smaller copy')
    note.textContent=t('Готово. Нажми «Поделиться копией».','Ready. Tap Share smaller copy.')
   }catch(e){
    if(!disposed)note.textContent=ctrl.signal.aborted?t('Подготовка отменена.','Canceled.'):explain(new Failure('compact'),en)
   }finally{ctrl=null;labels()}
  }
 }
 function can(file){
  try{return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&navigator.canShare({files:[file]})}catch{return false}
 }
 function send(file){
  if(tooLarge(file))throw new Failure('androidSize')
  if(!can(file))throw new Failure('unsupported')
  // Launch during the tap. A stalled native picker must not lock the UI forever.
  const opened=navigator.share({files:[file]})
  let timer
  const timeout=new Promise((_,reject)=>{
   timer=setTimeout(()=>reject(new Failure('timeout')),45000)
  })
  return Promise.race([opened,timeout]).finally(()=>clearTimeout(timer))
 }
 function explain(error,en=false,sharing=false){
  const m={
   androidSize:['MP4 больше 50 МиБ. Сделай лёгкую копию и нажми «Поделиться копией».','MP4 exceeds 50 MiB. Make and share a smaller copy.'],
   timeout:['Телефон не подтвердил отправку. Если меню не появилось, скачай копию и открой её в галерее.','No response from the device. If no menu appeared, share the downloaded copy from your gallery.'],
   compact:['Не удалось сделать копию. Скачай оригинал и отправь его через галерею.','Could not make a copy. Share the original from your gallery.'],
   AbortError:['Отправка отменена или меню не открылось.','Sharing canceled or the menu did not open.'],
   InvalidStateError:['Закрой предыдущее меню отправки и попробуй ещё раз.','Close the previous share menu and try again.'],
   login:['Снова войди в кабинет.','Please sign in again.'],
   expired:['Срок хранения истёк. Выбери сохранённый MP4.','Clip expired. Choose the saved MP4.'],
   size:['Слишком большой файл. Скачай MP4.','File too large. Download the MP4.'],
   busy:['Сервер занят. Повтори позже.','Server busy. Retry later.'],
   invalid:['Сервер вернул неполное видео. Повтори подготовку или выбери скачанный MP4.','Incomplete response. Retry or select the downloaded MP4.'],
   unsupported:['Телефон не поддерживает отправку этого файла. Скачай MP4 и выбери в приложении.','This file cannot be shared. Download it and open it in the app.'],
   NotAllowedError:['Открой кабинет в Chrome или Safari и нажми «Поделиться» ещё раз.','Open the dashboard in Chrome or Safari and tap Share again.'],
   DataError:['Телефон не передал MP4. Проверь свободное место или скачай файл.','Cannot share the file. Check storage or download the MP4.']
  }
  const stage=sharing||error.message==='unsupported'?(en?'Device':'Телефон'):'MP4'
  const code=/^[A-Za-z]{2,32}$/.test(error.name)?error.name:'Error'
  return '['+stage+' · '+(m[error.message]?error.message:code)+'] '+(m[error.message]||m[error.name]||(sharing?['Меню отправки недоступно. Попробуй открыть скачанный MP4 в галерее.','Cannot open sharing. Open the saved video in your gallery.']:['Передача прервалась. Повтори подготовку или выбери сохранённый MP4.','Transfer interrupted. Retry or select a saved MP4.']))[en?1:0]
 }
 return {load,send,can,explain,controls,compact}
})()
