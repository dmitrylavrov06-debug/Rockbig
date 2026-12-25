import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import './r50fx.js'
const opts={width:640,height:360,offset:0,duration:10,start:7.4,audio:'0:a:0'}
const scan=spawnSync('ffmpeg',['-v','error','-f','lavfi','-i',
 "testsrc2=s=640x360:r=30:d=10,drawbox=x=160:y=256:w=320:h=64:color=white:t=fill:enable='between(t,1,5)'",
 '-filter_threads','1','-vf','fps=3,scale=192:108:flags=area,format=gray','-threads','1','-f','rawvideo','pipe:1'])
assert.equal(scan.status,0)
// The plain panel alone is not evidence of a banner. Add high-contrast
// lettering to the same samples without depending on installed fonts.
const N=192*108
const clean=b=>assert.deepEqual(R50FX.build(opts,b).areas,[])
clean(scan.stdout)
clean(null)
const graphic=Buffer.from(scan.stdout)
for(let k=3;k<15;k++)for(let y=81;y<92;y++)for(let x=60;x<=130;x+=10){
 const i=k*N+y*192+x
 graphic.fill(20,i,i+(y===81||y===86||y===91?7:2))
}
const fx=R50FX.build(opts,graphic)
clean(graphic.subarray(0,15*N)) // no exit
clean(graphic.subarray(3*N)) // no entrance
clean(graphic.subarray(0,-1)) // incomplete scan
const fixture=Buffer.from(graphic)
for(let k=0;k<30;k++){
 for(let y=77;y<96;y++){
  const i=y*192+48
  graphic.copy(fixture,k*N+i,5*N+i,5*N+i+96)
 }
}
clean(fixture) // fixed, detailed rectangle with a moving background
const cut=Buffer.from(graphic)
for(let k of [2,15])for(let i=k*N;i<(k+1)*N;i++)cut[i]^=255
clean(cut) // scene cuts on both sides
const gap=Buffer.from(graphic)
graphic.copy(gap,8*N,N,2*N)
clean(gap) // never blur across a missing banner
assert.deepEqual(R50FX.build({...opts,brand:false},graphic).areas,fx.areas)
assert.equal(R50FX.build({...opts,mask:{mode:'off'}},graphic).areas.length,0)
assert.equal(fx.areas.length,1)
const area=fx.areas[0]
assert(Math.abs(area.x-25)<3&&Math.abs(area.y-71)<4&&Math.abs(area.w-50)<6&&area.from===1&&area.to===5)
assert.equal(fx.total,14.4)
assert.equal(fx.frame,222)
assert.equal(R50FX.build({...opts,mask:{mode:'off'}},scan.stdout).areas.length,0)
const mask={mode:'manual',x:20,y:60,w:60,h:20,from:29,to:35}
assert.equal(R50FX.build({...opts,mask,offset:30},null).areas[0].to,5)
assert.equal(R50FX.build({...opts,mask,offset:40},null).areas.length,0)

function check(video,graph=fx.video){
 const result=spawnSync('ffmpeg',['-v','error','-filter_complex_threads','1','-f','lavfi','-i',
 'testsrc2=s=640x360:r=30:d=10[out0];sine=frequency=400:duration=10[out1]','-f','lavfi','-i','sine=frequency=950:duration=4.4',
 '-filter_complex',video?graph+';[clean]'+fx.freeze+'[held]':fx.audio,'-map',video?'[held]':'[sound]',video?'-an':'-vn','-t','14.4','-f',video?'framemd5':'s16le',...(video?[]:['-ac','1','-ar','48000']),'pipe:1'],{maxBuffer:3*1024*1024})
 assert.equal(result.status,0,result.stderr.toString())
 return result.stdout
}
const hashes=data=>data.toString().trim().split('\n').filter(l=>!l.startsWith('#')).map(l=>l.split(',').pop().trim())
const frames=hashes(check(true))
const baseline=hashes(check(true,R50FX.build(opts,null).video))
assert.equal(frames.length,432)
assert.equal(baseline.length,frames.length)
for(let i=0;i<frames.length;i++)
 assert.equal(frames[i]!==baseline[i],i>=30&&i<150,'unexpected mask timing at frame '+i)
assert.equal(new Set(frames.slice(222,354)).size,1)
assert.notEqual(frames[220],frames[222])
assert.notEqual(frames[355],frames[222])
const pcm=check(false)
function frequency(t){
 const start=Math.round(48000*t)
 let flips=0
 for(let i=start;i<start+4800;i++)if(pcm.readInt16LE(i*2)<0&&pcm.readInt16LE(i*2+2)>=0)flips++
 return flips*10
}
for(const [at,hz] of [[7.22,400],[7.45,950],[11.66,950],[11.86,400],[14.2,400]])assert(Math.abs(frequency(at)-hz)<20)
console.log('PASS static fixtures, cuts, gaps, blank panels, temporary graphics, manual masks, 132 frozen frames and original/spot/original audio')
