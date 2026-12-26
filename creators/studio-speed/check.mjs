// Isolated network fixtures for the installed transfer helper. Never contact the VPS.
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {runInNewContext} from 'node:vm'
import assert from 'node:assert/strict'
const source=readFileSync(resolve(process.argv[2]||'.','public/client.js'),'utf8')
const start=source.indexOf('globalThis.R50Transfer=')
assert(start>=0)
const stop=source.indexOf('\n})()',start)
assert(stop>start)
let calls=0,request,shared
const env={navigator:{canShare:()=>true,share:({files})=>{shared=files[0];return Promise.resolve()},userAgent:'Android Chrome/140'},
 fetch:(...args)=>{calls++;return request(...args)},Blob,File,AbortController,setTimeout,clearTimeout,Uint8Array}
runInNewContext(source.slice(start,stop+5),env,{timeout:2000})
const api=env.R50Transfer
const data=new Uint8Array(5*1024*1024+55)
data.set([0,0,0,32,102,116,121,112]);data[1025]=94;data[data.length-1]=199
const signal=new AbortController().signal
const load=(id=1,s=signal)=>api.load('/api/series/abc/file/'+id,'clip-'+id+'.mp4',s)
const full=()=>new Response(data,{headers:{'Content-Length':data.length}})
request=(path,opts)=>{assert.equal(opts.headers.Range,undefined);return full()}
const f=await load()
assert.equal(f.size,data.length);assert.equal(await load(),f)
const sent=api.send(f)
assert.equal(shared,f);await sent
assert.equal(calls,1)
await load(2);assert.equal(await load(),f)
assert.equal(calls,2)
api.purge()
let count=0
request=(path,opts)=>{
 if(!count++){
  return new Response(data.slice(0,1025),{headers:{'Content-Length':data.length}})
 }
 assert.equal(opts.headers.Range,'bytes=1025-')
 return new Response(data.slice(1025),{status:206,headers:{'Content-Range':'bytes 1025-'+(data.length-1)+'/'+data.length}})
}
assert.deepEqual(new Uint8Array(await (await load(3)).arrayBuffer()),data);assert.equal(count,2)
request=(url,o)=>o.headers.Range?full():new Response(data.slice(0,99),{headers:{'Content-Length':data.length}})
assert.equal((await load(4)).size,data.length)
request=()=>new Response('invalid response')
await assert.rejects(load(5),/invalid/)
for(const [status,msg] of [[401,'login'],[404,'expired'],[429,'busy']]){
 request=()=>new Response(null,{status});await assert.rejects(load(6),{message:msg})
}
const ctrl=new AbortController()
ctrl.abort()
await assert.rejects(load(7,ctrl.signal),{name:'AbortError'})
assert(source.includes('r50Fast')&&source.includes('fast:r50Fast'))
console.log('OK · streaming, resume, file integrity, repeat selection, direct sharing, errors and cancellation')
