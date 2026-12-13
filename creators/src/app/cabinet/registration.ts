// The API stores a bare Telegram handle and canonical HTTPS profile links.
export function telegramName(value:string){
 const match=value.trim().match(/^(?:@|(?:https?:\/\/)?(?:www\.)?(?:t\.me|telegram\.me)\/)?([a-z][a-z\d_]{4,31})\/?(?:\?[^\s]*)?$/i)
 return match?.[1]||''
}
export function profileAddress(input:string) {
 const raw=input.trim()
 if(!raw)return ''
 try{
  const u=new URL(/^https?:\/\//i.test(raw)?raw:'https://'+raw)
  if(u.username||u.password||u.port)return ''
  const host=u.hostname.replace(/^(www|m)\./,'')
  const path=u.pathname.replace(/\/+$/,'')
  if(host==='tiktok.com'&&/^\/@[a-z\d._]+$/i.test(path))return 'https://www.tiktok.com'+path
  if(host==='instagram.com'&&/^\/[a-z\d._]{1,30}$/i.test(path))return 'https://www.instagram.com'+path.toLowerCase()
  if(host==='youtube.com'){
   const name=path.match(/^\/(?:@[^/]+|(?:channel|c|user)\/[^/]+)(?=\/(?:videos|shorts|featured|streams|about|playlists|community)$|$)/i)
   if(name)return 'https://www.youtube.com'+name[0]
  }
 }catch{}
 return ''
}
