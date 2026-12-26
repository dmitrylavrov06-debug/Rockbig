// Hold the compressed, static video engine for repeated local exports.
// No user media is stored in persistent browser caches.
const r50StartExport=(()=>{
 let engine,timer
 function clear(){engine=null;clearTimeout(timer)}
 window.addEventListener('pagehide',clear)
 return function(worker,job,active,failed){
  if(!engine)engine=fetch('/cut/engine.bin',{credentials:'same-origin'}).then(async res=>{
   if(!res.ok)throw Error('engine')
   const blob=await res.blob()
   if(!blob.size)throw Error('engine')
   return blob
  })
  const request=engine
  clearTimeout(timer);timer=setTimeout(clear,180000)
  request.then(blob=>{
   if(active())worker.postMessage({...job,engineBlob:blob})
  }).catch(()=>{
   if(engine===request)clear()
   if(!active())return
   try{worker.postMessage(job)}catch{failed()}
  })
 }
})()
