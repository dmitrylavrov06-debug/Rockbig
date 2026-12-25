// Shared by the isolated server renderers and the ffmpeg.wasm worker.
globalThis.R50FX=(()=>{
 const W=192,H=108,FPS=3,N=W*H
 const clamp=(n,a,b)=>Math.max(a,Math.min(n,b))
 // A fixed rectangle in a moving scene may just be a ceiling light or the HUD.
 // Only mask a detailed graphic that appears AND disappears independently.
 function confirmed(bytes,count,t){
  const {x,y,w,h,first,last}=t
  if(first===0||last===count-1)return false
  const at=k=>bytes.subarray(k*N,(k+1)*N)
  const ref=at(first)
  // Look for repeated high-contrast strokes away from the border. Plain panels
  // and most blank patches of wall should not qualify as a graphic.
  let strokes=0
  for(let j=y+1;j<y+h-1;j++){
   let edges=0
   for(let i=j*W+x+2;i<j*W+x+w-1;i++)
    if(Math.abs(ref[i]-ref[i-1])>30)edges++
   if(edges>=6)strokes++
  }
  if(strokes<Math.max(2,(h-2)*.18))return false
  // Compare each interior sample against the same original image, including
  // missed detections. Avoid spanning an occlusion or a cut between sightings.
  for(let k=first+1;k<=last;k++){
   const f=at(k)
   let different=0
   for(let j=y+1;j<y+h-1;j++)
    for(let i=j*W+x+1;i<j*W+x+w-1;i++)
     if(Math.abs(f[i]-ref[i])>16)different++
   if(different>.12*(w-2)*(h-2))return false
  }
  function localChange(on,off){
   const a=at(on),b=at(off)
   let outside=0,changed=0,ring=0,near=0
   const cells=[0,0,0,0],hits=[0,0,0,0]
   for(let j=0;j<H;j++)for(let i=0;i<W;i++){
    const p=j*W+i,delta=Math.abs(a[p]-b[p])>24
    if(i>=x&&i<x+w&&j>=y&&j<y+h){
     const q=(i<x+w/2?0:1)+(j<y+h/2?0:2)
     cells[q]++;if(delta)hits[q]++
    }else if(i<x-1||i>x+w||j<y-1||j>y+h){
     outside++;if(delta)changed++
     if(i>=x-5&&i<x+w+5&&j>=y-5&&j<y+h+5){
      ring++;if(delta)near++
     }
    }
   }
   const inside=hits.reduce((a,b)=>a+b,0)/(w*h)
   return hits.every((n,q)=>n>=.35*cells[q])&&inside>.52&&
     changed/outside<.32&&inside>near/ring+.32
  }
  return localChange(first,first-1)&&localChange(last,last+1)
 }
 // Horizontal and vertical edges only generate candidates.
 function detect(bytes,duration){
  const count=Math.floor((bytes?.length||0)/N),tracks=[]
  if(count<6||bytes.length%N)return []
  for(let k=0;k<count;k++){
   const f=bytes.subarray(k*N,(k+1)*N)
   const rows=[]
   for(let y=2;y<H-2;y++){
    let n=0
    for(let i=y*W+1;i<(y+1)*W-1;i++)if(Math.abs(f[i]-f[i-W])>25)n++
    if(n>=34)rows.push([y,n])
   }
   rows.sort((a,b)=>b[1]-a[1]);rows.length=Math.min(14,rows.length)
   let best=null
   for(const [y] of rows)for(const [b] of rows){
    const h=b-y
    if(h<6||h>35)continue
    const cols=[]
    for(let x=2;x<W-2;x++){
     let edge=0
     for(let r=y+1;r<b-1;r++){const i=r*W+x;if(Math.abs(f[i]-f[i-1])>19)edge++}
     if(edge>=(h-2)*.51)cols.push(x)
    }
    for(const x of cols)for(const end of cols){
     const w=end-x
     if(w<38||w/h<1.85||w/h>15||w>178||w*h>N*.245)continue
     let top=0,bot=0
     for(let i=x;i<end;i++){
      if(Math.abs(f[y*W+i]-f[(y-1)*W+i])>20)top++
      if(Math.abs(f[b*W+i]-f[(b-1)*W+i])>20)bot++
     }
     if(Math.min(top,bot)<.54*w)continue
     const score=(top+bot-.94*w)*Math.sqrt(h)*Math.min(top,bot)/w
     if(!best||score>best.score)best={x,y,w,h,score}
    }
   }
   if(!best)continue
   const {x,y,w,h}=best
   let t=tracks.find(v=>k-v.last<=2&&Math.abs(v.x-x)<=2&&Math.abs(v.y-y)<=2&&Math.abs(v.w-w)<=4&&Math.abs(v.h-h)<=3)
   if(!t){tracks.push({...best,first:k,last:k,hits:1,stable:0,motion:0});continue}
   const prev=bytes.subarray(t.last*N,(t.last+1)*N)
   let fixed=0,inside=0,changed=0,outside=0
   for(let j=1;j<H;j+=2)for(let i=1;i<W;i+=2){
    const delta=Math.abs(f[j*W+i]-prev[j*W+i])
    if(i>x&&i<x+w-1&&j>y&&j<y+h-1){inside++;if(delta<10)fixed++}
    else{outside++;if(delta>16)changed++}
   }
   t.hits++;t.stable+=fixed/inside;t.motion+=changed/outside;t.last=k
  }
  return tracks.filter(t=>t.hits>=4&&t.hits/(t.last-t.first+1)>=.8&&t.stable/(t.hits-1)>.82&&t.motion/(t.hits-1)>.02&&confirmed(bytes,count,t))
    .sort((a,b)=>b.hits-a.hits).slice(0,6).map(t=>({
      x:100*(t.x-1)/W,y:100*(t.y-1)/H,w:100*(t.w+2)/W,h:100*(t.h+2)/H,
      from:t.first/FPS,to:Math.min(duration,(t.last+1)/FPS)}))
 }
 function build({width,height,duration,start,brand=true,voice='1:a:0',audio,mask={},offset=0},bytes){
  const d=Number(duration),frame=clamp(Math.round(start*30),0,Math.round(d*30)-1)
  const length=Math.round(d*48000),at=frame*1600
  let areas=[]
  if(mask.mode==='manual'){
   if(![mask.x,mask.y,mask.w,mask.h,mask.from,mask.to].every(Number.isFinite))throw Error('mask')
   const from=Math.max(0,mask.from-offset),to=mask.to?Math.min(d,mask.to-offset):d
   if(to>from)areas=[{...mask,from,to}]
  }else if(mask.mode!=='off')areas=detect(bytes,d)
  let video='[0:v:0]setpts=PTS-STARTPTS,fps=30,setsar=1'
  const even=n=>2*Math.floor(n/2)
  for(const [i,r] of areas.entries()){
   const x=clamp(even(width*r.x/100),0,even(width)-4),y=clamp(even(height*r.y/100),0,even(height)-4)
   const w=clamp(even(width*r.w/100+3),4,even(width)-x),h=clamp(even(height*r.h/100+3),4,even(height)-y)
   const enable=mask.mode==='manual'
    ? "between(t,"+r.from.toFixed(3)+','+r.to.toFixed(3)+")"
    : "gte(n,"+Math.round(r.from*30)+")*lt(n,"+Math.round(r.to*30)+")"
   video+=',split[v'+i+'][roi'+i+'];[roi'+i+']crop='+w+':'+h+':'+x+':'+y+
    ',scale=12:6:flags=area,boxblur=2:1:cr=1,scale='+w+':'+h+':flags=bilinear,setsar=1[soft'+i+'];[v'+i+'][soft'+i+']overlay='+x+':'+y+":enable='"+enable+"'"
  }
  video+=',trim=duration='+d+',settb=1/30,setpts=N[clean]'
  const fx={video,areas,frame,total:d+(brand?4.4:0)}
  if(!brand)return fx
  fx.freeze='loop=loop=132:size=1:start='+frame+',settb=1/30,setpts=N'
  fx.ad='fps=30,trim=end_frame=132,settb=1/30,setpts=N+'+frame
  fx.enable=":enable='gte(t,"+(frame/30-.0001)+")*lt(t,"+((frame+132)/30-.0001)+")'"
  const src=audio?'['+audio+']aresample=48000,aformat=channel_layouts=stereo,apad':'anullsrc=r=48000:cl=stereo'
  const seq=[
   '['+voice+']aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end_sample=211200,asetpts=N/SR/TB[spot]',
   src+',atrim=end_sample='+length+',asetpts=N/SR/TB'+(at?',asplit[pre][post]':'[post]')]
  if(at)seq.push('[pre]atrim=end_sample='+at+',asetpts=N/SR/TB[before]')
  seq.push('[post]atrim=start_sample='+at+',asetpts=N/SR/TB[after]',
    (at?'[before]':'')+'[spot][after]concat=n='+(at?3:2)+':v=0:a=1,apad[sound]')
  fx.audio=seq.join(';')
  return fx
 }
 return {build,detect}
})()
if(typeof process!=='undefined'&&process.versions?.node&&process.argv[2]==='--graph'){
 import('node:fs').then(fs=>{
  const info=JSON.parse(process.argv[3])
  const bytes=fs.readFileSync(0)
  process.stdout.write(JSON.stringify(globalThis.R50FX.build(info,bytes)))
 })
}
