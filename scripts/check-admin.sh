#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m py_compile ./*.py
python3 - <<'PY'
import ast, pathlib, subprocess, shutil, tempfile
tree=ast.parse(pathlib.Path('main.py').read_text())
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('ADMIN_HTML','SUPPORT_HTML') for t in node.targets):
        html=ast.literal_eval(node.value)
        js=html.split('<script>')[-1].split('</script>')[0]
        if shutil.which('node'):
            with tempfile.NamedTemporaryFile(suffix='.js',mode='w') as f:
                f.write(js); f.flush()
                subprocess.run(['node','--check',f.name],check=True)
        else: print('SKIP JS syntax: node unavailable')
print('Python syntax OK')
PY
for unit in luckyjet-web luckyjet-bot luckyjet-analytics luckyjet-history luckyjet-round-view luckyjet-monitor; do
  systemctl is-active "$unit.service"
done
python3 - <<'PY'
import json, urllib.request, urllib.error, sqlite3
from contextlib import closing
base='http://127.0.0.1:8765'
def check(path, expected, body=None):
    req=urllib.request.Request(base+path,data=body,headers={'Content-Type':'application/json'} if body else {})
    try:
        with urllib.request.urlopen(req,timeout=10) as r: status=r.status
    except urllib.error.HTTPError as e: status=e.code
    assert status in expected,(path,status)
    print(path,status,'OK')
for p in ('/admin','/support','/support/admin'): check(p,{200})
for p in ('/api/admin/report','/api/admin/report?section=settings','/api/support/chats','/api/support/client/1'): check(p,{401,403})
check('/api/admin/access',{401,403},b'{"uid":1,"active":true,"expected":false,"reason":"unauthorized test"}')
check('/api/admin/settings',{401,403},b'{"action":"source","value":"unauthorized_test"}')
with closing(sqlite3.connect('file:/opt/luckyjet/data.db?mode=ro',uri=True)) as c:
    assert c.execute('PRAGMA quick_check').fetchone()[0]=='ok'
    print('SQLite quick_check OK')
print('Read-only smoke checks passed; authenticated Telegram flows require manual testing.')
PY
