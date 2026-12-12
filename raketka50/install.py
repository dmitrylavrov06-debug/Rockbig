"""One-time side-by-side installation of RAKETKA50 for Rockbig on Ubuntu."""
import fcntl, getpass, grp, json, os, pwd, re, secrets, shutil, socket, sqlite3
import subprocess as sp
import sys, tempfile, time
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit

SRC=Path(__file__).resolve().parent
APP=Path('/opt/raketka50')
DATA=Path('/var/lib/raketka50')
ENV=Path('/etc/raketka50.env')
SYSTEM=Path('/etc/systemd/system')
ACCOUNT='raketka50'
UNITS=('raketka50-web','raketka50-bot')
PORT=8766
LOCATION="""
    # RAKETKA50 independent Telegram app
    location = /raketka50 { return 308 /raketka50/$is_args$args; }
    location ^~ /raketka50/ {
        proxy_pass http://127.0.0.1:8766/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header Cookie "";
        client_max_body_size 12m;
        proxy_cache off;
        access_log off;
    }
"""
def require(ok,why):
    if not ok: raise RuntimeError(why)

def run(*cmd,**kw):
    return sp.run(cmd, check=True, **kw)

def output(*cmd):
    return sp.check_output(cmd,text=True).strip()

def live(unit):
    pid=int(output("systemctl","show",unit,"-p","MainPID","--value"))
    require(pid>0,"Сначала проверьте службу "+unit)
    proc=Path('/proc')/str(pid)
    variables={}
    for part in (proc/'environ').read_bytes().split(b'\0'):
        key,_,val=part.partition(b'=')
        if key in (b'DOMAIN',b'ADMIN_ID',b'BOT_TOKEN',b'VIRTUAL_ENV'):
            variables[key.decode()]=val.decode()
    cmd=(proc/'cmdline').read_bytes().split(b'\0')[0].decode()
    return variables,cmd

def find_server(conf,host):
    # Offset-preserving mask for comments and quoted braces.
    masked=re.sub(r'''(?m)"(?:\\.|[^"\\])*"|'[^']*'|#[^\n]*|\$\{[^}]*\}''',
        lambda m: ' '*len(m[0]) if m[0][0]=='#' else m[0].replace('{',' ').replace('}',' '),conf)
    results=[]
    for opening in re.finditer(r'(?m)^\s*server\s*\{',masked):
        depth=1
        for x in re.finditer(r'[{}]',masked[opening.end():]):
            depth+=1 if x[0]=='{' else -1
            if not depth:
                contents=masked[opening.end():opening.end()+x.start()]
                names=[n.strip("'\"").lower() for line in re.findall(r'\bserver_name\s+([^;]+);',contents) for n in line.split()]
                if host in names and re.search(r'\blisten\s+(?:[^;\s]*:)?443(?:\s|;)',contents):
                    require('/raketka50' not in contents,"В блоке Nginx уже есть /raketka50. Ничего не заменено.")
                    results.append(opening.end())
                break
    return results

def nginx_site(host):
    data=output("nginx","-T")
    sites=[]
    for name in re.findall(r'^# configuration file (/.+):$',data,re.M):
        p=Path(name).resolve()
        if not p.is_file() or not p.is_relative_to('/etc/nginx'):continue
        t=p.read_text()
        for pos in find_server(t,host): sites.append((p,t,pos))
    require(len(sites)==1, f"Не найден единственный блок server_name {host} с listen 443 в /etc/nginx. Изменений нет.")
    return sites[0]

def new_config(path,text):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(text.encode()); f.flush(); os.fsync(f.fileno())
        os.fchown(f.fileno(),path.stat().st_uid,path.stat().st_gid)
        os.fchmod(f.fileno(),path.stat().st_mode & 0o777)
    os.replace(f.name,path)

