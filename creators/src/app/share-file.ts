// Both editor endpoints serve the same immutable MP4, with different dispositions.
const chunkSize=2*1024*1024
const maxSize=210*1024*1024
export class VideoError extends Error {}

export async function isMP4(blob:Blob){
 if(blob.size<12)return false
 const bytes=new Uint8Array(await blob.slice(4,8).arrayBuffer())
 return String.fromCharCode(...bytes)==='ftyp'
}

async function readPart(url:string,offset:number,total:number,signal:AbortSignal){
 const controller=new AbortController()
 const stop=()=>controller.abort()
 const timer=setTimeout(stop,45000)
 signal.addEventListener('abort',stop,{once:true})
 try{
  const last=Math.min(offset+chunkSize,total||maxSize)-1
  const r=await fetch(url,{signal:controller.signal,cache:'no-store',credentials:'same-origin',
   headers:{Range:'bytes='+offset+'-'+last}})
  if(r.status===401||r.status===403)throw new VideoError('login')
  if(r.status===404||r.status===410)throw new VideoError('expired')
  if(r.status===409||r.status===429)throw new VideoError('busy')
  if(r.status!==206&&r.status!==200)throw new VideoError('network')
  const declared=Number(r.headers.get('content-length'))
  if(declared>maxSize)throw new VideoError('size')
  let size=declared,end=declared-1
  if(r.status===206){
   const range=/^bytes (\d+)-(\d+)\/(\d+)$/i.exec(r.headers.get('content-range')||'')
   if(!range||Number(range[1])!==offset)throw new VideoError('invalid')
   end=Number(range[2]);size=Number(range[3])
   if(!Number.isSafeInteger(size)||size>maxSize||end!==Math.min(last,size-1)||end<offset)
    throw new VideoError('invalid')
  }
  const blob=await r.blob()
  const full=r.status===200
  if(full&&!size)size=blob.size
  if(!blob.size||size>maxSize||(total&&total!==size)||blob.size!==(full?size:end-offset+1))
   throw new VideoError('invalid')
  // Some proxies use application/octet-stream. Validate the MP4 bytes themselves.
  if((full||!offset)&&!await isMP4(blob))throw new VideoError('invalid')
  return {full,blob,size}
 }finally{
  clearTimeout(timer);signal.removeEventListener('abort',stop)
  controller.abort()
 }
}

export async function shareFile(path:string,filename:string,signal:AbortSignal,progress:(value:number)=>void){
 const urls=[path.replace(/\/file(?=\/|$)/,'/preview'),path]
 const parts:Blob[]=[]
 let offset=0,total=0,source=0
 do{
  for(let attempt=0;attempt<3;attempt++){
   signal.throwIfAborted()
   try{
    const {full,blob,size}=await readPart(urls[source],offset,total,signal)
    signal.throwIfAborted()
    if(full)parts.length=0
    total=size
    offset=(full?0:offset)+blob.size
    parts.push(blob)
    progress(Math.floor(100*offset/total))
    break
   }catch(err){
    signal.throwIfAborted()
    if(err instanceof VideoError&&['login','expired','busy','size'].includes(err.message))throw err
    if(attempt===2)throw err
    source=1-source
    if(attempt)await new Promise(resolve=>setTimeout(resolve,600))
   }
  }
 }while(offset<total)
 return new File(parts,filename,{type:'video/mp4'})
}
