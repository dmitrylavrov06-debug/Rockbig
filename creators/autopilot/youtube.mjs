import {existsSync,readFileSync,openAsBlob} from 'node:fs'
import {resolve} from 'node:path'

const credentials=resolve(process.env.DATA||'data','youtube.json')
const endpoint='https://www.googleapis.com/youtube/v3/'
export const connected=()=>existsSync(credentials)
export const searchable=()=>!!process.env.YOUTUBE_API_KEY||connected()
async function request(url,options={},timeout=30000){
 const r=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(timeout),...options})
 if(!r.ok)throw Error('HTTP '+r.status)
 return r
}
async function access(){
 const keys=JSON.parse(readFileSync(credentials))
 const body=new URLSearchParams({...keys,grant_type:'refresh_token'})
 const token=await (await request('https://oauth2.googleapis.com/token',{method:'POST',body})).json()
 if(!token.access_token)throw Error('OAuth')
 return {Authorization:'Bearer '+token.access_token}
}
export async function search(query){
 const params=new URLSearchParams({part:'snippet',type:'video',maxResults:'25',q:query,
    order:'date',publishedAfter:new Date(Date.now()-7*86400000).toISOString()})
 const headers=process.env.YOUTUBE_API_KEY?{'X-Goog-Api-Key':process.env.YOUTUBE_API_KEY}:await access()
 const data=await (await request(endpoint+'search?'+params,{headers})).json()
 return data.items.filter(i=>/^[\w-]{11}$/.test(i.id.videoId)&&i.snippet.liveBroadcastContent==='none')
  .map(i=>({id:i.id.videoId,title:i.snippet.title,channel:i.snippet.channelTitle,date:i.snippet.publishedAt}))
}
export async function channel(){
 const data=await (await request(endpoint+'channels?mine=true&part=snippet',{headers:await access()})).json()
 if(!data.items?.[0])throw Error('channel')
 return {id:data.items[0].id,name:data.items[0].snippet.title}
}
export async function publish(file,clip){
 const auth=await access()
 const ch=await (await request(endpoint+'channels?mine=true&part=id',{headers:auth})).json()
 if(!clip.channel||ch.items?.[0]?.id!==clip.channel)throw Error('channel changed')
 const body=await openAsBlob(file,{type:'video/mp4'})
 const init=await request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails&notifySubscribers=false',{
  method:'POST',headers:{...auth,'Content-Type':'application/json','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':String(body.size)},
  body:JSON.stringify({snippet:{title:clip.title,description:clip.description,categoryId:'20'},
     status:{privacyStatus:clip.privacy,selfDeclaredMadeForKids:clip.kids},
     paidProductPlacementDetails:{hasPaidProductPlacement:clip.paid}})})
 const url=new URL(init.headers.get('location'))
 if(url.protocol!=='https:'||!['www.googleapis.com','youtube.googleapis.com'].includes(url.host))throw Error('url')
 const response=await request(url,{method:'PUT',headers:{...auth,'Content-Type':'video/mp4'},body},300000)
 const result=await response.json()
 if(!/^[\w-]{11}$/.test(result.id))throw Error('id')
 return result.id
}
