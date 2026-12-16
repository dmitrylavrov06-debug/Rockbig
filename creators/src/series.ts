import {speechEnv} from './speech'
import {youtubeLink} from './video-link'
import {spawn,type ChildProcess} from 'node:child_process'
import {randomUUID} from 'node:crypto'
import {existsSync,mkdirSync,mkdtempSync,readdirSync,rmSync,statfsSync,statSync,unlinkSync,writeFileSync} from 'node:fs'
import {open} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import type {IncomingMessage,ServerResponse} from 'node:http'

type Job={listening?:boolean,subtitleCount?:number,subtitles?:boolean,
 id:string,owner:string,folder:string,state:'upload'|'queued'|'running'|'ready'|'error',
 total:number,received:number,seconds:number,expires:number,progress:number,plan:number[],done:number,
 link?:string,importing?:boolean,title?:string,bytes?:number,writing?:boolean,child?:ChildProcess,error?:string,archive?:ChildProcess
}
const jobs=new Map<string,Job>()
const root=resolve(process.env.DATA||'data','series')
const python=resolve('../link-env/bin/python'),worker=resolve('link-render.py'),overlay=resolve('public/cut/overlay.mp4')
const minute=60000,MiB=1048576
const env={PATH:'/usr/bin:/bin',LANG:'C.UTF-8',...speechEnv}
// Private scratch space on the data volume, outside the web root and the SQLite backup.
export function prepareSeries(){
 mkdirSync(root,{mode:0o700,recursive:true})
 for(const name of readdirSync(root))if(/^cut-[a-zA-Z0-9]{6}$/.test(name))remove(join(root,name))
}
function remove(path:string){
 try{rmSync(path,{force:true,recursive:true,maxRetries:2})}catch{console.error('Could not clear series scratch folder')}
}
function space(bytes:number){
 const disk=statfsSync(root)
 return disk.bavail*disk.bsize>=bytes+768*MiB
}
function clear(job:Job){
 jobs.delete(job.id)
 if(job.child?.pid)try{process.kill(-job.child.pid,'SIGKILL')}catch{}
 job.archive?.kill('SIGKILL')
 remove(job.folder)
}
function partPath(job:Job,i:number){return join(job.folder,'part-'+String(i).padStart(3,'0')+'.mp4')}
function finish(job:Job,error?:string){
 job.state=error?'error':'ready'
 if(!error)job.progress=100
 job.error=error
 job.expires=Date.now()+(job.done?120:10)*minute
 for(const name of ['input.mp4','ready.mp4','audio.webm','audio.m4a','speech.ass','subtitles','header.rgb','lower'])try{unlinkSync(join(job.folder,name))}catch{}
}
function schedule(){
 const all=[...jobs.values()]
 if(all.some(j=>j.state==='running'))return
 const job=all.find(j=>j.state==='queued')
 if(!job)return
 job.state='running'
 job.expires=Date.now()+6*60*minute
 const args=job.link?['--youtube-series',overlay,String(job.seconds),job.link,process.execPath]:['--series',overlay,String(job.seconds)]
 const child=spawn(python,['-I',worker,...args],{
  detached:true,cwd:job.folder,env:{...env,HOME:job.folder,TMPDIR:job.folder},stdio:['ignore','pipe','ignore']
 })
 job.child=child
 let error=job.link?'source':'encode',buffer=''
 child.on('error',()=>{error='setup'})
 child.stdout.setEncoding('utf8')
 child.stdout.on('data',data=>{
  if(!jobs.has(job.id))return
  const lines=(buffer+data).split('\n')
  buffer=lines.pop()!.slice(0,8192)
  for(const line of lines){
   if(line==='listening'){job.listening=true;continue}
   if(line==='captioned'||line==='quiet'){
    job.listening=false
    if(line==='captioned')job.subtitleCount=(job.subtitleCount||0)+1
    continue
   }
   if(line.startsWith('title=')){
    try{
     const title=JSON.parse(line.slice(6))
     if(typeof title==='string')job.title=title.slice(0,360)
    }catch{}
   }else if(/^bytes=\d+$/.test(line)){
    job.bytes=Number(line.slice(6))
   }else if(line==='imported'){
    job.importing=false;error='encode'
   }else if(line.startsWith('plan=')){
    try{
     const plan=JSON.parse(line.slice(5))
     if(Array.isArray(plan)&&plan.length<=240&&plan.every(t=>Number.isFinite(t)&&t>=4.4&&t<=job.seconds+.001))job.plan=plan
    }catch{}
   }else if(line.startsWith('part=')){
    const index=Number(line.slice(5))
    if(index===job.done+1&&index<=job.plan.length){
     const file=statSync(partPath(job,index),{throwIfNoEntry:false})
     if(file?.isFile()&&file.size>1500)job.done=index
    }
   }else if(/^\d{1,2}$/.test(line))job.progress=Math.max(job.progress,+line)
   else if(['space','media','duration','original','encode','limit','source','access','clean','subtitles'].includes(line))error=line
  }
 })
 child.once('close',code=>{
  job.child=undefined
  if(jobs.has(job.id))finish(job,code===0&&job.done&&job.done===job.plan.length?undefined:error)
  schedule()
 })
}
setInterval(()=>{
 for(const job of jobs.values())if(Date.now()>=job.expires){
  if(job.state==='running'&&job.child?.pid){
   try{process.kill(-job.child.pid,'SIGKILL')}catch{}
   job.expires=Date.now()+minute
  }else clear(job)
 }
 schedule()
},30000).unref()

