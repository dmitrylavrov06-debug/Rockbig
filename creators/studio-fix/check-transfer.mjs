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
