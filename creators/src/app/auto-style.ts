// RGB title strips are generated on the device. Never print a local filename or tracking URL.
const colors=['#ff503b','#61ddc1','#b898ff','#ffbf50','#67bfff']
const preference='r50-edit-mode'
export function autoMode(){
 try{return localStorage.getItem(preference)!=='manual'}catch{return true}
}
export function rememberMode(auto:boolean){
 try{localStorage.setItem(preference,auto?'auto':'manual')}catch{}
}
let previous=-1,lower=Math.random()<.5
export function autoStyle(link=''){
 let index=Math.floor(Math.random()*colors.length)
 if(previous===index)index=(index+1)%colors.length
 previous=index;lower=!lower
 const canvas=document.createElement('canvas')
 canvas.width=540;canvas.height=64
 const c=canvas.getContext('2d')!
 c.fillStyle='#121219';c.fillRect(0,0,540,64)
 const accent=colors[index]
 c.fillStyle=accent;c.fillRect(0,0,6,64)
 c.save();c.translate(19,12);c.scale(.78,.78)
 c.fill(new Path2D('M51 2C39 2 27 7 20 17L10 18 3 27 16 26 25 35 24 46 33 39 34 31C45 25 51 13 51 2ZM37 10a4.5 4.5 0 1 0 .1 0Z M15 29 1 43l17-11zm5 5L10 47l14-10Z'),'evenodd')
 c.restore()
 c.font='italic bold 25px Text, sans-serif'
 c.fillStyle='white';c.fillText('РАКЕТКА',70,41)
 c.fillStyle=accent;c.fillText('50',70+c.measureText('РАКЕТКА').width+2,41)
 const u=link?new URL(link):null
 // Only TikTok and local uploads have a secondary label. Never draw a YouTube ID.
 const label=!u?'R50 STUDIO':u.hostname.endsWith('.tiktok.com')?
  'TikTok'+(u.pathname.startsWith('/@')?' · '+u.pathname.split('/')[1]:''):''
 if(label){
  c.font='bold 18px Text, sans-serif';c.textAlign='right';c.fillText(label,519,39,258)
 }
 const data=c.getImageData(0,0,540,64).data,rgb=new Uint8Array(540*64*3)
 for(let i=0,j=0;i<data.length;i+=4){rgb[j++]=data[i];rgb[j++]=data[i+1];rgb[j++]=data[i+2]}
 let bytes=''
 for(let i=0;i<rgb.length;i+=8192)bytes+=String.fromCharCode(...rgb.subarray(i,i+8192))
 return {header:btoa(bytes),lower}
}
