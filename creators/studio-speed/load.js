 // Completed jobs have immutable IDs. Keep up to two small results in this tab
 // for quick part switching. Never persist video data to browser storage.
 const clips=new Map()
 let sweep
 function purge(){clearTimeout(sweep);clips.clear()}
 if(typeof window!=='undefined')window.addEventListener('pagehide',purge)
 function trim(){
  clearTimeout(sweep)
  const now=Date.now()
  let total=0
  for(const [key,x] of clips){
   if(now>=x.until)clips.delete(key)
   else total+=x.file.size
  }
  for(const [key,x] of clips){
   if(total<=48*MB && clips.size<=2)break
   total-=x.file.size;clips.delete(key)
  }
  if(clips.size&&typeof window!=='undefined'){
   const due=Math.min(...Array.from(clips.values(),x=>x.until))
   sweep=setTimeout(trim,Math.max(10,due-now))
  }
 }
 async function load(path,name,signal,onProgress=()=>{}){
  signal.throwIfAborted()
  trim()
  const key=path+'\n'+name
  if(clips.has(key)){
   const item=clips.get(key)
   clips.delete(key);clips.set(key,item)
   onProgress(100);return item.file
  }
  const preview=path.replace(/\/file(?=\/|$)/,'/preview').replace('/pilot/download/','/pilot/file/')
  let blocks=[],pos=0,size=0,progress=-1,verified=false
  function reset(){blocks=[];size=pos=0;progress=-1;verified=false}
  for(let attempt=0;attempt<4;attempt++){
   signal.throwIfAborted()
   const c=new AbortController(),stop=()=>c.abort()
   let timer
   const arm=()=>{clearTimeout(timer);timer=setTimeout(stop,20000)}
   signal.addEventListener('abort',stop,{once:true})
   try{
    arm()
    // One streaming GET in the normal case. Resume at the exact byte received.
    const res=await fetch(attempt%2?path:preview,{cache:'no-store',credentials:'same-origin',signal:c.signal,
     headers:pos?{Range:'bytes='+pos+'-'}:{}})
    if([401,403].includes(res.status))throw new Failure('login')
    if([404,410].includes(res.status))throw new Failure('expired')
    if([409,429].includes(res.status))throw new Failure('busy')
    const len=Number(res.headers.get('content-length')||0)
    if(!Number.isSafeInteger(len)||len<0)throw new Failure('invalid')
    if(res.status===206){
     const m=/^bytes\s+(\d+)-(\d+)\/(\d+)$/i.exec(res.headers.get('content-range')||'')
     if(!m||+m[1]!==pos||+m[2]!==+m[3]-1||+m[2]<pos||size&&+m[3]!==size||
       len&&len!==+m[3]-pos)throw new Failure('invalid')
     size=+m[3]
    }else if(res.status===200){
     reset();size=len
    }else if(res.status===416)throw new Failure('invalid')
    else throw new Failure('network')
    if(!Number.isSafeInteger(size)||size>max)throw new Failure('size')
    const reader=res.body?.getReader()
    while(true){
     arm()
     const part=reader?await reader.read():{value:new Uint8Array(await res.arrayBuffer())}
     if(part.done)break
     const bytes=part.value
     if(pos+bytes.byteLength>max)throw new Failure('size')
     if(size&&pos+bytes.byteLength>size)throw new Failure('invalid')
     blocks.push(bytes);pos+=bytes.byteLength
     if(!verified&&pos>=8){
      if(await new Blob(blocks).slice(4,8).text()!=='ftyp')throw new Failure('invalid')
      verified=true
     }
     const pct=size?Math.min(99,Math.floor(100*pos/size)):0
     if(pct!==progress){progress=pct;onProgress(pct)}
     if(!reader)break
    }
    signal.throwIfAborted()
    if(size&&pos<size)throw new Failure('network')
    if(!verified)throw new Failure('invalid')
    const file=new File(blocks,name,{type:'video/mp4'})
    if(file.size!==pos)throw new Failure('invalid')
    if(file.size<=48*MB){clips.set(key,{file,until:Date.now()+120000});trim()}
    onProgress(100)
    return file
   }catch(err){
    signal.throwIfAborted()
    if(['login','expired','busy','size'].includes(err.message)||attempt>=3)throw err
    if(err.message==='invalid'||size&&pos>=size)reset()
   }finally{
    clearTimeout(timer);signal.removeEventListener('abort',stop);c.abort()
   }
  }
 }
