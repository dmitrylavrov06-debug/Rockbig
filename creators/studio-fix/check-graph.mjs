import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import './r50fx.js'
const opts={width:640,height:360,offset:0,duration:10,start:7.4,audio:'0:a:0'}
const scan=spawnSync('ffmpeg',['-v','error','-f','lavfi','-i',
 "testsrc2=s=640x360:r=30:d=10,drawbox=x=160:y=256:w=320:h=64:color=white:t=fill:enable='between(t,1,5)'",
 '-filter_threads','1','-vf','fps=3,scale=192:108:flags=area,format=gray','-threads','1','-f','rawvideo','pipe:1'])
assert.equal(scan.status,0)
const fx=R50FX.build(opts,scan.stdout)
assert.equal(fx.areas.length,1)
const area=fx.areas[0]
assert(Math.abs(area.x-25)<3&&Math.abs(area.y-71)<4&&Math.abs(area.w-50)<6&&area.from<=1&&area.to>=5)
assert.equal(fx.total,14.4)
assert.equal(fx.frame,222)
assert.equal(R50FX.build({...opts,mask:{mode:'off'}},scan.stdout).areas.length,0)
const mask={mode:'manual',x:20,y:60,w:60,h:20,from:29,to:35}
assert.equal(R50FX.build({...opts,mask,offset:30},null).areas[0].to,5)
assert.equal(R50FX.build({...opts,mask,offset:40},null).areas.length,0)

function check(video){
 const result=spawnSync('ffmpeg',['-v','error','-filter_complex_threads','1','-f','lavfi','-i',
 'testsrc2=s=640x360:r=30:d=10[out0];sine=frequency=400:duration=10[out1]','-f','lavfi','-i','sine=frequency=950:duration=4.4',
 '-filter_complex',video?fx.video+';[clean]'+fx.freeze+'[held]':fx.audio,'-map',video?'[held]':'[sound]',video?'-an':'-vn','-t','14.4','-f',video?'framemd5':'s16le',...(video?[]:['-ac','1','-ar','48000']),'pipe:1'],{maxBuffer:3*1024*1024})
 assert.equal(result.status,0,result.stderr.toString())
 return result.stdout
}
const frames=check(true).toString().trim().split('\n').filter(l=>!l.startsWith('#')).map(l=>l.split(',').pop().trim())
assert.equal(frames.length,432)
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
console.log('PASS detection, manual masks, 132 frozen frames and original/spot/original audio')
