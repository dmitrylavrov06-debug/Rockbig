import {useState} from 'react'
import Logo from './app/brand'
import {useLang} from './app/lang'
export function SignIn(){
 const {t,en,toggle}=useLang()
 const [join,setJoin]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 return <div className="desk loginPage"><header><div className="deskBar"><Logo/><button onClick={toggle} className="locale">{en?'RU':'EN'}</button></div></header>
 <main className="deskBody narrow"><div className="sheet">
 <h3>{join?t('Регистрация по приглашению','Join by invitation'):t('Вход в кабинет','Sign in')}</h3>
 <p>{join?t('Введи одноразовый код от администратора и придумай логин и пароль.','Enter your invitation code and choose a username and password.'):t('Закрытая программа для авторов','Private creator program')}</p>
 <form key={String(join)} onSubmit={async e=>{
 e.preventDefault();setBusy(true);setError('')
 const data=Object.fromEntries(new FormData(e.currentTarget))
 try{
 const resp=await fetch(join?'/api/register':'/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
 if(resp.ok){location.replace('/cabinet');return}
 setError(resp.status===429?t('Слишком много попыток. Попробуй позже.','Too many attempts. Try again later.'):join?t('Проверь код и выбери свободный логин.','Check the code and choose an available username.'):t('Неверный логин или пароль.','Incorrect username or password.'))
 }catch{setError(t('Нет связи с сервером.','Server unavailable.'))}finally{setBusy(false)}
 }}>
 {join&&<label>{t('Код приглашения','Invitation code')}<input name="code" required maxLength={120} autoComplete="off"/></label>}
 <label>{t('Логин','Username')}<input name="login" required pattern="[a-zA-Z0-9_]{3,32}" autoCapitalize="none" autoComplete="username"/>{join&&<small>{t('От 3 до 32 латинских букв, цифр или знаков подчёркивания.','Use 3–32 letters A–Z, numbers or underscores.')}</small>}</label>
 <label>{t('Пароль','Password')}<input type="password" name="password" autoComplete={join?'new-password':'current-password'} minLength={12} maxLength={128} required/>{join&&<small>{t('Не менее 12 символов.','At least 12 characters.')}</small>}</label>
 {error&&<span role="alert">{error}</span>}
 <button disabled={busy} className="primary">{join?t('Создать аккаунт','Create account'):t('Войти','Sign in')}</button>
 </form><button className="account" onClick={()=>{setJoin(!join);setError('')}}>{join?t('Уже есть аккаунт','I have an account'):t('У меня есть приглашение','I have an invitation')}</button>
 </div></main></div>
}
export async function logout(){await fetch('/api/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});location.replace('/cabinet')}
export function Invitation({t}){
 const [code,set]=useState('')
 return <section className="sheet invite"><h3>{t('Доступ для автора','Invite a creator')}</h3><p>{t('Одноразовый код действует 24 часа. Передай его автору вместе со ссылкой на кабинет.','Send the creator this single-use code and the dashboard link. The code expires in 24 hours.')}</p>
 <button className="account" onClick={async()=>{try{const r=await fetch('/api/invite',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!r.ok)throw Error();set((await r.json()).code)}catch{set(t('Ошибка. Обнови страницу.','Error. Reload the page.'))}}}>{t('Создать код','Create code')}</button>
 {code&&<code>{code}</code>}</section>
}
