import os, sqlite3, hmac, hashlib, json, time
from urllib.parse import parse_qsl
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from pydantic import BaseModel
from pathlib import Path
from decimal import Decimal
import partner
app=FastAPI()
TOKEN=os.environ['BOT_TOKEN']; ADMIN=int(os.environ['ADMIN_ID'])
DB='/opt/luckyjet/data.db'
def db():
 c=sqlite3.connect(DB); c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, active INTEGER DEFAULT 0)'); c.execute('CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT)'); return c
def auth(raw):
 try:
  d=dict(parse_qsl(raw,strict_parsing=True)); sig=d.pop('hash'); msg='\n'.join(f'{k}={v}' for k,v in sorted(d.items())); key=hmac.digest(b'WebAppData',TOKEN.encode(),'sha256'); 
  if not hmac.compare_digest(sig,hmac.new(key,msg.encode(),hashlib.sha256).hexdigest()) or not 0<=time.time()-int(d['auth_date'])<86400: raise ValueError('Invalid signature or timestamp')
  profile=json.loads(d['user']); uid=int(profile['id'])
 except Exception: raise HTTPException(401,'Invalid Telegram authorization')
 with db() as c:
  c.execute('INSERT OR IGNORE INTO users(id) VALUES (?)',(uid,))
  partner.save_profile(c,uid,' '.join(x for x in (profile.get('first_name'),profile.get('last_name')) if x),profile.get('username'))
 return uid
@app.get('/',response_class=HTMLResponse)
def home(): return Path('/opt/luckyjet/index.html').read_text()
@app.get('/api/me')
def me(x_telegram: str=Header('')):
 uid=auth(x_telegram)
 with db() as c: active=c.execute('SELECT active FROM users WHERE id=?',(uid,)).fetchone()[0]
 return {'id':uid,'active':bool(active),'admin':uid==ADMIN}
@app.get('/api/users')
def users(x_telegram:str=Header('')):
 if auth(x_telegram)!=ADMIN: raise HTTPException(403)
 with db() as c: return [{'id':i,'active':bool(a),'name':partner.profile_label(n,u)} for i,a,n,u in c.execute('SELECT id,active,display_name,username FROM users LEFT JOIN telegram_profiles ON uid=id ORDER BY id LIMIT 500')]
class Access(BaseModel):
 id:int
 active:bool
@app.post('/api/access')
def access(body:Access,x_telegram:str=Header('')):
 if auth(x_telegram)!=ADMIN: raise HTTPException(403)
 with db() as c: c.execute('UPDATE users SET active=? WHERE id=?',(body.active,body.id))
 return {'ok':True}

@app.get('/api/dashboard')
def dashboard(x_telegram: str = Header('')):
    profile = me(x_telegram)
    directory = Path('/var/lib/luckyjet-history')
    try:
        view = json.loads((directory / 'round-view.json').read_text())
    except (OSError, ValueError):
        raise HTTPException(503, 'Round feed unavailable')
    result = {key: view[key] for key in ('rounds', 'average', 'signal')}
    result['highs'] = view.get('highs')
    result['simulation'] = view.get('simulation')
    result['active'] = profile['active']
    if not profile['active']:
        result['signal'] = None
        result['average'] = {k: v for k, v in view['average'].items() if k != 'rare'}
        if result['simulation']:
            history = result['simulation'].get('history', [])
            if history and view['rounds'] and history[0]['round_id'] == view['rounds'][0][0]:
                result['signal_outcome'] = {'id': history[0]['round_id'], 'net': history[0]['net']}
            result['simulation'] = dict(result['simulation'], pending=None, history=[])
    result['partner_url'] = partner.status()[0]
    if not profile['active']:
        result['onboarding'] = partner.stage(profile['id'])
    return result


@app.post('/api/partner/open')
async def open_partner(request: Request):
    form = dict(parse_qsl((await request.body()).decode('utf-8')))
    uid = auth(form.get('telegram', ''))
    try:
        url = partner.count_click(uid, form.get('url', ''))
    except PermissionError:
        raise HTTPException(403, 'Доступ закрыт')
    except ValueError:
        raise HTTPException(409, 'Ссылка изменилась. Откройте игру ещё раз.')
    return RedirectResponse(url, status_code=303, headers={'Referrer-Policy': 'no-referrer',
                                                           'Cache-Control': 'no-store'})


@app.get('/assets/golden-kef.webp', include_in_schema=False)
def brand_art():
    return FileResponse('/opt/luckyjet/assets/golden-kef.webp', media_type='image/webp')

@app.post('/api/acquisition/open')
def acquisition_open(x_telegram: str = Header('')):
    partner.visit(auth(x_telegram))
    return {'ok': True}


class PartnerEvent(BaseModel):
    click_id: str
    event: str
    amount: Decimal | None = None
    currency: str | None = None


@app.post('/api/partner/event')
def partner_event(body: PartnerEvent, authorization: str = Header('')):
    secret = Path('/var/lib/luckyjet-admin/postback.key').read_text().strip()
    if not secret or not hmac.compare_digest(authorization.encode(), ('Bearer '+secret).encode()):
        raise HTTPException(403)
    if body.event not in ('registration', 'first_deposit'):
        raise HTTPException(422, 'Unknown event')
    if (body.amount is None) != (body.currency is None) or (body.amount is not None and
            (not body.amount.is_finite() or body.amount < 0 or not body.currency.strip())):
        raise HTTPException(422, 'Provide a nonnegative amount and currency together')
    if not partner.conversion(body.click_id, body.event, body.amount, body.currency):
        raise HTTPException(404, 'Unknown click')
    return {'ok': True}


@app.get('/api/partner/postback/{event}', include_in_schema=False)
def campaign_postback(event: str, sub1: str, key: str, amount: Decimal | None = None, transaction_id: str = ''):
    if event not in ('registration', 'first_deposit', 'repeat_deposit'):
        raise HTTPException(404)
    if not hmac.compare_digest(key.encode(), partner.postback_token(event).encode()):
        raise HTTPException(403)
    deposit = event != 'registration'
    if deposit and (amount is None or not amount.is_finite() or amount < 0):
        raise HTTPException(422, 'Expected a nonnegative USD amount')
    if event == 'repeat_deposit':
        if (not transaction_id.strip() or len(transaction_id) > 256 or '{' in transaction_id
                or amount > 1_000_000_000 or amount != amount.quantize(Decimal('0.01'))):
            raise HTTPException(422, 'Expected transaction ID and USD amount in cents')
    if not partner.conversion(sub1, event, amount if deposit else None, 'USD' if deposit else None, transaction_id):
        raise HTTPException(404, 'Unknown click')
    return {'ok': True}
