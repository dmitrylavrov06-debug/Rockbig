import assert from 'node:assert/strict'
import {shareFile,isMP4} from './src/app/share-file.ts'

const path='/api/series/test/file/2'
const name='RAKETKA50-002.mp4'
const bytes=new Uint8Array(5*1024*1024+113)
bytes.set([0,0,0,32,102,116,121,112])
bytes[bytes.length-1]=42
const original=globalThis.fetch
const get=(controller=new AbortController(),progress=()=>{})=>shareFile(path,name,controller.signal,progress)
try{
 const calls=[],values=[]
 globalThis.fetch=async(url,{headers})=>{
  const [start,last]=headers.Range.match(/\d+/g).map(Number)
  calls.push([url,start])
  if(calls.length===2)throw new TypeError('Connection closed')
  const end=Math.min(last,bytes.length-1)
  return new Response(bytes.slice(start,end+1),{status:206,headers:{
   'Content-Range':'bytes '+start+'-'+end+'/'+bytes.length,'Content-Type':'application/octet-stream'
  }})
 }
 const f=await get(undefined,n=>values.push(n))
 assert.equal(f.name,name)
 assert.equal(f.type,'video/mp4')
 assert.deepEqual(new Uint8Array(await f.arrayBuffer()),bytes)
 assert.equal(calls.length,4)
 assert.equal(calls[0][0],'/api/series/test/preview/2')
 assert.equal(calls[1][1],calls[2][1])
 assert.equal(calls[2][0],path)
 assert.deepEqual(values,[39,79,100])
 const controller=new AbortController()
 await assert.rejects(get(controller,()=>controller.abort()),{name:'AbortError'})
 globalThis.fetch=async()=>new Response(bytes)
 assert.equal((await get()).size,bytes.length)
 assert.equal(await isMP4(new Blob(['<html>Sign in</html>'])),false)
 for(const [status,message] of [[401,'login'],[403,'login'],[404,'expired'],[410,'expired'],[429,'busy']]){
  globalThis.fetch=async()=>new Response('',{status})
  await assert.rejects(get(),{message})
 }
 globalThis.fetch=async()=>new Response(bytes.slice(0,20),{status:206,headers:{'Content-Range':'bytes 0-2097151/'+bytes.length}})
 await assert.rejects(get(),{message:'invalid'})
 console.log('Share file retry, byte integrity, cancellation, fallback, expiry and truncation PASS')
}finally{globalThis.fetch=original}
