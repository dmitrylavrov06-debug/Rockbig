from pathlib import Path
import tempfile,sys,os,io,shutil
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import install as x
import subprocess
from types import SimpleNamespace as NS
realopen=open
def trial(fail):
 with tempfile.TemporaryDirectory() as t:
  t=Path(t); (t/'units').mkdir()
  x.APP=t/'app';x.DATA=t/'data';x.ENV=t/'env';x.SYSTEM=t/'units'
  conf=t/'site'; original='server { listen 443 ssl; server_name example.org; location / {return 200;} }'
  conf.write_text(original)
  def mockopen(f,mode):
   if f=='/dev/tty':return io.StringIO('https://example.org/ref\n')
   if f=='/run/lock/raketka50-install.lock':return realopen(t/'lock','a')
   return realopen(f,mode)
  def run(*cmd,**kw):
   if cmd[0]=='nginx' and fail and conf.read_text()!=original:raise RuntimeError('mock failure')
  former=Path.cwd()
  realmkdir=Path.mkdir
  saved=tempfile.mkdtemp
  def mkdir(path,*args,**kw):
   if str(path)!='/var/backups':realmkdir(path,*args,**kw)
  try:
   from contextlib import ExitStack
   with ExitStack() as stack:
    for mock in [patch.object(x,'open',mockopen,create=True),patch.object(os,'geteuid',return_value=0),patch.object(x,'live',return_value=({'BOT_TOKEN':'123456:old','ADMIN_ID':'42','DOMAIN':'example.org'},'/usr/bin/python3')),patch.object(x,'nginx_site',return_value=(conf,original,8)),patch.object(x.getpass,'getpass',return_value='654321:'+'x'*32),patch.object(x,'api',return_value={'id':654321,'is_bot':True,'username':'demo'}),patch.object(x,'source_texts',return_value={}),patch.object(x,'run',side_effect=run),patch.object(x,'output',return_value='0'),patch.object(x,'as_app'),patch.object(x,'health'),patch.object(x,'python_for',return_value='/usr/bin/python3'),patch.object(shutil,'which',return_value='binary'),patch.object(shutil,'chown'),patch.object(x.time,'sleep'),patch.object(Path,'mkdir',mkdir),patch.object(tempfile,'mkdtemp',side_effect=lambda **kw:saved(dir=t)),patch.object(subprocess,'call',return_value=0),patch.object(subprocess,'run',return_value=NS(returncode=0,stdout=b'"raketka50"'))]:stack.enter_context(mock)
    try:x.main()
    except RuntimeError as e:
     if str(e)!='mock failure' or not fail:raise
    if fail:
     assert conf.read_text()==original and not x.ENV.exists() and not x.DATA.exists() and not x.APP.exists()
    else:
     assert (x.APP/'assets/onboarding/welcome.jpg').is_file() and (x.DATA/'postback.key').exists()
     assert '/raketka50/' in conf.read_text() and x.ENV.stat().st_mode&0o077==0
  finally:os.chdir(former)
trial(False)
trial(True)
print('Simulated install and rollback OK')