def api(token,method):
    try:
        with urlopen("https://api.telegram.org/bot"+token+"/"+method,timeout=12) as f:
            return json.load(f)['result']
    except Exception:
        raise RuntimeError("Не удалось проверить "+method+". Проверьте новый токен и соединение с Telegram.") from None

def source_texts():
    from partner import promo_copy
    old=Path('/opt/luckyjet/data.db')
    if not old.is_file(): return {}
    with closing(sqlite3.connect(old.as_uri()+'?mode=ro',uri=True,timeout=3)) as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_text_override'").fetchone(): return {}
        texts={}
        for k,v in c.execute("SELECT key,value FROM site_text_override WHERE key GLOB 'ru.bot.*'"):
            if re.search(r'(?i)https?://|@\w+|t\.me/',v): continue
            v=re.sub(r'(?i)GOLDEN\s+KEF','РАКЕТКА50',v)
            texts[k]=re.sub(r'(?i)GOLDENKEF','RAKETKA50',promo_copy(v))
        return texts

def as_app(cmd, **kwargs):
    return run('runuser','-u',ACCOUNT,'--','env','-i','HOME='+str(DATA),'PATH=/usr/local/bin:/usr/bin:/bin','PYTHONDONTWRITEBYTECODE=1','LANG=C.UTF-8',*cmd,cwd=APP,**kwargs)

