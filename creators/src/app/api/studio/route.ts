import {env} from '../../../runtime'
import {pinHash,connections,oauthStart,sync} from './social'
import {countries,programStatus} from '../../countries'
import {currentUser} from '../../../runtime'
import {authors,clips,payouts,profiles,security,history,messages,regions,counters,tokens} from '../../../db/schema'
import {getDb} from '../../../runtime'
import {validTron} from './validation'
import {sql} from 'drizzle-orm'
import {block,rate} from '../../rate'
import {desc,eq,and,gt,lt,or} from 'drizzle-orm'
import {z} from 'zod'

export const dynamic='force-dynamic'
const reply=(data:unknown,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store'}})
const fail=(error:string,code=400)=>reply({error},code)
const identity=currentUser
function normalize(value:string,clip=false){
 try{
 const u=new URL(value.trim())
 if(u.protocol!=='https:'||u.username||u.password||u.port)return ''
 const domain=u.hostname.replace(/^(www|m)\./,'')
 const path=u.pathname.replace(/\/+$/,'')
 if(domain==='instagram.com'){
  if(clip){
   const reel=path.match(/^\/(?:(?!share\/)[a-z0-9._]{1,30}\/)?reels?\/([a-z0-9_-]{5,32})$/i)
   return reel?'https://www.instagram.com/reel/'+reel[1]:''
  }
  const name=path.slice(1).toLowerCase()
  if(!/^(?!\.)(?!.*\.\.)[a-z0-9._]{1,30}(?<!\.)$/.test(name)||/^(?:p|reels?|stories|explore|accounts|direct|share|tv|about|developer|legal|web|api|challenge|oauth|help|directory|tags)$/.test(name))return ''
  return 'https://www.instagram.com/'+name
 }
 if(domain==='youtube.com'||domain==='youtu.be'){
  const id=domain==='youtu.be'?path.slice(1):path==='/watch'?u.searchParams.get('v'):path.match(/^\/shorts\/([\w-]+)$/)?.[1]
  if(clip&&id&&/^[\w-]{11}$/.test(id))return 'https://www.youtube.com/shorts/'+id
  if(!clip&&/^\/(?:@|channel\/|c\/|user\/)[^/]+/.test(path)&&domain==='youtube.com')return 'https://www.youtube.com'+path
 }
 if(domain==='tiktok.com'&&/^\/@[a-z\d._]+$/i.test(path)&&!clip)return 'https://www.tiktok.com'+path
 if(domain==='tiktok.com'&&/^\/@[a-z\d._]+\/video\/\d+$/i.test(path)&&clip)return 'https://www.tiktok.com'+path

 }catch{}
 return ''
}
const views=z.number().int().min(0).max(10000000000)
const url=z.string().max(512)
const pin=z.string().regex(/^\d{6}$/)
const country=z.string().refine(c=>countries.includes(c))
const account={username:z.string().trim().regex(/^@?[A-Za-z][A-Za-z\d_]{4,31}$/),channel:url,extra:url.default(''),third:url.default(''),nickname:z.string().trim().max(32).default(''),avatar:z.string().regex(/^[0-5]$/).default('0'),country,consent:z.literal(true)}
const schema=z.discriminatedUnion('action',[
 z.object({action:z.literal('apply'),...account}),
 z.object({action:z.literal('profile'),...account}),
 z.object({action:z.literal('wallet'),pin,next:pin.optional(),wallet:z.string().trim().max(50)}),
 z.object({action:z.literal('message'),thread:z.string().uuid().optional(),body:z.string().trim().min(1).max(1600),staff:z.boolean().default(false)}),
 z.object({action:z.literal('close'),thread:z.string().uuid()}),
 z.object({action:z.literal('seen')}),
 z.object({action:z.literal('region'),country,status:z.enum(['allowed','blocked','unknown'])}),
 z.object({action:z.literal('sync')}),
 z.object({action:z.literal('connect')}),
 z.object({action:z.literal('disconnect')}),
 z.object({action:z.literal('refresh'),id:z.string().uuid(),claimed:views}),
 z.object({action:z.literal('recount'),id:z.string().uuid(),verified:views}),
 z.object({action:z.literal('submit'),url,claimed:views}),
 z.object({action:z.literal('withdraw'),pin,id:z.string().uuid(),wallet:z.string().trim().max(50),amount:z.number().int().positive().max(10000000)}),
 z.object({action:z.literal('paid'),id:z.string().uuid(),tx:z.string().trim().regex(/^[a-fA-F0-9]{64}$/)}),
 z.object({action:z.literal('reject'),id:z.string().uuid()})
])
async function list(who:{id:string,owner:boolean},extra:Record<string,unknown>={}){
 const db=getDb()
 const people=await db.select({id:authors.id,username:authors.username,channel:authors.channel,status:authors.status,created:authors.created,extra:profiles.extra,third:profiles.third}).from(authors).leftJoin(profiles,eq(authors.id,profiles.id)).where(who.owner?undefined:eq(authors.id,who.id)).orderBy(desc(authors.created))
 const videos=await db.select().from(clips).where(who.owner?undefined:eq(clips.author,who.id)).orderBy(desc(clips.created))
 const transfers=await db.select().from(payouts).where(who.owner?undefined:eq(payouts.author,who.id)).orderBy(desc(payouts.created))
 const [settings,safe,events,threads,rules,link,counts]=await Promise.all([
 db.select().from(profiles).where(eq(profiles.id,who.id)).get(),
 db.select({wallet:security.wallet}).from(security).where(eq(security.id,who.id)).get(),
 db.select().from(history).where(eq(history.author,who.id)).orderBy(desc(history.created)),
 db.select().from(messages).where(who.owner?undefined:eq(messages.author,who.id)).orderBy(messages.created),
 db.select().from(regions),
 db.select({linked:sql<number>`cipher is not null`}).from(tokens).where(eq(tokens.id,who.id)).get(),
 db.select({clip:counters.clip,count:counters.count,updated:counters.updated}).from(counters).innerJoin(clips,eq(clips.id,counters.clip)).where(and(who.owner?undefined:eq(clips.author,who.id),gt(counters.updated,Date.now()-29*86400000)))])
 return reply({...extra,settings,saved:safe?.wallet,events,threads,rules,api:{...connections(),linked:!!link?.linked},counts,transfers,owner:who.owner,me:people.find(a=>a.id===who.id)||null,people,videos})
}
export async function GET(){
 const who=await identity()
 if(!who)return reply({login:true},401)
 return list(who)
}
export async function POST(req:Request){
 const who=await identity()
 if(!who)return reply({login:true},401)
 if(!req.headers.get('content-type')?.startsWith('application/json')||req.headers.get('sec-fetch-site')==='cross-site')return fail('Запрос отклонён',403)
 const parsed=schema.safeParse(await req.json().catch(()=>null))
 if(!parsed.success)return fail('Проверьте введённые данные и повторите попытку.')
 const data=parsed.data,db=getDb()
 const id=who.id,now=Date.now()
 const me=await db.select().from(authors).where(eq(authors.id,id)).get()
 if(data.action==='region'){
  if(!who.owner)return fail('forbidden',403)
  await db.insert(regions).values({country:data.country,status:data.status}).onConflictDoUpdate({target:regions.country,set:{status:data.status}})
 }else if(data.action==='apply'||data.action==='profile'){
  if(data.action==='profile'&&!me)return fail('register')
  if(data.action==='apply'&&me?.status==='approved')return fail('exists')
  const rule=await db.select().from(regions).where(eq(regions.country,data.country)).get()
  if(programStatus(data.country,rule?[rule]:[])!=='allowed')return fail('blocked')
  const channel=normalize(data.channel),extra=data.extra?normalize(data.extra):''
  const third=data.third?normalize(data.third):''
  if(!channel||(data.extra&&(!extra||extra===channel))||(data.third&&(!third||third===channel||third===extra)))return fail('channel')
  const username='@'+data.username.replace(/^@/,'')
  const fields={nickname:data.nickname||username.slice(1),avatar:data.avatar,country:data.country,extra,third}
  await db.batch([db.insert(authors).values({id,username,channel,created:now,status:'approved'}).onConflictDoUpdate({target:authors.id,set:{username,channel,status:'approved'}}),db.insert(profiles).values({id,...fields}).onConflictDoUpdate({target:profiles.id,set:fields})])
 }else if(data.action==='seen'){
  await db.update(profiles).set({seen:now}).where(eq(profiles.id,id))
 }else if(data.action==='message'||data.action==='close'){
  const row=data.thread?await db.select().from(messages).where(eq(messages.id,data.thread)).get():null
  if(data.thread&&(!row||row.closed||(!who.owner&&row.author!==id)))return fail('forbidden',403)
  if(data.action==='close')await db.update(messages).set({closed:1}).where(eq(messages.id,data.thread))
  else{
   if(!me&&!who.owner)return fail('register')
   if(data.staff&&(!who.owner||!row))return fail('forbidden',403)
   const mid=crypto.randomUUID()
   await db.insert(messages).values({id:mid,author:row?.author||id,thread:row?.thread||mid,created:now,owner:data.staff?1:0,body:data.body})
  }
 }else if(data.action==='sync'||data.action==='connect'||data.action==='disconnect'){
  if(!me)return fail('register')
  if(data.action==='connect')return reply({redirect:await oauthStart(id,new URL(req.url).origin)})
  if(data.action==='disconnect'){
   await db.delete(tokens).where(eq(tokens.id,id))
   await db.run(sql`DELETE FROM counters WHERE clip IN (SELECT id FROM clips WHERE author=${id} AND url LIKE 'https://www.tiktok.com/%')`)
  }else return list(who,{sync:await sync(id)})
 }else if(data.action==='wallet'||data.action==='withdraw'){
 if(!me)return fail('register',403)
 const auth=await db.select().from(security).where(eq(security.id,id)).get()
 if(auth){
  if(auth.until>now)return fail('locked',429)
  const hash=await pinHash(data.pin,auth.salt,id)
  let mismatch=0
  for(let i=0;i<hash.length;i++)mismatch|=hash.charCodeAt(i)^auth.hash.charCodeAt(i)
  if(mismatch){
   await db.run(sql`UPDATE security SET until=CASE WHEN attempts>=4 THEN ${now+900000} ELSE until END, attempts=(attempts+1)%5 WHERE id=${id}`)
   return fail('pin',403)
  }
  await db.update(security).set({attempts:0,until:0}).where(eq(security.id,id))
 }else if(data.action==='withdraw')return fail('setup')
 if(data.action==='wallet'){
  if(!await validTron(data.wallet))return fail('wallet')
  const salt=crypto.randomUUID(),hash=await pinHash(data.next||data.pin,salt,id)
  if(auth)await db.update(security).set({salt,hash,wallet:data.wallet}).where(and(eq(security.id,id),eq(security.hash,auth.hash)))
  else await db.insert(security).values({id,wallet:data.wallet,salt,hash}).onConflictDoNothing()
  return list(who)
 }
 if(!auth||auth.wallet!==data.wallet)return fail('wallet')

 if(!await validTron(data.wallet))return fail('Проверьте адрес кошелька TRON (TRC-20).')
 // Check funds and reserve in a single write so concurrent requests cannot overdraw.
 const cents=data.amount*100
 const row=await db.get(sql`INSERT INTO payouts (id,author,wallet,blocks,cents,created,state)
 SELECT ${data.id},${who.id},${data.wallet},0,${cents},${Date.now()},'pending'
 WHERE EXISTS (SELECT 1 FROM authors WHERE id=${who.id} AND status='approved')
 AND EXISTS (SELECT 1 FROM security WHERE id=${id} AND wallet=${data.wallet} AND hash=${auth.hash})
 AND (SELECT CAST(COALESCE(SUM(verified),0)/${block} AS INTEGER)*${rate*100} FROM clips WHERE author=${who.id} AND status='approved')
 - (SELECT COALESCE(SUM(cents),0) FROM payouts WHERE author=${who.id} AND state IN ('pending','paid')) >= ${cents}
 ON CONFLICT DO NOTHING RETURNING id`)
 if(!row)return fail('Недостаточно средств или заявка уже создана. Обновите баланс.',409)
 }else if(data.action==='refresh'){
 const update=await db.update(clips).set({claimed:data.claimed}).where(and(eq(clips.author,who.id),eq(clips.id,data.id),eq(clips.status,'approved'),lt(clips.claimed,data.claimed),lt(clips.verified,data.claimed))).returning().get()
 if(!update)return fail('Новый счётчик должен превышать предыдущий.')
 }else if(data.action==='submit'){
 if(me?.status!=='approved')return fail('Зарегистрируйтесь в кабинете.',403)
 const profile=await db.select({country:profiles.country,status:regions.status}).from(profiles).leftJoin(regions,eq(profiles.country,regions.country)).where(eq(profiles.id,id)).get()
 if(!profile||programStatus(profile.country,profile.status?[{country:profile.country,status:profile.status}]:[])!=='allowed')return fail('blocked')
 const url=normalize(data.url,true)
 if(!url)return fail('videoLink')
 const row=await db.insert(clips).values({id:crypto.randomUUID(),url,claimed:data.claimed,verified:0,status:'approved',author:who.id,created:Date.now()}).onConflictDoNothing().returning().get()
 if(!row)return fail('Этот ролик уже отправлен.')
 }else{
 if(!who.owner)return fail('Нет доступа',403)
 if(data.action==='recount'){
 const d=env.DB!
 const [,done]=await d.batch([
 d.prepare("INSERT INTO history (id,author,clip,delta,created) SELECT ?,author,id,?-verified,? FROM clips WHERE id=? AND status='approved' AND claimed>verified AND ?>verified AND ?<=claimed").bind(crypto.randomUUID(),data.verified,now,data.id,data.verified,data.verified),
 d.prepare("UPDATE clips SET verified=?,claimed=? WHERE id=? AND status='approved' AND claimed>verified AND verified<=? AND claimed>=? RETURNING id").bind(data.verified,data.verified,data.id,data.verified,data.verified)])
 const update=done.results[0]
 if(!update)return fail('Проверьте число просмотров и обновите данные.')
 }
 if(data.action==='reject'||data.action==='paid'){
 const tx=data.action==='paid'?data.tx.toLowerCase():null
 try{
 const updated=await db.update(payouts).set({state:tx?'paid':'rejected',tx,resolved:Date.now()}).where(and(eq(payouts.id,data.id),eq(payouts.state,'pending'))).returning().get()
 if(!updated)return fail('Заявка уже обработана.',409)
 }catch(e){
 if(String(e).includes('UNIQUE')||String((e as Error).cause).includes('UNIQUE'))return fail('Этот TXID уже указан для другой выплаты.',409)
 throw e
 }
 }
 }
 return list(who)
}
