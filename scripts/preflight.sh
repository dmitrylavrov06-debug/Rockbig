#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v node >/dev/null || { echo "Node.js required for JavaScript validation; install nodejs"; exit 1; }
python3 -m py_compile ./*.py scripts/monitor-history.py scripts/backup-databases.py scripts/publish-round-view.py scripts/build-public-site.py
python3 - <<'PY'
import ast, pathlib, subprocess, tempfile
from html.parser import HTMLParser
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active=False
        self.parts=[]
        self.scripts=[]
    def handle_starttag(self, tag, attrs):
        if tag=='script':
            a=dict(attrs)
            self.active='src' not in a and a.get('type','').lower() in ('','text/javascript','application/javascript','module')
            self.parts=[]
    def handle_data(self,data):
        if self.active: self.parts.append(data)
    def handle_endtag(self,tag):
        if tag=='script' and self.active:
            self.scripts.append(''.join(self.parts))
            self.active=False
pages={'index.html':pathlib.Path('index.html').read_text()}
tree=ast.parse(pathlib.Path('main.py').read_text())
for n in tree.body:
    if isinstance(n,ast.Assign):
        for t in n.targets:
            if isinstance(t,ast.Name) and t.id in ('ADMIN_HTML','SUPPORT_HTML'):
                pages[t.id]=ast.literal_eval(n.value)
for required in ('ADMIN_HTML','SUPPORT_HTML'):
    if required not in pages: raise SystemExit('Missing '+required)
for name,html in pages.items():
    parser=Scripts()
    parser.feed(html)
    if not parser.scripts: raise SystemExit('No inline scripts: '+name)
    for js in parser.scripts:
        with tempfile.NamedTemporaryFile(suffix='.js',mode='w') as f:
            f.write(js);f.flush()
            subprocess.run(['node','--check',f.name],check=True)
    print(name,'JavaScript OK')
print('Preflight passed')
PY

# Build the public site using an isolated temporary text database.
python3 -m unittest discover -s tests -p 'test_hi_in_site.py'
python3 -m unittest discover -s tests -p 'test_site_text_editor.py'

python3 -m unittest discover -s tests -p 'test_bot_text_editor.py'

python3 -m unittest discover -s tests -p 'test_aviator_site.py'

python3 -m unittest discover -s tests -p 'test_aviator_import.py'

python3 -m py_compile scripts/probe-aviator.py

python3 -m unittest discover -s tests -p 'test_aviator_observer.py'

python3 -m unittest discover -s tests -p 'test_aviator_export.py'

python3 -m unittest discover -s tests -p 'test_aviator_web_history.py'

python3 -m unittest discover -s tests -p 'test_aviator_historical_model.py'
