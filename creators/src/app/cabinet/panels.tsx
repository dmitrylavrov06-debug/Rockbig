'use client'
import {useState} from 'react'
import {CountryPicker} from './country-picker'
import {telegramName,profileAddress} from './registration'
import {LockKeyhole,MessageCircle,ShieldCheck,UserRound,TriangleAlert} from 'lucide-react'
import {countries,availableCountries,localizedCountries,programStatus} from '../countries'
import {date,icon,regionLabel,type Data,type Lang,type Send} from './data'

type Props={d:Data,en:boolean,t:Lang,send:Send}
export function Country({value,set,en,choices=countries}:{value:string,set:(v:string)=>void,en:boolean,choices?:string[]}){
 const options=localizedCountries(choices,en)
 return <select name="country" aria-label={en?'Country':'Страна'} value={value} onChange={e=>set(e.target.value)} required><option value="">{en?'Choose country':'Выбери страну'}</option>{options.map(({code:c,name})=><option value={c} key={c}>{name}</option>)}</select>
}
export function Profile({d,en,t,send}:Props){
 const me=d.me,pr=d.settings
 const [issue,setIssue]=useState({name:'',message:''})
 const report=(name:string)=>issue.name===name?<small className="hint" role="alert">{issue.message}</small>:null
 const [country,setCountry]=useState(pr?.country||''),[avatar,setAvatar]=useState(pr?.avatar||'0')
 const choices=availableCountries(d.rules)
 const status=programStatus(country,d.rules)
 return <div className="sheet"><h3><UserRound/>{me?t('Мой профиль','My profile'):t('Регистрация автора','Creator registration')}</h3>
 {!me&&<p>{t('После регистрации откроются материалы и редактор.','Register for immediate access to materials and the editor.')}</p>}
 {d.owner&&!me&&<p>{t('Этот профиль будет привязан к admin. Для отдельного аккаунта сотрудника открой «Управление» → «Авторы» → «Создать код».','This profile belongs to admin. For a separate creator account, go to Manage → Authors → Create code.')}</p>}
 <form noValidate onInput={()=>setIssue({name:'',message:''})} onSubmit={e=>{
  e.preventDefault()
  const form=e.currentTarget, f=new FormData(form)
  const invalid=(name:string,message:string)=>{
   setIssue({name,message})
   const control=(name==='country'?form.querySelector('[data-country]'):form.elements.namedItem(name)) as HTMLElement
   control?.focus({preventScroll:true})
   control?.scrollIntoView({block:'center',behavior:'instant'})
  }
  const username=telegramName(String(f.get('username')||''))
  if(!username)return invalid('username',t('Введи ник Telegram, например @username или t.me/username. От 5 до 32 знаков, первая буква латинская.','Enter a Telegram handle such as @username or t.me/username. Use 5–32 characters starting with a letter.'))
  f.set('username',username)
  if(!choices.includes(country))return invalid('country',t('Выбери страну из списка.','Choose your country from the list.'))
  f.set('country',country)
  const links=new Set<string>()
  for(const key of ['channel','extra','third']){
   const value=String(f.get(key)||'').trim()
   if(!value&&key!=='channel'){f.delete(key);continue}
   const link=profileAddress(value)
   if(!link)return invalid(key,/tiktok\.com/i.test(value)?t('Укажи ссылку вида tiktok.com/@username. Замени username на свой ник. Короткие ссылки не подходят.','Use tiktok.com/@username with your own TikTok handle instead of a short link.'):t('Нужна ссылка на профиль, например instagram.com/username, youtube.com/@username или tiktok.com/@username.','Use a profile link such as instagram.com/username, youtube.com/@username or tiktok.com/@username.'))
   if(links.has(link))return invalid(key,t('Эта ссылка уже указана.','You already entered this link.'))
   links.add(link)
   f.set(key,link)
  }
  if(!f.has('consent'))return invalid('consent',t('Для регистрации подтверди согласие на обработку данных.','Confirm your consent to data processing to continue.'))
  setIssue({name:'',message:''})
  send({...Object.fromEntries(f),action:me?'profile':'apply',avatar,consent:true})
 }}>
 <div className="avatars">{icon.map((emoji,i)=><button key={i} aria-label={t('Аватар ','Avatar ')+(i+1)} type="button" aria-pressed={+avatar===i} onClick={()=>setAvatar(String(i))}>{emoji}</button>)}</div>
 <div className="fields"><label>{t('Никнейм','Display name')}<input name="nickname" maxLength={32} defaultValue={pr?.nickname||me?.username.slice(1)} placeholder="Creator"/></label>
 <label>Telegram<input name="username" autoCapitalize="none" spellCheck={false} defaultValue={me?.username} placeholder="@username" required/><small>@username {t('или','or')} t.me/username</small>{report('username')}</label></div>
 <div className="residence">{t('Страна проживания','Country of residence')}<CountryPicker choices={choices} value={choices.includes(country)?country:''} set={code=>{setCountry(code);setIssue({name:'',message:''})}} en={en}/>{report('country')}</div>
 {country&&<div className="hint"><TriangleAlert size={18}/>{regionLabel(status,t)}</div>}
 <label>{me?t('Основной профиль','Primary profile'):t('Ссылка на профиль','Profile link')}<input name="channel" inputMode="url" autoCapitalize="none" spellCheck={false} defaultValue={me?.channel} placeholder="https://www.tiktok.com/@username" required maxLength={512}/><small>{t('Достаточно одной ссылки на TikTok, YouTube или Instagram.','One TikTok, YouTube or Instagram profile link is enough.')}</small>{report('channel')}</label>
 {me&&<>
 <label>{t('Второй профиль (необязательно)','Second profile (optional)')}<input inputMode="url" autoCapitalize="none" spellCheck={false} name="extra" defaultValue={pr?.extra} placeholder="https://www.youtube.com/@username" maxLength={512}/>{report('extra')}</label>
 <label>{t('Третий профиль (необязательно)','Third profile (optional)')}<input inputMode="url" autoCapitalize="none" spellCheck={false} name="third" defaultValue={pr?.third} placeholder="https://www.instagram.com/username/" maxLength={512}/>{report('third')}</label>
 </>}
 <label className="check"><input type="checkbox" name="consent" required/>{t('Я согласен на обработку данных профиля и связь в Telegram.','I consent to profile data processing and contact via Telegram.')}</label>
 {report('consent')}
 <button className="primary" type="submit">{me?t('Сохранить профиль','Save profile'):t('Зарегистрироваться','Register')}</button>
 </form></div>
}
export function Social({d,t,send}:Props){
 return <div className="sheet"><h3>{t('Статистика площадок','Platform statistics')}</h3>
 <p>{t('По ссылке на канал можно открыть профиль. Для автоматического обновления просмотров требуется отдельное подключение.','Channel links open your profiles. Automatic view counts require a separate connection.')}</p>
 {[d.me?.channel,d.settings?.extra,d.settings?.third].filter(Boolean).map(c=><a key={c} className="channel" href={c!} target="_blank" rel="noreferrer">{c}</a>)}
 <div className="item"><b>YouTube</b><small>{d.api.youtube?t('API настроен','API configured'):t('Нужен ключ API','API key required')}</small></div>
 <div className="item"><b>TikTok</b><small>{d.api.linked?t('Подключён','Connected'):d.api.tiktok?t('Требуется вход','Sign-in required'):t('Нужны ключи приложения','App keys required')}</small></div>
 <div className="item"><b>Instagram Reels</b><small>{t('Ручная сверка просмотров','Manual view verification')}</small></div>
 {(d.api.tiktok||d.api.linked)&&<button className="account" onClick={()=>send({action:d.api.linked?'disconnect':'connect'})}>{d.api.linked?t('Отключить TikTok','Disconnect TikTok'):t('Подключить TikTok','Connect TikTok')}</button>}
 <small className="sub">{t('Данные площадки служат для сверки. В баланс входят только подтверждённые просмотры.','Platform counts are for reference. Only verified views affect your balance.')}</small>
 </div>
}
function Pin({title,name='pin',optional=false}:{title:string,name?:string,optional?:boolean}){return <label>{title}<input type="password" autoComplete="off" required={!optional} name={name} pattern="[0-9]{6}" maxLength={6} inputMode="numeric" placeholder="••••••"/></label>}
export function WalletSettings({d,t,send}:Props){
 const [err,set]=useState('')
 return <div className="sheet"><h3><ShieldCheck/>{t('Защита выплат','Payout security')}</h3>
 <p>{t('Создай отдельный PIN из шести цифр для этой программы. Никогда не вводи PIN или секретную фразу своего криптокошелька.','Create a separate six-digit PIN for this site. Never enter your crypto wallet PIN or seed phrase.')}</p>
 <form onSubmit={async e=>{e.preventDefault();const form=e.currentTarget,f=new FormData(form),wallet=String(f.get('wallet')).trim(),pin=f.get('pin'),next=f.get('next')||undefined
 if((!d.saved||next)&&(next||pin)!==f.get('repeat'))return set(t('PIN не совпадают.','PINs do not match.'))
 set('')
 if(!confirm(t('Сохранить адрес USDT в сети TRON?','Save this USDT address on TRON?')+'\n'+wallet))return
 if(await send({action:'wallet',wallet,pin,next}))form.reset()
 }}>
 <label>{t('Адрес USDT в сети TRON (TRC-20)','USDT address on TRON (TRC-20)')}<input required name="wallet" key={d.saved} defaultValue={d.saved} placeholder="T…" pattern="T[1-9A-HJ-NP-Za-km-z]{33}"/></label>
 <Pin title={d.saved?t('Текущий PIN','Current PIN'):t('Придумай PIN · 6 цифр','Create a PIN · 6 digits')}/>
 {d.saved&&<Pin title={t('Новый PIN (для замены)','New PIN (to change it)')} name="next" optional/>}
 <Pin title={t('Повтори новый PIN','Repeat new PIN')} name="repeat" optional={!!d.saved}/>
 {err&&<small role="alert">{err}</small>}<button className="account"><LockKeyhole size={17}/>{t('Сохранить настройки','Save settings')}</button></form></div>
}
export function Withdraw({d,t,send,available}:{d:Data,t:Lang,send:Send,available:number}){
 const [id,setId]=useState('')
 return <div className="sheet"><h3>{t('Вывод USDT','Withdraw USDT')}</h3>
 <p>{t('Доступно','Available')} <strong>{available} USDT</strong></p>
 <code>{d.saved}</code>
 <form onSubmit={async e=>{e.preventDefault();const form=e.currentTarget,f=new FormData(form),amount=Number(f.get('amount'))
 if(!confirm(t('Подать заявку на вывод','Request withdrawal of')+' '+amount+' USDT · TRC-20\n'+d.saved))return
 const key=id||crypto.randomUUID();setId(key)
 if(await send({action:'withdraw',id:key,amount,wallet:d.saved,pin:f.get('pin')})){form.reset();setId('')}
 }}>
 <label>{t('Сумма, USDT','Amount, USDT')}<input type="number" name="amount" step="1" min="1" required max={available} placeholder="20"/></label>
 <Pin title={t('PIN для вывода','Withdrawal PIN')}/>
 <small>{t('Сумма резервируется до обработки заявки. Команда переводит USDT вручную.','Funds are reserved until review. The team sends USDT manually.')}</small>
 <button disabled={available<1} className="primary">{t('Запросить вывод','Request withdrawal')}</button></form></div>
}
export function Support({d,en,t,send,staff=false}:Props&{staff?:boolean}){
 const threads=d.threads.filter(r=>r.id===r.thread&&(staff||r.author===d.me?.id)).reverse()
 function reply(thread?:string){return <form onSubmit={async e=>{e.preventDefault();const form=e.currentTarget,body=new FormData(form).get('body');if(await send({action:'message',staff,thread,body}))form.reset()}}>
 <textarea name="body" required maxLength={1600} aria-label={t('Сообщение','Message')} placeholder={thread?t('Твой ответ','Your reply'):t('Опиши вопрос. Не отправляй PIN и ключи.','Describe your issue. Never send PINs or keys.')}/>
 <div className="row"><button className="primary">{thread?t('Ответить','Reply'):t('Создать обращение','Open ticket')}</button>
 {thread&&<button type="button" onClick={()=>{if(confirm(t('Закрыть обращение?','Close ticket?')))send({action:'close',thread})}}>{t('Закрыть','Close ticket')}</button>}</div></form>}
 return <div className="sheet"><h3><MessageCircle/>{t('Поддержка','Support')}</h3>{!staff&&reply()}
 {!threads.length&&<p>{t('Пока нет обращений.','No tickets yet.')}</p>}
 {threads.map(a=><details className="ticket" key={a.id}><summary>#{a.id.slice(0,6)} · {staff?d.people.find(p=>p.id===a.author)?.username:date(a.created,en)} · {a.closed?t('Закрыто','Closed'):t('Открыто','Open')}</summary>
 {d.threads.filter(m=>m.thread===a.id).map(m=><div className={'bubble '+(m.owner?'staff':'')} key={m.id}><small>{m.owner?t('Поддержка','Support'):t('Автор','Creator')} · {date(m.created,en)}</small><div>{m.body}</div></div>)}
 {!a.closed&&reply(a.id)}</details>)}</div>
}
