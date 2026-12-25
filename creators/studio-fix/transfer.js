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
 function can(file){
  try{return typeof navigator.share==='function'&&typeof navigator.canShare==='function'&&navigator.canShare({files:[file]})}catch{return false}
 }
 function send(file){
  if(!can(file))throw new Failure('unsupported')
  return navigator.share({files:[file]})
 }
 function explain(error,en=false,sharing=false){
  const m={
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
 return {load,send,can,explain}
})()
