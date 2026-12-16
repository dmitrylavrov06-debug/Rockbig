'use client'
import {useRef,useState,useEffect} from 'react'
import {CircleUserRound, Play, X, Menu, Plus, RotateCcw} from 'lucide-react'
import {calculate} from './rate'
import Logo from './brand'
import {useLang} from './lang'
import {localizedCountries,programCountries} from './countries'

function CountryList({en}:{en:boolean}){
 const [codes,setCodes]=useState(programCountries)
 const [query,search]=useState('')
 useEffect(()=>{
  const ac=new AbortController()
  fetch('/api/countries',{signal:ac.signal,cache:'no-store'}).then(res=>res.ok?res.json():null).then(data=>{if(Array.isArray(data))setCodes(data)}).catch(()=>{})
  return ()=>ac.abort()
 },[])
 const label=en?'Available countries':'Доступные страны'
 const word=query.trim().toLowerCase()
 const aliases:Record<string,string>={RU:'рф',CG:'конго',KR:'республика корея',KG:'киргизия',ZA:'юар',AE:'uae объединённые арабские эмираты'}
 const shown=localizedCountries(codes,en).filter(({code,name})=>[name,code,aliases[code]||''].some(s=>s.toLowerCase().includes(word)))
 return <details className="regionList" id="countries"><summary>{label} · {codes.length}<Plus/></summary>
 <input type="search" value={query} onChange={e=>search(e.target.value)} placeholder={en?'Find your country':'Найти свою страну'} aria-label={en?'Search countries':'Поиск страны'}/>
 <ul>{shown.map(c=><li key={c.code}>{c.name}</li>)}</ul>
 {!shown.length&&<p>{en?'No matches in the list.':'Совпадений в списке нет.'}</p>}
 </details>
}
function Platforms(){return <div className="platforms"><span><svg viewBox="0 0 24 26" aria-hidden>{['#0bf3ef','#ff004f','white'].map((fill,i)=><path key={fill} transform={['translate(-1 -1)','translate(1 1)',''][i]} fill={fill} d="M13.1 2h3.6c.4 3.3 2.1 5.1 5.3 5.5v3.9a10 10 0 0 1-5.2-1.8v7.2a7.1 7.1 0 1 1-6.2-7.1v4a3.25 3.25 0 1 0 2.5 3.1Z"/>)}</svg>TikTok</span><i/><span><svg viewBox="0 0 24 26" aria-hidden><path fill="#ff1537" d="M13.9 1.4C20-1.5 24 6.6 18.7 10l-1.9 1.1c5.1.8 6.7 7.2 1.8 10l-8.4 4.1c-6.4 2.9-10.4-5.6-4.8-9l1.9-1.1c-5.5-.8-6.8-7.2-1.8-9.8Z"/><path fill="white" d="M10 9.5v7.5l6-3.75Z"/></svg>YouTube Shorts</span><i/><span><svg viewBox="0 0 24 24" aria-hidden><defs><linearGradient id="insta" x1="0" y1="1" x2=".82" y2="0"><stop stopColor="#ffcf50"/><stop offset=".34" stopColor="#ff5021"/><stop offset=".68" stopColor="#ed168a"/><stop offset="1" stopColor="#8947ee"/></linearGradient></defs><rect x="1" y="1" width="22" height="22" rx="6" fill="url(#insta)"/><g stroke="white" fill="none" strokeWidth="1.65"><rect x="4.8" y="4.8" width="14.4" height="14.4" rx="4.4"/><circle cx="12" cy="12" r="3.5"/></g><circle cx="16.4" cy="7.7" r="1" fill="white"/></svg>Instagram Reels</span></div>}
const steps=[
 ['Сделай нарезку','Загрузи свою нарезку в личный кабинет. Редактор добавит вставку Ракетка50 с озвучкой.'],
 ['Опубликуй ролик','Отправь ссылку на видео в личном кабинете.'],
 ['Получи оплату','После проверки просмотров деньги поступят на баланс. Выводи USDT на свой кошелёк.']
]
const faqs=[
 ['Кто может стать автором?','Присоединиться могут авторы из доступных стран. Перед публикацией проверь местные требования к рекламе и правила площадки.'],
 ['Что нужно для регистрации?','Введи код приглашения, создай логин и пароль, выбери страну, укажи свой ник в Telegram и добавь ссылку на профиль TikTok, YouTube или Instagram. После регистрации сразу откроется личный кабинет.'],
 ['Где взять вставку с озвучкой?','Сразу после регистрации открой «Монтаж» в кабинете. Там доступны автоматический монтаж, отдельная вставка на зелёном фоне и озвучка.'],
 ['Как работает автомонтаж?','Короткие файлы до 200 МБ и 3 минут можно смонтировать на устройстве. В «Нарезке» вставь ссылку YouTube или загрузи файл до 2 ГБ и 2 часов. Сервер подготовит вертикальные части со вставкой в каждой. Готовые части доступны два часа.'],
 ['Какие просмотры учитываются?','Для добавления ролика достаточно ссылки. Число просмотров можно указать позже. Команда сверяет число просмотров перед начислением. Накрутка и купленные просмотры в расчёт не входят.'],
 ['Как получить оплату?','За каждые 100 000 подтверждённых просмотров на баланс поступает 20 USDT. Просмотры суммируются по всем роликам и площадкам. Для вывода сохрани адрес кошелька в сети TRON (TRC-20), задай PIN для выплат и укажи сумму. Команда обрабатывает заявки вручную.'],
 ['Можно ли публиковать пример без изменений?','Нет. Это образец монтажа для проекта, связанного с азартными играми. Используй только материалы с разрешением правообладателей. До публикации проверь правила площадки и требования в своей стране. Если такая реклама запрещена, не размещай ролик.']
]
const stepsEn=[
 ['Edit a clip','Select your clip in the dashboard. The editor adds the Ракетка50 banner with a voice-over.'],
 ['Publish the video','Submit a link to your video in your dashboard.'],
 ['Get paid','Once views are verified, your balance updates. Withdraw USDT to your wallet.']
]
const faqsEn=[
 ['Who can join?','Creators from the listed countries can join. Check local advertising requirements and platform rules before posting.'],
 ['How do I register?','Use your invitation code to create a login and password. Enter your Telegram username, select your country and add your TikTok, YouTube or Instagram profile. Your dashboard opens immediately.'],
 ['Where are the materials?','Open Editor to use the automatic editor, download the green screen MP4 or get the voice-over separately.'],
 ['How does editing work?','Edit short files up to 200 MB and 3 minutes on your device. In Split, paste a YouTube link or upload a file up to 2 GB and 2 hours. The server creates vertical clips with the banner in each. Download them within two hours of completion.'],
 ['Which views count?','Just submit the video link. You can add the view count later. The team verifies views before payment. Purchased and artificial views do not count.'],
 ['How do I get paid?','You earn 20 USDT per 100,000 verified views across all clips. Save a TRON (TRC-20) address and set your withdrawal PIN. Payout requests are processed manually.'],
 ['Can I repost the example?','No. It demonstrates an ad related to gambling. Use only licensed materials. Check local laws and platform rules before publishing. Do not publish where prohibited.']
]
const number=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:2})
function Estimate({en}:{en:boolean}){
 const t=(ru:string,eng:string)=>en?eng:ru
 const [views,setViews]=useState('250000')
 const {amount,remainder,needed}=calculate(+views)
 return <section id="calc" className="wrap split">
 <div><h2>{t('Калькулятор оплаты','Payout calculator')}</h2><p>{t('За каждые 100 000 подтверждённых просмотров ты получаешь 20 USDT. Складываем просмотры всех твоих роликов в TikTok, YouTube Shorts и Instagram Reels.','Earn 20 USDT for every 100,000 verified views across TikTok, YouTube Shorts and Instagram Reels.')}</p><p className="note">{t('Остаток просмотров переносится на следующее начисление.','Remaining views carry over to the next payment.')}</p></div>
 <div className="estimate panel"><label>{t('Суммарные просмотры','Total views')}<input value={views?number(+views):''} onChange={e=>setViews(e.target.value.replace(/\D/g,'').slice(0,10))} inputMode="numeric" placeholder="0"/></label>
 <input type="range" aria-label={t('Количество просмотров','View count')} value={Math.min(1000000,+views)} step={10000} max={1000000} onChange={e=>setViews(e.target.value)}/>
 <div className="total"><span>{t('Начисление','Earnings')}</span><output>{number(amount)} USDT</output></div>
 <small>{t('В зачёте','Carried over')} {number(remainder)} · {t('До следующих 20 USDT ещё','Views to next 20 USDT')} {number(needed)}</small>
 </div></section>
}
type Mode='video'|'join'|'profile'|'admin'
export default function Home(){
 const {en,t,toggle}=useLang()
 const [mode,setMode]=useState<Mode|null>(null),[menu,setMenu]=useState(false)
 const dialog=useRef<HTMLDialogElement>(null),player=useRef<HTMLVideoElement>(null)
 function open(next:Mode){if(next!=='video'){location.href='/cabinet'+(next==='admin'?'#admin':next==='join'?'#join':'');return}setMenu(false);setMode(next);dialog.current?.showModal()}
 function close(){
 if(dialog.current?.querySelector('[data-rendering]')&&!confirm('Остановить монтаж и закрыть кабинет?'))return
 dialog.current?.close();setMode(null)
 }
 useEffect(()=>{const hash=location.hash.slice(1);if(['join','profile','admin'].includes(hash)){location.replace('/cabinet'+(hash==='admin'?'#admin':hash==='join'?'#join':''))}},[])
 function jump(time:number){if(player.current){player.current.currentTime=time;player.current.play().catch(()=>{})}}
 return <div id="top">
 <header><div className="wrap topbar"><Logo/>
 <nav className={menu?'expanded':''} onClick={()=>setMenu(false)}><a href="#how">{t('Как это работает','How it works')}</a><a href="#calc">{t('Калькулятор','Calculator')}</a><button onClick={()=>open('video')}>{t('Пример видео','Sample video')}</button><a href="#faq">FAQ</a></nav>
 <button className="locale" onClick={toggle}>{en?'RU':'EN'}</button><button className="account" onClick={()=>open('profile')}><CircleUserRound size={19}/><span>{t('Личный кабинет','Dashboard')}</span><strong>{t('Кабинет','Account')}</strong></button>
 <button className="menu" aria-label={t('Меню','Menu')} aria-expanded={menu} onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button></div></header>
 <main>
 <section className="hero"><div className="art"/><div className="wrap intro">
 <Platforms/>
 <h1>{en?'Get paid':'Зарабатывай'}<br/><em>{en?'for clips':'на нарезках'}</em></h1>
 <p>{t('Добавляй вставку Ракетка50 в свои ролики и получай ','Add the Ракетка50 banner to your clips and earn ')}<b>{t('20 USDT за каждые 100 000 подтверждённых просмотров.','20 USDT per 100,000 verified views.')}</b></p>
 <div className="actions"><button className="primary" onClick={()=>open('join')}>{t('Стать автором','Join as a creator')}</button><button className="watch" onClick={()=>open('video')}><span><Play fill="currentColor" size={16}/></span>{t('Смотреть пример','Watch example')}</button></div>
 </div></section>
 <section className="wrap how" id="how"><h2>{t('Как это работает','How it works')}</h2>
 <div className="steps">{(en?stepsEn:steps).map(([title,description],i)=><article className="panel" key={title}><div className="stepart"><span>0{i+1}</span><img src={'/step'+(i+1)+'.webp'} alt=""/></div><h3>{title}</h3><p>{description}</p></article>)}</div>
 </section>
 <Estimate en={en}/>
 <section className="wrap split" id="faq"><div><h2>{t('Частые вопросы','FAQ')}</h2><button className="primary" onClick={()=>open('join')}>{t('Стать автором','Join as a creator')}</button></div>
 <div><CountryList en={en}/>{(en?faqsEn:faqs).map(([q,a])=><details key={q}><summary>{q}<Plus/></summary><p>{a}</p></details>)}</div></section>
 </main>
 <footer><div className="wrap"><Logo/><p>{t('Программа для авторов · Рекламные материалы об азартных играх','Creator program · Gambling advertising materials')}</p></div></footer>
 <dialog ref={dialog} aria-label={t('Пример нарезки','Sample clip')} className={mode==='video'?'video':'studioDialog'} onCancel={e=>{e.preventDefault();close()}} onClick={e=>{if(e.currentTarget===e.target)close()}}>
 <div className="inside"><button className="close" aria-label={t('Закрыть','Close')} onClick={close}><X/></button>
 {mode==='video'?<><h3>{t('Пример нарезки','Sample clip')}</h3>
 <video ref={player} poster="/poster.jpg" src="/example.mp4#t=33.7" controls playsInline autoPlay preload="metadata"/>
 <div className="switch"><button onClick={()=>jump(0)}><RotateCcw size={16}/>{t('С начала','From start')}</button><button onClick={()=>jump(33.7)}><Play size={16} fill="currentColor"/>{t('Вставка 00:34','Banner 00:34')}</button></div><small>{t('Только для ознакомления с монтажом','Editing example only')}</small></>:null}
 </div></dialog>
 </div>
}
