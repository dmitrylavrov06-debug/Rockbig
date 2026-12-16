import {spawn} from 'node:child_process'
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {tmpdir} from 'node:os'
import type {ServerResponse} from 'node:http'

const active=new Set<string>()
export const speechEnv={OPENBLAS_NUM_THREADS:'1',OMP_NUM_THREADS:'2',UCX_VFS_ENABLE:'n',HF_HUB_OFFLINE:'1'}
export function speechRequest(owner:string,input:any,res:ServerResponse,json:(status:number,data:unknown)=>void,limited:(k:string,n:number)=>boolean){
 const {w,h,start,duration,lower,y,bh,audio}=input
 if(![w,h,y,bh].every(Number.isInteger)||w<16||h<16||w>1280||h>1280||y<0||bh<1||y+bh>h+2||
   !Number.isFinite(start)||!Number.isFinite(duration)||duration<4.4||duration>180.05||start<0||start>duration||
   typeof lower!=='boolean'||typeof audio!=='string'||audio.length>960000)return json(400,{error:'media'})
 const data=Buffer.from(audio,'base64')
 if(data.toString('ascii',4,8)!=='ftyp')return json(400,{error:'media'})
 if(active.size>=2||active.has(owner)||limited('speech:'+owner,6))return json(429,{error:'busy'})
 const folder=mkdtempSync(join(tmpdir(),'r50-speech-'))
 active.add(owner)
 function cleanup(){
  active.delete(owner)
  try{rmSync(folder,{recursive:true,force:true})}catch{console.error('Speech cleanup failed')}
 }
 try{
  writeFileSync(join(folder,'layout.json'),JSON.stringify({w,h,start,duration,lower,y,bh}),{flag:'wx'})
  writeFileSync(join(folder,'speech.m4a'),data,{flag:'wx'})
  const child=spawn(resolve('../link-env/bin/python'),['-I',resolve('link-render.py'),'--speech'],{
    cwd:folder,detached:true,stdio:'ignore',env:{HOME:folder,TMPDIR:folder,PATH:'/usr/bin:/bin',LANG:'C.UTF-8',...speechEnv}
  })
  function stop(){if(child.pid&&child.exitCode===null)try{process.kill(-child.pid,'SIGKILL')}catch{}}
  res.once('close',stop)
  const timer=setTimeout(stop,180000)
  child.on('error',()=>{})
  child.once('close',code=>{
   clearTimeout(timer);res.off('close',stop)
   try{
    if(res.destroyed)return
    if(code!==0)return json(503,{error:'subtitles'})
    json(200,{script:readFileSync(join(folder,'speech.ass'),'utf8')})
   }catch{if(!res.headersSent)json(503,{error:'subtitles'})}
   finally{cleanup()}
  })
 }catch{cleanup();json(503,{error:'subtitles'})}
}
