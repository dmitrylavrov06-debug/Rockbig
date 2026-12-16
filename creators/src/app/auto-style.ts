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
 // Keep the two marks inside the side crop used by tall phone screens.
 const u=link?new URL(link):null
 const label=!u?'R50 STUDIO':u.hostname.endsWith('.tiktok.com')?
  'TikTok'+(u.pathname.startsWith('/@')?' · '+u.pathname.split('/')[1]:''):''
 c.save();c.translate(40,13);c.scale(.76,.76)
 c.fill(new Path2D('M51 2C39 2 27 7 20 17L10 18 3 27 16 26 25 35 24 46 33 39 34 31C45 25 51 13 51 2ZM37 10a4.5 4.5 0 1 0 .1 0Z M15 29 1 43l17-11zm5 5L10 47l14-10Z'),'evenodd')
 c.restore()
 c.font='italic bold 24px Text, sans-serif'
 const nameY=label?31:41
 c.fillStyle='white';c.fillText('РАКЕТКА',88,nameY)
 c.fillStyle=accent;c.fillText('50',90+c.measureText('РАКЕТКА').width,nameY)
 if(label){
  c.font='bold 15px Text, sans-serif'
  c.fillStyle='#b6b7c5';c.fillText(label,89,51,152)
 }
 c.fillStyle='#41414c';c.fillRect(260,15,2,34)
 // Draw the Telegram badge into the RGB strip before both local and server exports.
 c.save();c.translate(282,13)
 const blue=c.createLinearGradient(0,0,0,38)
 blue.addColorStop(0,'#37bbed');blue.addColorStop(1,'#168ed5')
 c.fillStyle=blue;c.beginPath();c.arc(19,19,19,0,2*Math.PI);c.fill()
 c.fillStyle='white'
 c.fill(new Path2D('M8.1 18.2Q15.5 15 26.8 10.6C28.3 10.1 29 10.7 28.7 12.4L25.7 27C25.4 28.6 24.5 29 23.1 28L16.2 23C15.3 22.4 15.3 21.9 16.2 21L24 13.9Q24.4 13.3 23.6 13.7L13.8 20.3Q12.9 21 11.5 20.6L8.2 19.6Q6.4 19 8.1 18.2Z'))
 c.restore()
 c.font='bold 24px Text, sans-serif'
 c.fillStyle='white';c.fillText('raketka50_bot',330,40,170)
 const data=c.getImageData(0,0,540,64).data,rgb=new Uint8Array(540*64*3)
 for(let i=0,j=0;i<data.length;i+=4){rgb[j++]=data[i];rgb[j++]=data[i+1];rgb[j++]=data[i+2]}
 let bytes=''
 for(let i=0;i<rgb.length;i+=8192)bytes+=String.fromCharCode(...rgb.subarray(i,i+8192))
 return {header:btoa(bytes),lower}
}
