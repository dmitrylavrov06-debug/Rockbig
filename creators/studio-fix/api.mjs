import * as fs from 'node:fs'
import {resolve,join} from 'node:path'
import {randomUUID} from 'node:crypto'
import * as yt from './youtube.mjs'

const dir=resolve(process.env.DATA||'data','pilot')
const file=name=>join(dir,name), mp4=id=>file(id+'.mp4')
const MB=1048576, hour=3600000, maxSize=2*1024*MB
const now=Date.now
const read=name=>JSON.parse(fs.readFileSync(file(name)))
const write=(name,data)=>{
 fs.writeFileSync(file(name+'.new'),JSON.stringify(data),{mode:0o600})
 fs.renameSync(file(name+'.new'),file(name))
}
const remove=name=>fs.rmSync(file(name),{force:true})
const age=name=>now()-(fs.statSync(file(name),{throwIfNoEntry:false})?.mtimeMs||0)
const free=()=>{const d=fs.statfsSync(dir);return Math.floor(d.bavail*d.bsize/MB)}
const ram=()=>Math.floor(Number(fs.readFileSync('/proc/meminfo','utf8').match(/MemAvailable:\s+(\d+)/)[1])/1024)
const day=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Kyiv'}).format(new Date())
const text=(s,n)=>String(s||'').replace(/[\x00-\x1f<>]/g,' ').trim().slice(0,n)
const titleOf=name=>text(name.replace(/\.mp4$/i,'').replace(/[_-]+/g,' '),64)||'CS2'
const defaults={on:true,limit:10,seconds:30,subs:false,brand:false,watch:false,
 search:false,query:'CS2 clutch|CS2 highlights|CS GO моменты'}
