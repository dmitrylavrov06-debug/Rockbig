'use client'
import {useState,useEffect,useRef} from 'react'
import {House,Film,Scissors,Wallet,UserRound,Bell,Headphones,Settings2,RefreshCw,Plus,Eye,Coins,History,LogOut,Clapperboard,CheckCheck} from 'lucide-react'
import {SignIn,logout} from '../signin'
import Logo from './brand'
import {useLang} from './lang'
import {programStatus} from './countries'
import {balance} from './rate'
import Editor from './editor'
import {entries,date,fmt,icon,regionLabel,type Data,type Send} from './cabinet/data'
import {Profile,Social,Support,Withdraw,WalletSettings} from './cabinet/panels'
import {Admin,Videos,AddVideo} from './cabinet/videos'
import Chart from './cabinet/chart'
import './cabinet/dashboard.css'
export default function Studio(){
 const {t,en,toggle}=useLang()
 const [page,select]=useState(''),[data,setData]=useState<Data>(),[busy,wait]=useState(false),[notice,notify]=useState(''),[error,warn]=useState('')
 const lock=useRef(false),sequence=useRef(0)
 const labels:Record<string,string>={
 pin:t('Неверный PIN.','Incorrect PIN.'),locked:t('Слишком много попыток. Повтори через 15 минут.','Too many attempts. Try again in 15 minutes.'),
 wallet:t('Проверь адрес USDT в сети TRON.','Check your TRON address.'),setup:t('Сначала сохрани кошелёк и PIN.','Save your wallet and PIN first.'),
 channel:!data?.me?t('Вставь одну ссылку на профиль TikTok, YouTube или Instagram. Ссылка на видео не подходит.','Paste one TikTok, YouTube or Instagram profile link. Video links are not accepted.'):t('Проверь ссылки на профили. Ссылки должны быть разными.','Check your profile links. Each link must be unique.'),
 blocked:t('Программа недоступна в этой стране.','Program unavailable in this country.'),
 forbidden:t('Нет доступа.','Access denied.'),
 'Этот ролик уже отправлен.':t('Этот ролик уже добавлен.','This clip has already been added.'),
 videoLink:t('Нужна прямая ссылка на ролик из TikTok, YouTube Shorts или Instagram Reels. Для Reels используй instagram.com/reel/…','Enter a direct TikTok, YouTube Shorts or Instagram Reels link. For Reels, use instagram.com/reel/…'),
 'Новый счётчик должен превышать предыдущий.':t('Новый счётчик должен превышать предыдущий.','The new total must exceed the previous count.')}
 const send:Send=async(body,silent=false)=>{
  if(lock.current)return false
  const n=++sequence.current
  if(!silent){lock.current=true;wait(true);warn('');notify('')}
  try{
   const res=await fetch('/api/studio',body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'})
   const json=await res.json() as Data&{error?:string,redirect?:string,sync?:{failed:boolean,updated:number}}
   if(sequence.current!==n)return false
   if(json.login){setData(json);return false}
   if(!res.ok){if(!silent)warn((res.status===429?t('Слишком много запросов. Повтори через минуту.','Too many requests. Try again in a minute.'):res.status>=500?t('Сервер не сохранил данные. Повтори позже или сообщи администратору.','Server error. Try again or contact the administrator.'):'')||labels[json.error||'']||(!en&&json.error&&/[а-я]/.test(json.error)?json.error:t('Проверь данные и повтори попытку.','Check your entries and try again.')));return false}
   if(body?.action==='connect'){if(json.redirect?.startsWith('https://www.tiktok.com/'))location.assign(json.redirect);else warn(t('Подключение недоступно','Connection unavailable'));return false}
   setData(json)
   if(body?.action==='apply'){
    history.replaceState(null,'','/cabinet#home')
    select('home')
    window.scrollTo({top:0,behavior:'instant'})
   }
   if(!silent&&body){
    if(json.sync)notify(json.sync.failed?t('Не все счётчики доступны. Можно указать просмотры вручную.','Some counts could not be refreshed. Enter views manually.'):t('Обновлено роликов · ','Videos refreshed · ')+json.sync.updated)
    else notify(body.action==='apply'?t('Профиль создан. Редактор доступен.','Profile created. Your editor is ready.'):body.action==='withdraw'?t('Заявка на вывод создана.','Withdrawal requested.'):body.action==='message'?t('Сообщение отправлено.','Message sent.'):t('Сохранено','Saved'))
   }
   return true
  }catch{if(!silent)warn(t('Ошибка соединения. Попробуй обновить данные.','Could not connect. Please refresh.'));return false}
  finally{if(!silent){lock.current=false;wait(false)}}
 }
 useEffect(()=>{
  if(error)document.querySelector<HTMLElement>('.deskBody > [role=alert]')?.scrollIntoView({block:'center',behavior:'instant'})
 },[error])
 const titles:Record<string,string>={home:t('Главная','Home'),videos:t('Мои видео','Videos'),editor:t('Монтаж','Editor'),wallet:t('Кошелёк','Wallet'),profile:t('Профиль','Profile'),help:t('Поддержка','Support'),alerts:t('Уведомления','Notifications'),admin:t('Управление','Manage')}
 const me=data?.me
 function go(id:string){location.hash=id;select(id);notify('');warn('');window.scrollTo(0,0)}
 useEffect(()=>{
  function nav(){const key=location.hash.slice(1);select(key==='join'||Object.hasOwn(titles,key)?key:'');window.scrollTo(0,0)}
  nav();window.addEventListener('hashchange',nav)
  send()
  const timer=setInterval(()=>{if(!document.hidden)send(undefined,true)},60000)
  return ()=>{clearInterval(timer);window.removeEventListener('hashchange',nav)}
 },[])
 const apiReady=data?.api&&(data.api.youtube||data.api.linked)
 useEffect(()=>{
  if(!apiReady||!me)return
  const run=()=>{if(!document.hidden)send({action:'sync'},true)}
  const soon=setTimeout(run,1100),repeat=setInterval(run,3600000)
  return ()=>{clearInterval(repeat);clearTimeout(soon)}
 },[apiReady,me?.id,data?.videos?.length])
 useEffect(()=>{if(!notice)return;const timer=setTimeout(()=>notify(''),4500);return ()=>clearTimeout(timer)},[notice])
 const videos=data?.videos?.filter(v=>v.author===me?.id)||[]
 const transfers=data?.transfers?.filter(v=>v.author===me?.id)||[]
 const total=videos.reduce((s,v)=>s+(v.verified||0),0)
 const funds=balance(total,transfers),number=(v:number)=>fmt(v,en)
 const {opening,list}=entries(total,data?.events||[])
 const ledger=[
 ...list.filter(e=>e.earned).map(e=>({id:e.id,at:e.created,label:t('Начисление за просмотры','View earnings'),amount:e.earned,detail:'+'+number(e.delta)+t(' просмотров',' views'),tx:''})),
 ...transfers.flatMap(p=>[{id:p.id,at:p.created,label:t('Резерв на вывод','Withdrawal reserved'),amount:-p.cents/100,detail:p.wallet,tx:''},...(!p.resolved?[]:[{id:p.id+'done',at:p.resolved,label:p.tx?t('Перевод выполнен','Transfer complete'):t('Возврат на баланс','Funds returned'),amount:p.tx?0:p.cents/100,detail:number(p.cents/100)+' USDT · '+p.wallet,tx:p.tx||''}])])
 ].sort((a,b)=>b.at-a.at)
 const alerts=[...ledger.map(e=>({at:e.at,id:e.id,title:e.label+' · '+(e.amount?number(Math.abs(e.amount))+' USDT':e.detail.split(' · ')[0]),to:'wallet'})),
 ...(data?.threads||[]).filter(m=>m.owner&&m.author===me?.id||!m.owner&&data?.owner).map(m=>({at:m.created,id:m.id,title:(m.owner?t('Ответ поддержки','Support reply'):t('Новое сообщение','New message'))+' · '+m.body.slice(0,80),to:m.owner?'help':'admin'})),
 ...(data?.owner?data.transfers.filter(p=>p.state==='pending').map(p=>({at:p.created,id:p.id+'req',title:t('Заявка на вывод','Payout request')+' · '+p.cents/100+' USDT',to:'admin'})):[])
 ].sort((a,b)=>b.at-a.at)
 const seen=data?.settings?.seen||0
 const unread=alerts.filter(a=>a.at>seen).length
 const allowed=me?.status==='approved',admin=!!data?.owner
 // An owner can manage creators without ever creating a creator profile.
 const requested=page==='join'?(allowed?'home':'profile'):page||(admin?'admin':'home')
 const tab=admin&&!allowed?(['profile','editor'].includes(requested)?requested:'admin'):requested==='admin'&&!admin?'home':requested
 const active=allowed||admin&&['admin','editor'].includes(tab)
 const settings=data?.settings
 const status=programStatus(settings?.country||'',data?.rules||[])
 const props={t,en,send,d:data!}
 const menu=[House,Film,Scissors,Wallet,UserRound]
 const link=(key:string,i:number)=>{const Icon=menu[i];return <button key={key} className={tab===key?'on':''} onClick={()=>go(key)}><Icon size={21}/>{titles[key]}</button>}
 const balancePanel=<section className="balancePanel"><small>{t('Доступно для вывода','Available balance')}</small>
 <div className="cash">{number(funds.available)} <span>USDT</span></div><div className="next"><progress max={100000} value={funds.remainder}/><span>{t('Ещё ','Another ')}{number(funds.needed)}{t(' просмотров до ',' views to ')}<b>+20 USDT</b></span></div>
 {tab==='home'&&<button className="primary" onClick={()=>go('wallet')}><Wallet size={18}/>{t('Открыть кошелёк','Open wallet')}</button>}</section>
 const notes=<div className="sheet"><div className="row"><h3><Bell/>{titles.alerts}</h3>{!!unread&&settings&&<button className="plain" onClick={()=>send({action:'seen'})}><CheckCheck size={17}/>{t('Прочитано','Mark all read')}</button>}</div>
 {!alerts.length&&<p>{t('Здесь появятся сообщения о начислениях, выплатах и ответы поддержки.','Your earnings, payout updates and support replies will appear here.')}</p>}
 {alerts.map(n=><button className={'news '+(n.at>seen?'unread':'')} key={n.id} onClick={()=>go(n.to)}><span>{n.title}</span><small>{date(n.at,en)}</small></button>)}</div>
 if(data?.login)return <SignIn/>
 return <div className="desk">
 <header><div className="deskBar"><Logo/><div className="deskTools">
 <button className="locale" onClick={toggle}>{en?'RU':'EN'}</button>
 {data&&!data.login&&<>
 {!allowed&&<button onClick={logout} aria-label={t("Выйти","Sign out")}><LogOut size={19}/></button>}
 {admin&&allowed&&<button title={titles.admin} onClick={()=>go(tab==='admin'?'home':'admin')} aria-label={titles.admin}><Settings2 size={21}/></button>}
 {allowed&&<><button aria-label={titles.help} title={titles.help} onClick={()=>go('help')}><Headphones size={21}/></button>
 <button className="bell" aria-label={titles.alerts} onClick={()=>go('alerts')}><Bell size={21}/>{!!unread&&<i>{unread}</i>}</button>
 <button className="who" onClick={()=>go('profile')}><i>{icon[+(settings?.avatar||0)]}</i><span>{settings?.nickname||me?.username}</span></button></>}
 </>}</div></div></header>
 {allowed&&<div className="dock">{['home','videos','editor','wallet','profile'].map(link)}</div>}
 <main className={'deskBody '+(!active?'narrow':'')}>
 {error&&<div role="alert" className="hint">{error}<button onClick={()=>send()}><RefreshCw size={18}/>{t('Обновить','Refresh')}</button></div>}
 {notice&&<div className="toast" role="status">{notice}</div>}
 {!data?!error&&<p>{t('Загружаем кабинет…','Loading dashboard…')}</p>:
 <fieldset disabled={busy}>
 {!active?<>{admin&&<button className="plain" onClick={()=>go('admin')}>← {titles.admin}</button>}<Profile {...props}/></>:<>
 <div className="row pageHeading" hidden={tab==='editor'}><h1>{tab==='home'?t('Обзор','Overview'):titles[tab]}</h1>
 {tab==='home'?<button className="primary" onClick={()=>go('videos')}><Plus size={19}/>{t('Добавить видео','Add video')}</button>:<button className="plain" onClick={()=>send()}><RefreshCw size={17}/>{t('Обновить','Refresh')}</button>}</div>
 {tab==='home'&&<>
 <div className="heroGrid">{balancePanel}<div className="kpis">
 {[[t('Всего заработано','Lifetime earnings'),number(funds.amount)+' USDT',Coins],[t('Подтверждено просмотров','Verified views'),number(total),Eye],[t('Добавлено роликов','Submitted videos'),videos.length,Film]].map(([label,value,Item])=>{const I=Item as typeof Eye;return <div className="kpi" key={String(label)}><i><I/></i><div><small>{String(label)}</small><strong>{String(value)}</strong></div></div>})}</div></div>
 <div className="dashGrid"><Chart en={en} t={t} list={list}/><section className="sheet start"><h3><Clapperboard/>{t('Автомонтаж','Auto editor')}</h3><img src="/cut/banner.jpg" alt="Ракетка50"/><p>{t('Вставка с озвучкой · 4,4 секунды','Banner with voice-over · 4.4 seconds')}</p><button className="account" onClick={()=>go('editor')}>{t('Открыть редактор','Open editor')}</button></section></div>
 <Videos {...props} items={videos} short/>
 </>}
 {tab==='videos'&&<div className="dashGrid equal">{status==='allowed'?<AddVideo {...props}/>:<div className="sheet"><p>{settings?.country?regionLabel(status,t):t('Укажи страну проживания в профиле.','Set your country of residence in your profile.')}</p><button className="account" onClick={()=>go('profile')}>{titles.profile}</button></div>}<Videos {...props} items={videos}/></div>}
 {admin&&!allowed&&tab==='editor'&&<button className="plain" onClick={()=>go('admin')}>← {titles.admin}</button>}
 {(allowed||admin)&&<div hidden={tab!=='editor'} className="sheet editorSheet"><Editor en={en} visible={tab==='editor'}/></div>}
 {tab==='wallet'&&<><div className="heroGrid">{balancePanel}<div className="sheet sums"><div className="item">{t('Начислено','Earned')}<b>{number(funds.amount)} USDT</b></div><div className="item">{t('На выводе','Reserved')}<b>{number(funds.pending)} USDT</b></div><div className="item">{t('Выведено','Paid out')}<b>{number(funds.paid)} USDT</b></div></div></div>
 <div className="dashGrid equal"><div>{data.saved?<Withdraw {...props} available={funds.available}/>:<WalletSettings {...props}/>}
 {data.saved&&<details className="sheet"><summary>{t('Изменить адрес или PIN','Change address or PIN')}</summary><WalletSettings {...props}/></details>}</div>
 <section className="sheet"><h3><History/>{t('История операций','Transaction history')}</h3>
 {!ledger.length&&!opening&&<p>{t('Операций пока нет.','No transactions yet.')}</p>}
 {ledger.map(l=><div key={l.id} className="operation"><div className="row"><b>{l.label}</b>{!!l.amount&&<strong className={l.amount>0?'positive':''}>{l.amount>0?'+':''}{number(l.amount)} USDT</strong>}</div><small>{date(l.at,en)} · {l.detail}</small>{l.tx&&<a href={'https://tronscan.org/#/transaction/'+l.tx} target="_blank" rel="noreferrer">TRONSCAN</a>}</div>)}
 {!!opening&&<div className="item">{t('Прежние начисления','Earlier credits')}<b>{opening} USDT</b></div>}</section></div></>}
 {tab==='profile'&&<div className="dashGrid equal"><Profile {...props}/><div><Social {...props}/><div className="sheet"><h3>{t('Условия участия','Eligibility')}</h3><p>{regionLabel(status,t)}</p><button className="account" onClick={()=>go('help')}>{titles.help}</button></div>
 <a href="/cabinet" onClick={e=>{e.preventDefault();logout()}} className="logout"><LogOut size={18}/>{t('Выйти','Sign out')}</a></div></div>}
 {tab==='alerts'&&notes}
 {tab==='help'&&<Support {...props}/>}
 {admin&&tab==='admin'&&<>{!allowed&&<button className="account adminEdit" onClick={()=>go('editor')}><Scissors size={18}/>{t('Открыть монтаж','Open editor')}</button>}<Admin {...props}/>{!allowed&&<button className="plain" onClick={()=>go('profile')}>{t('Создать профиль автора','Create a creator profile')}</button>}</>}
 </>}
 </fieldset>}
 </main></div>
}
