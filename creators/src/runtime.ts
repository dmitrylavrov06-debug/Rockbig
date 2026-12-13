import {DatabaseSync} from 'node:sqlite'
import {readdirSync,readFileSync,mkdirSync} from 'node:fs'
import {AsyncLocalStorage} from 'node:async_hooks'
import {drizzle} from 'drizzle-orm/d1'
import {resolve} from 'node:path'
process.umask(0o077)
const root=resolve(process.env.DATA||'data')
mkdirSync(root,{recursive:true,mode:0o700})
export const sqlite=new DatabaseSync(resolve(root,'app.sqlite'))
sqlite.exec('PRAGMA foreign_keys=ON;PRAGMA journal_mode=WAL;PRAGMA busy_timeout=5000;CREATE TABLE IF NOT EXISTS migrations(file TEXT PRIMARY KEY);')
export function atomic(fn){
 sqlite.exec('BEGIN IMMEDIATE')
 try {const v=fn();sqlite.exec('COMMIT');return v}
 catch(e){sqlite.exec('ROLLBACK');throw e}
}
atomic(()=>{
 for(const file of readdirSync('drizzle').filter(n=>n.endsWith('.sql')).sort()){
  if(sqlite.prepare('SELECT 1 FROM migrations WHERE file=?').get(file))continue
  sqlite.exec(readFileSync(resolve('drizzle',file),'utf8'))
  sqlite.prepare('INSERT INTO migrations VALUES(?)').run(file)
 }
 sqlite.exec(`
 CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, login TEXT NOT NULL COLLATE NOCASE UNIQUE,salt TEXT NOT NULL,hash TEXT NOT NULL,owner INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,account TEXT NOT NULL REFERENCES accounts(id),expires INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS invites(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL);
 CREATE INDEX IF NOT EXISTS clips_author ON clips(author);
 CREATE INDEX IF NOT EXISTS messages_author ON messages(author);
 CREATE INDEX IF NOT EXISTS history_author ON history(author);
 CREATE INDEX IF NOT EXISTS payouts_author ON payouts(author);
 `)
})
const DB={
 prepare(query){
  const s=sqlite.prepare(query)
  return {bind(...params){return {
   execute(){return {results:s.all(...params)}},
   async all(){return this.execute()},
   async run(){return s.run(...params)},
   async raw(){s.setReturnArrays(true);return s.all(...params)}
  }}}
 },
 async batch(q){return atomic(()=>q.map(x=>x.execute()))}
}
const orm=drizzle(DB)
export function getDb(){return orm}
export const env={DB,STUDIO_SECRET:process.env.STUDIO_SECRET,YOUTUBE_API_KEY:process.env.YOUTUBE_API_KEY,TIKTOK_CLIENT_KEY:process.env.TIKTOK_CLIENT_KEY,TIKTOK_CLIENT_SECRET:process.env.TIKTOK_CLIENT_SECRET}
export const context=new AsyncLocalStorage()
export const currentUser=async()=>context.getStore()||null
