"""Verify the classic auto layout with FFmpeg using a white test strip and dark footage."""
import ast, math, subprocess, sys
from pathlib import Path
source=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent/'link-render.py')
tree=ast.parse(source.read_text())
tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('auto_layout','enhance')]
exec(compile(tree,str(source),'exec'))
for w,h,src in [(540,960,'320x180'),(720,1280,'360x640'),(1080,1920,'600x660')]:
    graph=auto_layout(w,h,.5,1,False,720)
    assert graph==auto_layout(w,h,.5,1,True,720)
    graph='[0:v]null[clean];'+graph+';[base]scale=180:320:flags=area,format=gray[test]'
    raw=subprocess.check_output(['/usr/bin/ffmpeg','-v','error','-filter_complex_threads','1',
        '-f','lavfi','-i','color=black:s='+src+':r=30:d=0.5',
        '-f','lavfi','-i','color=white:s=540x64:r=30:d=0.033',
        '-filter_complex',graph,'-map','[test]','-threads','1','-f','rawvideo','pipe:1'],timeout=40)
    n=180*320
    assert len(raw)==15*n
    def at(k,x,y):return raw[n*k+y*180+x]
    for k in range(15):
        assert all(at(k,x,49)>210 for x in (18,90,161))
        assert all(at(k,x,y)<30 for x,y in [(6,49),(172,49),(90,30),(90,280),(90,302)])
    assert at(0,90,59)<140 and at(14,90,59)>145
    print('OK',w,h,'stable top strip, progress, clear margins')