def python_for(preferred,env,modules):
    options=[preferred]
    if env.get('VIRTUAL_ENV'):options.append(env['VIRTUAL_ENV']+'/bin/python')
    options.extend(['/opt/luckyjet/venv/bin/python','/opt/luckyjet/.venv/bin/python','/opt/luckyjet-venv/bin/python','/usr/local/bin/python3','/usr/bin/python3'])
    for exe in dict.fromkeys(options):
        if not re.fullmatch(r'/[\w./-]+/python[\d.]*',exe) or not Path(exe).is_file() or exe.startswith(('/root/','/home/')):continue
        try:
            as_app([exe,'-c',modules],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            return exe
        except sp.CalledProcessError:pass

def service(exe,args,groups):
    return f"""[Unit]
Description=RAKETKA50 {args.split()[0]}
After=network-online.target
Wants=network-online.target

[Service]
User=raketka50
Group=raketka50
SupplementaryGroups={groups}
WorkingDirectory=/opt/raketka50
EnvironmentFile=/etc/raketka50.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart={exe} {args}
Restart=on-failure
RestartSec=5
UMask=0077
ProtectSystem=strict
ReadWritePaths=/var/lib/raketka50
InaccessiblePaths=-/opt/luckyjet/data.db -/var/lib/luckyjet-admin
ProtectHome=true
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
"""

def health(url,delay=20):
    for _ in range(delay):
        try:
            with urlopen(url,timeout=3) as f:
                if json.load(f).get('service')=='raketka50':return
        except Exception:pass
        time.sleep(1)
    raise RuntimeError('Нет ответа РАКЕТКА50 по адресу '+url)

def main():
    require(os.geteuid()==0,'Запустите от root.')
    os.umask(0o077)
    lock=open('/run/lock/raketka50-install.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    units=[SYSTEM/(n+'.service') for n in UNITS]
    for path in [APP,DATA,ENV,*units]:
        require(not path.exists() and not path.is_symlink(),str(path)+' уже существует. Повторная установка не требуется, файлы сохранены.')
    for binary in ('nginx','systemctl','runuser','useradd','curl'):
        require(shutil.which(binary),'Не найдена утилита '+binary)
    bot,botpy=live('luckyjet-bot')
    web,webpy=live('luckyjet-web')
    host=bot.get('DOMAIN','').lower().strip().removeprefix('https://').rstrip('/')
    require(re.fullmatch(r'[a-z0-9.-]+',host) and '.' in host,'Нет корректного DOMAIN в luckyjet-bot.')
    admin=bot.get('ADMIN_ID','')
    require(admin.isdecimal() and int(admin)>0,'Не найден ADMIN_ID в luckyjet-bot.')
    require(bot.get('BOT_TOKEN'),'Не найден токен действующего бота для проверки различий.')
    site,old,pos=nginx_site(host)
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        sock.bind(('127.0.0.1',PORT))
    print('Адрес https://'+host+'/raketka50/  ·  Nginx '+str(site))
    with open('/dev/tty','r') as tty, open('/dev/tty','w') as display:
        token=getpass.getpass('Новый токен РАКЕТКА50 из @BotFather (ввод скрыт): ',stream=display).strip()
        require(re.fullmatch(r'[1-9][0-9]{4,15}:[A-Za-z0-9_-]{25,100}',token),'Неверный формат токена.')
        require(token.split(':')[0]!=bot['BOT_TOKEN'].split(':')[0],'Это токен GOLDEN KEF, установка остановлена.')
        me=api(token,'getMe')
        require(me.get('is_bot') and str(me['id'])==token.split(':')[0],'Токен не прошёл проверку.')
        require(not api(token,'getWebhookInfo').get('url'),'Этот бот уже использует webhook. Он не изменён.')
        print('Новый бот @'+me['username']+'. Администратор тот же, что у GOLDEN KEF.')
        print('Новая партнёрская HTTPS-ссылка без sub1 или Enter для настройки позже через /admin:',file=display,flush=True)
        link=tty.readline().strip()
    if link:
        parts=urlsplit(link)
        require(parts.scheme=='https' and parts.hostname and '.' in parts.hostname and not parts.username and not parts.password and len(link)<=2048 and not re.search(r'\s|[?&]sub(?:1|id)=',link,re.I),'Нужна базовая HTTPS-ссылка без sub1 или subid.')
    payload={'link':link,'texts':source_texts()}
    Path('/var/backups').mkdir(parents=True,exist_ok=True)
    backup=Path(tempfile.mkdtemp(dir='/var/backups',prefix='raketka50-nginx-'))
    shutil.copy2(site,backup/'site.conf')
    (backup/'original-path').write_text(str(site))
    print("Резервная копия Nginx:",backup)
    new=old[:pos]+LOCATION+old[pos:]
    made_user=False
    config=False
    service_files=False
    try:
        try:pwd.getpwnam(ACCOUNT)
        except KeyError:
            run("useradd","--system","--user-group","--home-dir",str(DATA),"--no-create-home","--shell","/usr/sbin/nologin",ACCOUNT)
            made_user=True
        require(made_user,'Системное имя raketka50 занято. Прежние файлы не изменены.')
        APP.mkdir();APP.chmod(0o755)
        DATA.mkdir(mode=0o700)
        for f in SRC.iterdir():
            if f.name in ('install.py','__main__.py') or f.suffix not in ('.py','.html'):continue
            shutil.copyfile(f,APP/f.name)
            (APP/f.name).chmod(0o644)
        shutil.copytree(SRC/'assets',APP/'assets')
        for p in (APP/'assets').rglob('*'):p.chmod(0o755 if p.is_dir() else 0o644)
        (APP/'assets').chmod(0o755)
        (DATA/'postback.key').write_text(secrets.token_hex(32))
        for path in [DATA,DATA/'postback.key']:shutil.chown(path,ACCOUNT,ACCOUNT)
        env=f"BOT_TOKEN={token}\nADMIN_ID={admin}\nDOMAIN={host}\n"
        ENV.write_text(env);ENV.chmod(0o600)
        b=python_for(botpy,bot,'import aiogram')
        w=python_for(webpy,web,'import uvicorn,fastapi,pydantic')
        if not b or not w:
            print('Создаю отдельную среду Python для РАКЕТКА50…')
            code=sp.call(['/usr/bin/python3','-m','venv',str(APP/'venv')])
            require(code==0,'Для отдельной среды установите пакет python3-venv и повторите команду.')
            for parent in [APP/'venv',APP/'venv/bin']:parent.chmod(0o755)
            b=w=str(APP/'venv/bin/python')
            oldmask=os.umask(0o022)
            try:run(b,'-m','pip','install','--disable-pip-version-check','aiogram>=3.15,<4','fastapi>=0.115,<1','uvicorn>=0.30,<1')
            finally:os.umask(oldmask)
            run('chmod','-R','a+rX',str(APP/'venv'))
        as_app([b,'bootstrap.py'],input=json.dumps(payload),text=True)
        for exe,mods in [(b,'admin_history,support'),(w,'main,analytics_bot')]:
            as_app([exe,'-c','import os;os.environ.update(ADMIN_ID="1",DOMAIN="example.org",BOT_TOKEN="test");import '+mods])
        groups=set()
        for d in ('/var/lib/luckyjet-history','/var/lib/aviator-history'):
            for path in (Path(d),Path(d)/'latest.json',Path(d)/'round-view.json'):
                if path.exists():
                    group=grp.getgrgid(path.stat().st_gid).gr_name
                    if group in ('luckyjet','luckyjet-history','jetcollector','aviator-history','aviator','jet-monitor'):groups.add(group)
        service_files=True
        for dest,exe,args in [(units[0],w,'-m uvicorn main:app --host 127.0.0.1 --port 8766 --no-access-log'),(units[1],b,'bot.py')]:
            dest.write_text(service(exe,args,' '.join(sorted(groups))));dest.chmod(0o644)
        run('systemctl','daemon-reload')
        run('systemctl','start',UNITS[0])
        health('http://127.0.0.1:8766/healthz')
        require(site.read_text()==old,'Конфигурация Nginx успела измениться.')
        new_config(site,new)
        config=True
        run('nginx','-t')
        run('systemctl','reload','nginx')
        url='https://'+host+'/raketka50/'
        for attempt in range(6):
            chk=sp.run(['curl','--noproxy','*','-fsS','--max-time','4','--resolve',host+':443:127.0.0.1',url+'healthz'],capture_output=True)
            if chk.returncode==0 and b'"raketka50"' in chk.stdout:break
            time.sleep(1)
        else:health(url+'healthz',3)
        run('systemctl','enable','--now',*UNITS)
        time.sleep(7)
        for u in (*UNITS,'luckyjet-bot','luckyjet-web'):
            run('systemctl','is-active','--quiet',u)
        for u in UNITS:require(output('systemctl','show',u,'-p','NRestarts','--value')=='0','Перезапуски службы '+u)
        print('РАКЕТКА50 установлена: @'+me['username'],url)
        print('Откройте /start и /admin. Для новой кампании настройте отдельные адреса /postbacks. Не заменяйте адреса GOLDEN KEF.')
        for folder,name in [('luckyjet-history','round-view.json'),('aviator-history','latest.json')]:
            location='/var/lib/'+folder+'/'+name
            if sp.call(['runuser','-u',ACCOUNT,'--','test','-r',location])!=0 and not groups:
                print('Проверьте доступность источника истории:',location)
        if not link:print('Ссылка не задана. Откройте /admin → Партнёрская ссылка.')
    except BaseException:
        if config:
            if site.read_text()==new:
                new_config(site,old)
                run('nginx','-t')
                run('systemctl','reload','nginx')
            else: print("Конфигурация изменена другим процессом. Проверьте её вручную.",backup)
        if service_files:
            sp.run(['systemctl','disable','--now',*UNITS])
            for unit in units:unit.unlink(missing_ok=True)
            sp.run(['systemctl','daemon-reload'])
        if made_user:
            for folder in (APP,DATA):
                if folder.exists():shutil.move(str(folder),str(backup/folder.name))
            if ENV.exists():ENV.unlink()
            sp.run(['userdel',ACCOUNT])
        raise

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print("Установка не завершена:",exc,file=sys.stderr)
        sys.exit(1)
