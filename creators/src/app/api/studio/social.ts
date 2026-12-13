import {env} from '../../../runtime'
import {getDb} from '../../../runtime'
import {tokens,clips,counters} from '../../../db/schema'
import {eq,and,gt,sql} from 'drizzle-orm'
const utf=new TextEncoder()
const b64=(a:Uint8Array)=>btoa(String.fromCharCode(...a))
const decode=(v:string)=>Uint8Array.from(atob(v),c=>c.charCodeAt(0))
export function connections(){return {youtube:!!env.YOUTUBE_API_KEY,tiktok:!!(env.TIKTOK_CLIENT_KEY&&env.TIKTOK_CLIENT_SECRET&&env.STUDIO_SECRET)}}
export async function pinHash(pin:string,salt:string,id:string){
 if(!env.STUDIO_SECRET)throw Error('Missing secret')
 const key=await crypto.subtle.importKey('raw',utf.encode(env.STUDIO_SECRET),{name:'HMAC',hash:'SHA-256'},false,['sign'])
 return b64(new Uint8Array(await crypto.subtle.sign('HMAC',key,utf.encode(JSON.stringify([id,salt,pin])))))
}
async function key(){
 const raw=await crypto.subtle.digest('SHA-256',utf.encode('social:'+env.STUDIO_SECRET))
 return crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt'])
}
type Grant={access_token:string;refresh_token:string;expires_in:number;expiry:number}
async function exchange(id:string,fields:Record<string,string>){
 const r=await fetch('https://open.tiktokapis.com/v2/oauth/token/',{method:'POST',body:new URLSearchParams({client_key:env.TIKTOK_CLIENT_KEY!,client_secret:env.TIKTOK_CLIENT_SECRET!,...fields}),signal:AbortSignal.timeout(9000)})
 const grant=await r.json() as Grant
 if(!r.ok||!grant.access_token||!grant.refresh_token)throw Error('token')
 grant.expiry=Date.now()+grant.expires_in*1000
 const iv=crypto.getRandomValues(new Uint8Array(12))
 const cipher=b64(iv)+'.'+b64(new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:utf.encode(id)},await key(),utf.encode(JSON.stringify(grant)))))
 await getDb().update(tokens).set({cipher}).where(eq(tokens.id,id))
 return grant
}
export async function oauthStart(id:string,origin:string){
 if(!connections().tiktok)return null
 const state=crypto.randomUUID(),deadline=Date.now()+600000
 await getDb().insert(tokens).values({id,state,deadline}).onConflictDoUpdate({target:tokens.id,set:{state,deadline}})
 return 'https://www.tiktok.com/v2/auth/authorize/?'+new URLSearchParams({client_key:env.TIKTOK_CLIENT_KEY!,scope:'user.info.basic,video.list',response_type:'code',redirect_uri:origin+'/api/tiktok/callback',state})
}
export async function oauthFinish(id:string,url:URL){
 const state=url.searchParams.get('state'),code=url.searchParams.get('code')
 if(!state||!code||!connections().tiktok)return false
 const row=await getDb().update(tokens).set({state:null,deadline:null}).where(and(eq(tokens.id,id),eq(tokens.state,state),gt(tokens.deadline,Date.now()))).returning().get()
 if(!row)return false
 await exchange(id,{grant_type:'authorization_code',code,redirect_uri:url.origin+'/api/tiktok/callback'})
 return true
}
async function access(id:string){
 const row=await getDb().select().from(tokens).where(eq(tokens.id,id)).get()
 if(!row?.cipher)throw Error('disconnected')
 const [iv,ct]=row.cipher.split('.')
 const grant=JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:decode(iv),additionalData:utf.encode(id)},await key(),decode(ct)))) as Grant
 return grant.expiry>Date.now()+120000?grant:exchange(id,{grant_type:'refresh_token',refresh_token:grant.refresh_token})
}
export async function sync(id:string){
 const db=getDb(),ready=connections()
 const rows=await db.select({id:clips.id,url:clips.url,at:counters.updated}).from(clips).leftJoin(counters,eq(counters.clip,clips.id)).where(eq(clips.author,id)).orderBy(counters.updated)
 const updates=new Map<string,number>()
 const due=rows.filter(c=>!c.at||c.at<Date.now()-3600000)
 const keyOf=(v:{url:string})=>v.url.split('/').at(-1)!
 let failed=false
 const yt=due.filter(v=>v.url.includes('youtube.com/')).slice(0,50)
 if(ready.youtube&&yt.length)try{
  const params=new URLSearchParams({part:'statistics',id:yt.map(keyOf).join(',')})
  const r=await fetch('https://www.googleapis.com/youtube/v3/videos?'+params,{headers:{'X-Goog-Api-Key':env.YOUTUBE_API_KEY!},signal:AbortSignal.timeout(9000)})
  const body=await r.json() as {items:{id:string;statistics:{viewCount:string}}[]}
  if(!r.ok)throw Error()
  for(const item of body.items){const clip=yt.find(v=>keyOf(v)===item.id);if(clip)updates.set(clip.id,Number(item.statistics.viewCount))}
  if(body.items.length!==yt.length)failed=true
 }catch{failed=true}
 const tt=due.filter(v=>v.url.includes('tiktok.com/')).slice(0,20)
 if(ready.tiktok&&tt.length)try{
  const grant=await access(id)
  const r=await fetch('https://open.tiktokapis.com/v2/video/query/?fields=id,view_count',{method:'POST',headers:{Authorization:'Bearer '+grant.access_token,'Content-Type':'application/json'},body:JSON.stringify({filters:{video_ids:tt.map(keyOf)}}),signal:AbortSignal.timeout(9000)})
  const body=await r.json() as {data:{videos:{id:string;view_count:number}[]}}
  if(!r.ok)throw Error()
  for(const item of body.data.videos){const clip=tt.find(v=>keyOf(v)===item.id);if(clip)updates.set(clip.id,item.view_count)}
  if(body.data.videos.length!==tt.length)failed=true
 }catch{failed=true}
 const updated=Date.now()
 const values=[...updates].filter(([,n])=>Number.isSafeInteger(n)&&n>=0).map(([clip,count])=>({clip,count,updated}))
 for(let i=0;i<values.length;i+=20)await db.insert(counters).values(values.slice(i,i+20)).onConflictDoUpdate({target:counters.clip,set:{count:sql`excluded.count`,updated}})
 // API readings only queue new views for review. They never credit the balance.
 if(values.length)await db.run(sql`UPDATE clips SET claimed=(SELECT count FROM counters WHERE clip=clips.id)
  WHERE author=${id} AND status='approved' AND EXISTS
  (SELECT 1 FROM counters WHERE clip=clips.id AND updated=${updated} AND count>clips.claimed AND count<=10000000000)`)
 return {failed,updated:values.length}
}
