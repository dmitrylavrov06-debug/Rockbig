import json, math, subprocess
from pathlib import Path
BASE=Path(__file__).resolve().parent

def graph(src,container,offset,d,start,audio,brand=True,mask=None,width=None,height=None):
    mask=mask or {'mode':'auto'}
    if not width:
        probe=json.loads(subprocess.check_output(['/usr/bin/ffprobe','-v','error','-protocol_whitelist','file',
         '-f',container,'-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation',
         '-of','json',src],timeout=30))['streams'][0]
        width,height=probe['width'],probe['height']
        if any(abs(s.get('rotation',0))%180==90 for s in probe.get('side_data_list',[])):
            width,height=height,width
    raw=b''
    if mask.get('mode','auto')=='auto':
        raw=subprocess.check_output(['/usr/bin/ffmpeg','-v','error','-nostdin','-max_alloc','268435456',
            '-threads','1','-filter_threads','1','-protocol_whitelist','file','-f',container,'-ss',str(offset),
            '-t',str(d),'-i',src,'-map','0:v:0','-an','-vf','fps=3,scale=192:108:flags=area,format=gray',
            '-threads','1','-f','rawvideo','pipe:1'],timeout=360)
        if len(raw)>192*108*(math.ceil(d*3)+3): raise ValueError('samples')
    info=dict(width=width,height=height,duration=d,start=start,brand=brand,audio=audio,mask=mask,offset=offset)
    return json.loads(subprocess.check_output([BASE/'node',BASE/'public/cut/r50fx.js','--graph',json.dumps(info)],
        input=raw,timeout=35))
