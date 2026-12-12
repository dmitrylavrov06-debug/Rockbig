"""Install a fresh RAKETKA50 or update its Mini App from the first release."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

SRC = Path(__file__).resolve().parents[1]
APP = Path('/opt/raketka50')
UNITS = ('raketka50-web.service', 'raketka50-bot.service')
URL = 'http://127.0.0.1:8766'
BASE = {
    'admin_history.py': 'c487d801cbfad084609ae2613056cf543852bf565e42c113c24baf003aa439ce',
    'bootstrap.py': '3f95f8e0325ac2f82e6741ec3d8caa1d8f8e406f6ecfcab14fcac3b555c0d3a9',
    'main.py': 'af8f2f704777be41a83d8f609f21584fbc39cef7a79ab70d120de55bf46f3c41',
    'partner.py': 'a9f50240d85dc775c1750d1cff9ada98dfacfa14d636960a25e11764d65d9580',
    'index.html': 'aa550fab74d819dbaca7f8e59b442803290ef2bcdc1610ef05d5fa66d044060e',
}
# Also accept the previous release with the six Mini App covers.
PREVIOUS = {
    'partner.py': '90412172cd5f976805e306818b12ddebe16147deba7830daf938cd65d49737d4',
    'bootstrap.py': 'b8047c6b838b66d401c3e9209f7ad7b83aaa6e63419f5771ce00e621bd438ffe',
    'main.py': 'cab0d3aec5dc878d0b2a31430018dcd9fe4cd4fa58d25ee69ad3841af3c91d48',
}
ART = ['assets/stages/'+name+'.webp' for name in
       ('welcome', 'registration', 'deposit', 'access', 'account', 'aviator')]


def copy_atomic(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
    with tempfile.NamedTemporaryFile(dir=dst.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        shutil.copy2(src, tmp)
        tmp.chmod(0o644)
        tmp.replace(dst)
    finally:
        tmp.unlink(missing_ok=True)


def running():
    for unit in UNITS:
        subprocess.run(['systemctl','is-active','--quiet',unit],check=True)


def check():
    for _ in range(25):
        try:
            with urlopen(URL+'/healthz', timeout=2) as r:
                if json.load(r).get('service')=='raketka50':
                    break
        except (OSError, ValueError):
            pass
        time.sleep(.4)
    else:
        raise RuntimeError('Служба РАКЕТКА50 не отвечает.')
    for name in ART:
        with urlopen(URL+'/'+name, timeout=3) as r:
            if r.read() != (SRC/name).read_bytes():
                raise RuntimeError('Не удалось проверить '+name)
    with urlopen(URL+'/', timeout=4) as r:
        if b'/assets/stages/welcome.webp' not in r.read():
            raise RuntimeError('Служба отдаёт старую страницу.')
    running()


def restart():
    subprocess.run(['systemctl','restart',*UNITS],check=True)
    time.sleep(5)
    running()
    for unit in UNITS:
        if subprocess.check_output(['systemctl','show',unit,'-p','NRestarts','--value'],text=True).strip()!='0':
            raise RuntimeError('Служба перезапустилась: '+unit)


def update():
    changes=[]
    for name in [*ART, *BASE]:
        src, dst = SRC/name, APP/name
        if dst.resolve()!=dst or not src.is_file():
            raise RuntimeError('Проверьте путь '+name)
        if name in BASE:
            if name.endswith('.py'):
                compile(src.read_bytes(), name, 'exec')
        elif src.read_bytes()[8:12]!=b'WEBP':
            raise RuntimeError('Ошибка файла '+name)
        if dst.is_file() and src.read_bytes()==dst.read_bytes():
            continue
        if name in BASE:
            if not dst.is_file() or hashlib.sha256(dst.read_bytes()).hexdigest() not in (BASE[name], PREVIOUS.get(name)):
                raise RuntimeError('Файл отличается от первой версии, обновление отменено: '+str(dst))
        elif dst.exists():
            raise RuntimeError('Уже есть другая картинка: '+str(dst))
        changes.append(name)
    if not changes:
        check()
        print('Обновление РАКЕТКА50 уже установлено.')
        return
    running()
    backup=Path(tempfile.mkdtemp(prefix='raketka50-mini-',dir='/var/backups'))
    print('Резервная копия файлов Mini App:',backup,flush=True)
    for name in changes:
        if (APP/name).exists():
            copy_atomic(APP/name,backup/name)
    applied=[]
    try:
        for name in changes:
            applied.append(name)
            copy_atomic(SRC/name,APP/name)
        restart()
        check()
    except BaseException:
        print('Проверка не пройдена. Возвращаю прежние файлы.',file=sys.stderr)
        for name in reversed(applied):
            if (backup/name).exists():
                copy_atomic(backup/name,APP/name)
            else:
                (APP/name).unlink(missing_ok=True)
        restart()
        raise
    print('Бот и Mini App РАКЕТКА50 обновлены. Все шесть обложек доступны.')


def main():
    if os.geteuid()!=0:
        raise RuntimeError('Запустите от root.')
    if not APP.exists():
        os.execv(sys.executable,[sys.executable,str(SRC/'install.py')])
    os.umask(0o022)
    with open('/run/lock/raketka50-install.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        update()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        sys.exit('Обновление не завершено. '+str(exc))
