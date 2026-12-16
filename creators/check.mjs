import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {mkdtempSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {randomBytes,randomUUID} from 'node:crypto'
import assert from 'node:assert/strict'
const scratch=mkdtempSync(tmpdir()+'/raketka-check-')
const secret=()=>randomBytes(28).toString('hex')
const port=String(25000+Math.floor(Math.random()*10000)),local='http://127.0.0.1:'+port
const env={ADMIN_INIT:secret(),STUDIO_SECRET:secret(),DATA:scratch,PORT:port,ORIGIN:local}
let proc
async function start(){
 proc=spawn(process.execPath,['server.mjs'],{env,stdio:['ignore','pipe','inherit']})
 await Promise.race([once(proc.stdout,'data'),once(proc,'exit').then(()=>{throw Error('startup failed')})])
}
async function stop(){if(proc&&proc.exitCode===null){proc.kill('SIGTERM');await once(proc,'exit')}}
const cookies={}
async function req(user,path,body,status=200,extra={}){
 const r=await fetch(local+path,{method:body?'POST':'GET',headers:{origin:local,'content-type':'application/json',cookie:cookies[user]||'',...extra},body:body?JSON.stringify(body):undefined,redirect:'manual'})
 assert.equal(r.status,status,path+' '+r.status+' '+(body?.action||''))
 if(r.headers.has('set-cookie'))cookies[user]=r.headers.get('set-cookie').split(';')[0]
 if(r.headers.get('content-type')?.includes('application/json'))return r.json()
 return r
}
const api=(u,action,props={},status=200)=>req(u,'/api/studio',action?{action,...props}:null,status)
try{
 await start()
 await req('x','/healthz')
 await req('x','/api/speech',{},401)
 await req('x','/api/speech/font',null,401)
 await req('x','/api/series',null,401)
 await req('x','/api/link-edit',{link:'https://youtu.be/a1234567890'},401)
 await req('x','/',null,303)
 await req('x','/cabinet')
 await req('x','/client.js')
 await req('x','/cut/overlay.mp4',null,401)
 await req('x','/api/studio',null,401,{'oai-authenticated-user-id':'admin'})
 await req('x','/api/login',{},403,{origin:'https://wrong.invalid'})
 await req('admin','/api/login',{login:'admin',password:env.ADMIN_INIT})
 assert.equal((await api('admin')).owner,true)
 const {code}=await req('admin','/api/invite',{})
 const login={login:'tester',password:secret(),code}
 await req('a','/api/register',login)
 await req('dup','/api/register',{...login,login:'second'},403)
 await req('a','/api/invite',{},403)
 await req('a','/api/speech',{},403)
 await req('a','/api/series',null,403)
 await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890'},403)
 await req('a','/cut/overlay.mp4',null,403)
 assert.equal((await req('a','/api/countries')).length,57)
 const info={country:'UA',username:'testauthor',channel:'https://instagram.com/testauthor',consent:true}
 await api('a','apply',{...info,country:'US'},400)
 const result=await api('a','apply',info)
 assert.equal(result.owner,false)
 assert.equal(result.me.status,'approved')
 for(const link of ['http://127.0.0.1/','https://youtu.be.evil.invalid/a1234567890','https://www.youtube.com/@profile','https://example.com@youtu.be/a1234567890','https://tiktok.com/@sample','file:///tmp/foo',null]){
  assert.equal((await req('a','/api/link-edit',{link},400)).error,'url')
 }
 for(const cards of [{intro:'abc'},{outro:123},{invalid:'frame'},[]]){
  assert.equal((await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890',cards},400)).error,'media')
 }
 await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890',lower:'yes'},400)
 for(const header of [null,42,'short','!'.repeat(540*64*4)]){
  assert.equal((await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890',header},400)).error,'media')
 }
 await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890',cards:{intro:'x'.repeat(1000000)}},413)
 await req('admin','/api/link-edit',{link:'https://youtu.be/a1234567890'},403,{origin:'https://wrong.invalid'})
 await req('a','/api/link-edit/'+randomUUID()+'/file',null,404)
 await req('a','/api/speech',{},400)
 await req('a','/api/link-edit',{link:'https://youtu.be/a1234567890',subtitles:'yes'},400)
 const series='/api/series'
 const fields={header:Buffer.alloc(540*64*3).toString('base64'),lower:false,total:2**31,seconds:60}
 await req('a',series,{...fields,total:2**31+1},400)
 await req('a',series,{...fields,subtitles:1},400)
 await req('a',series,{...fields,seconds:1},400)
 const ytFields={seconds:30,header:fields.header,lower:true}
 for(const link of ['https://www.youtube.com/playlist?list=abc','https://youtu.be.example.com/a1234567890',
    'https://vm.tiktok.com/Zabcde/','file:///var/tmp/movie.mp4','http://localhost/','',null]){
  assert.equal((await req('a',series,{...ytFields,link},400)).error,'url')
 }
 await req('a',series,{...ytFields,total:100,link:'https://youtu.be/a1234567890'},400)
 await req('a',series,{...ytFields,seconds:2,link:'https://youtu.be/a1234567890'},400)
 const created=await req('a',series,{...fields,total:32},201)
 const path=series+'/'+created.id
 await req('admin',path,null,404)
 await req('admin',path+'/cancel',{},404)
 await req('a',series,fields,409)
 const chunk=(n,origin=local)=>fetch(local+path+'/chunk/'+n,{method:'POST',body:Buffer.alloc(16),
  headers:{cookie:cookies.a,origin,'content-type':'application/octet-stream'}})
 assert.equal((await chunk(0,'https://wrong.invalid')).status,403)
 assert.equal((await chunk(1)).status,409)
 assert.equal((await chunk(0)).status,200)
 assert.equal((await chunk(0)).status,409)
 assert.equal((await req('a',path)).received,16)
 await req('a',path+'/file/1',null,404)
 await req('a',path+'/cancel',{})
 await req('a',path,null,404)
 const media=await req('a','/cut/overlay.mp4',null,206,{range:'bytes=0-19'})
 assert.equal((await media.arrayBuffer()).byteLength,20)
 const {videos}=await api('a','submit',{url:'https://instagram.com/reel/Test1234567',claimed:100000})
 const count={id:videos[0].id,verified:100000}
 await api('a','recount',count,403)
 await api('admin','recount',count)
 assert.equal((await api('a')).events[0].delta,100000)
 const pin=String(Math.floor(Math.random()*900000)+100000),wallet='TJRabPrwbZy45sbavfcjinPJC18kjpRTv8'
 await api('a','wallet',{pin,wallet})
 const w={wallet,pin,amount:20,id:randomUUID()}
 await api('a','withdraw',w)
 await api('a','withdraw',{...w,id:randomUUID()},409)
 await api('admin','reject',{id:w.id})
 await stop()
 delete env.ADMIN_INIT
 await start()
 assert.equal((await api('a')).videos[0].verified,100000)
 assert.equal((await api('a')).transfers[0].state,'rejected')
 await req('a','/api/logout',{})
 await api('a',null,{},401)
 await req('a','/api/login',login)
 assert.equal((await api('a')).me.username,'@testauthor')
 console.log('PASS · series uploads, login, single use invites, roles, assets, 57 regions, views, PIN, payout, persistence and logout')
}finally{await stop();rmSync(scratch,{recursive:true,force:true})}
