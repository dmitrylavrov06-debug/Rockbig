"""Apply the add-on only to a recognised dashboard. Always patch staged copies."""
import hashlib
from pathlib import Path
import sys

source=Path(sys.argv[1])
dest=Path(sys.argv[2])
def edit(name,digest,changes):
    data=(source/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:
        sys.exit('Другая версия '+name+'. Остановлено без замены кабинета.')
    text=data.decode()
    for before,after in changes:
        if text.count(before)!=1: sys.exit('Версия не совпадает: '+name)
        text=text.replace(before,after)
    (dest/name).parent.mkdir(exist_ok=True,parents=True)
    (dest/name).write_text(text)

edit('server.mjs','1f9639f1718d2bbf4b8830ac620fe4cd153ed05b8d3def9a4f380d362b81153b',[
 ('var __defProp =',"""import {pilot,startPilot,working} from './autopilot/api.mjs';
var __defProp ="""),
 ('  prepareSeries();',"""  prepareSeries();
  try { startPilot(()=>active.size>0 || [...jobs.values(),...jobs2.values()].some(x=>['running','queued','upload'].includes(x.state))); }
  catch(e){ console.error('Pilot unavailable',e.name,e.code); }"""),
 ('const chunkUpload = post &&',r'''const pilotUpload = post && /^\/api\/pilot\/chunk\/[a-f0-9-]{36}\/\d{1,10}$/.test(p);
    const chunkUpload = pilotUpload || post &&'''),
 ('    if (!p.startsWith("/api/"))',"""    if (p==='/autopilot'||p.startsWith('/autopilot/')) {
      if(!who?.owner) return fail3(403);
      return await pilot(p,req,res,null,json,sendFile);
    }
    if (!p.startsWith("/api/"))"""),
 ('    if (p === "/api/speech" ||',"""    if (p.startsWith('/api/pilot/')) {
      if(!who.owner) return fail3(403);
      return await pilot(p,req,res,payload,json,sendFile);
    }
    if(post && ['/api/series','/api/speech','/api/link-edit'].includes(p) && working()) return json(429,{error:'busy'});
    if (p === "/api/speech" ||""")])
needle='children:[!se&&(0,b.jsxs)("button",{className:"account adminEdit"'
edit('public/client.js','3349d03baaf0ddb23ad9f3a3daba44c2ce818b4f362ab8c0932c24fa45f79270',[
 (needle,'children:[(0,b.jsx)("a",{className:"account adminEdit",href:"/autopilot",children:e("Автопилот","Autopilot")}),'+needle[10:])])
