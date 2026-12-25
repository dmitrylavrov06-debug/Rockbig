"""Connect a Desktop OAuth client through an SSH loopback forward."""
import base64,hashlib,json,os,secrets,sys,time,urllib.parse,urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

os.umask(0o077)
if os.getuid()==0: sys.exit('Запусти от r50-creators, см. README.')
config=json.load(sys.stdin)['installed']
state=secrets.token_urlsafe(30)
verifier=secrets.token_urlsafe(60)
challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
uri='http://127.0.0.1:13951/'
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        p=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        if p.get('state')!=[state] or not p.get('code'): return self.send_error(400)
        self.server.code=p['code'][0]
        self.send_response(200)
        self.send_header('Content-Type','text/plain; charset=utf-8')
        self.end_headers()
        self.wfile.write('Код получен. Вернись в SSH и проверь результат.'.encode())
with HTTPServer(('127.0.0.1',13951),Handler) as server:
    server.timeout=5
    print('Открой ссылку на устройстве с SSH-туннелем в течение 5 минут',flush=True)
    print('https://accounts.google.com/o/oauth2/v2/auth?'+urllib.parse.urlencode(dict(
        client_id=config['client_id'],redirect_uri=uri,scope='https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly',
        state=state,code_challenge=challenge,code_challenge_method='S256',response_type='code',
        access_type='offline',prompt='consent')),flush=True)
    until=time.time()+300
    while not hasattr(server,'code') and time.time()<until: server.handle_request()
    if not hasattr(server,'code'): sys.exit('Время ожидания вышло.')
keys={k:config[k] for k in ['client_id','client_secret']}
data=urllib.parse.urlencode(dict(**keys,code=server.code,code_verifier=verifier,redirect_uri=uri,grant_type='authorization_code')).encode()
with urllib.request.urlopen('https://oauth2.googleapis.com/token',data,timeout=30) as res:
    keys['refresh_token']=json.load(res)['refresh_token']
tmp=Path('/var/lib/r50-creators/youtube.'+secrets.token_hex(8))
tmp.write_text(json.dumps(keys))
tmp.replace(tmp.with_name('youtube.json'))
print('Доступ сохранён. Нажми «Проверить канал» в кабинете.')
