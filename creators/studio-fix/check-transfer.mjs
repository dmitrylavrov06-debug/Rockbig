import assert from 'node:assert/strict'
import './transfer.js'
const data=new Uint8Array(4*1024*1024+123)
data.set([0,0,0,32,102,116,121,112])
data[data.length-1]=19
const controller=new AbortController()
let calls=0,shares=0
const load=(signal=controller.signal)=>R50Transfer.load('/api/series/abc/file/3','clip.mp4',signal)
global.fetch=async (url,{headers})=>{
 const [a,b]=headers.Range.match(/\d+/g).map(Number)
 calls++
 if(calls===2)throw Error('lost')
 if(calls===3)assert.equal(a,524288)
 const stop=Math.min(b,data.length-1)
 return new Response(data.slice(a,stop+1),{status:206,headers:{'content-range':'bytes '+a+'-'+stop+'/'+data.length}})
}
const file=await load()
assert.equal(calls,4)
assert.deepEqual(new Uint8Array(await file.arrayBuffer()),data)
navigator.canShare=payload=>!!payload.files?.length
navigator.share=payload=>{assert.deepEqual(Object.keys(payload),['files']);assert.equal(file,payload.files[0]);shares++;return Promise.resolve()}
const sent=R50Transfer.send(file)
assert.equal(shares,1);assert.equal(calls,4);await sent
global.fetch=async(url,{headers})=>headers.Range?new Response(data.slice(0,20),{status:206}):new Response(data)
assert.equal((await load()).size,data.length)
global.fetch=async()=>new Response('HTML')
await assert.rejects(load(),/invalid/)
for(const [s,why] of [[404,'expired'],[401,'login'],[429,'busy']]){
 global.fetch=async()=>new Response('',{status:s})
 await assert.rejects(load(),{message:why})
}
controller.abort()
await assert.rejects(load(),{name:'AbortError'})
console.log('PASS sharing: byte ranges, retry, no second transfer, immediate file-only share, fallback, cancellation')

// A failed Android handoff must leave a retry path with a smaller file.
// Simulate the worker and the operating system, without sharing any data.
Object.defineProperty(navigator,'userAgent',{value:'Android 15 Chrome/140.0',configurable:true})
const large=new File([new Uint8Array(1024*1024)],'long.mp4',{type:'video/mp4'})
Object.defineProperty(large,'size',{value:51*1024*1024})
assert.throws(()=>R50Transfer.send(large),/androidSize/)
assert.equal(shares,1)
const cancelError=new DOMException('canceled','AbortError')
navigator.share=()=>Promise.reject(cancelError)
await assert.rejects(R50Transfer.send(file),{name:'AbortError'})
assert.match(R50Transfer.explain(cancelError,false,true),/AbortError/)
let running
global.Worker=class{
 constructor(url){assert.equal(url,'/cut/render.js?v=mobile1');running=this}
 postMessage(payload){assert.equal(payload.task,'compact');this.file=payload.file}
 terminate(){this.stopped=true}
}
const mk=()=>({style:{},setAttribute(){},replaceChildren(...children){this.children=children}})
global.document={createElement:mk}
const host=mk()
R50Transfer.controls(host,large)
const [notice,button,link]=host.children
const pending=button.onclick()
running.onmessage({data:{percent:60}})
assert.match(notice.textContent,/60%/)
assert.equal(running.file,large)
running.onmessage({data:{result:data.buffer}})
await pending
assert(running.stopped)
assert.equal(link.hidden,false)
assert.match(button.textContent,/Поделиться копией/)
let chosen
navigator.share=payload=>{chosen=payload.files[0];return Promise.resolve()}
const dispatch=button.onclick()
assert.equal(chosen.name,'RAKETKA50-mobile.mp4')
assert.equal(chosen.size,data.length)
await dispatch
const oldURL=link.href
R50Transfer.controls(host,file)
assert.equal((await import('node:buffer')).resolveObjectURL(oldURL),undefined)
const job=host.children[1].onclick()
R50Transfer.controls(host,null)
await job
assert(running.stopped)
assert.equal(host.children.length,0)
console.log('PASS Android size, visible cancellation, compact copy, synchronous retry, switching clips')
