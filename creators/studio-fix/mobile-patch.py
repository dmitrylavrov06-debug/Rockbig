"""Upgrade the installed Studio bundle without rebuilding unrelated components."""
import hashlib
from pathlib import Path
import sys

src, out = map(Path,sys.argv[1:])
pkg = Path(__file__).resolve().parent
def read(name):
    return (pkg/name).read_text()
def check(value, digest):
    if hashlib.sha256(value.encode()).hexdigest()!=digest:
        sys.exit('Другая версия редактора. Файлы не изменены.')
def replace(value, start, after, digest, name):
    if value.count(start)!=1:
        sys.exit('Не найдена ожидаемая версия '+name)
    i=value.index(start)
    j=value.index(after,i)
    check(value[i:j],digest)
    return value[:i]+read(name)+value[j:]
def save(name, data):
    path=out/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(data)

client=(src/'public/client.js').read_text()
worker=(src/'public/cut/render.js').read_text()
pilot=src/'autopilot/app.js'
prefix=read('transfer.js')+';\n'+read('mask-ui.js')+';\n'
if client.startswith(prefix) and worker==read('render.js') and (not pilot.exists() or pilot.read_text()==prefix+read('app.js')):
    print('Обновление уже установлено.')
    sys.exit(0)
check(worker,'5a04b7e94612ac42154d40300dc7ddd773d3a25afef2b24363de155524d41e58')
save('public/cut/render.js',read('render.js'))
old=client[:11354]
check(old,'9c4d7881b0aef452aa526bbd0a7cbd68f7db3393f736e55d5f5e4828e23afbff')
client=prefix+client[len(old):]
client=replace(client,'// Hook implementation inside the compiled ShareVideo closure.','function te(F,qe=se)',
    '888707fc2dc71814f99374f80fc5648baae77fc924fae51c2bc5cba6557ccf73','share-body.js')
client=replace(client,'async function ba(){\n if(x||pending)return','return(0,de.jsxs)("section",{className:"postBox"',
    '75df57e043709621b772ec6b5a062e691121b13a3a991918f0061e013368d16e','share-action.js')
marker='!x&&!p&&(0,de.jsxs)("small",{children:[o('
if client.count(marker)!=1:
    sys.exit('Неизвестная версия кнопки отправки.')
save('public/client.js',client.replace(marker,'(0,de.jsx)("div",{ref:mobileBox}),'+marker))
if pilot.exists():
    text=pilot.read_text()
    if not text.startswith(old):
        sys.exit('Другая версия Автопилота.')
    check(text[len(old):],'e2745e0f9ee4490ef05f5be61bacfee18f1e72cc384227c2010a0fd35c832d23')
    save('autopilot/app.js',prefix+read('app.js'))
