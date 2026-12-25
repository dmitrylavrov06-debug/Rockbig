;(()=>{
 class MaskBox extends HTMLElement{
  connectedCallback(){
   if(this.shadowRoot)return
   const root=this.attachShadow({mode:'open'})
   const en=this.hasAttribute('english')
   const t=(a,b)=>en?b:a
   root.innerHTML='<style>:host([hidden]){display:none}:host{display:block;width:100%;box-sizing:border-box;margin:10px 0;color:#eee;font-size:14px}details{border:1px solid #38383f;border-radius:12px;background:#18181d;padding:12px}summary{cursor:pointer;font-weight:700}small{display:block;color:#c7c7ce;line-height:1.5;margin:8px 0}select,input{font:inherit;font-size:16px;background:#101014;color:#fff;border:1px solid #48484f;border-radius:8px;padding:9px;width:100%;box-sizing:border-box;margin:5px 0}label{min-width:0;font-size:13px}.fields{display:grid;grid-template-columns:1fr 1fr;gap:6px 12px}.map{touch-action:none;position:relative;aspect-ratio:16/9;border-radius:8px;overflow:hidden;margin:10px auto;background:linear-gradient(#3a3a4480 1px,transparent 1px),linear-gradient(90deg,#3a3a4480 1px,transparent 1px),#101014;background-size:10% 10%;cursor:crosshair}.region{position:absolute;background:#ff392666;box-shadow:inset 0 0 0 2px #ff705d;pointer-events:none}.map video{width:100%;height:100%;object-fit:fill;pointer-events:none}input[type=range]{accent-color:#ff4933;padding:0}input[type=file]{font-size:12px}</style><details><summary>'+t('Чужой баннер','Existing banner')+' · <span></span></summary><select aria-label="'+t('Режим','Mode')+'"><option value="auto">'+t('Автопоиск','Auto')+'</option><option value="manual">'+t('Указать область','Choose area')+'</option><option value="off">'+t('Оставить как есть','Keep original')+'</option></select><small>'+t('Размываем только плашку. Проверь результат, чтобы не скрыть элементы игры.','Blur the banner only. Check the HUD after rendering.')+'</small><div class="manual" hidden><small>'+t('Проведи пальцем по прямоугольнику на схеме или выбери видео для разметки. Оно останется на телефоне.','Drag over the region or choose a local preview. The preview stays on this device.')+'</small><input type="file" accept="video/*"><div class="map"><video muted playsinline preload="metadata"></video><div class="region"></div></div><input type="range" min="0" max="1" step="0.1" value="0" hidden><div class="fields"></div><small>'+t('Секунды от начала исходника. Конец 0 — до конца записи.','Seconds from the source start. Use 0 for the end of the video.')+'</small></div></details>'
   const get=q=>root.querySelector(q),box=get('.map'),region=get('.region'),movie=get('video'),range=get('[type=range]')
   const fields={}
   for(const [key,name,n] of [['x',t('Слева, %','Left, %'),25],['y',t('Сверху, %','Top, %'),72],['w',t('Ширина, %','Width, %'),50],['h',t('Высота, %','Height, %'),18],['from',t('Начало, с','Start, s'),0],['to',t('Конец, с','End, s'),0]]){
    const label=document.createElement('label');label.textContent=name
    const inp=document.createElement('input')
    inp.type='number';inp.step='0.1';inp.min=0;inp.max=key.length===1?100:7200;inp.value=n
    label.append(inp);get('.fields').append(label);fields[key]=inp
   }
   const mode=get('select')
   this.config=()=>{
    const data={mode:mode.value}
    for(const k in fields)data[k]=Math.max(0,Math.min(+fields[k].max,+fields[k].value||0))
    data.x=Math.min(98,data.x);data.y=Math.min(98,data.y)
    data.w=Math.min(100-data.x,Math.max(2,data.w));data.h=Math.min(100-data.y,Math.max(2,data.h))
    return data
   }
   const draw=()=>{
    const r=this.config()
    get('span').textContent=mode.selectedOptions[0].textContent
    get('.manual').hidden=r.mode!=='manual'
    Object.assign(region.style,{left:r.x+'%',top:r.y+'%',width:r.w+'%',height:r.h+'%'})
   }
   mode.onchange=draw;for(const k in fields)fields[k].oninput=draw
   let anchor
   function point(e){
    const rect=box.getBoundingClientRect()
    return [100*(e.clientX-rect.left)/rect.width,100*(e.clientY-rect.top)/rect.height].map(n=>Math.min(100,Math.max(0,n)))
   }
   box.onpointerdown=e=>{anchor=point(e);box.setPointerCapture(e.pointerId)}
   box.onpointermove=e=>{
    if(!anchor)return
    const [x,y]=point(e),[a,b]=anchor
    for(const [k,v] of Object.entries({x:Math.min(x,a),y:Math.min(y,b),w:Math.abs(x-a),h:Math.abs(y-b)}))fields[k].value=v.toFixed(1)
    draw()
   }
   box.onlostpointercapture=()=>anchor=null
   get('[type=file]').onchange=e=>{
    const f=e.target.files[0];if(!f)return
    if(this.url)URL.revokeObjectURL(this.url)
    movie.src=this.url=URL.createObjectURL(f)
   }
   movie.onloadedmetadata=()=>{box.style.aspectRatio=movie.videoWidth+'/'+movie.videoHeight;range.max=movie.duration;range.hidden=false;movie.currentTime=.01}
   range.oninput=()=>movie.currentTime=+range.value
   draw()
   const saved=document.createElement('details')
   saved.style.marginTop='8px'
   saved.innerHTML='<summary>'+t('Поделиться готовым MP4','Share a saved MP4')+'</summary><small>'+t('Выбери уже смонтированный файл. Повторная загрузка на сервер не нужна.','Select an exported video. It stays on this device.')+'</small><input type="file" accept="video/mp4,.mp4"><button type="button" disabled style="background:#ec3927;border:none;color:white;border-radius:10px;padding:12px;font:inherit;width:100%">'+t('Поделиться','Share')+'</button><small role="status"></small>'
   root.append(saved)
   const send=saved.querySelector('button'),picker=saved.querySelector('input'),notice=saved.querySelector('[role=status]')
   const options=document.createElement('div')
   saved.append(options)
   this.disposeShare=()=>R50Transfer.controls(options,null)
   let file
   picker.onchange=async()=>{
    const f=picker.files[0];this.disposeShare();file=null;send.disabled=true;notice.textContent=''
    if(!f)return
    try{
     if(await f.slice(4,8).text()!=='ftyp')throw Error('invalid')
     if(f!==picker.files[0])return
     file=f.type==='video/mp4'?f:new File([f],'export.mp4',{type:'video/mp4'})
     R50Transfer.controls(options,file,en)
     if(!R50Transfer.can(file))throw Error('unsupported')
     send.disabled=false
    }catch(e){notice.textContent=R50Transfer.explain(e,en)}
   }
   send.onclick=async()=>{
    if(!file)return
    try{const result=R50Transfer.send(file);send.disabled=true;await result;notice.textContent=''}
    catch(e){notice.textContent=R50Transfer.explain(e,en,true)}
    finally{send.disabled=false}
   }
  }
  disconnectedCallback(){this.disposeShare?.();if(this.url)URL.revokeObjectURL(this.url)}
 }
 if(!customElements.get('r50-mask'))customElements.define('r50-mask',MaskBox)
 globalThis.r50Mask=()=>document.querySelector('r50-mask')?.config?.()||{mode:'auto'}
})()
