import sys,os, tempfile, pathlib,json,hashlib,time,hmac,re,subprocess,sqlite3
from pathlib import Path
from urllib.parse import urlencode
from unittest.mock import patch
from decimal import Decimal
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.update(ADMIN_ID='42',DOMAIN='example.org',BOT_TOKEN='demo')
import main, partner, bootstrap, install, support
def signed(uid,key='demo'):
 d={'auth_date':str(int(time.time())),'user':json.dumps({'id':uid,'first_name':'user'})}
 d['hash']=hmac.new(hmac.digest(b'WebAppData',key.encode(),'sha256'),'\n'.join(f'{k}={d[k]}' for k in sorted(d)).encode(),hashlib.sha256).hexdigest()
 return {'X-Telegram':urlencode(d)}
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 partner.DB=main.DB=str(root/'data.db')
 bootstrap.initialize(dict(texts={'ru.bot.menu_home':'🏠 Начало','ru.bot.welcome_info':'wrong'},link='https://example.com/campaign'))
 assert 'wrong' not in partner.bot_text('welcome_info')
 assert partner.bot_text('menu_home')=='🏠 Начало'
 (root/'postback.key').write_text('test-new')
 def wrap(path):
  return Path(str(path).replace('/opt/raketka50',str(Path(__file__).resolve().parents[1])).replace('/var/lib/raketka50',tmp))
 main.Path=partner.Path=wrap
 old_file=main.FileResponse
 main.FileResponse=lambda f,**kw:old_file(wrap(f),**kw)
 client=TestClient(main.app)
 for path in ['/','/admin','/support','/healthz','/assets/welcome.jpg','/assets/raketka50.webp']:
  r=client.get(path)
  assert r.status_code==200,(path,r.status_code)
  if path in ('/','/admin','/support'):
   assert 'GOLDEN' not in r.text.upper()
   assert "fetch('/api/" not in r.text
   assert '/raketka50/api/' in r.text
   for js in re.findall('<script>(.*?)</script>',r.text,re.S):
    subprocess.run(['node','--check','-'],input=js,text=True,check=True)
 print('pages and JS OK')
 assert client.get('/api/me',headers=signed(42,'old')).status_code==401
 assert client.get('/api/admin/site-texts',headers=signed(20)).status_code==403
 for path in ['/api/admin/site-texts','/api/admin/report','/api/admin/report?section=users','/api/admin/report?section=events','/api/admin/news','/api/me','/api/support/chats','/api/profile','/api/notifications','/api/dashboard','/api/dashboard?game=aviator']:
  r=client.get(path,headers=signed(42))
  assert r.status_code==200,(path,r.text)
 print('Telegram auth, support, admin OK')
 partner.visit(21,start_tag='')
 text,label,url,k=partner.invitation(21,include_click=True)
 assert 'RAKETKA50' in text and 'РАКЕТКА50' in text
 assert 'Ждём' in partner.registration_status_text(21,k)
 for event in ('registration','first_deposit'):
  path='/api/partner/postback/'+event
  args={'sub1':k,'key':partner.postback_token(event)}
  if event=='first_deposit':args['amount']='20'
  assert client.get(path,params=args).status_code==200
  assert client.get(path,params=args).status_code==200
 assert partner.has_access(21)
 assert 'подтверждена' in partner.registration_status_text(21,k)
 assert sqlite3.connect(main.DB).execute('SELECT count(*) FROM partner_notices').fetchone()==(2,)
 print('Isolated postbacks and dedup OK')
 assert install.find_server('server { listen 80; server_name test.net; }','test.net')==[]
 assert len(install.find_server('server { listen 443 ssl; server_name example.org; location / {proxy_pass http://localhost:8765;} }','example.org'))==1
 for name in ['welcome','registration','account','access','deposit','aviator']:
  art=client.get('/assets/stages/'+name+'.webp')
  assert art.status_code==200 and art.content[8:12]==b'WEBP'
  assert art.headers['content-type']=='image/webp'
 assert client.get('/assets/stages/missing.webp').status_code==404
 for game in ('luckyjet','aviator'):
  data=client.get('/api/dashboard?game='+game,headers=signed(42)).json()
  assert data['onboarding']['text'].endswith(partner.REGISTRATION_HINT)
  assert 'Вернись в чат' not in data['onboarding']['text']
 print('All six images and both Mini App hints OK')
