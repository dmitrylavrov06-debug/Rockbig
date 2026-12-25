'use strict'
const $=s=>document.querySelector(s), el=id=>document.getElementById(id)
const field=id=>el(id).value, checked=id=>el(id).checked
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
let state,selected,timer,prepared,loading=false,version=0
const dialog=el('preview')
function toast(msg){
 const box=el('toast');(dialog.open?dialog:$('main')).append(box)
 box.hidden=false;box.textContent=msg;clearTimeout(timer);timer=setTimeout(()=>box.hidden=true,5500)
}
function guard(fn){return async e=>{try{await fn(e)}catch(error){toast(error.message||'Ошибка сети')}}}
async function request(path,data){
 const r=await fetch('/api/pilot/'+path,data===undefined?{}:{method:'POST',headers:{'Content-Type':data instanceof Blob?'application/octet-stream':'application/json'},body:data instanceof Blob?data:JSON.stringify(data)})
 if(r.status===401||r.status===403)throw Error('Войди заново как администратор.')
 const b=await r.json()
 if(!r.ok)throw Error(b.error||'Проверь соединение с сервером.')
 return b
}
const btn=(label,act,id)=>'<button data-action="'+act+'" data-id="'+id+'" class="'+(['delete','remove'].includes(act)?'danger':'')+'">'+label+'</button>'
const dates=t=>new Date(t).toLocaleString('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
function page(name){
 for(const b of document.querySelectorAll('nav button')){
  const open=b.dataset.page===name
  b.classList.toggle('current',open);el(b.dataset.page).hidden=!open
 }
}
function consentForm(p,brand){
 return '<p>Канал · '+esc(state.channel.name)+'</p><label>Видимость<select id="'+p+'privacy"><option value="private">Только я</option><option value="unlisted">По ссылке</option><option value="public">Все</option></select></label>'+
 '<label>Аудитория<select required id="'+p+'kids"><option value="">Выбери аудиторию</option><option value="no">Не для детей</option><option value="yes">Для детей</option></select></label>'+
 '<label class="check"><input type="checkbox" id="'+p+'paid" '+(brand?'checked disabled':'')+'>Есть платная реклама</label>'+
 '<label class="check"><input type="checkbox" required id="'+p+'confirm"><span>Подтверждаю загрузку '+(p==='batch'?'всех клипов этого исходника':'этого клипа')+' на выбранный канал и соблюдение <a target="_blank" rel="noopener" href="https://www.youtube.com/t/terms">условий YouTube</a> и <a target="_blank" rel="noopener" href="https://www.youtube.com/howyoutubeworks/policies/community-guidelines/">правил сообщества</a>. Права других лиц и конфиденциальность соблюдены.</span></label>'
}
const consent=p=>({channel:state.channel.id,confirm:checked(p+'confirm'),privacy:field(p+'privacy'),kids:field(p+'kids')==='yes',paid:checked(p+'paid')})
function fill(id,html){const node=el(id);if(node.innerHTML!==html)node.innerHTML=html}
async function refresh(){
 const v=++version
 const s=await request('state')
 if(v!==version)return
 if(!state){
  for(const k of ['query','limit','seconds'])el(k).value=s.settings[k]
  for(const k of ['watch','subs','brand'])el(k).checked=s.settings[k]
  el('searchOn').checked=s.settings.search
 }
 if(state?.channel?.id!==s.channel?.id){el('auto').checked=false;el('autoFields').replaceChildren();dialog.close()}
 state=s
 const a=s.settings
 el('reason').textContent=(s.reason||'Ожидание')+(!a.on&&s.active?' · затем пауза':'')
 el('reason').classList.toggle('off',!s.worker||!a.on)
 el('today').textContent=s.count+' / '+a.limit
 el('space').textContent=(s.free/1024).toFixed(1)+' ГБ'
 el('ram').textContent=s.ram+' МБ'
 el('toggle').textContent=a.on?'Пауза':'Продолжить';el('toggle').disabled=false
 el('format').textContent=['720 × 1280',a.seconds+' сек','30 FPS',a.subs?'субтитры':'',a.brand?'с рекламой':''].filter(Boolean).join(' · ')
 el('total').textContent='В очереди '+s.sources.filter(x=>x.status==='queued').length
 const rows=s.sources.map(x=>{
  const active=x.id===s.active
  const phase=active?s.reason:({done:'Готово',queued:'В очереди',upload:'Загружено '+Math.floor(100*x.received/x.size)+'%',error:x.error})[x.status]
  return '<article><b>'+esc(x.title)+'</b><p>'+esc(phase)+(x.total?' · '+x.index+' из '+x.total:'')+(x.auto?' · автоотправка':'')+'</p><div class="actions">'+
    (x.auto?btn('Отключить отправку','stopauto',x.id):'')+
    (x.status==='error'&&!x.error.includes('уже был')?btn('Повторить','retry',x.id):'')+
    (!active&&x.status!=='done'?btn('Убрать','remove',x.id):'')+'</div></article>'
 }).join('')
 fill('sources',rows||'<article><p>Здесь появится ход обработки. Загрузка с телефона требует открытой вкладки до 100%.</p></article>')
 const clips=s.clips.map(x=>{
  const status=({ready:'Готов',scheduled:'YouTube · '+dates(x.at),sending:'Отправляется',sent:'Передан на YouTube',check:'Проверь YouTube Studio до повтора, загрузка могла пройти.'})[x.status]
  return '<article><b>'+esc(x.title)+'</b><p>'+x.duration+' сек · с '+Math.floor(x.start/60)+':'+String(x.start%60).padStart(2,'0')+(x.captions?' · субтитры':'')+(x.brand?' · реклама':'')+(x.masks?' · размытых областей '+x.masks:'')+'</p><p>'+status+'</p><div class="actions">'+btn('▶ Смотреть','preview',x.id)+
   (x.status==='sent'?'<a class="btn" target="_blank" rel="noopener" href="https://youtu.be/'+x.video+'">YouTube</a>':'')+
   (['scheduled','check'].includes(x.status)?btn(x.status==='check'?'Вернуть в готовые':'Отменить','cancel',x.id):'')+
   (!['scheduled','sending'].includes(x.status)?btn('Удалить','delete',x.id):'')+'</div></article>'
 }).join('')
 fill('clips',clips||'<article><h2>Пока нет клипов</h2><p>После монтажа здесь можно будет посмотреть, скачать и отправить видео.</p></article>')
 el('autoRow').hidden=!s.channel
 el('channel').textContent=s.channel?.name||(s.connected?'Проверь канал перед отправкой.':'Для загрузки подключи Google через connect.py на сервере.')
 el('verify').disabled=!s.connected
 el('searchInfo').textContent=!s.searchable?'Для поиска подключи Google или добавь YOUTUBE_API_KEY в server.env и перезапусти кабинет.':s.searching?'Ищу видео…':s.searchError||''
 el('find').disabled=!s.searchable||s.searching
 fill('found',s.found.map(x=>'<article><b>'+esc(x.title)+'</b><p>'+esc(x.channel)+' · '+dates(x.date)+'</p><div class="actions"><a class="btn" target="_blank" rel="noopener" href="https://www.youtube.com/watch?v='+x.id+'">На YouTube ↗</a>'+btn('Добавить исходник','use',x.id)+'</div></article>').join(''))
}
const mobileBox=document.createElement('div')
el('shareInfo').after(mobileBox)
let transfer=null,objectUrl=''
function clearClip(){
 R50Transfer.controls(mobileBox,null)
 transfer?.abort();transfer=null
 if(objectUrl)URL.revokeObjectURL(objectUrl)
 objectUrl='';prepared=null
}
async function preloadClip(){
 const clip=selected,btn=el('share')
 clearClip()
 const ctrl=new AbortController()
 transfer=ctrl
 btn.disabled=true;btn.textContent='Подготовка MP4 · 0%'
 try{
  const f=await R50Transfer.load('/api/pilot/download/'+clip.id,'CS2-'+clip.id.slice(0,8)+'.mp4',ctrl.signal,
    n=>{if(!ctrl.signal.aborted)btn.textContent='Подготовка MP4 · '+n+'%'})
  if(ctrl.signal.aborted||selected!==clip)return
  R50Transfer.controls(mobileBox,f)
  prepared=f;objectUrl=URL.createObjectURL(f)
  el('download').href=objectUrl
  el('download').download=f.name
  if($('video').paused)$('video').src=objectUrl
  btn.textContent='Поделиться MP4'
  if(!R50Transfer.can(f)){btn.hidden=true;el('shareInfo').textContent=R50Transfer.explain(Error('unsupported'))}
 }catch(error){
  if(ctrl.signal.aborted)return
  btn.textContent='Повторить подготовку'
  el('shareInfo').textContent=R50Transfer.explain(error)
 }finally{if(!ctrl.signal.aborted)btn.disabled=false}
}
function preview(x){
 clearClip()
 selected=x;prepared=null
 $('video').src='/api/pilot/file/'+x.id
 el('download').href='/api/pilot/download/'+x.id
 el('share').hidden=!navigator.canShare||!navigator.share
 el('share').textContent='Подготовить для TikTok'
 el('shareInfo').textContent='Подпись скопируй отдельно. Если приложение не появится в меню, скачай MP4 и открой его в TikTok.'
 el('post').hidden=!state.channel||x.status!=='ready'
 el('postHint').textContent=!state.channel?'Для отправки на YouTube подключи канал в настройках.':''
 el('postFields').innerHTML=state.channel?consentForm('one',x.brand):''
 el('title').value=x.title;el('description').value=x.description;el('at').value=''
 dialog.showModal()
 if(!el("share").hidden)preloadClip()
}
el('close').onclick=()=>dialog.close()
dialog.onclose=()=>{clearClip();$('video').removeAttribute('src');$('video').load();prepared=null;selected=null}
el('share').onclick=guard(async()=>{
 if(!prepared)return preloadClip()
 try{await R50Transfer.send(prepared)}catch(e){el('shareInfo').textContent=R50Transfer.explain(e,false,true)}
})
el('copy').onclick=guard(async()=>{await navigator.clipboard.writeText(field('title')+'\n'+field('description'));toast('Подпись скопирована')})
el('post').onsubmit=guard(async e=>{
 e.preventDefault()
 await request('schedule/'+selected.id,{...consent('one'),title:field('title'),description:field('description'),at:field('at')?Date.parse(field('at')):Date.now()})
 dialog.close();await refresh();toast('Добавлено в очередь YouTube')
})
document.addEventListener('click',guard(async e=>{
 const b=e.target.closest('button[data-action],button[data-page]')
 if(!b)return
 const {action,id}=b.dataset
 if(b.dataset.page)return page(b.dataset.page)
 if(action==='use'){el('name').value=state.found.find(x=>x.id===id).title.slice(0,64);page('queue');el('file').click();return}
 if(action==='preview')return preview(state.clips.find(x=>x.id===id))
 if(['delete','remove'].includes(action)&&!confirm('Удалить файл с сервера? Уже опубликованные ролики сохранятся.'))return
 await request(action+'/'+id,{});await refresh()
}))
el('file').onchange=()=>{
 const f=el('file').files[0]
 if(!f)return
 el('fileName').textContent=f.name
 if(!field('name'))el('name').value=f.name.replace(/\.mp4$/i,'').slice(0,64)
}
el('auto').onchange=()=>{
 el('autoFields').hidden=!checked('auto')
 el('autoFields').innerHTML=checked('auto')?consentForm('batch',state.settings.brand):''
}
el('add').onsubmit=guard(async e=>{
 e.preventDefault()
 if(loading)return
 const f=el('file').files[0],progress=$('progress')
 if(!f||!state)return
 loading=true;el('submit').disabled=true;progress.hidden=false;progress.value=0
 try{
  const {id}=await request('add',{name:field('name'),mask:r50Mask(),rights:checked('rights'),size:f.size,auto:checked('auto')?consent('batch'):null})
  for(let n=0;n<f.size;){
   const {received}=await request('chunk/'+id+'/'+n,f.slice(n,n+768*1024))
   n=received;progress.value=100*n/f.size
  }
  el('add').reset();el('auto').onchange();el('fileName').textContent='＋ Выбрать MP4'
  await refresh();toast('Запись загружена')
 }finally{loading=false;el('submit').disabled=false;progress.hidden=true}
})
el('toggle').onclick=guard(async()=>{await request('toggle',{});await refresh()})
el('verify').onclick=guard(async()=>{await request('channel',{});await refresh();toast('Канал подключён')})
el('prefs').onsubmit=guard(async e=>{
 e.preventDefault()
 await request('settings',{...state.settings,seconds:+field('seconds'),limit:+field('limit'),watch:checked('watch'),brand:checked('brand'),subs:checked('subs')})
 el('auto').checked=false;el('auto').onchange();await refresh();toast('Сохранено')
})
el('find').onclick=guard(async()=>{
 await request('settings',{...state.settings,query:field('query'),search:checked('searchOn')})
 el('find').disabled=true
 try{await request('search',{})}finally{await refresh()}
})
guard(refresh)()
setInterval(()=>{if(!document.hidden)guard(refresh)()},6000)
