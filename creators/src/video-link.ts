// Only canonical single-video URLs cross the server/worker boundary.
export function clipLink(raw:unknown):string {
 if(typeof raw!=='string'||raw.length>2048)return ''
 const s=raw.trim()
 if(!s||/[\\\s\x00-\x1f]/.test(s))return ''
 try{
  const u=new URL(/^https?:\/\//i.test(s)?s:'https://'+s)
  if(u.username||u.password||u.port)return ''
  const host=u.hostname.replace(/^(www|m)\./,''),path=u.pathname.replace(/\/+$/,'')
  if(host==='youtube.com'||host==='youtu.be'){
   const id=host==='youtu.be'?path.slice(1):path==='/watch'?u.searchParams.get('v'):path.match(/^\/(?:shorts|embed)\/([\w-]{11})$/)?.[1]
   if(id&&/^[\w-]{11}$/.test(id))return 'https://www.youtube.com/watch?v='+id
  }
  if(host==='tiktok.com'&&/^\/(?:@[a-z0-9._]{1,32}|share)\/video\/\d{10,22}$/i.test(path))return 'https://www.tiktok.com'+path
  if(host==='tiktok.com'&&/^\/t\/[a-zA-Z0-9_-]{5,50}$/.test(path))return 'https://www.tiktok.com'+path+'/'
  if(['vm.tiktok.com','vt.tiktok.com'].includes(u.hostname)&&/^\/[a-zA-Z0-9_-]{5,50}$/.test(path))return 'https://'+u.hostname+path+'/'
 }catch{}
 return ''
}

export function youtubeLink(raw:unknown):string{
 const url=clipLink(raw)
 return url.startsWith('https://www.youtube.com/watch?v=')?url:''
}
