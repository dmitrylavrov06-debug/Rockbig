import os, sqlite3, hmac, hashlib, json, time
from urllib.parse import parse_qsl
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from pydantic import BaseModel
from pathlib import Path
from decimal import Decimal
import partner
from contextvars import ContextVar

website_uid = ContextVar("website_uid", default=None)
app=FastAPI()
TOKEN=os.environ['BOT_TOKEN']; ADMIN=int(os.environ['ADMIN_ID'])
DB='/opt/luckyjet/data.db'

# Aggregate rejected authorization requests without storing credentials or IPs.
@app.middleware("http")
async def security_watch(request:Request,call_next):
    response=await call_next(request)
    path=request.url.path
    if response.status_code in (401,403) and path.startswith('/api/'):
        category=('partner' if path.startswith('/api/partner/') else
                  'admin' if path.startswith('/api/admin/') or path in ('/api/users','/api/access') else 'telegram')
        try:
            from starlette.concurrency import run_in_threadpool
            await run_in_threadpool(security_record,category)
        except Exception:
            import logging
            logging.getLogger(__name__).warning('Security counter unavailable')
    return response

def security_record(category):
    from contextlib import closing
    bucket=int(time.time())//300
    with closing(sqlite3.connect(DB,timeout=1)) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS security_buckets(category TEXT,bucket INTEGER,hits INTEGER NOT NULL DEFAULT 0,notified INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(category,bucket))')
        c.execute('INSERT INTO security_buckets(category,bucket,hits) VALUES(?,?,1) ON CONFLICT(category,bucket) DO UPDATE SET hits=hits+1',(category,bucket))
        c.execute('DELETE FROM security_buckets WHERE bucket<?',(bucket-2016,))

def db():
 c=sqlite3.connect(DB); c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, active INTEGER DEFAULT 0)'); c.execute('CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT)'); return c
def auth(raw):
 if website_uid.get() is not None:
  return website_uid.get()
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
def home():
    from contextlib import closing
    doc=Path('/opt/luckyjet/index.html').read_text(encoding='utf-8')
    fields=mini_copy_catalog(doc)
    overrides={}
    try:
        with closing(sqlite3.connect(DB,timeout=2)) as c:
            if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_text_override'").fetchone():
                overrides={k:v for k,v in c.execute("SELECT key,value FROM site_text_override WHERE key LIKE 'ru.mini_%'") if k in fields}
    except sqlite3.Error:
        pass
    return HTMLResponse(inject_mini_copy(doc,overrides),headers={"Cache-Control":"no-store"})

def mini_copy_catalog(doc):
    marker='<script type="application/json" id="miniCopyCatalog">'
    if marker not in doc:
        return {}
    return json.loads(doc.split(marker,1)[1].split("</script>",1)[0])

