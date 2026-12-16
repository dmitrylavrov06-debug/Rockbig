import {speechRequest} from './speech'
import {series,prepareSeries} from './series'
import {linkJob} from './link-jobs'
import {createServer} from 'node:http'
import {createHash,randomBytes,randomUUID,scrypt,timingSafeEqual} from 'node:crypto'
import {promisify} from 'node:util'
import {resolve,extname} from 'node:path'
import {readFileSync,createReadStream,readdirSync,statSync} from 'node:fs'
import {sqlite,context,atomic,env} from './runtime'
import * as studio from './app/api/studio/route'
import {GET as countries} from './app/api/countries/route'
import {GET as callback} from './app/api/tiktok/callback/route'
const port=Number(process.env.PORT||3090)
const origin=new URL(process.env.ORIGIN||'http://127.0.0.1:'+port)
const tls=origin.protocol==='https:'
if(!tls&&!['127.0.0.1','localhost'].includes(origin.hostname))throw Error('Set HTTPS ORIGIN for non-local access')
if(!env.STUDIO_SECRET||env.STUDIO_SECRET.length<40)throw Error('STUDIO_SECRET missing or too short')
const prefix=tls?'__Host-r50':'r50'
const key=()=>randomBytes(32).toString('base64url')
const sha=(str:string)=>createHash('sha256').update(str).digest('hex')
const derive=async (password,salt)=> (await promisify(scrypt)(password,salt,64,{N:32768,r:8,p:3,maxmem:64*1024*1024})).toString('hex')
const stmt=q=>sqlite.prepare(q)
const admin=stmt('SELECT id FROM accounts WHERE owner=1').get()
if(!admin||process.argv.includes('--reset-admin')){
 const password=process.env.ADMIN_INIT
 if(!password||password.length<16||password.length>128)throw Error('First start requires ADMIN_INIT (16-128 chars)')
 const salt=key(),hash=await derive(password,salt)
 atomic(()=>{
 if(admin){
 stmt('UPDATE accounts SET hash=?,salt=? WHERE id=?').run(hash,salt,admin.id)
 stmt('DELETE FROM sessions WHERE account=?').run(admin.id)
 }else stmt('INSERT INTO accounts VALUES(?,?,?,?,1)').run(randomUUID(),'admin',salt,hash)
 })
 if(process.argv.includes('--reset-admin'))process.exit(0)
}
delete process.env.ADMIN_INIT
const allowed=new Map()
for(const p of readdirSync('public',{recursive:true})){
 const file=resolve('public',p)
 if(statSync(file).isFile())allowed.set('/'+p,file)
}
const types={'.ttf':'font/ttf','.css':'text/css','.js':'text/javascript','.jpg':'image/jpeg','.woff':'font/woff','.svg':'image/svg+xml','.webp':'image/webp','.mp3':'audio/mpeg','.mp4':'video/mp4','.txt':'text/plain'}
const html='<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><link rel="icon" href="/favicon.svg"><title>Ракетка50</title><link rel="stylesheet" href="/client.css"><script src="/client.js" defer></script></head><body><div id="root"></div></body></html>'
const limits=new Map()
let hashing=0
function limited(key,max){
 const now=Date.now()
 if(!limits.has(key)||limits.get(key).until<now)limits.set(key,{count:0,until:now+60000})
 return ++limits.get(key).count>max
}
function clean(){
 const now=Date.now()
 for(const [k,v] of limits)if(v.until<now)limits.delete(k)
 stmt('DELETE FROM sessions WHERE expires<=?').run(now)
 stmt('DELETE FROM invites WHERE expires<=?').run(now)
}
clean()
setInterval(clean,60000).unref()
const server=createServer({maxHeaderSize:16384,requestTimeout:30000,headersTimeout:12000},async(req,res)=>{
 const json=(status,object={})=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(object))}
 function sendFile(file:string,disposition?:string,name='RAKETKA50.mp4'){
 const size=statSync(file).size
 const headers={'Content-Type':types[extname(file)]||'application/octet-stream','Accept-Ranges':'bytes','Cache-Control':disposition?'private, no-store':'private, no-cache'}
 if(disposition)headers["Content-Disposition"]=disposition+'; filename="'+name+'"'
 let start=0,end=size-1,code=200
 if(req.headers.range){
 const m=/^bytes=(\d*)-(\d*)$/.exec(req.headers.range)
 if(m&&(m[1]||m[2])){
 if(m[1]){start=Number(m[1]);if(m[2])end=Math.min(end,Number(m[2]))}
 else start=Math.max(0,size-Number(m[2]))
 if(start>end||start>=size){res.writeHead(416,{'Content-Range':'bytes */'+size});return res.end()}
 headers['Content-Range']='bytes '+start+'-'+end+'/'+size
 code=206
 }}
 res.writeHead(code,{...headers,'Content-Length':end-start+1})
 if(req.method==='HEAD')return res.end()
 const stream=createReadStream(file,{start,end});res.once('close',()=>stream.destroy());stream.on('error',()=>res.destroy());return stream.pipe(res)
 }
 const fail=(status)=>json(status,{error:'request'})
 const redirect=to=>{res.writeHead(303,{Location:to});res.end()}
 res.setHeader('Cache-Control','private, no-store')
 res.setHeader('X-Content-Type-Options','nosniff')
 res.setHeader('Referrer-Policy','no-referrer')
 res.setHeader('X-Frame-Options','DENY')
 res.setHeader('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; img-src 'self' data: blob:; worker-src 'self' blob:")
 try{
 if(req.url==='/healthz'&&req.method==='GET')return json(200,{ok:stmt('SELECT 1 AS ok').get().ok===1})
 if(req.headers.host!==origin.host||!req.url.startsWith('/')||req.url.startsWith('//'))return fail(400)
 const url=new URL(req.url,origin),p=url.pathname
 if(url.origin!==origin.origin)return fail(400)
 const post=req.method==='POST'
 if(!post&&!['GET','HEAD'].includes(req.method))return fail(405)
 const chunkUpload=post&&/^\/api\/series\/[a-f0-9-]{36}\/chunk\/\d{1,10}$/.test(p)
 if(post&&(req.headers.origin!==origin.origin||req.headers['content-type']?.split(';')[0]!== (chunkUpload?'application/octet-stream':'application/json')))return fail(403)
 const sid=(req.headers.cookie||'').split(';').map(s=>s.trim()).find(s=>s.startsWith(prefix+'='))?.split('=')[1]
 const account=sid&&stmt('SELECT a.id,a.owner FROM sessions s JOIN accounts a ON a.id=s.account WHERE s.hash=? AND s.expires>?').get(sha(sid),Date.now())
 const who=account?{id:account.id,owner:!!account.owner}:null
 if(!post&&(p==='/'||p==='/cabinet'||p==='/cabinet/')){
 if(!who&&p==='/')return redirect('/cabinet')
 res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(html)
 }
 if(!post&&allowed.has(p)){
 if(!who&&!['/client.css','/client.js','/orbit.webp','/favicon.svg','/Inter_400Regular.woff','/Inter_700Bold.woff','/Oswald_700Bold.woff'].includes(p))return fail(401)
 if(p.startsWith('/cut/')&&!who?.owner&&!stmt("SELECT 1 FROM authors WHERE id=? AND status='approved'").get(who.id))return fail(403)
 return sendFile(allowed.get(p))
 }
 if(!p.startsWith('/api/'))return fail(404)
 const ip=process.env.TRUST_PROXY==='1'?String(req.headers['x-forwarded-for']||'').split(',').at(-1).trim():req.socket.remoteAddress
 if(chunkUpload&&(!who||limited('upload:'+who.id,3600)))return fail(who?429:401)
 if(post&&!chunkUpload&&limited('api:'+(who?.id||ip),120))return fail(429)
 let input='',payload
 if(post&&!chunkUpload){
 const limit=(p==='/api/link-edit'||p==='/api/speech')&&who?1000000:p==='/api/series'&&who?150000:16384
 const chunks=[];let len=0
 for await(const chunk of req){len+=chunk.length;if(len>limit)return fail(413);chunks.push(chunk)}
 input=Buffer.concat(chunks).toString()
 try{payload=JSON.parse(input)}catch{return fail(400)}
 if(!payload||typeof payload!=='object'||Array.isArray(payload))return fail(400)
 }
 const cookie=(token,seconds)=>res.setHeader('Set-Cookie',prefix+'='+token+'; Path=/; HttpOnly; SameSite=Lax; Max-Age='+seconds+(tls?'; Secure':''))
 if(post&&p==='/api/logout'){
 if(sid)stmt('DELETE FROM sessions WHERE hash=?').run(sha(sid))
 cookie('',0);return json(200,{ok:true})
 }
 if(post&&(p==='/api/register'||p==='/api/login')){
 const login=String(payload.login||'').toLowerCase().trim(),password=payload.password
 if(limited('ip:'+ip,15)||limited('name:'+login.slice(0,32),8)||hashing>=4)return fail(429)
 if(!/^[a-z0-9_]{3,32}$/.test(login)||typeof password!=='string'||password.length<12||password.length>128)return fail(400)
 const register=p==='/api/register',code=sha(String(payload.code||'').trim())
 let row=stmt('SELECT id,salt,hash FROM accounts WHERE login=?').get(login)
 if(register&&(row||!stmt('SELECT 1 FROM invites WHERE hash=? AND expires>?').get(code,Date.now())))return fail(403)
 const salt=row?.salt||key()
 hashing++
 let hash
 try{hash=await derive(password,salt)}finally{hashing--}
 if(register){
 const id=randomUUID()
 const ok=atomic(()=>{
 if(stmt('SELECT 1 FROM accounts WHERE login=?').get(login))return false
 if(!stmt('DELETE FROM invites WHERE hash=? AND expires>?').run(code,Date.now()).changes)return false
 stmt('INSERT INTO accounts VALUES(?,?,?,?,0)').run(id,login,salt,hash);return true
 })
 if(!ok)return fail(403)
 row={id}
 }else if(!row||!timingSafeEqual(Buffer.from(hash,'hex'),Buffer.from(row.hash,'hex')))return fail(401)
 const token=key(),seconds=7*86400
 if(sid)stmt('DELETE FROM sessions WHERE hash=?').run(sha(sid))
 stmt('INSERT INTO sessions VALUES(?,?,?)').run(sha(token),row.id,Date.now()+seconds*1000)
 cookie(token,seconds);return json(200,{ok:true})
 }
 if(!who)return json(401,{login:true})
 if(p==='/api/speech'||p==='/api/speech/font'||p==='/api/speech/OFL.txt'){
  if(!who.owner&&!stmt("SELECT 1 FROM authors WHERE id=? AND status='approved'").get(who.id))return fail(403)
  if(post&&p==='/api/speech')return speechRequest(who.id,payload,res,json,limited)
  if(!post&&p==='/api/speech/OFL.txt')return sendFile(resolve('../subtitles/OFL.txt'))
  if(!post&&p==='/api/speech/font'){
   res.setHeader('Link','</api/speech/OFL.txt>; rel="license"')
   return sendFile(resolve('../subtitles/fonts/Montserrat.ttf'))
  }
  return fail(405)
 }
 if(p==='/api/series'||p.startsWith('/api/series/')){
  if(!who.owner&&!stmt("SELECT 1 FROM authors WHERE id=? AND status='approved'").get(who.id))return fail(403)
  return await series(who.id,p,req,res,payload,sendFile,json,limited)
 }
 if(p==='/api/link-edit'||p.startsWith('/api/link-edit/')){
  if(!who.owner&&!stmt("SELECT 1 FROM authors WHERE id=? AND status='approved'").get(who.id))return fail(403)
  return linkJob(who.id,p,post,payload,sendFile,json,limited)
 }
 if(post&&p==='/api/invite'){
 if(!who.owner)return fail(403)
 const code=randomBytes(16).toString('hex')
 stmt('INSERT INTO invites VALUES(?,?)').run(sha(code),Date.now()+86400000)
 return json(200,{code})
 }
 const request=new Request(url,{method:post?'POST':'GET',headers:{'Content-Type':'application/json'},body:post?input:undefined})
 const result=await context.run(who,async()=>{
 if(p==='/api/studio')return post?studio.POST(request):studio.GET()
 if(!post&&p==='/api/countries')return countries()
 if(!post&&p==='/api/tiktok/callback')return callback(request)
 return null
 })
 if(!result)return fail(404)
 res.writeHead(result.status,Object.fromEntries(result.headers));res.end(Buffer.from(await result.arrayBuffer()))
 }catch(e){console.error('Request failed',e.name,e.code||'',e.stack?.split('\n').find(line=>line.includes('server.mjs:'))?.trim());if(!res.headersSent)fail(500);else res.destroy()}
})
server.listen(port,process.env.BIND||'127.0.0.1',()=>{prepareSeries();console.log('R50 ready',port)})
process.on('SIGTERM',()=>server.close(()=>{sqlite.close();process.exit(0)}))
