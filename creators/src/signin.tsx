import {useState,useEffect} from 'react'
import Logo from './app/brand'
import {useLang} from './app/lang'
export function SignIn(){
 const {t,en,toggle}=useLang()
 const [join,setJoin]=useState(location.hash==='#join'),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 useEffect(()=>{
  function hashChanged(){setJoin(location.hash==='#join');setError('')}
  window.addEventListener('hashchange',hashChanged)
  return ()=>window.removeEventListener('hashchange',hashChanged)
 },[])
 return <div className="desk loginPage"><header><div className="deskBar"><Logo/><button onClick={toggle} className="locale">{en?'RU':'EN'}</button></div></header>
 <main className="deskBody narrow"><div className="sheet">
 <h3>{join?t('Регистрация по приглашению','Join by invitation'):t('Вход в кабинет','Sign in')}</h3>
 <p>{join?t('Введи одноразовый код от администратора и придумай логин и пароль.','Enter your invitation code and choose a username and password.'):t('Закрытая программа для авторов','Private creator program')}</p>
 <form noValidate key={String(join)} onSubmit={async e=>{
 e.preventDefault()
 const f=new FormData(e.currentTarget)
 const data={login:String(f.get('login')||'').trim(),password:String(f.get('password')||''),code:String(f.get('code')||'').replace(/\s/g,'').toLowerCase()}
 if(join&&!/^[a-f0-9]{32}$/.test(data.code))return setError(t('Вставь все 32 знака кода приглашения из раздела «Авторы».','Paste the entire 32-character invitation code from Authors.'))
 if(!/^[a-zA-Z0-9_]{3,32}$/.test(data.login))return setError(t('Логин должен содержать от 3 до 32 латинских букв, цифр или знаков подчёркивания. Введи его без @.','Use 3–32 letters A–Z, numbers or underscores for your username. Leave out @.'))
 if(data.password.length<12||data.password.length>128)return setError(t('Пароль должен содержать от 12 до 128 символов.','Enter a password with 12–128 characters.'))
 setBusy(true);setError('')
 try{
 const resp=await fetch(join?'/api/register':'/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
 if(resp.ok){location.replace('/cabinet');return}
 if(resp.status>=500)return setError(t('Ошибка сервера. Попробуй позже.','Server error. Try again later.'))
 setError(resp.status===429?t('Слишком много попыток. Попробуй позже.','Too many attempts. Try again later.'):join?t('Логин занят или код недействителен. Если аккаунт уже создан, нажми «Уже есть аккаунт» и войди. Иначе проверь логин и одноразовый код.','The username is taken or the code is invalid. If you have already created an account, sign in to finish your profile.'):t('Неверный логин или пароль.','Incorrect username or password.'))
 }catch{setError(t('Нет связи с сервером.','Server unavailable.'))}finally{setBusy(false)}
 }}>
 {join&&<label>{t('Код приглашения','Invitation code')}<input name="code" autoCapitalize="none" spellCheck={false} required maxLength={120} autoComplete="off"/></label>}
 <label>{t('Логин','Username')}<input name="login" required pattern="[a-zA-Z0-9_]{3,32}" autoCapitalize="none" autoComplete="username"/>{join&&<small>{t('От 3 до 32 латинских букв, цифр или знаков подчёркивания.','Use 3–32 letters A–Z, numbers or underscores.')}</small>}</label>
 <label>{t('Пароль','Password')}<input type="password" name="password" autoComplete={join?'new-password':'current-password'} minLength={12} maxLength={128} required/>{join&&<small>{t('Не менее 12 символов.','At least 12 characters.')}</small>}</label>
 {error&&<span role="alert">{error}</span>}
 <button disabled={busy} className="primary">{join?t('Создать аккаунт','Create account'):t('Войти','Sign in')}</button>
 </form><button className="account" disabled={busy} onClick={()=>{history.replaceState(null,'',join?'/cabinet':'/cabinet#join');setJoin(!join);setError('')}}>{join?t('Уже есть аккаунт','I have an account'):t('Регистрация автора по приглашению','Register with an invitation')}</button>
 </div></main></div>
}
export async function logout(){await fetch('/api/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});location.replace('/cabinet')}
export function Invitation({t}){
 const [code,set]=useState(''),[copied,copy]=useState(false),[error,showError]=useState('')
 return <section className="sheet invite"><h3>{t('Доступ для автора','Invite a creator')}</h3><p>{t('Одноразовый код действует 24 часа. Передай его автору. Для отдельного аккаунта открой ссылку в другом браузере или в режиме инкогнито.','Send this single-use code to the creator. It expires in 24 hours. Use a private window to register a separate account.')}</p>
 <button className="account" onClick={async()=>{try{copy(false);showError('');const r=await fetch('/api/invite',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!r.ok)throw Error();set((await r.json()).code)}catch{showError(t('Ошибка. Обнови страницу.','Error. Reload the page.'))}}}>{t('Создать код','Create code')}</button>
 {error&&<div role="alert">{error}</div>}
 {code&&<><code>{code}</code><p>{location.origin}/cabinet#join</p>
 <button className="account" onClick={async()=>{
   try{await navigator.clipboard.writeText(location.origin+'/cabinet#join\n'+code);copy(true);showError('')}
   catch{showError(t('Скопируй ссылку и код вручную.','Copy the link and code manually.'))}
 }}>{copied?t('Скопировано','Copied'):t('Скопировать ссылку и код','Copy link and code')}</button></>}</section>
}