def inject_mini_copy(doc,overrides):
    encoded=json.dumps(overrides,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return doc.replace('<script type="application/json" id="miniCopyOverrides">{}</script>',
                       '<script type="application/json" id="miniCopyOverrides">'+encoded+'</script>',1)
@app.get('/api/me')
def me(x_telegram: str=Header('')):
 uid=auth(x_telegram)
 with db() as c: active=c.execute('SELECT active FROM users WHERE id=?',(uid,)).fetchone()[0]
 return {'id':uid,'active':bool(active),'admin':uid==ADMIN}
@app.get('/api/profile')
def user_profile(x_telegram:str=Header('')):
    uid=auth(x_telegram)
    from contextlib import closing
    with closing(db()) as c:
        active=c.execute('SELECT active FROM users WHERE id=?',(uid,)).fetchone()[0]
        registered,total,_=partner.current_deposits(c,uid,partner.reset_record(c,uid))
        events=[{'kind':kind,'amount':amount,'currency':currency,'at':at} for kind,amount,currency,at in c.execute("SELECT kind,amount,currency,at FROM user_events WHERE uid=? AND kind IN ('first_deposit','repeat_deposit','reset') ORDER BY id DESC LIMIT 30",(uid,))]
    return {'id':uid,'name':partner.profile_name(uid),'active':bool(active),'registered':registered,'current_usd':str(total),'events':events}

def notification_tables(c):
    c.execute("CREATE TABLE IF NOT EXISTS notification_seen(uid INTEGER PRIMARY KEY,events INTEGER DEFAULT 0,support INTEGER DEFAULT 0,news INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS notification_news(id INTEGER PRIMARY KEY,uid INTEGER,title TEXT NOT NULL,body TEXT NOT NULL,at TEXT DEFAULT CURRENT_TIMESTAMP)")

def notification_feed(c,uid):
    notification_tables(c)
    seen=c.execute("SELECT events,support,news FROM notification_seen WHERE uid=?",(uid,)).fetchone() or (0,0,0)
    rows=[]
    for i,kind,amount,currency,at in c.execute("SELECT id,kind,amount,currency,at FROM user_events WHERE uid=? AND kind IN ('registration','first_deposit','repeat_deposit','reset') ORDER BY id DESC LIMIT 100",(uid,)):
        title={'registration':'Регистрация подтверждена','first_deposit':'Пополнение подтверждено','repeat_deposit':'Пополнение подтверждено','reset':'Аккаунт изменён'}[kind]
        rows.append(dict(source='events',id=i,title=title,body=(str(amount)+' '+str(currency)) if amount is not None else '',at=at,unread=i>seen[0]))
    if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='support_message'").fetchone():
        for i,at in c.execute("SELECT m.id,m.created FROM support_message m JOIN support_chat s ON s.id=m.chat WHERE s.uid=? AND m.sender='admin' ORDER BY m.id DESC LIMIT 100",(uid,)):
            rows.append(dict(source='support',id=i,title='Ответ поддержки',body='Открой чат поддержки для просмотра.',at=at,unread=i>seen[1]))
    for i,title,body,at in c.execute("SELECT id,title,body,at FROM notification_news WHERE uid IS NULL OR uid=? ORDER BY id DESC LIMIT 100",(uid,)):
        rows.append(dict(source='news',id=i,title=title,body=body,at=at,unread=i>seen[2]))
    rows.sort(key=lambda r:(r['at'],r['id']),reverse=True)
    return rows[:100]

@app.get('/api/notifications')
def notifications(x_telegram:str=Header('')):
    from contextlib import closing
    uid=auth(x_telegram)
    with closing(db()) as c,c:
        rows=notification_feed(c,uid)
    return {'items':rows,'unread':sum(r['unread'] for r in rows)}

class NotificationSeen(BaseModel):
    events:int=0
    support:int=0
    news:int=0

@app.post('/api/notifications/seen')
def notifications_seen(body:NotificationSeen,x_telegram:str=Header('')):
    from contextlib import closing
    uid=auth(x_telegram)
    with closing(db()) as c,c:
        rows=notification_feed(c,uid)
        marks=[min(max(0,getattr(body,k)),max((r['id'] for r in rows if r['source']==k),default=0)) for k in ('events','support','news')]
        c.execute("INSERT INTO notification_seen(uid,events,support,news) VALUES(?,?,?,?) ON CONFLICT(uid) DO UPDATE SET events=max(events,excluded.events),support=max(support,excluded.support),news=max(news,excluded.news)",(uid,*marks))
    return {'ok':True}

class NewsMessage(BaseModel):
    uid:int|None=None
    title:str
    body:str

@app.post('/api/admin/news')
def admin_news(body:NewsMessage,x_telegram:str=Header('')):
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    title,content=body.title.strip(),body.body.strip()
    if not 1<=len(title)<=100 or not 1<=len(content)<=1500: raise HTTPException(422)
    from contextlib import closing
    with closing(db()) as c,c:
        notification_tables(c)
        if body.uid is not None and not c.execute("SELECT 1 FROM users WHERE id=?",(body.uid,)).fetchone(): raise HTTPException(404)
        c.execute("INSERT INTO notification_news(uid,title,body) VALUES(?,?,?)",(body.uid,title,content))
    return {'ok':True}

@app.get('/api/admin/news')
def admin_news_history(x_telegram:str=Header('')):
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    from contextlib import closing
    with closing(db()) as c,c:
        notification_tables(c)
        total=c.execute("SELECT count(*) FROM users").fetchone()[0]
        rows=[]
        for i,uid,title,body,at in c.execute("SELECT id,uid,title,body,at FROM notification_news ORDER BY id DESC LIMIT 100"):
            readers=c.execute("SELECT count(*) FROM notification_seen s JOIN users u ON u.id=s.uid WHERE s.news>=? AND (? IS NULL OR s.uid=?)",(i,uid,uid)).fetchone()[0]
            rows.append(dict(id=i,uid=uid,title=title,body=body,at=at,recipients=total if uid is None else 1,marked_read=readers))
    return {'items':rows,'users':total}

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

# Public descriptive history only. No synthetic fallback or prediction.
@app.get('/api/aviator-history')
@app.get('/api/site/aviator-history')
def aviator_history():
    from fastapi.responses import JSONResponse
    return JSONResponse(aviator_snapshot(), headers={"Cache-Control": "no-store"})


def aviator_snapshot(*, with_plan=False):
    from datetime import datetime, timezone
    from math import isfinite
    now = datetime.now(timezone.utc)
    result = {"game": "aviator", "source": "aviator_ui_observed",
              "operator_verified": False, "complete_history": False,
              "prediction": False, "status": "unavailable",
              "total_observations": None, "last_observed_at": None,
              "observations": []}
    try:
        with Path("/var/lib/aviator-history/latest.json").open(encoding="utf-8") as f:
            raw = json.loads(f.read(131073))
        if raw.get("schema_version") != 1 or raw.get("game") != "aviator" or raw.get("source") != "aviator_ui_observed":
            raise ValueError("Unknown provenance")
        if any(raw.get(k) is not False for k in ("operator_verified", "complete_history", "prediction")):
            raise ValueError("Unexpected provenance flags")
        def age(value):
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                raise ValueError("Timezone required")
            return (now - stamp).total_seconds()
        generated_age = age(raw["generated_at"])
        if not 0 <= generated_age <= 15 or raw.get("status") not in ("recent", "stale", "empty"):
            raise ValueError("Exporter unavailable")
        rows = raw["observations"]
        total = raw["total_observations"]
        if not isinstance(rows, list) or len(rows) > 100 or type(total) is not int or total < len(rows):
            raise ValueError("Invalid sample")
        previous = float("inf")
        for row in rows:
            rid, value, stamp = row["observation_id"], row["multiplier"], row["observed_at"]
            if type(rid) is not int or not 0 < rid < previous or type(value) not in (int, float) or not isfinite(value) or value < 1 or age(stamp) < 0:
                raise ValueError("Invalid observation")
            previous = rid
        if rows:
            last = max((row["observed_at"] for row in rows), key=lambda stamp: -age(stamp))
            result.update(status="recent" if age(last) <= 120 and raw["status"] == "recent" else "stale",
                          total_observations=total, last_observed_at=last,
                          observations=[{k: row[k] for k in ("observation_id", "multiplier", "observed_at")} for row in rows])
            mean = raw.get("all_average")
            if type(mean) in (int, float) and isfinite(mean) and mean >= 1:
                result["all_average"] = mean
            highs = {}
            for key in ("today", "all"):
                row = (raw.get("highs") or {}).get(key)
                if row and type(row.get("observation_id")) is int and row["observation_id"] > 0 and type(row.get("multiplier")) in (int, float) and isfinite(row["multiplier"]) and row["multiplier"] >= 1 and age(row["observed_at"]) >= 0:
                    highs[key] = {k: row[k] for k in ("observation_id", "multiplier", "observed_at")}
            result["highs"] = highs
            replay = raw.get("reference_replay")
            if isinstance(replay,dict) and replay.get("method") == "luckyjet_reference_replay_v1" and replay.get("mode") == "retrospective" and replay.get("currency") == "virtual_units":
                def integer_fields(obj, fields):
                    if not isinstance(obj,dict) or any(type(obj.get(k)) is not int for k in fields):
                        raise ValueError("Invalid replay integers")
                    return {k:obj[k] for k in fields}
                def replay_trade(obj):
                    clean=integer_fields(obj,("observation_id","target","actual","stake","net","balance"))
                    if clean["observation_id"]<=0 or clean["target"]<100 or clean["actual"]<100 or not 0<clean["stake"]<=20000 or clean["balance"]<0 or age(obj["observed_at"])<0 or type(obj.get("elevated")) is not bool:
                        raise ValueError("Invalid replay trade")
                    return dict(clean,observed_at=obj["observed_at"],elevated=obj["elevated"])
                def replay_cycle(obj):
                    clean=integer_fields(obj,("number","observation_id","ending","net"))
                    if clean["number"]<=0 or clean["observation_id"]<=0 or clean["ending"]<0 or age(obj["observed_at"])<0:
                        raise ValueError("Invalid replay cycle")
                    return dict(clean,observed_at=obj["observed_at"])
                try:
                    clean=integer_fields(replay,("observations","balance","settled","wins","skipped","closed_cycles","loss_cycles","closed_net","total_net"))
                    if clean["observations"]!=total or not 0<=clean["wins"]<=clean["settled"] or not 0<=clean["loss_cycles"]<=clean["closed_cycles"] or clean["balance"]<0:
                        raise ValueError("Invalid replay totals")
                    for key,parse in (("history",replay_trade),("cycles",replay_cycle)):
                        if not isinstance(replay[key],list) or len(replay[key])>20:
                            raise ValueError("Invalid replay history")
                        clean[key]=[parse(row) for row in replay[key]]
                    start = replay.get("cycle_history_start")
                    if type(start) is int and 0 <= start <= clean["closed_cycles"]:
                        clean["cycle_history_start"] = start
                    clean["best_day"]=replay_trade(replay["best_day"]) if replay.get("best_day") else None
                    if replay.get("best_all"):
                        winner = replay_trade(replay["best_all"])
                        if winner["net"] > 0:
                            clean["best_all"] = winner
                    if replay.get("record_trade"):
                        clean["record_trade"] = replay_trade(replay["record_trade"])
                    mae=replay.get("mae")
                    if mae is not None and (type(mae) not in (int,float) or not isfinite(mae) or mae<0):
                        raise ValueError("Invalid replay error")
                    result["reference_replay"]=dict(clean,method=replay["method"],mode="retrospective",currency="virtual_units",mae=mae)
                    plan = raw.get("mini_app_plan")
                    if with_plan and result["status"] == "recent" and plan:
                        plan = integer_fields(plan, ("observation_id", "target", "stake"))
                        if (plan["observation_id"] == rows[0]["observation_id"] and age(rows[0]["observed_at"]) <= 120
                                and plan["target"] >= 100
                                and 0 < plan["stake"] <= min(20000, clean["balance"])):
                            result["plan"] = dict(plan, at=now.timestamp()-age(rows[0]["observed_at"]))
                except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
                    pass
        elif total == 0 and raw["status"] == "empty":
            result.update(status="empty", total_observations=0)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        pass
    return result


def aviator_cycle_log(replay):
    cycles = replay["cycles"]  # Newest first, capped at 20 entries.
    start = replay.get("cycle_history_start")
    if start is None:
        # Older snapshots include the lifetime loss count and the newest cycles.
        losses = [cycle["number"] for cycle in cycles if cycle["ending"] == 0]
        since_reset = replay["loss_cycles"] % 3
        start = losses[since_reset] if len(losses) > since_reset else 0
    return [dict(cycle, number=cycle["number"]-start, at=cycle["observed_at"])
            for cycle in reversed(cycles) if cycle["number"] > start]


def aviator_round_view(snapshot):
    rows = [[str(row["observation_id"]), row["multiplier"]] for row in snapshot["observations"]]
    def recent_mean(size):
        if len(rows) >= size:
            return sum(row[1] for row in rows[:size]) / size

    def trade(row):
        return dict(row, round_id=str(row["observation_id"]), observed=row["observed_at"])

    replay = snapshot.get("reference_replay")
    plan = snapshot.get("plan")
    sim, best, best_all, record = None, None, None, None
    if replay:
        sim = {k: replay[k] for k in ("balance", "settled", "wins", "skipped")}
        sim.update(history=[trade(row) for row in replay["history"]], pending=plan,
                   cycles=aviator_cycle_log(replay), history_resets=replay["loss_cycles"] // 3,
                   closed_cycles=replay["closed_cycles"], loss_cycles=replay["loss_cycles"])
        if replay["best_day"]:
            best = trade(replay["best_day"])
        if replay.get("best_all"):
            best_all = trade(replay["best_all"])
    high = snapshot.get("highs", {}).get("all")
    if high:
        match = (replay or {}).get("record_trade")
        if not match or match["observation_id"] != high["observation_id"]:
            match = next((row for row in (sim or {}).get("history", [])
                          if row["observation_id"] == high["observation_id"]), None)
        record = dict(value=high["multiplier"], observed=high["observed_at"], trade=match)
    return dict(rounds=rows[:10], chart_rounds=rows, signal=plan["target"]/100 if plan else None,
                average=dict(count=snapshot["total_observations"] or 0, mean=snapshot.get("all_average"),
                             last100=recent_mean(100), last10=recent_mean(10)),
                highs=dict(best_win=best, best_all=best_all, all=record), simulation=sim, status=snapshot["status"])


@app.get('/api/dashboard')
def dashboard(x_telegram: str = Header(''), game: str = 'luckyjet'):
    profile = me(x_telegram)
    return dashboard_data(profile, game)


def luckyjet_round_view():
    directory = Path('/var/lib/luckyjet-history')
    try:
        return json.loads((directory / 'round-view.json').read_text())
    except (OSError, ValueError):
        raise HTTPException(503, 'Round feed unavailable')


def dashboard_data(profile, game='luckyjet'):
    if game == 'aviator':
        view = aviator_round_view(aviator_snapshot(with_plan=profile['active']))
    elif game == 'luckyjet':
        view = luckyjet_round_view()
    else:
        raise HTTPException(422, 'Unknown game')
    result = {key: view[key] for key in ('rounds', 'average', 'signal')}
    if 'status' in view:
        result['status'] = view['status']
    result['chart_rounds'] = view.get('chart_rounds', view['rounds'])
    result['highs'] = view.get('highs')
    result['simulation'] = view.get('simulation')
    result['active'] = profile['active']
    if not profile['active']:
        result['signal'] = None
        result['average'] = {k: v for k, v in view['average'].items() if k != 'rare'}
        if result['simulation']:
            history = result['simulation'].get('history', [])
            fresh = game != 'aviator' or view['status'] == 'recent'
            if fresh and history and view['rounds'] and history[0]['round_id'] == view['rounds'][0][0]:
                result['signal_outcome'] = {'id': history[0]['round_id'], 'net': history[0]['net']}
            result['simulation'] = dict(result['simulation'], pending=None, history=[])
    site = website_uid.get() is not None or profile.get('site_account')
    telegram_url = partner.status()[0] if not site and game == 'luckyjet' else ''
    result['partner_url'] = partner.game_partner_url(game, site, telegram_url)
    if not profile['active'] and profile['id'] is not None:
        result['onboarding'] = partner.stage(profile['id'], game)
    return result


@app.post('/api/partner/open')
async def open_partner(request: Request):
    form = dict(parse_qsl((await request.body()).decode('utf-8')))
    uid = auth(form.get('telegram', ''))
    try:
        url = partner.count_click(uid, form.get('url', ''), website=website_uid.get() is not None, game=form.get('game', 'luckyjet'))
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


def record_partner_conversion(click, event, amount, currency, transaction_id=None):
    from contextlib import closing
    from web_accounts import apply_partner_event
    with closing(db()) as c,c:
        try:
            if apply_partner_event(c,click,event,amount,currency,transaction_id):
                return True
        except ValueError:
            raise HTTPException(422,'Invalid deposit')
    return partner.conversion(click,event,amount,currency,transaction_id)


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
    if not record_partner_conversion(body.click_id, body.event, body.amount, body.currency):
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
    if not record_partner_conversion(sub1, event, amount if deposit else None, 'USD' if deposit else None, transaction_id):
        raise HTTPException(404, 'Unknown click')
    return {'ok': True}


# Support Mini App: same Telegram authentication, separate conversation storage.
from contextlib import contextmanager

def support_auth(raw):
    try:
        return auth(raw)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
    token=os.environ.get('ANALYTICS_BOT_TOKEN','')
    try:
        if not token: raise ValueError()
        d=dict(parse_qsl(raw,strict_parsing=True))
        sig=d.pop('hash')
        msg='\n'.join(f'{k}={v}' for k,v in sorted(d.items()))
        key=hmac.digest(b'WebAppData',token.encode(),'sha256')
        if not hmac.compare_digest(sig,hmac.new(key,msg.encode(),hashlib.sha256).hexdigest()): raise ValueError()
        if not 0<=time.time()-int(d['auth_date'])<86400: raise ValueError()
        uid=int(json.loads(d['user'])['id'])
        if uid!=ADMIN: raise ValueError()
        return uid
    except (ValueError,KeyError,TypeError):
        raise HTTPException(401,'Invalid Telegram authorization')

@contextmanager
def support_db():
    c=sqlite3.connect(DB,timeout=10)
    c.row_factory=sqlite3.Row
    try:
        c.execute("CREATE TABLE IF NOT EXISTS support_chat(id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, closed INTEGER DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        c.execute("CREATE TABLE IF NOT EXISTS support_message(id INTEGER PRIMARY KEY, chat INTEGER NOT NULL, sender TEXT NOT NULL, body TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        c.execute("CREATE INDEX IF NOT EXISTS support_message_chat ON support_message(chat,id)")
        c.execute("CREATE TABLE IF NOT EXISTS support_notice(message INTEGER PRIMARY KEY, status INTEGER DEFAULT 0)")
        c.execute("CREATE TABLE IF NOT EXISTS support_image(message INTEGER PRIMARY KEY, data BLOB NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS support_seen(chat INTEGER NOT NULL, viewer INTEGER NOT NULL, last_id INTEGER NOT NULL, PRIMARY KEY(chat,viewer))")
        yield c
        c.commit()
    finally:
        c.close()

@app.get('/support',response_class=HTMLResponse)
@app.get('/support/admin',response_class=HTMLResponse)
def support_page():
    return HTMLResponse(site_support_html(),headers={'Cache-Control':'no-store'})

@app.get('/api/support/chats')
def support_chats(x_telegram:str=Header(''),q:str='',status:str='all'):
    uid=support_auth(x_telegram)
    admin=uid==ADMIN
    q=q.strip()[:100].lstrip('@') if admin else ''
    with support_db() as c:
        rows=c.execute("""SELECT s.*, (SELECT body FROM support_message WHERE chat=s.id ORDER BY id DESC LIMIT 1) last,
            (SELECT count(*) FROM support_message m WHERE m.chat=s.id AND m.sender<>? AND m.id>coalesce(v.last_id,0)) unread,
            p.display_name,p.username
            FROM support_chat s LEFT JOIN support_seen v ON v.chat=s.id AND v.viewer=?
            LEFT JOIN telegram_profiles p ON p.uid=s.uid
            WHERE (? OR s.uid=?) AND (?='' OR instr(lower(coalesce(p.display_name,'')),lower(?))>0 OR instr(lower(coalesce(p.username,'')),lower(?))>0 OR cast(s.uid AS TEXT)=?)
            AND (?='all' OR (?='open' AND s.closed=0) OR (?='closed' AND s.closed=1))
            ORDER BY unread DESC,closed,s.id DESC LIMIT 100""",('admin' if admin else 'user',uid,admin,uid,q,q,q,q,status,status,status)).fetchall()
        result={'admin':admin,'chats':[dict(r) for r in rows]}
        if admin:
            stats=c.execute("""SELECT count(*) total,coalesce(sum(closed=0),0) opened,coalesce(sum(closed=1),0) closed,count(DISTINCT uid) clients FROM support_chat""").fetchone()
            result['stats']=dict(stats)
            result['stats']['unread']=c.execute("""SELECT count(*) FROM support_message m LEFT JOIN support_seen v ON v.chat=m.chat AND v.viewer=? WHERE m.sender='user' AND m.id>coalesce(v.last_id,0)""",(uid,)).fetchone()[0]
            result['stats']['avg_first_reply_min']=c.execute("""SELECT avg((julianday(first_reply)-julianday(created))*1440) FROM (SELECT s.created,(SELECT min(created) FROM support_message WHERE chat=s.id AND sender='admin') first_reply FROM support_chat s) WHERE first_reply IS NOT NULL""").fetchone()[0]
        return result

@app.get('/api/support/client/{client}')
def support_client(client:int,x_telegram:str=Header('')):
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    with support_db() as c:
        p=c.execute('SELECT display_name,username FROM telegram_profiles WHERE uid=?',(client,)).fetchone()
        chats=c.execute('SELECT id,closed,created FROM support_chat WHERE uid=? ORDER BY id DESC LIMIT 100',(client,)).fetchall()
        if not chats: raise HTTPException(404)
        return {'uid':client,'name':p['display_name'] if p else '', 'username':p['username'] if p else '', 'chats':[dict(r) for r in chats]}

import base64, binascii
from fastapi.responses import Response

class SupportText(BaseModel):
    body:str
    image:str | None = None

def support_image_data(body):
    if body.image is None:
        return None
    if len(body.image)>700000:
        raise HTTPException(413,'Image too large')
    try:
        data=base64.b64decode(body.image,validate=True)
    except (ValueError,binascii.Error):
        raise HTTPException(422,'Invalid image')
    if len(data)>500000 or not data.startswith(bytes.fromhex('ffd8ff')) or not data.endswith(bytes.fromhex('ffd9')):
        raise HTTPException(422,'Expected JPEG')
    return data

@app.get('/api/support/images/{mid}')
def support_image(mid:int,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    with support_db() as c:
        row=c.execute('SELECT m.chat,i.data FROM support_image i JOIN support_message m ON m.id=i.message WHERE i.message=?',(mid,)).fetchone()
        if not row: raise HTTPException(404)
        support_allowed(c,row['chat'],uid)
        return Response(row['data'],media_type='image/jpeg',headers={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})


@app.post('/api/support/chats')
def support_create(body:SupportText,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    image=support_image_data(body)
    value=body.body.strip()
    if len(value)>1200 or (not value and image is None): raise HTTPException(422)
    if not value: value='📷 Изображение'
    with support_db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute("SELECT count(*) FROM support_chat WHERE uid=? AND created>=datetime('now','-1 hour')",(uid,)).fetchone()[0]>=5: raise HTTPException(429)
        ticket=c.execute('INSERT INTO support_chat(uid) VALUES(?)',(uid,)).lastrowid
        mid=c.execute("INSERT INTO support_message(chat,sender,body) VALUES(?,'user',?)",(ticket,value)).lastrowid
        if image is not None: c.execute("INSERT INTO support_image(message,data) VALUES(?,?)",(mid,image))
        c.execute("INSERT INTO support_notice(message) VALUES(?)",(mid,))
    return {'id':ticket}

def support_allowed(c,ticket,uid):
    row=c.execute('SELECT * FROM support_chat WHERE id=?',(ticket,)).fetchone()
    if not row or (uid!=ADMIN and row['uid']!=uid): raise HTTPException(404)
    return row

@app.get('/api/support/chats/{ticket}')
def support_read(ticket:int,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    with support_db() as c:
        row=support_allowed(c,ticket,uid)
        messages=c.execute('SELECT m.*, EXISTS(SELECT 1 FROM support_image WHERE message=m.id) image FROM (SELECT * FROM support_message WHERE chat=? ORDER BY id DESC LIMIT 200) m ORDER BY id',(ticket,)).fetchall()
        return {'closed':bool(row['closed']),'messages':[dict(m) for m in messages]}

class SupportSeen(BaseModel):
    last_id:int

@app.post('/api/support/chats/{ticket}/seen')
def support_seen(ticket:int,body:SupportSeen,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    with support_db() as c:
        support_allowed(c,ticket,uid)
        last=c.execute('SELECT coalesce(max(id),0) FROM support_message WHERE chat=? AND id<=?',(ticket,body.last_id)).fetchone()[0]
        c.execute('INSERT INTO support_seen(chat,viewer,last_id) VALUES(?,?,?) ON CONFLICT(chat,viewer) DO UPDATE SET last_id=max(last_id,excluded.last_id)',(ticket,uid,last))
    return {'ok':True}

@app.post('/api/support/chats/{ticket}')
def support_send(ticket:int,body:SupportText,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    image=support_image_data(body)
    value=body.body.strip()
    if len(value)>1200 or (not value and image is None): raise HTTPException(422)
    if not value: value='📷 Изображение'
    with support_db() as c:
        c.execute('BEGIN IMMEDIATE')
        if support_allowed(c,ticket,uid)['closed']: raise HTTPException(409)
        sender='admin' if uid==ADMIN else 'user'
        if c.execute("SELECT count(*) FROM support_message WHERE chat=? AND sender=? AND created>=datetime('now','-1 minute')",(ticket,sender)).fetchone()[0]>=20: raise HTTPException(429)
        mid=c.execute('INSERT INTO support_message(chat,sender,body) VALUES(?,?,?)',(ticket,sender,value)).lastrowid
        if image is not None: c.execute('INSERT INTO support_image(message,data) VALUES(?,?)',(mid,image))
        c.execute('INSERT INTO support_notice(message) VALUES(?)',(mid,))
    return {'ok':True}

@app.post('/api/support/chats/{ticket}/close')
def support_close(ticket:int,x_telegram:str=Header('')):
    uid=support_auth(x_telegram)
    with support_db() as c:
        c.execute('BEGIN IMMEDIATE')
        support_allowed(c,ticket,uid)
        c.execute('UPDATE support_chat SET closed=1 WHERE id=?',(ticket,))
    return {'ok':True}

def site_support_html():
    try:
        return Path('/var/www/goldenkef/.site-support.html').read_text(encoding='utf-8')
    except OSError:
        return SUPPORT_HTML

SUPPORT_HTML="""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><script src="https://telegram.org/js/telegram-web-app.js"></script><style>
*{box-sizing:border-box}body{margin:0;background:#101114;color:#eee;font:16px system-ui}main{max-width:650px;margin:auto;padding:16px}h1{color:#e6ba55;font-size:22px;margin:0}small{color:#aaa}header{padding:12px 0 22px}button,textarea{font:inherit;border-radius:12px;padding:12px;border:1px solid #52452c}button{background:#d1a94f;color:#15110a;font-weight:700;cursor:pointer}button:disabled{opacity:.5}textarea{width:100%;background:#202126;color:white;resize:vertical}article{background:#202126;border-radius:14px;padding:15px;margin:10px 0;overflow-wrap:anywhere;white-space:pre-wrap}.mine{background:#44371e;margin-left:35px}.other{margin-right:35px}#list button{display:block;width:100%;text-align:left;margin:8px 0;background:#202126;color:#eee}#error{color:#ffb1a8;white-space:pre-wrap}#messages{min-height:100px}nav{display:flex;gap:8px;margin:12px 0}nav button{flex:1}form button{width:100%;margin-top:8px} [hidden]{display:none!important}
</style></head><body><main><header><h1>GOLDEN KEF</h1><small id="subtitle">Центр поддержки</small></header><div id="error" role="alert"></div><section id="inbox"><h2>Обращения <span id="unread" style="color:#ff7777"></span></h2><div id="adminTools" hidden><div id="stats" style="background:#202126;padding:12px;border-radius:12px;white-space:pre-line;margin-bottom:12px"></div><input id="search" placeholder="Имя, @username или ID" style="width:100%;padding:12px;background:#202126;color:white;border:1px solid #52452c;border-radius:12px"><select id="filter" style="width:100%;padding:10px;margin:8px 0;background:#202126;color:white"><option value="all">Все обращения</option><option value="open">Открытые</option><option value="closed">Закрытые</option></select></div><div id="list"></div><button id="new">Новое обращение</button></section><section id="dialog" hidden><nav><button id="back">← Назад</button><button id="close">Закрыть</button></nav><h2 id="title"></h2><button id="client" hidden>Карточка клиента</button><div id="profile" hidden style="white-space:pre-line;padding:12px;background:#202126;border-radius:12px"></div><div id="messages"></div><form id="form"><textarea id="body" maxlength="1200" placeholder="Напишите сообщение. Не отправляйте пароли и данные карт."></textarea><label style="display:block;padding:10px;color:#e6ba55">📎 Фото или скриншот <input id="photo" type="file" accept="image/jpeg,image/png,image/webp" style="max-width:100%"></label><button id="send">Отправить</button></form></section></main><script>
const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();const $=id=>document.getElementById(id);let admin=false,ticket=null,view=0,busy=false;const clients=new Map();
async function api(path,body){const opt={headers:{'X-Telegram':tg?.initData||''}};if(body!==undefined){opt.method='POST';opt.headers['Content-Type']='application/json';opt.body=JSON.stringify(body)}const r=await fetch('/api/support/'+path,opt);if(!r.ok)throw Error(r.status===401?'Откройте поддержку из Telegram.':r.status===429?'Слишком много сообщений. Попробуйте позже.':'Ошибка запроса: '+r.status);return r.json()}
const pictures=new Map();let rendered='';
async function photoData(file){if(!file)return null;if(file.size>15000000)throw Error('Фото больше 15 МБ');const img=await createImageBitmap(file);try{const canvas=document.createElement('canvas');const scale=Math.min(1,1280/Math.max(img.width,img.height));canvas.width=Math.max(1,Math.round(img.width*scale));canvas.height=Math.max(1,Math.round(img.height*scale));const ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);const data=canvas.toDataURL('image/jpeg',0.72).split(',')[1];if(data.length>666000)throw Error('Фото слишком большое после сжатия');return data}finally{img.close()}}
async function loadPhoto(mid,img){try{const r=await fetch('/api/support/images/'+mid,{headers:{'X-Telegram':tg?.initData||''}});if(!r.ok)throw Error();const url=URL.createObjectURL(await r.blob());if(!img.isConnected){URL.revokeObjectURL(url);return}pictures.set(img,url);img.src=url}catch{img.alt='Не удалось загрузить фото'}}
function clearPhotos(){for(const url of pictures.values())URL.revokeObjectURL(url);pictures.clear();rendered=''}
function err(e){$('error').textContent=e.message}
async function inbox(){const v=++view;ticket=null;$('dialog').hidden=true;$('inbox').hidden=false;const d=await api('chats?q='+encodeURIComponent($('search').value)+'&status='+$('filter').value);if(v!==view)return;admin=d.admin;$('adminTools').hidden=!admin;if(admin&&d.stats){const s=d.stats;$('stats').textContent='Всего: '+s.total+' · Открыто: '+s.opened+' · Закрыто: '+s.closed+'\\nКлиентов: '+s.clients+' · Непрочитано: '+s.unread+'\\nСредний первый ответ: '+(s.avg_first_reply_min==null?'—':Math.max(0,s.avg_first_reply_min).toFixed(1)+' мин');}const count=admin?d.stats.unread:d.chats.reduce((n,c)=>n+c.unread,0);$('unread').textContent=count?'('+count+')':'';$('subtitle').textContent=admin?'Панель администратора':'Центр поддержки';$('new').hidden=admin;$('list').replaceChildren();for(const c of d.chats){clients.set(c.id,c.uid);const b=document.createElement('button');b.textContent='#'+c.id+' · '+(c.closed?'Закрыто':'Открыто')+(admin?' · '+(c.display_name||'')+(c.username?' @'+c.username:'')+' · ID '+c.uid:'')+' — '+(c.last||'').slice(0,100);if(c.unread){b.style.borderColor='#e85d68';const badge=document.createElement('span');badge.textContent=' '+c.unread;badge.style='float:right;background:#c93848;color:white;border-radius:20px;padding:2px 9px';b.append(badge)}b.onclick=()=>open(c.id).catch(err);$('list').append(b)}}
async function refresh(){if(ticket===null)return;const id=ticket,v=view;const d=await api('chats/'+id);if(v!==view||id!==ticket)return;$('form').hidden=d.closed;$('close').hidden=d.closed;const signature=id+':'+d.messages.map(m=>m.id).join(',');if(signature===rendered)return;clearPhotos();rendered=signature;const nodes=d.messages.map(m=>{const a=document.createElement('article');a.className=m.sender===(admin?'admin':'user')?'mine':'other';const s=document.createElement('small');s.textContent=(m.sender==='admin'?'Поддержка':'Пользователь')+' · '+m.created+' UTC';a.append(s,document.createElement('br'),document.createTextNode(m.body));if(m.image){const img=document.createElement('img');img.alt='Фото';img.style='display:block;max-width:100%;border-radius:10px;margin-top:8px';a.append(img);loadPhoto(m.id,img)}return a});$('messages').replaceChildren(...nodes);if(d.messages.length&&!document.hidden){await api('chats/'+id+'/seen',{last_id:d.messages[d.messages.length-1].id})}}
async function open(id){++view;clearPhotos();ticket=id;$('profile').hidden=true;$('client').hidden=!admin||!clients.has(id);$('inbox').hidden=true;$('dialog').hidden=false;$('title').textContent=id===null?'Новое обращение':'Обращение №'+id;$('messages').replaceChildren();$('form').hidden=false;$('close').hidden=id===null;$('body').value='';$('photo').value='';await refresh()}
$('search').oninput=()=>inbox().catch(err);$('filter').onchange=()=>inbox().catch(err);
$('client').onclick=async()=>{try{const id=clients.get(ticket);if(!id)return;const p=await api('client/'+id);if(clients.get(ticket)!==id)return;$('profile').hidden=false;$('profile').replaceChildren(document.createTextNode((p.name||'Клиент')+(p.username?' @'+p.username:'')+' · ID '+p.uid));for(const c of p.chats){const b=document.createElement('button');b.textContent='#'+c.id+' · '+(c.closed?'Закрыто':'Открыто')+' · '+c.created;b.style='display:block;width:100%;margin-top:8px';clients.set(c.id,id);b.onclick=()=>open(c.id).catch(err);$('profile').append(b)}}catch(e){err(e)}};
$('new').onclick=()=>open(null).catch(err);$('back').onclick=()=>inbox().catch(err);$('close').onclick=async()=>{try{if(ticket!==null&&confirm('Закрыть обращение?')){await api('chats/'+ticket+'/close',{});await refresh()}}catch(e){err(e)}};
$('form').onsubmit=async e=>{e.preventDefault();if(busy)return;busy=true;$('send').disabled=true;try{const body=$('body').value.trim();const image=await photoData($('photo').files[0]);if(!body&&!image)return;if(ticket===null){const d=await api('chats',{body,image});await open(d.id)}else{await api('chats/'+ticket,{body,image});$('body').value='';await refresh()}$('error').textContent=''}catch(e){err(e)}finally{busy=false;$('send').disabled=false}};
inbox().then(()=>{const id=Number(new URLSearchParams(location.search).get('ticket'));if(Number.isSafeInteger(id)&&id>0)return open(id)}).catch(err);setInterval(()=>{if(!document.hidden&&!busy){if(ticket!==null)refresh().catch(err);else if(!$('inbox').hidden)inbox().catch(err)}},4000);
</script></body></html>"""

# Unified administrative Mini App
@app.get('/admin',response_class=HTMLResponse)
def admin_page():
    return HTMLResponse(ADMIN_HTML,headers={'Cache-Control':'no-store'})

@app.get('/api/admin/site')
def site_report(q:str='',page:int=0,account:int=0,days:int=7,x_telegram:str=Header('')):
    from web_accounts import site_report as report
    from contextlib import closing
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    if not 0<=page<=1000000 or account<0 or account>=2**63 or days not in (1,7,30,90): raise HTTPException(422)
    with closing(db()) as c,c:
        try:
            return report(c,q.strip()[:100],page,account,days)
        except LookupError:
            raise HTTPException(404)


class SiteAdminChange(BaseModel):
    account:int
    revision:int
    action:str
    cents:int=0
    reason:str


@app.post('/api/admin/site')
def change_site_account(body:SiteAdminChange,x_telegram:str=Header('')):
    from contextlib import closing
    from web_accounts import init_site_management
    actor=support_auth(x_telegram)
    if actor!=ADMIN: raise HTTPException(403)
    reason=body.reason.strip()
    if not (0<body.account<2**63 and 1<=len(reason)<=250 and body.action in ('open','closed','auto','adjust','logout')):
        raise HTTPException(422)
    if abs(body.cents)>100000000 or (body.action=='adjust')!=bool(body.cents): raise HTTPException(422)
    with closing(db()) as c,c:
        c.execute("BEGIN IMMEDIATE")
        init_site_management(c)
        if not c.execute("SELECT 1 FROM site_accounts WHERE id=?",(body.account,)).fetchone(): raise HTTPException(404)
        c.execute("INSERT OR IGNORE INTO site_activity(account_id) VALUES (?)",(body.account,))
        updated=c.execute("UPDATE site_activity SET revision=revision+1 WHERE account_id=? AND revision=?",(body.account,body.revision))
        if not updated.rowcount: raise HTTPException(409,'Карточка изменилась')
        if body.action=='adjust':
            paid=c.execute("SELECT coalesce(sum(cents),0) FROM site_partner_deposits WHERE account_id=?",(body.account,)).fetchone()[0]
            if not c.execute("UPDATE site_activity SET adjustment=adjustment+? WHERE account_id=? AND ?+adjustment+?>=0",(body.cents,body.account,paid,body.cents)).rowcount:
                raise HTTPException(422,'Недостаточно учтённых средств')
        elif body.action=='logout':
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='site_account_sessions'").fetchone():
                c.execute("DELETE FROM site_account_sessions WHERE account_id=?",(body.account,))
        else:
            c.execute("UPDATE site_activity SET mode=? WHERE account_id=?",(body.action,body.account))
        c.execute("INSERT INTO site_admin_log(account_id,actor,action,cents,reason) VALUES (?,?,?,?,?)",
                  (body.account,actor,body.action,body.cents,reason))
    return {'ok':True}



# The website editor uses the same signed Telegram administrator authorization.
def site_text_catalog():
    mini={}
    try:
        mini=mini_copy_catalog(Path('/opt/luckyjet/index.html').read_text(encoding='utf-8'))
    except (OSError,ValueError):
        pass
    for key in partner.REGISTRATION_FIELDS.values():
        mini[key] = {"default": partner.REGISTRATION_HINT, "locale": "ru",
                     "label": "Регистрация · текст под кнопкой"}
    try:
        items=json.loads(Path('/var/www/goldenkef/.site-text-catalog.json').read_text(encoding='utf-8'))
        if not isinstance(items,dict) or not items:
            raise ValueError()
        return {**items,**mini,**partner.bot_text_catalog()}
    except (OSError,ValueError):
        return {**mini,**partner.bot_text_catalog()}

def site_text_schema(c):
    c.execute("CREATE TABLE IF NOT EXISTS site_text_override(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS site_text_revision(id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER NOT NULL)")
    c.execute("INSERT OR IGNORE INTO site_text_revision VALUES(1,0)")
    c.execute("CREATE TABLE IF NOT EXISTS site_text_audit(id INTEGER PRIMARY KEY,actor INTEGER NOT NULL,key TEXT NOT NULL,old_value TEXT,new_value TEXT,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")

@app.get('/api/admin/site-texts')
def admin_site_texts(x_telegram:str=Header('')):
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    from contextlib import closing
    fields=site_text_catalog()
    with closing(sqlite3.connect(DB,timeout=10)) as c,c:
        site_text_schema(c)
        revision=c.execute("SELECT revision FROM site_text_revision WHERE id=1").fetchone()[0]
        saved=dict(c.execute("SELECT key,value FROM site_text_override"))
        history=[dict(zip(('key','actor','created','reset'),r)) for r in c.execute("SELECT key,actor,created,new_value IS NULL FROM site_text_audit ORDER BY id DESC LIMIT 30")]
    return {'revision':revision,'fields':[dict(info,key=k,value=saved.get(k,info['default']),custom=k in saved) for k,info in fields.items()],'history':history}

class SiteTextChange(BaseModel):
    key:str
    value:str|None=None
    revision:int

@app.post('/api/admin/site-texts')
def admin_save_site_text(body:SiteTextChange,x_telegram:str=Header('')):
    actor=support_auth(x_telegram)
    if actor!=ADMIN: raise HTTPException(403)
    from contextlib import closing
    fields=site_text_catalog()
    if body.key not in fields: raise HTTPException(422,'Unknown field')
    value=body.value.strip() if body.value is not None else None
    if value is not None and (not value or any(ord(ch)<32 and ch not in "\n\t" for ch in value)):
        raise HTTPException(422,'Введите текст без управляющих символов.')
    bot_key=body.key.removeprefix("ru.bot.") if body.key.startswith("ru.bot.") else None
    if bot_key is not None and value is not None:
        try:
            partner.validate_bot_text(bot_key,value)
        except (ValueError,UnicodeError):
            raise HTTPException(422,'Invalid bot text or placeholders')
    with closing(sqlite3.connect(DB,timeout=10)) as c,c:
        c.execute('BEGIN IMMEDIATE')
        site_text_schema(c)
        if bot_key in partner.BOT_MENU_KEYS:
            new_label=value if value is not None else partner.BOT_COPY[bot_key][1]
            for other in partner.BOT_MENU_KEYS:
                if other==bot_key: continue
                row=c.execute("SELECT value FROM site_text_override WHERE key=?",("ru.bot."+other,)).fetchone()
                if new_label in (partner.BOT_COPY[other][1],row[0] if row else None):
                    raise HTTPException(422,'Menu labels must be unique')
        revision=c.execute("SELECT revision FROM site_text_revision WHERE id=1").fetchone()[0]
        if body.revision!=revision: raise HTTPException(409,'Refresh before saving')
        row=c.execute("SELECT value FROM site_text_override WHERE key=?",(body.key,)).fetchone()
        old=row[0] if row else None
        if value==fields[body.key]['default']: value=None
        if old==value: return {'ok':True,'revision':revision}
        if value is None:
            c.execute("DELETE FROM site_text_override WHERE key=?",(body.key,))
        else:
            c.execute("INSERT INTO site_text_override(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(body.key,value))
        c.execute("INSERT INTO site_text_audit(actor,key,old_value,new_value) VALUES(?,?,?,?)",(actor,body.key,old,value))
        c.execute("UPDATE site_text_revision SET revision=revision+1 WHERE id=1")
    return {'ok':True,'revision':revision+1}

@app.get('/api/admin/report')
def admin_report(section:str='stats',q:str='',days:int=7,x_telegram:str=Header('')):
    if support_auth(x_telegram)!=ADMIN: raise HTTPException(403)
    import analytics_bot as analytics
    import server_health
    from contextlib import closing
    if section=='server':
        return {'report':server_health.report()}
    if section=='settings': return admin_settings()
    with closing(analytics.database()) as c:
        if section=='stats': return {'report':analytics.summary(c),'period':admin_period(c,days)}
        if section=='events': return {'report':analytics.journal(c)}
        if section=='users':
            query=q.strip()[:100].lstrip('@').casefold()
            rows=c.execute("""SELECT ids.id,coalesce(u.active,0) active,p.display_name,p.username,a.tag
                FROM (SELECT id FROM users UNION SELECT uid FROM acquisition) ids
                LEFT JOIN users u ON u.id=ids.id LEFT JOIN telegram_profiles p ON p.uid=ids.id
                LEFT JOIN acquisition a ON a.uid=ids.id ORDER BY ids.id DESC""")
            result=[]
            for row in rows:
                if query and not any(query in str(row[k] or '').casefold() for k in ('id','display_name','username')): continue
                result.append(dict(row))
                if len(result)>=100: break
            return {'users':result}
        if section=='client' and q.isdecimal() and len(q)<=18:
            uid=int(q)
            row=c.execute('SELECT active FROM users WHERE id=?',(uid,)).fetchone()
            registered,total,paid=partner.progress(c,uid)
            current=partner.current_deposits(c,uid,partner.reset_record(c,uid))[1]
            events=[dict(r) for r in c.execute("SELECT kind,amount,currency,at FROM user_events WHERE uid=? AND kind IN ('first_deposit','repeat_deposit','reset') ORDER BY id DESC LIMIT 100",(uid,))]
            audit=[]
            if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='admin_access_audit'").fetchone():
                audit=[dict(r) for r in c.execute('SELECT admin_id,old_active,new_active,reason,created FROM admin_access_audit WHERE uid=? ORDER BY id DESC LIMIT 50',(uid,))]
            return {'report':analytics.journal(c,uid),'client':{'id':uid,'active':bool(row[0]) if row else False,'exists':row is not None,'total_usd':str(total),'current_usd':str(current),'registered':registered,'events':events,'audit':audit}}
    raise HTTPException(422)

def admin_settings():
    from contextlib import closing
    with closing(sqlite3.connect(DB)) as c:
        sources=[r[0] for r in c.execute('SELECT tag FROM acquisition_sources ORDER BY tag LIMIT 500')]
        audit=[]
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='admin_settings_audit'").fetchone():
            audit=[{'action':r[0],'created':r[1]} for r in c.execute('SELECT action,created FROM admin_settings_audit ORDER BY id DESC LIMIT 30')]
    return {'settings':{'sources':sources,'audit':audit,'partner_configured':bool(partner.status()[0])}}

class AdminSettingChange(BaseModel):
    action:str
    value:str

@app.post('/api/admin/settings')
def admin_setting_change(body:AdminSettingChange,x_telegram:str=Header('')):
    actor=support_auth(x_telegram)
    if actor!=ADMIN: raise HTTPException(403)
    import re
    from contextlib import closing
    value=body.value.strip()
    if body.action=='source':
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',value): raise HTTPException(422)
    elif body.action=='partner':
        if not partner.valid_url(value): raise HTTPException(422)
    else: raise HTTPException(422)
    with closing(sqlite3.connect(DB,timeout=10)) as c,c:
        c.execute('BEGIN IMMEDIATE')
        c.execute('CREATE TABLE IF NOT EXISTS admin_settings_audit(id INTEGER PRIMARY KEY,admin_id INTEGER NOT NULL,action TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP)')
        if body.action=='source':
            result=c.execute('INSERT OR IGNORE INTO acquisition_sources(tag) VALUES(?)',(value,))
            if not result.rowcount: return {'ok':True}
            label='Создан источник: '+value
        else:
            c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('partner_url',?)",(value,))
            label='Изменена реферальная ссылка'
        c.execute('INSERT INTO admin_settings_audit(admin_id,action) VALUES(?,?)',(actor,label))
    return {'ok':True}

class AdminAccessChange(BaseModel):
    uid:int
    active:bool
    expected:bool
    reason:str

@app.post('/api/admin/access')
def admin_change_access(body:AdminAccessChange,x_telegram:str=Header('')):
    actor=support_auth(x_telegram)
    if actor!=ADMIN: raise HTTPException(403)
    reason=body.reason.strip()
    if not 1<=len(reason)<=300: raise HTTPException(422)
    from contextlib import closing
    with closing(sqlite3.connect(DB,timeout=10)) as c,c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT active FROM users WHERE id=?',(body.uid,)).fetchone()
        if row is None: raise HTTPException(404)
        old=bool(row[0])
        if old!=body.expected: raise HTTPException(409,'Access changed; reload')
        if old==body.active: return {'ok':True}
        c.execute("""CREATE TABLE IF NOT EXISTS admin_access_audit(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,admin_id INTEGER NOT NULL,old_active INTEGER NOT NULL,new_active INTEGER NOT NULL,reason TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute('UPDATE users SET active=? WHERE id=?',(int(body.active),body.uid))
        c.execute('INSERT INTO admin_access_audit(uid,admin_id,old_active,new_active,reason) VALUES(?,?,?,?,?)',(body.uid,actor,int(old),int(body.active),reason))
    return {'ok':True}

def admin_period(c,days):
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    days=days if days in (1,7,30,90) else 7
    zone=ZoneInfo('Europe/Kyiv')
    today=datetime.now(zone).date()
    first=today-timedelta(days=days-1)
    previous=first-timedelta(days=days)
    cutoff=datetime.combine(previous,datetime.min.time(),zone).astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    def bucket():
        return {'start':set(),'registration':set(),'payer':set(),'payments':0,'usd':Decimal(0)}
    daily={str(first+timedelta(days=i)):bucket() for i in range(days)}
    current,prior=bucket(),bucket()
    sources={}
    def add(b,r):
        kind=r['kind']
        if kind in ('start','registration'): b[kind].add(r['uid'])
        elif kind in ('first_deposit','repeat_deposit'):
            b['payer'].add(r['uid'])
            if r['currency']=='USD' and r['amount'] is not None:
                try:
                    amount=Decimal(r['amount'])
                    if amount.is_finite() and amount>=0:
                        b['usd']+=amount
                        b['payments']+=1
                except (ValueError,ArithmeticError): pass
    for r in c.execute("""SELECT e.*,coalesce(a.tag,'direct') source FROM user_events e
        LEFT JOIN acquisition a ON a.uid=e.uid WHERE e.at>=? AND e.kind IN ('start','registration','first_deposit','repeat_deposit')""",(cutoff,)):
        try: day=datetime.fromisoformat(r['at']).replace(tzinfo=timezone.utc).astimezone(zone).date()
        except ValueError: continue
        if previous<=day<first: add(prior,r)
        elif first<=day<=today:
            add(current,r);add(daily[str(day)],r);add(sources.setdefault(r['source'],bucket()),r)
    def pack(b):
        return {'starts':len(b['start']),'registrations':len(b['registration']),'payers':len(b['payer']),'payments':b['payments'],'usd':float(b['usd'])}
    return {'days':days,'current':pack(current),'previous':pack(prior),'daily':[dict(date=k,**pack(v)) for k,v in daily.items()],
        'sources':sorted([dict(source=k,**pack(v)) for k,v in sources.items()],key=lambda x:(-x['starts'],-x['usd']))[:30]}

ADMIN_HTML="""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><script src="https://telegram.org/js/telegram-web-app.js"></script><style>
*{box-sizing:border-box}body{background:#101114;color:#eee;font:16px system-ui;margin:0}main{max-width:700px;margin:auto;padding:18px}h1{color:#e6ba55;margin-bottom:4px}small{color:#aaa}nav{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:20px 0}button,input,a{font:inherit;padding:12px;border-radius:12px;border:1px solid #63502c}button,a{background:#25221b;color:#e6ba55;cursor:pointer;text-decoration:none;text-align:center}button.selected{background:#d1a94f;color:#101114}input{width:100%;background:#202126;color:white}article{background:#202126;padding:16px;border-radius:14px;margin:10px 0;white-space:pre-wrap;overflow-wrap:anywhere}#error{color:#ff9999}#content button{width:100%;text-align:left;margin:5px 0} [hidden]{display:none!important}
select,textarea{width:100%;font:inherit;background:#202126;color:white;border:1px solid #63502c;border-radius:12px;padding:12px;margin:6px 0}textarea{resize:vertical}article input{margin:6px 0}
</style></head><body><main><h1>GOLDEN KEF ADMIN</h1><small>Центр управления проектом</small><nav><button data-section="stats">📊 Аналитика</button><button data-section="site">🌐 Сайт GOLDEN KEF</button><button data-section="users">👥 Пользователи</button><button data-section="events">📋 Журнал</button><button data-section="server">🛡 Сервер</button><a href="/support/admin">🎧 Поддержка</a><button data-section="settings">⚙️ Настройки</button><button data-section="news">📣 Объявления</button><button data-section="texts">✏️ Тексты сайта</button><button id="reload">↻ Обновить</button></nav><div id="period" style="display:flex;gap:6px;margin-bottom:12px"><button data-days="1">Сегодня</button><button data-days="7">7 дней</button><button data-days="30">30 дней</button><button data-days="90">90 дней</button></div><input id="search" hidden placeholder="Имя, username или ID"><div id="error"></div><div id="content"></div></main><script>
const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();const $=id=>document.getElementById(id);let section='stats',client='',seq=0,timer,days=7;
async function load(){const v=++seq;$('error').textContent='';try{if(section==='site'){await loadSite(v);return}if(section==='news'){await loadNews(v);return}if(section==='texts'){await loadTexts(v);return}const q=section==='client'?client:$('search').value;const r=await fetch('/api/admin/report?section='+section+'&q='+encodeURIComponent(q)+'&days='+days,{headers:{'X-Telegram':tg?.initData||''},cache:'no-store'});if(!r.ok)throw Error(r.status===401||r.status===403?'Доступ только администратору из Telegram.':'Ошибка загрузки: '+r.status);const d=await r.json();if(v!==seq)return;$('content').replaceChildren();if(d.settings){renderSettings(d.settings);return}if(d.period){renderPeriod(d.period)}if(d.client){renderClient(d.client)}if(d.users){for(const u of d.users){const b=document.createElement('button');b.textContent=(u.display_name||'Пользователь')+(u.username?' @'+u.username:'')+' · '+u.id+' · '+(u.active?'Доступ открыт':'Доступ закрыт');b.onclick=()=>{client=String(u.id);show('client')};$('content').append(b)}if(!d.users.length)$('content').textContent='Нет результатов'}else{const a=document.createElement('article');a.textContent=d.report;$('content').append(a)}}catch(e){if(v===seq)$('error').textContent=e.message}}
function show(s){if(s!=='site'){sitePage=0;siteAccount=0}if((section==='site')!==(s==='site'))$('search').value='';
 section=s;$('period').hidden=s!=='stats'&&!(s==='site'&&!siteAccount);$('search').hidden=s!=='users'&&!(s==='site'&&!siteAccount);$('search').placeholder=s==='site'?'Логин сайта, ID или Sub1':'Имя, username или ID';document.querySelectorAll('[data-section]').forEach(b=>b.classList.toggle('selected',b.dataset.section===s));load()}
let sitePage=0, siteAccount=0;
const siteMoney=cents=>(cents/100).toLocaleString('ru-RU',{style:'currency',currency:'USD'});
const siteActions={open:'Открыть доступ',closed:'Закрыть доступ',auto:'Вернуть авторежим',adjust:'Скорректировать сумму для доступа',logout:'Завершить все сеансы'};
async function loadSite(version){
 const params=new URLSearchParams({q:$('search').value,page:sitePage,account:siteAccount,days});
 const headers={'X-Telegram':tg?.initData||''};
 const response=await fetch('/api/admin/site?'+params,{headers,cache:'no-store'});
 if(!response.ok)throw Error('Не удалось открыть раздел сайта · '+response.status);
 const d=await response.json();if(version!==seq)return;
 const root=$('content');root.replaceChildren();
 function box(title){const node=document.createElement('article'),h=document.createElement('strong');h.textContent=title;node.append(h);root.append(node);return node}
 function line(parent,text){const p=document.createElement('p');p.textContent=text;parent.append(p)}
 function button(parent,label,fn){const b=document.createElement('button');b.textContent=label;b.onclick=fn;parent.append(b)}
 if(!d.account){
  const s=d.stats,ratio=n=>s.users?(100*n/s.users).toFixed(1)+'%':'—';
  const overview=box('Сайт · за всё время');
  line(overview,'Аккаунтов: '+s.users+' · Доступ открыт: '+s.active);
  line(overview,'Переходов на 1win с начала учёта: '+s.clicks);
  line(overview,'Регистраций на 1win: '+s.registrations+' ('+ratio(s.registrations)+' аккаунтов)');
  line(overview,'Внесли депозит: '+s.payers+' ('+ratio(s.payers)+' аккаунтов)');
  line(overview,'Платежей: '+s.payments+' · '+siteMoney(s.cents));
  const p=box('Депозиты за последние '+days+' сут.');line(p,'Плательщиков: '+d.period.payers+' · Платежей: '+d.period.payments+' · '+siteMoney(d.period.cents));
  const users=box('Аккаунты сайта');
  for(const u of d.users)button(users,u.login+' · #'+u.id+' · '+(u.active?'Доступ открыт':'Доступ закрыт')+' · '+siteMoney(u.cents),()=>{siteAccount=u.id;show('site')});
  if(!d.users.length)line(users,'Аккаунты не найдены');
  if(sitePage)button(users,'← Назад',()=>{sitePage--;load()});
  if(d.more)button(users,'Далее →',()=>{sitePage++;load()});
  return
 }
 const a=d.account;
 button(root,'← Все аккаунты сайта',()=>{siteAccount=0;show('site')});
 const card=box(a.login+' · #'+a.id);
 line(card,'Создан: '+(a.created?a.created+' UTC':'дата не записана')+' · Sub1: '+(a.click_id||'ещё не выдан'));
 line(card,'Регистрация 1win: '+(a.registered?'подтверждена':'ожидается')+' · Переходов с начала учёта: '+a.clicks);
 line(card,'Подтверждено: '+siteMoney(a.cents)+' · Корректировка: '+siteMoney(a.adjustment)+' · Для доступа: '+siteMoney(a.cents+a.adjustment));
 line(card,'Доступ '+(a.active?'открыт':'закрыт')+' · '+({auto:'автоматически',open:'выдан вручную',closed:'закрыт вручную'}[a.mode]));
 for(const [action,label] of Object.entries(siteActions)){
  if(action===a.mode)continue;
  button(card,label,async event=>{
   let cents=0;
   if(action==='adjust'){
    const raw=prompt('Изменение в USD, например 5 или -2,50');if(raw===null)return;
    if(!/^[+-]?[0-9]+([.,][0-9]{1,2})?$/.test(raw.trim())){alert('Введите сумму до цента');return}
    cents=Math.round(Number(raw.trim().replace(',','.'))*100);
   }
   const reason=prompt(label+' · '+a.login+'. Укажите причину:');if(!reason?.trim())return;
   const b=event.currentTarget;b.disabled=true;
   try{
    const r=await fetch('/api/admin/site',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({account:a.id,revision:a.revision,action,cents,reason:reason.trim()})});
    if(!r.ok)throw Error(r.status===409?'Карточка изменилась. Обновите данные.':r.status===422?'Проверьте сумму и причину изменения.':'Ошибка изменения: '+r.status);
    if(section==='site'&&siteAccount===a.id)await load();
   }catch(e){$('error').textContent=e.message}finally{b.disabled=false}
  })
 }
 const history=box('Последние платежи');for(const item of d.deposits)line(history,item.at+' UTC · '+(item.receipt==='first'?'Первый':'Повторный')+' · '+siteMoney(item.cents));if(!d.deposits.length)line(history,'Платежей пока нет');
 const log=box('Журнал действий');for(const item of d.audit)line(log,item.at+' UTC · '+siteActions[item.action]+(item.cents?' · '+siteMoney(item.cents):'')+' · '+item.reason+' · Админ '+item.actor);if(!d.audit.length)line(log,'Действий пока нет');
}


async function loadTexts(version){
 const headers={'X-Telegram':tg?.initData||''};
 const r=await fetch('/api/admin/site-texts',{headers,cache:'no-store'});
 if(!r.ok)throw Error(r.status===401||r.status===403?'Только для администратора Telegram.':r.status===503?'Сначала установите обновление публичного сайта.':'Ошибка загрузки: '+r.status);
 const d=await r.json();if(version!==seq)return;
 const root=$('content');root.replaceChildren();
 const intro=document.createElement('article');
 intro.textContent='Редактор текстов Mini App, сайта и Telegram-бота · изменения сохраняются в базе. Mini App — при повторном открытии, сайт — по таймеру. Ссылки, логика доступа и предупреждения не редактируются.';
 const locale=document.createElement('select');locale.setAttribute('aria-label','Язык');
 for(const [value,label] of [['ru','Русский'],['hi-IN','हिंदी · Индия']]){const o=document.createElement('option');o.value=value;o.textContent=label;locale.append(o)}
 const group=document.createElement('select');group.setAttribute('aria-label','Раздел сайта');
 const filter=document.createElement('input');filter.type='search';filter.placeholder='Поиск по тексту или названию';filter.setAttribute('aria-label','Поиск текста');
 const field=document.createElement('select');field.setAttribute('aria-label','Поле сайта');
 const label=document.createElement('p'),area=document.createElement('textarea');area.rows=7;area.setAttribute('aria-label','Новый текст');
 const preview=document.createElement('article');preview.hidden=true;
 const save=document.createElement('button');save.textContent='Сохранить текст';
 const reset=document.createElement('button');reset.textContent='Вернуть исходный текст';
 const feedback=document.createElement('p');feedback.setAttribute('role','status');
 let current=null;
 function display(){
  current=d.fields.find(f=>f.key===field.value);
  area.value=current?.value||'';
  if(current?.max_length)area.maxLength=current.max_length;
  else area.removeAttribute('maxlength');
  label.textContent=current?(current.custom?'Изменённый текст':'Исходный текст')+' · '+current.key+(current.placeholders?.length?' · Сохраните переменные: '+current.placeholders.map(p=>'{'+p+'}').join(', '):''):'Нет полей';
  preview.hidden=true;save.disabled=!current;reset.disabled=!current?.custom;
 }
 const groups={home:'Главная страница',profile:'Личный кабинет и вход',app:'Публичный сайт · приложение (старые поля)',mini_luckyjet:'Mini App · Lucky Jet',mini_aviator:'Mini App · Aviator',nav:'Меню',learn:'Обучение',statistics:'Статистика',history:'История',records:'Рекорды',faq:'FAQ',about:'О проекте',support:'Поддержка',bot:'Telegram-бот',stats:'Динамические показатели'};
 function options(){const selected=field.value;field.replaceChildren();const q=filter.value.trim().toLocaleLowerCase();const matches=d.fields.filter(f=>f.locale===locale.value&&(!group.value||f.key.split('.')[1]===group.value)&&(!q||[f.label,f.key,f.value,f.default].some(v=>v.toLocaleLowerCase().includes(q))));for(const f of matches){const o=document.createElement('option');o.value=f.key;o.textContent=(f.custom?'● ':'')+f.label;field.append(o)}if(matches.some(f=>f.key===selected))field.value=selected;display()}
 function setGroups(){group.replaceChildren();const all=document.createElement('option');all.value='';all.textContent='Все разделы';group.append(all);for(const key of [...new Set(d.fields.filter(f=>f.locale===locale.value).map(f=>f.key.split('.')[1]))]){const o=document.createElement('option');o.value=key;o.textContent=groups[key]||key;group.append(o)}options()}
 locale.onchange=setGroups;group.onchange=options;filter.oninput=options;field.onchange=display;
 const showPreview=document.createElement('button');showPreview.textContent='Предпросмотр';showPreview.onclick=()=>{preview.hidden=false;preview.textContent=area.value};
 area.oninput=()=>{preview.hidden=true};
 async function submit(value){
   if(!current||!confirm(value===null?'Вернуть исходный текст?':'Сохранить изменение?'))return;
   save.disabled=reset.disabled=field.disabled=locale.disabled=group.disabled=filter.disabled=area.disabled=true;
   feedback.textContent='';
   try{
     const response=await fetch('/api/admin/site-texts',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({key:current.key,value,revision:d.revision})});
     if(!response.ok)throw Error(response.status===409?'Другой сеанс изменил тексты. Нажмите Обновить.':response.status===422?(current.key.startsWith('ru.bot.')?'Проверьте длину, уникальность кнопки и обязательные переменные.':'Введите текст без управляющих символов.'):'Ошибка сохранения: '+response.status);
     const result=await response.json();d.revision=result.revision;
     current.value=value===null?current.default:value.trim();current.custom=current.value!==current.default;display();
     feedback.textContent=current.key.startsWith('ru.mini_')?'Сохранено. Переоткройте Mini App; сайт обновится по таймеру.':current.key.startsWith('ru.bot.')?'Сохранено. Новые сообщения бота используют этот текст. Для обновления меню отправьте /start.':'Сохранено. Публикация выполняется таймером сайта.';
   }catch(e){feedback.textContent=e.message}finally{field.disabled=locale.disabled=group.disabled=filter.disabled=area.disabled=false;save.disabled=!current;reset.disabled=!current?.custom}
 }
 save.onclick=()=>submit(area.value);reset.onclick=()=>submit(null);
 root.append(intro,locale,group,filter,field,label,area,showPreview,preview,save,reset,feedback);
 const audit=document.createElement('article');audit.textContent='Последние изменения';
 for(const e of d.history){const p=document.createElement('p');p.textContent=e.created+' UTC · '+e.key+' · '+(e.reset?'Сброс':'Изменение')+' · админ '+e.actor;audit.append(p)}
 root.append(audit);setGroups()
}

async function loadNews(v){
 const headers={'X-Telegram':tg?.initData||''};
 const r=await fetch('/api/admin/news',{headers,cache:'no-store'});if(!r.ok)throw Error('Ошибка загрузки: '+r.status);
 const d=await r.json();if(v!==seq)return;
 const root=$('content');root.replaceChildren();
 const form=document.createElement('article');
 const heading=document.createElement('h2');heading.textContent='Новое объявление';
 const target=document.createElement('select');target.setAttribute('aria-label','Получатели');
 for(const [value,label] of [['','Все пользователи ('+d.users+')'],['one','Конкретный пользователь']]){const o=document.createElement('option');o.value=value;o.textContent=label;target.append(o)}
 const uid=document.createElement('input');uid.placeholder='Telegram ID';uid.inputMode='numeric';uid.hidden=true;target.onchange=()=>{uid.hidden=target.value!=='one'};
 const title=document.createElement('input');title.placeholder='Заголовок';title.maxLength=100;
 const body=document.createElement('textarea');body.placeholder='Текст объявления';body.maxLength=1500;body.rows=5;
 const preview=document.createElement('button');preview.textContent='Предпросмотр';
 const pane=document.createElement('div');pane.hidden=true;
 const send=document.createElement('button');send.textContent='Подтвердить отправку';send.hidden=true;
 let draft=null;
 function invalidate(){draft=null;pane.hidden=true;send.hidden=true}
 for(const el of [target,uid,title,body])el.addEventListener('input',invalidate);
 preview.onclick=()=>{const id=uid.value.trim();if(target.value==='one'&&(!/^\\d{1,16}$/.test(id)||!Number.isSafeInteger(Number(id))||Number(id)<=0)){ $('error').textContent='Укажи корректный Telegram ID';return}if(!title.value.trim()||!body.value.trim()){ $('error').textContent='Заполни заголовок и сообщение';return}draft={uid:target.value==='one'?Number(id):null,title:title.value.trim(),body:body.value.trim()};pane.textContent=(draft.uid===null?'Все пользователи':'Telegram ID '+draft.uid)+'\\n\\n'+draft.title+'\\n'+draft.body;pane.hidden=false;send.hidden=false;$('error').textContent=''};
 send.onclick=async()=>{if(!draft||!confirm('Опубликовать объявление?'))return;send.disabled=true;try{const res=await fetch('/api/admin/news',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify(draft)});if(!res.ok)throw Error('Ошибка отправки: '+res.status);if(section==='news')await load()}catch(e){$('error').textContent=e.message}finally{send.disabled=false}};
 form.append(heading,target,uid,title,body,preview,pane,send);root.append(form);
 const history=document.createElement('h2');history.textContent='История объявлений';root.append(history);
 for(const e of d.items){const a=document.createElement('article');a.textContent=e.title+'\\n'+e.body+'\\n'+e.at+' UTC · '+(e.uid===null?'Все пользователи':'ID '+e.uid)+'\\nТекущая аудитория: '+e.recipients+' · Отмечено прочитанным: '+e.marked_read;root.append(a)}
 if(!d.items.length){const a=document.createElement('article');a.textContent='Публикаций пока нет';root.append(a)}
}
function renderSettings(p){
 const root=$('content'),a=document.createElement('article');a.textContent='Реферальная ссылка: '+(p.partner_configured?'настроена':'не настроена');root.append(a);
 async function change(action,value){if(!value||!confirm('Подтвердить изменение настройки?'))return;try{const r=await fetch('/api/admin/settings',{method:'POST',headers:{'Content-Type':'application/json','X-Telegram':tg?.initData||''},body:JSON.stringify({action,value})});if(!r.ok)throw Error('Ошибка: '+r.status);if(section==='settings')await load()}catch(e){$('error').textContent=e.message}}
 for(const [label,action,hint] of [['Изменить реферальную ссылку','partner','Полная HTTPS-ссылка'],['Создать источник трафика','source','Метка: латиница, цифры, _ или -']]){const b=document.createElement('button');b.textContent=label;b.onclick=()=>change(action,prompt(hint));root.append(b)}
 const sources=document.createElement('article');sources.textContent='Источники трафика';for(const tag of p.sources){const line=document.createElement('p');line.textContent=tag;sources.append(line)}root.append(sources);
 const audit=document.createElement('article');audit.textContent='Журнал изменений';for(const e of p.audit){const line=document.createElement('p');line.textContent=e.created+' UTC · '+e.action;audit.append(line)}root.append(audit);
}
function renderClient(p){
 const root=$('content'),a=document.createElement('article');
 const title=document.createElement('strong');title.textContent='Доступ и подтверждённые пополнения';a.append(title);
 const info=document.createElement('p');info.textContent='Доступ: '+(p.active?'открыт':'закрыт')+' · Регистрация: '+(p.registered?'да':'нет')+' · Всего USD: '+p.total_usd+' · Текущий аккаунт USD: '+p.current_usd;a.append(info);
 if(p.exists){const b=document.createElement('button');b.textContent=p.active?'Отозвать доступ':'Выдать доступ';b.onclick=async()=>{const reason=prompt('Укажите причину изменения доступа');if(!reason||!reason.trim())return;if(!confirm((p.active?'Отозвать':'Выдать')+' доступ пользователю '+p.id+'?'))return;b.disabled=true;try{const r=await fetch('/api/admin/access',{method:'POST',headers:{'Content-Type':'application/json','X-Telegram':tg?.initData||''},body:JSON.stringify({uid:p.id,active:!p.active,expected:p.active,reason:reason.trim()})});if(!r.ok)throw Error('Ошибка изменения: '+r.status);if(section==='client'&&client===String(p.id))await load()}catch(e){$('error').textContent=e.message}finally{b.disabled=false}};a.append(b)}
 root.append(a);
 for(const [name,items] of [['Пополнения и смены аккаунта',p.events],['Журнал ручных изменений доступа',p.audit]]){const box=document.createElement('article'),h=document.createElement('strong');h.textContent=name;box.append(h);if(!items.length){const x=document.createElement('p');x.textContent='Нет записей';box.append(x)}for(const e of items){const x=document.createElement('p');x.textContent=e.kind?e.at+' UTC · '+({first_deposit:'Первый депозит',repeat_deposit:'Повторный депозит',reset:'Смена аккаунта'}[e.kind]||e.kind)+(e.amount!=null?' · '+e.amount+' '+(e.currency||''):''):e.created+' UTC · '+(e.new_active?'Выдан':'Отозван')+' · Админ '+e.admin_id+' · '+e.reason;box.append(x)}root.append(box)}
}
function renderPeriod(p){
 const root=$('content'),grid=document.createElement('div');grid.style='display:grid;grid-template-columns:1fr 1fr;gap:8px';
 const labels={starts:'Пользователи /start',registrations:'Регистрации',payers:'Плательщики',usd:'Депозиты USD'};
 for(const k of Object.keys(labels)){const a=document.createElement('article');a.style='margin:0';const title=document.createElement('small');title.textContent=labels[k];const n=document.createElement('h2');n.style='color:#e6ba55;margin:8px 0';n.textContent=k==='usd'?'USD '+p.current[k].toFixed(2):p.current[k];const delta=document.createElement('small');const prev=p.previous[k];delta.textContent='Пред. период: '+(k==='usd'?'USD '+prev.toFixed(2):prev);a.append(title,n,delta);grid.append(a)}root.append(grid);
 for(const k of ['starts','registrations','usd']){const a=document.createElement('article');const title=document.createElement('strong');title.textContent=labels[k]+' по дням';a.append(title);const max=Math.max(1,...p.daily.map(d=>d[k]));const chart=document.createElement('div');chart.style='display:flex;align-items:end;gap:2px;height:110px;margin:12px 0';for(const d of p.daily){const bar=document.createElement('div');bar.style='flex:1;min-width:1px;background:#d1a94f;border-radius:3px 3px 0 0;height:'+Math.max(1,100*d[k]/max)+'%';bar.title=d.date+': '+d[k];bar.onclick=()=>{detail.textContent=bar.title};chart.append(bar)}const detail=document.createElement('small');detail.textContent=p.daily[0].date+' — '+p.daily[p.daily.length-1].date+' · нажмите на столбец';a.append(chart,detail);root.append(a)}
 const a=document.createElement('article');const title=document.createElement('strong');title.textContent='Источники трафика (текущая метка)';a.append(title);for(const s of p.sources){const line=document.createElement('p');line.textContent=s.source+' · старт '+s.starts+' · рег. '+s.registrations+' · плательщики '+s.payers+' · USD '+s.usd.toFixed(2);a.append(line)}root.append(a);
}
document.querySelectorAll('[data-days]').forEach(b=>{b.classList.toggle('selected',Number(b.dataset.days)===days);b.onclick=()=>{days=Number(b.dataset.days);document.querySelectorAll('[data-days]').forEach(x=>x.classList.toggle('selected',Number(x.dataset.days)===days));load()}});
document.querySelectorAll('[data-section]').forEach(b=>b.onclick=()=>show(b.dataset.section));$('reload').onclick=load;$('search').oninput=()=>{sitePage=0;clearTimeout(timer);timer=setTimeout(load,300)};show(['site','texts'].includes(new URLSearchParams(location.search).get('section'))?new URLSearchParams(location.search).get('section'):'stats');
</script></body></html>"""


# Standalone website sessions; never accepted by Telegram admin endpoints.
@app.post('/api/site/login')
async def site_login(request: Request):
    from web_login import verify_login, create_session
    from contextlib import closing
    from fastapi.responses import JSONResponse
    if request.headers.get('origin') != 'https://goldenkef.xyz':
        raise HTTPException(403)
    try:
        payload=await request.json()
        uid=verify_login(payload,TOKEN)
    except (ValueError,TypeError,KeyError,OverflowError):
        raise HTTPException(401,'Invalid login')
    with closing(db()) as c,c:
        c.execute('INSERT OR IGNORE INTO users(id) VALUES (?)',(uid,))
        c.execute('CREATE TABLE IF NOT EXISTS web_login_used (signature TEXT PRIMARY KEY, expires INTEGER NOT NULL)')
        c.execute('DELETE FROM web_login_used WHERE expires<?',(int(time.time()),))
        try:
            c.execute('INSERT INTO web_login_used VALUES (?,?)',(payload['hash'],int(payload['auth_date'])+301))
        except sqlite3.IntegrityError:
            raise HTTPException(401,'Login already used')
        partner.save_profile(c,uid,' '.join(str(payload[k]) for k in ('first_name','last_name') if payload.get(k)),payload.get('username'))
        raw=create_session(c,uid)
    response=JSONResponse({'ok':True},headers={'Cache-Control':'no-store'})
    response.set_cookie('__Host-gk_session',raw,max_age=86400,secure=True,httponly=True,samesite='strict',path='/')
    return response

@app.get('/api/site/profile')
def site_profile(request: Request):
    from web_login import session_user
    from contextlib import closing
    from fastapi.responses import JSONResponse
    with closing(db()) as c,c:
        uid=session_user(c,request.cookies.get('__Host-gk_session'))
        if uid is None:
            raise HTTPException(401)
        row=c.execute('SELECT id FROM users WHERE id=?',(uid,)).fetchone()
        if row is None:
            raise HTTPException(401)
    return JSONResponse({'id':uid},headers={'Cache-Control':'no-store'})

@app.post('/api/site/logout')
def site_logout(request: Request):
    from web_login import revoke_session
    from contextlib import closing
    from fastapi.responses import JSONResponse
    if request.headers.get('origin') != 'https://goldenkef.xyz':
        raise HTTPException(403)
    with closing(db()) as c,c:
        revoke_session(c,request.cookies.get('__Host-gk_session'))
    response=JSONResponse({'ok':True},headers={'Cache-Control':'no-store'})
    response.delete_cookie('__Host-gk_session',path='/',secure=True,httponly=True,samesite='strict')
    return response


# Independent website accounts; no access to Telegram identities or admin APIs.
SITE_ACCOUNT_COOKIE = '__Host-gk_account'

def site_account_response(payload, token=None):
    from fastapi.responses import JSONResponse
    from web_accounts import SESSION_COOKIE_MAX_AGE
    response=JSONResponse(payload,headers={'Cache-Control':'no-store'})
    if token:
        response.set_cookie(SITE_ACCOUNT_COOKIE,token,max_age=SESSION_COOKIE_MAX_AGE,secure=True,httponly=True,samesite='strict',path='/')
    return response

def site_account_origin(request):
    if request.headers.get('origin') != 'https://goldenkef.xyz':
        raise HTTPException(403)

def site_account_limit(request,login):
    from contextlib import closing
    # Nginx overwrites X-Real-IP; use only on loopback connections.
    peer=request.client.host if request.client else 'unknown'
    ip=request.headers.get('x-real-ip',peer) if peer in ('127.0.0.1','::1') else peer
    now=int(time.time())
    with closing(db()) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS site_account_attempts (scope TEXT NOT NULL, at INTEGER NOT NULL)')
        c.execute('CREATE INDEX IF NOT EXISTS site_attempts_at ON site_account_attempts(at)')
        c.execute('DELETE FROM site_account_attempts WHERE at<=?',(now-900,))
        for key,limit in [('ip:'+ip[:64],15),('login:'+login,8),('global',120)]:
            if c.execute('SELECT count(*) FROM site_account_attempts WHERE scope=?',(key,)).fetchone()[0]>=limit:
                raise HTTPException(429,'Too many attempts')
            c.execute('INSERT INTO site_account_attempts VALUES (?,?)',(key,now))

@app.post('/api/site/account/auth/{action}')
def site_account_auth(action: str, request: Request, payload: dict):
    from contextlib import closing
    from web_accounts import normalize_login, register, authenticate, issue_session
    site_account_origin(request)
    if action not in ('register','login'):
        raise HTTPException(404)
    try:
        login=normalize_login(payload.get('login'))
        password=payload.get('password')
        if not isinstance(password,str) or not 8<=len(password)<=128:
            raise ValueError()
    except ValueError:
        raise HTTPException(400,'Invalid credentials format')
    site_account_limit(request,login)
    try:
        with closing(db()) as c,c:
            uid=register(c,login,password) if action=='register' else authenticate(c,login,password)
            if uid is None:
                raise HTTPException(401,'Invalid credentials')
            token=issue_session(c,uid)
    except sqlite3.IntegrityError:
        raise HTTPException(409,'Login unavailable')
    return site_account_response({'login':login},token)

@app.get('/api/site/account/profile')
def site_account_profile(request: Request):
    from contextlib import closing
    from web_accounts import account_for_session
    token=request.cookies.get(SITE_ACCOUNT_COOKIE)
    with closing(db()) as c,c:
        row=account_for_session(c,token)
    if row is None:
        raise HTTPException(401)
    return site_account_response({'login':row[1], **site_progress(row[0])[1]},token)

def site_progress(account_id):
    from contextlib import closing
    from web_accounts import onboarding
    with closing(db()) as c,c:
        return onboarding(c,account_id)


@app.post('/api/site/account/partner')
def site_partner_open(request: Request):
    from contextlib import closing
    from web_accounts import account_for_session, onboarding
    site_account_origin(request)
    with closing(db()) as c,c:
        row=account_for_session(c,request.cookies.get(SITE_ACCOUNT_COOKIE))
        if not row:
            raise HTTPException(401)
        try:
            url=partner.game_partner_url(request.query_params.get('game','luckyjet'), True, '')
        except ValueError:
            raise HTTPException(422, 'Unknown game')
        if not partner.valid_url(url):
            raise HTTPException(503, 'Partner link unavailable')
        click,_=onboarding(c,row[0])
        c.execute("INSERT INTO site_activity(account_id,clicks) VALUES (?,1) ON CONFLICT(account_id) DO UPDATE SET clicks=clicks+1",(row[0],))
        c.execute("INSERT INTO settings(k,v) VALUES ('partner_clicks','1') ON CONFLICT(k) DO UPDATE SET v=CAST(v AS INTEGER)+1")
    return RedirectResponse(partner.tracked_url(url,click),status_code=303,headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer'})


@app.post('/api/site/account/logout')
def site_account_logout(request: Request):
    from contextlib import closing
    from web_accounts import end_session
    site_account_origin(request)
    with closing(db()) as c,c:
        end_session(c,request.cookies.get(SITE_ACCOUNT_COOKIE))
    response=site_account_response({'ok':True})
    response.delete_cookie(SITE_ACCOUNT_COOKIE,path='/',secure=True,httponly=True,samesite='strict')
    return response

@app.middleware("http")
async def website_app(request: Request, call_next):
    """Reuse the Mini App handlers with the identity of a signed browser session."""
    from contextlib import closing
    from fastapi.responses import JSONResponse
    from starlette.concurrency import run_in_threadpool
    import re

    prefix = '/api/site/app/'
    path = request.url.path
    if not path.startswith(prefix):
        return await call_next(request)
    route = path[len(prefix):]
    allowed = {'dashboard', 'profile', 'notifications', 'notifications/seen',
               'acquisition/open', 'partner/open', 'support-page'}
    if route not in allowed and not re.fullmatch(r'support/(?:chats(?:/[0-9]+(?:/seen|/close)?)?|images/[0-9]+|client/[0-9]+)', route):
        return JSONResponse({}, status_code=404)
    if request.method != 'GET' and request.headers.get('origin') != 'https://goldenkef.xyz':
        return JSONResponse({}, status_code=403)

    def lookup():
        from web_login import session_user
        from web_accounts import account_for_session
        with closing(db()) as conn:
            account=account_for_session(conn,request.cookies.get(SITE_ACCOUNT_COOKIE))
            if account:
                return None,account
            return session_user(conn, request.cookies.get('__Host-gk_session')),None

    uid,account = await run_in_threadpool(lookup)
    if account:
        _,progress=await run_in_threadpool(site_progress,account[0])
        if not progress['active']:
            return JSONResponse({'detail':'Подтверди регистрацию и пополнение'},status_code=403)
        if route=='dashboard' and request.method=='GET':
            try:
                result=await run_in_threadpool(dashboard_data,{'active':True,'id':None,'site_account':True}, request.query_params.get('game','luckyjet'))
            except HTTPException as exc:
                return JSONResponse({},status_code=exc.status_code)
            result['site_account']=True
        elif route=='profile' and request.method=='GET':
            def deposits():
                with closing(db()) as c:
                    return [dict(kind='deposit',amount=cents/100,currency='USD',at=at) for cents,at in c.execute(
                        "SELECT cents,at FROM site_partner_deposits WHERE account_id=? ORDER BY rowid DESC LIMIT 30",(account[0],))]
            result=dict(id=account[0],name=account[1],active=True,registered=True,
                        current_usd=progress['cents']/100,events=await run_in_threadpool(deposits))
        elif route in ('notifications','notifications/seen'):
            if (route=='notifications' and request.method!='GET') or (route.endswith('/seen') and request.method!='POST'):
                return JSONResponse({},status_code=405)
            mark=0
            if route.endswith('/seen'):
                try:
                    mark=NotificationSeen(**await request.json()).events
                except (ValueError,TypeError):
                    return JSONResponse({},status_code=422)
            def website_notifications():
                with closing(db()) as c,c:
                    c.execute("CREATE TABLE IF NOT EXISTS site_notice_seen(account_id INTEGER PRIMARY KEY,last_id INTEGER DEFAULT 0)")
                    rows=c.execute("SELECT rowid,cents,at FROM site_partner_deposits WHERE account_id=? ORDER BY rowid DESC LIMIT 100",(account[0],)).fetchall()
                    if mark>0 and rows:
                        c.execute("INSERT INTO site_notice_seen VALUES (?,?) ON CONFLICT(account_id) DO UPDATE SET last_id=max(last_id,excluded.last_id)",(account[0],min(mark,rows[0][0])))
                    seen=c.execute("SELECT last_id FROM site_notice_seen WHERE account_id=?",(account[0],)).fetchone() or (0,)
                    items=[dict(id=i,source='events',title='Пополнение подтверждено',body=f'{cents/100:.2f} USD',at=at,unread=i>seen[0]) for i,cents,at in rows]
                    return {'items':items,'unread':sum(item['unread'] for item in items)}
            result=await run_in_threadpool(website_notifications)
        elif route=='acquisition/open' and request.method=='POST':
            result={'ok':True}
        else:
            return JSONResponse({},status_code=404)
        return JSONResponse(result,headers={'Cache-Control':'no-store'})
    if uid is None:
        return JSONResponse({},status_code=401)
    if route == 'support-page' and request.method == 'GET':
        return HTMLResponse(site_support_html().replace("'/api/support/", "'/api/site/app/support/"),
                            headers={'Cache-Control':'no-store'})
    token = website_uid.set(uid)
    try:
        request.scope['path'] = '/api/' + route
        request.scope['raw_path'] = request.scope['path'].encode()
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        return response
    finally:
        website_uid.reset(token)
