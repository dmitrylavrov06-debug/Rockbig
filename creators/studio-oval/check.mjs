// Run from the installed root with ./node path/to/check.mjs [staged-root]
import {resolve} from 'node:path'
import {spawnSync} from 'node:child_process'
import assert from 'node:assert/strict'
const cut=resolve(process.argv[2]||'.','public/cut')
await import(cut+'/r50fx.js')
const opt={width:480,height:270,duration:6.4,start:1,audio:'0:a:0',mask:{mode:'off',orbit:true}}
const fx=R50FX.build(opt)
assert.equal(fx.total,opt.duration)
assert.equal(R50FX.build({...opt,mask:{mode:'off'}}).total,10.8)
assert.equal(R50FX.build({...opt,brand:false}).orbit,undefined)
assert.ok(!fx.freeze&&!fx.ad)
assert.match(R50FX.build({...opt,audio:null}).audio,/anullsrc/)
const graph=[fx.video,fx.layout,'[composed]null[timeline]',fx.sticker,fx.audio,'[branded]scale=90:160,format=gray[probe]'].join(';')
const args=['-v','error','-filter_complex_threads','1','-threads','1','-f','lavfi','-i',
 'testsrc2=s=480x270:r=30:d=6.4[out0];sine=frequency=440:duration=6.4:sample_rate=48000[out1]',
 '-i',cut+'/orbit.png','-filter_complex',graph,'-map','[probe]','-an','-t','6.4','-threads','1','-f','rawvideo','-pix_fmt','gray','pipe:1',
 '-map','[sound]','-vn','-t','6.4','-ac','1','-ar','48000','-f','s16le','pipe:3']
const result=spawnSync('/usr/bin/ffmpeg',args,{maxBuffer:6*1024*1024,stdio:['ignore','pipe','pipe','pipe'],timeout:90000})
assert.equal(result.status,0,result.stderr?.toString())
const raw=result.stdout,pcm=result.output[3],size=90*160
assert.equal(raw.length,192*size)
assert.equal(pcm.length,48000*6.4*2)
for(let i=0;i<192;i++){
 const head=raw.subarray(i*size,i*size+90*56)
 assert.ok(head.filter(v=>v>190).length>100,'missing banner frame '+i)
}
for(let i=0;i<64;i++){
 let cycles=0
 for(let p=i*9600;p<(i+1)*9600-2;p+=2)
  if(pcm.readInt16LE(p)<0&&pcm.readInt16LE(p+2)>=0)cycles++
 assert.ok(Math.abs(cycles-44)<=1,'audio gap')
}
console.log('OK · 192 frames with banner, original audio, no extra time.')
