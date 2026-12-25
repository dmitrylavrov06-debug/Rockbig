// node check.mjs — network is stubbed. No dashboard database or real keys used.
import assert from 'node:assert/strict'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import * as fs from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
const dir=fs.mkdtempSync(join(tmpdir(),'r50-check-'))
const bin=fileURLToPath(new URL('worker.py',import.meta.url))
try{
 process.env.DATA=dir
 delete process.env.YOUTUBE_API_KEY
 const yt=await import('./youtube.mjs')
 assert.equal(yt.connected(),false)
 fs.writeFileSync(join(dir,'youtube.json'),'{}')
 let puts=0
 const mockId='r50testclip'
 global.fetch=async (url,options)=>{
  const u=new URL(url)
  if(u.hostname==='oauth2.googleapis.com')return Response.json({access_token:'fake'})
  assert.equal(options.headers.Authorization,'Bearer fake')
  if(u.pathname.endsWith('/channels'))return Response.json({items:[{id:'abc',snippet:{title:'test'}}]})
  if(u.pathname.endsWith('/search'))return Response.json({items:[{id:{videoId:mockId},snippet:{liveBroadcastContent:'none',title:'sample'}}]})
  if(options.method==='POST'){
   const data=JSON.parse(options.body)
   assert.equal(data.status.privacyStatus,'private')
   assert.equal(data.paidProductPlacementDetails.hasPaidProductPlacement,false)
   return new Response(null,{headers:{location:'https://www.googleapis.com/upload/clip'}})
  }
  assert.equal(options.method,'PUT')
  assert.equal((await options.body.arrayBuffer()).byteLength,300)
  puts++
  return Response.json({id:mockId})
 }
 assert.equal((await yt.channel()).id,'abc')
 assert.equal((await yt.search('CS2'))[0].id,mockId)
 const api=await import('./api.mjs')
 api.startPilot(()=>false)
 const call=(action,payload)=>api.pilot('/api/pilot/'+action,{method:payload?'POST':'GET'},null,payload,(status,value)=>({status,value}))
 assert.equal((await call('add',{name:'test',size:400})).status,400)
 assert.equal((await call('settings',{limit:11})).status,400)
 assert.equal((await call('channel',{})).status,200)
 const opt={channel:'abc',confirm:true,privacy:'private',kids:false,paid:false}
 assert.equal((await call('add',{name:'test',size:400,rights:true,auto:{...opt,channel:'different'}})).status,400)
 const path=join(dir,'fake.mp4')
 fs.writeFileSync(path,Buffer.alloc(300))
 await assert.rejects(yt.publish(path,{...opt,channel:'wrong'}))
 assert.equal(await yt.publish(path,opt),mockId)
 assert.equal(puts,1)
 console.log('OK  Search, consent, channel check, metadata, upload (mock)')
 const cmd=spawnSync('python3',['-c',String.raw`
import sys,runpy,json,subprocess
from pathlib import Path
worker=runpy.run_path(sys.argv[1])
src=Path('sample.mp4').resolve()
subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=480x270:rate=15:duration=65',
 '-f','lavfi','-i',"sine=frequency=300:duration=65,volume='if(between(t,38,41),5,0.15)':eval=frame",
 '-threads','1','-preset','ultrafast','-c:v','libx264','-c:a','aac',src],check=True)
plan=worker['plan'](src,20)
start=plan['starts'][0]
assert start<=39<=start+20
points=sorted(plan['starts'])
assert len(points)>=2 and all(b-a>=20 for a,b in zip(points,points[1:]))
worker['render'](src,start,20,True,False,False)
v=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams','tmp.mp4']))['streams']
assert (v[0]['width'],v[0]['height'],v[0]['r_frame_rate'],v[1]['codec_name'])==(720,1280,'30/1','aac')
`,bin],{cwd:dir,stdio:'inherit'})
 assert.equal(cmd.status,0)
 console.log('OK  FFmpeg, audio peak, 720x1280, 30 fps, non-overlapping cuts')
}finally{fs.rmSync(dir,{recursive:true,force:true})}
