"""Run with Python Playwright, Chromium and Node 24. Uses a disposable local database."""
from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import tempfile,os,secrets,subprocess
base=Path(__file__).resolve().parent
url="http://127.0.0.1:25890"
pw=secrets.token_hex(18)
with tempfile.TemporaryDirectory() as db,sync_playwright() as p:
 server=subprocess.Popen(['node','server.mjs'],cwd=base,env=dict(os.environ,DATA=db,PORT='25890',ORIGIN=url,STUDIO_SECRET=secrets.token_hex(30),ADMIN_INIT=pw),stdout=subprocess.PIPE)
 try:
  assert b'ready' in server.stdout.readline()
  b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--disable-dev-shm-usage'])
  a=b.new_page()
  def post(page,api,data):
   r=page.request.post(url+'/api/'+api,headers={'Origin':url},data=data)
   assert r.ok,(api,r.status,r.text())
   return r.json()
  post(a,'login',dict(login='admin',password=pw))
  code=post(a,'invite',{})['code']
  u=b.new_page(viewport=dict(width=360,height=800),has_touch=True,is_mobile=True)
  u.set_default_timeout(6000)
  errs=[]
  u.on('pageerror',lambda e:errs.append(str(e)))
  def btn(label):return u.get_by_role('button',name=label,exact=True)
  def pick(s):return u.locator(s)
  u.goto(url+'/cabinet#join')
  for k,v in [('code',code),('login','testcreator'),('password',pw)]:pick('[name='+k+']').fill(v)
  btn('Создать аккаунт').tap()
  pick('[name=username]').fill('https://t.me/testcreator')
  pick('[name=channel]').fill('instagram.com/testcreator')
  btn('Зарегистрироваться').tap()
  expect(u.get_by_role('alert')).to_contain_text('страну')
  native=pick('select[name=country]')
  assert native.count()==1
  codes=native.locator('option').evaluate_all('opts=>opts.map(o=>o.value).filter(Boolean)')
  assert len(codes)==57 and 'KZ' not in codes
  assert pick('[name=country]').count()==1
  for w in [320,360,412]:
   u.set_viewport_size(dict(width=w,height=780))
   assert u.evaluate('document.documentElement.scrollWidth<=innerWidth')
  for c in codes:
   native.select_option(c)
   assert native.input_value()==c
   assert native.evaluate('el=>new FormData(el.form).get("country")')==c
  print('all 57 native options and form values PASS')
  btn('Поиск').tap()
  field=pick('.countrySearch input')
  field.fill('Казахстан')
  assert native.input_value()=='' and pick('.countryRows button').count()==0
  field.fill('рф')
  expect(native).to_have_value('RU')
  pick('.countryRows button').first.tap()
  expect(native).to_have_value('RU')
  btn('Поиск').tap()
  field.fill('ukr')
  pick('.countryRows button').first.tap()
  expect(native).to_have_value('UA')
  btn('Поиск').tap()
  field.fill('abcdef')
  btn('Закрыть').tap()
  expect(native).to_have_value('UA')
  btn('EN').tap()
  assert native.evaluate('el=>el.selectedOptions[0].text')=='Ukraine'
  btn('RU').tap()
  pick('[name=consent]').check()
  btn('Поиск').tap()
  field.fill('Беларусь')
  expect(native).to_have_value('BY')
  field.fill('Украина')
  expect(native).to_have_value('UA')
  with u.expect_request(lambda r:r.url.endswith('/api/studio') and r.method=='POST') as submit:
   btn('Зарегистрироваться').tap()
  assert submit.value.post_data_json['country']=='UA'
  expect(pick('h1')).to_have_text('Обзор')
  u.reload()
  btn('Профиль').tap()
  expect(native).to_have_value('UA')
  btn('Поиск').tap()
  field.fill('PL')
  field.press('Enter')
  expect(native).to_have_value('PL')
  pick('[name=consent]').check()
  btn('Сохранить профиль').tap()
  expect(u.get_by_role('status')).to_be_visible()
  u.reload()
  expect(native).to_have_value('PL')
  assert not errs,errs
  print('exact name + immediate submit, search by code, touch, reselect, language, profile reload PASS')
  a.goto(url+'/cabinet#profile')
  a.locator('select[name=country]').select_option('UA')
  expect(a.locator('select[name=country]')).to_have_value('UA')
  print('admin registration PASS')
  b.close()
 finally:
  server.terminate();server.wait(timeout=5)