// Write a stored ZIP directly to the response, without a second copy of all the videos.
const archiveCode=`import zipfile,sys
with zipfile.ZipFile(sys.stdout.buffer,'w',allowZip64=True) as z:
    for n in range(1,int(sys.argv[1])+1):
        z.write(f'part-{n:03}.mp4',f'RAKETKA50-{n:03}.mp4')`
function archive(job:Job,req:IncomingMessage,res:ServerResponse){
 res.writeHead(200,{'Content-Type':'application/zip','Content-Disposition':'attachment; filename="RAKETKA50.zip"'})
 if(req.method==='HEAD')return res.end()
 const zip=spawn(python,['-I','-c',archiveCode,String(job.done)],{cwd:job.folder,env,stdio:['ignore','pipe','ignore']})
 job.archive=zip
 res.once('close',()=>{if(zip.exitCode===null)zip.kill('SIGKILL')})
 zip.on('error',()=>res.destroy())
 zip.once('close',code=>{job.archive=undefined;if(code===0)res.end();else res.destroy()})
 zip.stdout.pipe(res,{end:false})
}

export async function series(owner:string,path:string,req:IncomingMessage,res:ServerResponse,payload:any,
 sendFile:(file:string,disposition:string,name:string)=>void,json:(status:number,body:unknown)=>void,limited:(key:string,max:number)=>boolean){
 const post=req.method==='POST'
 const fail=(status:number,error:string)=>json(status,{error})
 if(path==='/api/series'){
  const all=[...jobs.values()]
  const current=all.find(j=>j.owner===owner)
  if(!post)return json(200,{id:current?.id})
  if(current)return json(409,{id:current.id,error:'exists'})
  const {seconds,header,lower}=payload
  const link=payload.link===undefined?undefined:youtubeLink(payload.link)
  if(link===''||(link&&payload.total!==undefined))return fail(400,'url')
  const total=link?0:payload.total
  if(![30,60,90].includes(seconds)||(!link&&(!Number.isSafeInteger(total)||total<1||total>2048*MiB)))return fail(400,'limit')
  if(typeof header!=='string'||header.length!==540*64*4||typeof lower!=='boolean')return fail(400,'media')
  const pixels=Buffer.from(header,'base64')
  if(pixels.length!==540*64*3)return fail(400,'media')
  if(payload.subtitles!==undefined&&typeof payload.subtitles!=='boolean')return json(400,{error:'subtitles'})
  if(![python,worker,overlay].every(p=>existsSync(p)))return fail(503,'setup')
  if(all.length>=10||all.filter(j=>['upload','queued','running'].includes(j.state)).length>=3||limited('series:'+owner,6))return fail(429,'busy')
  if(!space(total+all.reduce((v,j)=>v+j.total-j.received,0)))return fail(507,'space')
  const folder=mkdtempSync(join(root,'cut-'))
  try{
   writeFileSync(join(folder,'header.rgb'),pixels,{flag:'wx'})
   if(payload.subtitles)writeFileSync(join(folder,'subtitles'),'1',{flag:'wx'})
   if(lower)writeFileSync(join(folder,'lower'),'1',{flag:'wx'})
   if(!link)writeFileSync(join(folder,'input.mp4'),'',{flag:'wx'})
  }catch{remove(folder);return fail(507,'space')}
  const id=randomUUID()
  jobs.set(id,{subtitles:!!payload.subtitles,id,owner,folder,link,importing:!!link,state:link?'queued':'upload',total,received:0,seconds,
   expires:Date.now()+(link?18*60:30)*minute,plan:[],done:0,progress:0})
  if(link)schedule()
  return json(201,{id})
 }
 const match=path.match(/^\/api\/series\/([a-f0-9-]{36})(?:\/(cancel|chunk|zip|file|preview)(?:\/(\d{1,10}))?)?$/)
 const job=match&&jobs.get(match[1])
 if(!match||!job||job.owner!==owner||job.expires<=Date.now())return fail(404,'expired')
 const action=match[2],index=Number(match[3])
 if(post&&action==='cancel'){clear(job);schedule();return json(200,{ok:true})}
 if(!post&&!action){
  const {id,state,received,total,plan,progress,done,error,expires,seconds}=job
  return json(200,{id,state,received,total,plan,progress,done,error,expires,seconds,
   listening:job.listening,subtitles:job.subtitles,subtitleCount:job.subtitleCount,youtube:!!job.link,importing:job.importing&&state==='running',bytes:job.bytes,title:job.title})
 }
 if(post&&action==='chunk'){
  const length=Number(req.headers['content-length'])
  if(!Number.isSafeInteger(length)||length<1||length>768*1024||index+length>job.total)return fail(413,'limit')
  if(job.state!=='upload'||job.writing||index!==job.received)return json(409,{received:job.received})
  job.writing=true
  try{
   const data:Buffer[]=[]
   let count=0
   for await(const chunk of req){
    count+=chunk.length
    if(count>length)return fail(413,'limit')
    data.push(chunk)
   }
   if(count!==length||!jobs.has(job.id))return fail(400,'network')
   if(!space(length))return fail(507,'space')
   const fd=await open(join(job.folder,'input.mp4'),'r+')
   try{
    const {bytesWritten}=await fd.write(Buffer.concat(data),0,length,index)
    if(bytesWritten!==length)return fail(507,'space')
   }finally{await fd.close()}
   job.received+=length
   job.expires=Date.now()+30*minute
   if(job.received===job.total){
    job.state='queued';job.expires=Date.now()+18*60*minute;schedule()
   }
   return json(200,{received:job.received})
  }catch{return fail(503,'network')}
  finally{job.writing=false}
 }
 if(!post&&action==='zip'&&job.done&&(job.state==='ready'||job.state==='error')){
  if(job.archive)return fail(429,'busy')
  return archive(job,req,res)
 }
 if(!post&&(action==='preview'||action==='file')&&index>=1&&index<=job.done){
  return sendFile(partPath(job,index),action==='preview'?'inline':'attachment','RAKETKA50-'+String(index).padStart(3,'0')+'.mp4')
 }
 return fail(404,'expired')
}
