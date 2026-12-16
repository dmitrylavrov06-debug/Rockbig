import {speechEnv} from './speech'
import {spawn,type ChildProcess} from 'node:child_process'
import {randomUUID} from 'node:crypto'
import {writeFileSync,mkdtempSync,rmSync,statSync,existsSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {tmpdir} from 'node:os'
import {clipLink} from './video-link'

type Job={listening?:boolean,subtitleCount?:number,subtitles?:boolean,id:string,owner:string,path:string,state:string,progress:number,expires:number,child?:ChildProcess,error?:string,title?:string}
const jobs=new Map<string,Job>()
const python=resolve('../link-env/bin/python')
const script=resolve('link-render.py')
const overlay=resolve('public/cut/overlay.mp4')
const errors=new Set(['access','duration','limit','original','clean','media','encode','setup','timeout','source','subtitles'])
function removeTemp(path:string){
 try{rmSync(path,{recursive:true,force:true,maxRetries:2})}
 catch{console.error('Temporary video cleanup failed')}
}
function clear(job:Job){
 jobs.delete(job.id)
 if(job.child?.pid){try{process.kill(-job.child.pid,'SIGKILL')}catch{}}
 removeTemp(job.path)
}
function fail(job:Job,error:string){
 job.state='error';job.error=error;job.expires=Date.now()+120000
 removeTemp(job.path)
}
function start(job:Job,link:string){
 const child=spawn(python,['-I',script,link,overlay,process.execPath],{
  detached:true,cwd:job.path,stdio:['ignore','pipe','ignore'],
  env:{HOME:job.path,TMPDIR:job.path,PATH:'/usr/bin:/bin',LANG:'C.UTF-8',...speechEnv}
 })
 job.child=child
 let error='source',buf=''
 const timer=setTimeout(()=>{
  error='timeout'
  if(child.pid)try{process.kill(-child.pid,'SIGKILL')}catch{}
 },900000)
 child.on('error',()=>{error='setup'})
 child.stdout.setEncoding('utf8')
 child.stdout.on('data',chunk=>{
  const lines=(buf+chunk).split('\n')
  buf=lines.pop()!.slice(0,2400)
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
    continue
   }
   if(errors.has(line))error=line
   if(/^\d{1,2}$/.test(line))job.progress=Math.max(job.progress,Number(line))
  }
 })
 child.once('close',code=>{
  clearTimeout(timer)
  job.child=undefined
  if(!jobs.has(job.id))return removeTemp(job.path)
  if(code===0){
   const file=statSync(join(job.path,'ready.mp4'),{throwIfNoEntry:false})
   if(file?.isFile()&&file.size>1500&&file.size<=210*1024*1024){
    job.state='ready';job.progress=100;job.expires=Date.now()+15*60000
    return
   }
   error='encode'
  }
  fail(job,error)
 })
}
setInterval(()=>{for(const job of jobs.values())if(job.expires<=Date.now())clear(job)},30000).unref()

export function linkJob(owner:string,path:string,post:boolean,payload:any,sendFile:(file:string,disposition:string)=>void,json:(status:number,body:unknown)=>void,limited:(id:string,max:number)=>boolean){
 if(path==='/api/link-edit'&&post){
  const link=clipLink(payload.link)
  if(!link)return json(400,{error:'url'})
  const cards=payload.cards??{}
  if(typeof cards!=='object'||Array.isArray(cards)||Object.keys(cards).some(k=>k!=='intro'&&k!=='outro'))return json(400,{error:'media'})
  const frames=new Map<string,Buffer>()
  if(payload.lower!==undefined&&(typeof payload.lower!=='boolean'||payload.header===undefined))return json(400,{error:'media'})
  if(payload.header!==undefined){
   const h=payload.header
   if(Object.keys(cards).length||typeof h!=='string'||h.length!==540*64*4)return json(400,{error:'media'})
   const rgb=Buffer.from(h,'base64')
   if(rgb.length!==540*64*3)return json(400,{error:'media'})
   frames.set('header',rgb)
  }
  for(const key of ['intro','outro']){
   const data=cards[key]
   if(data===undefined)continue
   if(typeof data!=='string'||data.length!==576*216*4)return json(400,{error:'media'})
   const pixels=Buffer.from(data,'base64')
   if(pixels.length!==576*216*3)return json(400,{error:'media'})
   frames.set(key,pixels)
  }
  if(payload.subtitles!==undefined&&typeof payload.subtitles!=='boolean')return json(400,{error:'subtitles'})
  if(![python,script,overlay].every(p=>existsSync(p)))return json(503,{error:'setup'})
  const all=[...jobs.values()],pending=all.filter(j=>j.state==='running')
  if(pending.length>=2||pending.some(j=>j.owner===owner)||all.filter(j=>j.state==='ready'&&j.owner!==owner).length>=10||limited('edit:'+owner,5))return json(429,{error:'busy'})
  const folder=mkdtempSync(join(tmpdir(),'r50-edit-'))
  const job:Job={subtitles:!!payload.subtitles,id:randomUUID(),owner,path:folder,state:'running',progress:1,expires:Date.now()+930000}
  jobs.set(job.id,job)
  try{
   for(const [key,pixels] of frames)writeFileSync(join(folder,key+'.rgb'),pixels,{flag:'wx',mode:0o600})
   if(payload.subtitles)writeFileSync(join(folder,'subtitles'),'1',{flag:'wx'})
   if(payload.lower)writeFileSync(join(folder,'lower'),'1',{flag:'wx',mode:0o600})
   start(job,link)
  }catch{clear(job);return json(503,{error:'setup'})}
  for(const prior of all)if(prior.owner===owner)clear(prior)
  return json(202,{id:job.id})
 }
 const match=path.match(/^\/api\/link-edit\/([a-f0-9-]{36})(?:\/(file|preview|cancel))?$/)
 const job=match&&jobs.get(match[1])
 if(!match||!job||job.owner!==owner||job.expires<=Date.now())return json(404,{error:'expired'})
 if(post&&match[2]==='cancel'){clear(job);return json(200,{ok:true})}
 if(!post&&!match[2])return json(200,{listening:job.listening,subtitles:job.subtitles,subtitleCount:job.subtitleCount,state:job.state,progress:job.progress,error:job.error,title:job.state==='ready'?job.title:undefined})
 if(post||job.state!=='ready')return json(409,{error:'expired'})
 return sendFile(join(job.path,'ready.mp4'),match[2]==='preview'?'inline':'attachment')
}
