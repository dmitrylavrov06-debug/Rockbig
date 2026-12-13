import {currentUser} from '../../../../runtime'
import {oauthFinish} from '../../studio/social'
export const dynamic='force-dynamic'
export async function GET(req:Request){
 const user=await currentUser(),url=new URL(req.url)
 const ok=user&&await oauthFinish(user.id,url).catch(()=>false)
 return Response.redirect(url.origin+'/cabinet?connection='+(ok?'ok':'error')+'#profile',303)
}