const uploading=new Set()
let st,reason='',net=false,searching=false,busy=()=>false
const save=()=>write('queue.json',st)
const channelOK=()=>yt.connected()&&st.channel?.id
function newSource(name,size,status,auto=null){
 const s={id:randomUUID(),title:titleOf(name),size,received:0,time:now(),status,
   seconds:st.settings.seconds,subs:st.settings.subs,brand:st.settings.brand,index:0,auto}
 st.sources.unshift(s)
 return s
}
export function working(){return fs.existsSync(file('request.json'))}
function clearTask(){
 remove('request.json');remove('started');remove('status.json');remove('result.json')
}
function finish(){
 if(!fs.existsSync(file('result.json')))return
 if(!working()){clearTask();return}
 const task=read('request.json'),result=read('result.json')
 if(task.token!==result.token)throw Error('result mismatch')
 const s=st.sources.find(x=>x.id===task.id)
 if(!s||s.last===task.token){save();clearTask();return}
 s.last=task.token
 if(result.error){s.status='error';s.error=result.error;s.duplicate=!!result.duplicate}
 else if(!task.plan){
  s.plan=result;s.status='queued'
  st.seen=[result.digest,...st.seen].slice(0,2000)
 }else{
  const start=s.plan.starts[s.index++]
  const clip={id:task.clip,source:s.id,title:text(s.title+' • '+(s.title.includes('CS2')?'Момент':'CS2')+' №'+s.index,92),
    start,duration:s.plan.length+(s.brand?4.4:0),masks:result.masks,time:now(),brand:s.brand,captions:result.captions,
    description:'#CS2 #CounterStrike #Shorts',status:'ready'}
  if(s.auto){
   Object.assign(clip,s.auto,{batch:true,status:'scheduled',at:Math.max(now(),st.nextSlot||0)})
   st.nextSlot=clip.at+hour
  }
  st.clips.unshift(clip)
  st.count++
  if(s.index>=s.plan.starts.length){s.status='done';s.finished=now()}
  else s.status='queued'
 }
 save()
 clearTask()
 if(s.status==='done'||s.duplicate)remove(s.id+'.mp4')
}
function watch(){
 if(!st.settings.watch||st.sources.some(s=>s.status==='queued'))return
 for(const name of fs.readdirSync(file('inbox'))){
  if(!/\.mp4$/i.test(name))continue
  const p=file('inbox/'+name),stat=fs.lstatSync(p)
  if(!stat.isFile()||stat.nlink!==1||!stat.size||stat.size>maxSize||now()-stat.mtimeMs<30000)continue
  const s=newSource(name,stat.size,'queued')
  try{fs.renameSync(p,mp4(s.id))}catch{st.sources.shift();return}
  save();break
 }
}
async function discover(){
 if(searching||!yt.searchable())return
 searching=true;st.searched=now();save()
 try{
  const items=await yt.search(st.settings.query)
  st.found=items;st.searchError=''
 }catch{st.searchError='Поиск недоступен. Проверь ключ YouTube Data API и квоту.'}
 finally{searching=false;save()}
}
async function upload(){
 if(net)return
 const clip=st.clips.findLast(c=>c.status==='scheduled'&&c.at<=now()&&(!c.batch||!st.lastBatch||now()-st.lastBatch>=hour))
 if(!clip)return
 if(!channelOK()||clip.channel!==st.channel.id){clip.status='check';save();return}
 net=true
 clip.status='sending';if(clip.batch)st.lastBatch=now();save()
 try{
  clip.video=await yt.publish(mp4(clip.id),clip)
  clip.status='sent'
 }catch{clip.status='check'}
 finally{net=false;save()}
}
function tick(){
 try{
  if(st.day!==day()){st.day=day();st.count=0;save()}
  finish()
  if(working()){reason='Обработка';return}
  if(!st.settings.on){reason='Пауза';return}
  if(st.settings.search&&now()-(st.searched||0)>=1800000)discover().catch(()=>{})
  upload().catch(()=>{})
  if(net){reason='Отправка на YouTube';return}
  if(st.count>=st.settings.limit){reason='Дневной лимит';return}
  if(busy()){reason='Жду окончания ручного монтажа';return}
  if(age('heartbeat')>20000){reason='Проверь службу r50-autopilot';return}
  if(free()<3072){reason='Осталось меньше 3 ГБ';return}
  if(ram()<580){reason='Жду свободную память';return}
  watch()
  const s=st.sources.findLast(x=>x.status==='queued')
  if(!s){reason='Жду исходники';return}
  if(s.subs&&ram()<760){reason='Для субтитров нужно 760 МБ доступной памяти';return}
  const {id,index,seconds,subs,brand,plan}=s
  write('request.json',{id,mask:s.mask,index,seconds,subs,brand,plan,clip:randomUUID(),token:randomUUID(),seen:plan?[]:st.seen})
 }catch(e){reason='Проверь диск и журнал службы';console.error('Pilot',e.code||e.name)}
}
function cleanup(){
 const t=now()
 for(const s of st.sources){
  if(s.status==='upload'&&t-s.time>6*hour&&!uploading.has(s.id)){
   remove(s.id+'.part');s.status='removed'
  }
  if(s.status==='done'||s.duplicate)remove(s.id+'.mp4')
 }
 st.sources=st.sources.filter(s=>s.status!=='removed'&&(s.status!=='done'||t-s.finished<24*hour))
 st.found=st.found.filter(item=>t-Date.parse(item.date)<7*24*hour)
 save()
}
export function startPilot(isBusy){
 fs.mkdirSync(file('inbox'),{recursive:true,mode:0o700})
 busy=isBusy
 st=fs.existsSync(file('queue.json'))?read('queue.json'):{settings:defaults,sources:[],clips:[],seen:[],found:[],count:0}
 for(const c of st.clips)if(c.status==='sending')c.status='check'
 for(const s of st.sources)if(s.status==='upload'){
  if(fs.existsSync(mp4(s.id)))s.status='queued'
  else s.received=fs.statSync(file(s.id+'.part'),{throwIfNoEntry:false})?.size||0
 }
 cleanup();tick()
 setInterval(tick,3000).unref()
 setInterval(()=>{try{cleanup()}catch{}},hour).unref()
}
async function chunk(req,s,offset,json){
 const len=Number(req.headers['content-length'])
 if(!s||s.status!=='upload'||uploading.has(s.id)||s.received!==offset)return json(409,{error:'Проверь очередь загрузки.'})
 if(!Number.isSafeInteger(len)||len<1||len>768*1024||len+offset>s.size)return json(413,{error:'Размер блока'})
 if(free()<3072)return json(507,{error:'Освободи место на диске.'})
 uploading.add(s.id)
 try{
  let n=0;const parts=[]
  for await(const part of req){n+=part.length;if(n>len)break;parts.push(part)}
  if(n!==len)return json(400,{error:'Ошибка сети'})
  const temp=file(s.id+'.part')
  fs.appendFileSync(temp,Buffer.concat(parts),{mode:0o600})
  s.received+=len
  if(s.received===s.size){
   fs.renameSync(temp,mp4(s.id));s.status='queued';save()
  }
  return json(200,{received:s.received})
 }finally{uploading.delete(s.id)}
}
function consent(v){
 if(v?.confirm!==true||!channelOK()||v.channel!==st.channel.id||!['private','unlisted','public'].includes(v.privacy)
   ||typeof v.kids!=='boolean'||typeof v.paid!=='boolean')return null
 return {channel:v.channel,privacy:v.privacy,kids:v.kids,paid:v.paid}
}
export async function pilot(p,req,res,v,json,sendFile){
 const post=req.method==='POST', ok=(o={ok:true})=>json(200,o),bad=(error='Проверь параметры')=>json(400,{error})
 if(!st)return json(503,{error:'Проверь службу и права на каталог pilot.'})
 if(!post&&p==='/autopilot'){
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'})
  return res.end(fs.readFileSync('autopilot/index.html'))
 }
 if(!post&&['/autopilot/app.js','/autopilot/style.css'].includes(p))return sendFile(p.slice(1))
 const [,action,id,offset]=p.match(/^\/api\/pilot\/([a-z]+)(?:\/([a-f0-9-]{36})(?:\/(\d+))?)?$/)||[]
 const s=st.sources.find(a=>a.id===id),c=st.clips.find(a=>a.id===id)
 if(!post&&action==='state'){
  const active=working()?read('request.json'):null
  const status=active&&fs.existsSync(file('status.json'))?read('status.json').step:reason
  return ok({settings:st.settings,sources:st.sources.map(({plan,auto,last,...a})=>({...a,total:plan?.starts.length,auto:!!auto})),
   clips:st.clips,found:st.found,count:st.count,active:active?.id,reason:status,
   channel:yt.connected()?st.channel:null,connected:yt.connected(),searchable:yt.searchable(),searching,
   searchError:st.searchError,ram:ram(),free:free(),worker:!!active||age('heartbeat')<20000})
 }
 if(!post&&c&&['file','download'].includes(action))return sendFile(mp4(id),action==='file'?'inline':'attachment','CS2-'+id.slice(0,8)+'.mp4')
 if(!post)return bad()
 if(action==='chunk')return chunk(req,s,Number(offset),json)
 if(action==='settings'){
  if(!Number.isInteger(v.limit)||v.limit<1||v.limit>10||![20,30,45,60].includes(v.seconds)||!text(v.query,100))return bad()
  st.settings={...st.settings,limit:v.limit,seconds:v.seconds,subs:!!v.subs,brand:!!v.brand,
    search:!!v.search,query:text(v.query,100),watch:!!v.watch}
 }else if(action==='toggle')st.settings.on=!st.settings.on
 else if(action==='search'){
  if(!yt.searchable())return bad('Подключи YouTube или укажи ключ API на сервере.')
  if(now()-(st.searched||0)<60000)return bad('Повтори через минуту.')
  await discover()
 }else if(action==='channel'){
  try{st.channel=await yt.channel()}catch{return bad('Проверь OAuth YouTube на сервере.')}
 }else if(action==='add'){
  if(v.rights!==true||!Number.isSafeInteger(v.size)||v.size<100||v.size>maxSize||!text(v.name,100))return bad('Нужен MP4 до 2 ГБ и подтверждение прав.')
  if(st.sources.filter(a=>a.status==='upload').length>=3||free()<3072+(v.size+st.sources.filter(a=>a.status==='upload').reduce((sum,a)=>sum+a.size-a.received,0))/MB)return bad('Проверь свободное место и активные загрузки.')
  const auto=v.auto?consent(v.auto):null
  if(v.auto&&(!auto||(st.settings.brand&&!auto.paid)))return bad('Проверь настройки YouTube и маркировку рекламы.')
  const mask=r50Region(v.mask)
  const source=newSource(text(v.name,100),v.size,'upload',auto)
  source.mask=mask
  save();return ok({id:source.id})
 }else if(s&&['remove','retry','stopauto'].includes(action)){
  if(uploading.has(id)||(working()&&read('request.json').id===id&&action!=='stopauto'))return bad('Дождись окончания обработки.')
  if(action==='retry'&&s.status==='error'&&!s.duplicate){s.status='queued';s.error=''}
  else if(action==='stopauto'){s.auto=null;for(const item of st.clips)if(item.source===id&&item.batch&&item.status==='scheduled')item.status='ready'}
  else if(action==='remove'){st.sources=st.sources.filter(a=>a!==s);save();remove(id+'.part');remove(id+'.mp4')}
  else return bad()
 }else if(c&&c.status!=='sending'){
  if(action==='delete'&&c.status!=='scheduled'){st.clips=st.clips.filter(x=>x!==c);save();remove(id+'.mp4')}
  else if(action==='cancel'&&['scheduled','check'].includes(c.status))c.status='ready'
  else if(action==='schedule'&&c.status==='ready'){
   const choice=consent(v)
   if(!choice||!text(v.title,100)||!Number.isSafeInteger(v.at)||v.at<now()-120000||(c.brand&&!choice.paid))return bad('Проверь канал, дату и настройки публикации.')
   Object.assign(c,choice,{title:text(v.title,100),description:text(v.description,2000),status:'scheduled',batch:false,at:v.at})
  }else return bad()
 }else return bad()
 save();return ok()
}
