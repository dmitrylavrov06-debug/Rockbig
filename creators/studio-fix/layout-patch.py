"""Update only the two classic layout sections in the installed renderers."""
from pathlib import Path
import hashlib, sys
src,out=map(Path,sys.argv[1:])
pkg=Path(__file__).resolve().parent
def section(name,start,stop,old_sha):
    current=(src/name).read_text()
    new=(pkg/Path(name).name).read_text()
    def find(text):
        if text.count(start)!=1 or text.count(stop)!=1:
            sys.exit('Неизвестная версия '+name)
        a=text.index(start)
        return a,text.index(stop,a)
    i,j=find(current)
    a,b=find(new)
    if current[i:j]!=new[a:b] and hashlib.sha256(current[i:j].encode()).hexdigest()!=old_sha:
        sys.exit('Изменено расположение элементов в '+name+'. Обновление остановлено.')
    target=out/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(current[:i]+new[a:b]+current[j:])
section('link-render.py','def auto_layout(', 'def inspect_source(', '8ddb1f36095bb2e1e09064c38626a13b90a5097ea15a22bc27762019f35c3f0a')
section('public/cut/render.js',"  ff.FS.writeFile('header.rgb',"," const bw=even(Math.min(w*scale", '27095a5f0324ed16a6a277a0753080d5f546592fe44a2d4daf7ae109a5da8894')
