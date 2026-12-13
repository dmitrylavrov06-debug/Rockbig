'use client'
import {Invitation} from '../../signin'
import {useState} from 'react'
import {Film,RefreshCw,Plus,ShieldCheck} from 'lucide-react'
import {date,fmt,type Data,type Video,type Send,type Lang} from './data'
import {balance} from '../rate'
import {availableCountries,localizedCountries,programStatus} from '../countries'
import {Support,Country} from './panels'
export type Props={d:Data,en:boolean,t:Lang,send:Send}
const networks={youtube:'YouTube Shorts',tiktok:'TikTok',instagram:'Instagram Reels'}
function platform(url:string){
 const host=new URL(url).hostname
 return host==='www.instagram.com'?'instagram':host==='www.youtube.com'?'youtube':'tiktok'
}
export function Videos({d,en,t,send,items,staff=false,short=false}:Props&{items:Video[],staff?:boolean,short?:boolean}){
 const [filter,set]=useState('all'),[search,find]=useState('')
 const user=(v:Video)=>d.people.find(p=>p.id===v.author)?.username||''
 const shown=items.filter(v=>(filter==='all'||(filter==='waiting'?v.claimed>v.verified:platform(v.url)===filter))&&(v.url+' '+user(v)).toLowerCase().includes(search.toLowerCase()))
 const api=items.some(v=>platform(v.url)==='youtube'?d.api.youtube:platform(v.url)==='tiktok'&&d.api.linked)
 return <section className="sheet library"><div className="row"><h3><Film/>{short?t('Последние видео','Latest videos'):t('Видео','Videos')} · {items.length}</h3>
 {!short&&!staff&&api&&<button className="plain" onClick={()=>send({action:'sync'})}><RefreshCw size={16}/>{t('Обновить','Refresh')}</button>}</div>
 {!short&&!!items.length&&<div className="fields toolRow"><input value={search} aria-label={t('Поиск','Search')} placeholder={staff?t('Ник или ссылка','Username or link'):t('Поиск по ссылке','Search by link')} onChange={e=>find(e.target.value)}/><select aria-label={t('Фильтр','Filter')} value={filter} onChange={e=>set(e.target.value)}><option value="all">{t('Все видео','All videos')}</option>{Object.entries(networks).map(([id,name])=><option key={id} value={id}>{name}</option>)}<option value="waiting">{t('На сверке','Pending count')}</option></select></div>}
 {!items.length?<p>{t('Здесь появятся добавленные ролики и их статистика.','Your submitted clips and view counts will appear here.')}</p>:!shown.length?<p>{t('Совпадений нет.','No matches.')}</p>:null}
 {(short?shown.slice(0,4):shown).map(v=>{
 const count=d.counts.find(x=>x.clip===v.id),net=networks[platform(v.url)],total=v.verified||0,waiting=v.claimed>total
 return <div className="clipRow" key={v.id}><div className="item">
 <div><a target="_blank" rel="noreferrer" href={v.url}>{net} · {staff?user(v):v.url.split('/').at(-1)}</a><small>{date(v.created,en)}</small></div>
 <div><b>{fmt(total,en)}</b><small>{t('Подтверждено','Verified')}</small></div></div>
 {waiting&&<small className="pending">{t('На сверке','Pending verification')} · {fmt(v.claimed,en)}</small>}
 {count&&<small className="sub">{net} · {fmt(count.count,en)} · {date(count.updated,en)}</small>}
 {!short&&(!staff||waiting)&&<details><summary>{staff?t('Сверить просмотры','Verify count'):t('Обновить просмотры','Update views')}</summary>
 <form onSubmit={async e=>{e.preventDefault();const f=e.currentTarget,n=Number(new FormData(f).get('count'))
 if(staff&&!confirm(t('Сохранить итоговое число просмотров?','Confirm the cumulative view count?')+' '+fmt(n,en)))return
 if(await send(staff?{action:'recount',id:v.id,verified:n}:{action:'refresh',id:v.id,claimed:n})) {f.reset();f.closest('details')?.removeAttribute('open')}
 }}>
 <label>{t('Всего просмотров с момента публикации','Total views since publication')}<input type="number" inputMode="numeric" name="count" required min={staff?total:v.claimed+1} max={staff?v.claimed:10000000000} defaultValue={staff?v.claimed:count&&count.count>v.claimed?count.count:undefined}/></label>
 <button className="account">{t('Сохранить','Save')}</button></form></details>}
 </div>})}</section>
}
export function AddVideo({send,t}:Props){
 return <div className="sheet"><h3><Plus/>{t('Добавить ролик','Add video')}</h3>
 <form onSubmit={async e=>{e.preventDefault();const el=e.currentTarget,f=new FormData(el);if(await send({action:'submit',url:f.get('url'),claimed:Number(f.get('claimed'))}))el.reset()}}>
 <label>{t('Прямая ссылка на публикацию','Direct link to the post')}<input type="url" required name="url" placeholder="https://www.instagram.com/reel/…"/><small>TikTok · YouTube Shorts · Instagram Reels</small></label>
 <label>{t('Просмотры по статистике (необязательно)','View count (optional)')}<input type="number" name="claimed" min={0} max={10000000000} inputMode="numeric" placeholder="0"/></label>
 <button className="primary">{t('Добавить видео','Add video')}</button>
 <small>{t('Ролик появится сразу. Для начисления нужно сверить просмотры.','Your clip appears immediately. Payment requires verified views.')}</small></form></div>
}
export function Admin(props:Props){
 const {d,t,en,send}=props
 const [tab,set]=useState(0),[country,region]=useState('')
 return <><div className="lineTabs manageTabs">{[t('Просмотры','Views'),t('Выплаты','Payouts'),t('Авторы','Authors'),t('Обращения','Tickets'),t('Страны','Countries')].map((s,i)=><button key={i} aria-pressed={tab===i} onClick={()=>set(i)}>{s}</button>)}</div>
 {tab===0&&<Videos {...props} items={d.videos} staff/>}
 {tab===1&&<div className="sheet"><h3>{t('Заявки на вывод','Payout requests')}</h3>{!d.transfers.length&&<p>{t('Заявок пока нет.','No requests yet.')}</p>}
 {d.transfers.map(p=><div className="record" key={p.id}>
 <div className="row"><b>{d.people.find(a=>a.id===p.author)?.username} · {fmt(p.cents/100,en)} USDT</b><small>{date(p.created,en)} · TRC-20</small></div><code>{p.wallet}</code>
 {p.state==='pending'?<form onSubmit={e=>{e.preventDefault();if(confirm(t('Подтверди, что перевод уже отправлен вручную.','Confirm the funds have already been sent manually.')))send({action:'paid',id:p.id,tx:new FormData(e.currentTarget).get('tx')})}}>
 <label>{t('TXID выполненного перевода','Completed transfer TXID')}<input name="tx" required pattern="[a-fA-F0-9]{64}"/></label>
 <div className="row"><button className="primary">{t('Подтвердить','Confirm')}</button>
 <button type="button" onClick={()=>{if(confirm(t('Вернуть средства на баланс?','Return funds to the balance?')))send({action:'reject',id:p.id})}}>{t('Отклонить','Reject')}</button></div></form>:p.tx?<a target="_blank" rel="noreferrer" href={'https://tronscan.org/#/transaction/'+p.tx}>TRONSCAN</a>:t('Отклонено','Rejected')}</div>)}</div>}
 {tab===2&&<Invitation t={t}/>}
 {tab===2&&<section className="sheet"><h3>{t('Авторы','Authors')} · {d.people.length}</h3>{d.people.map(a=><div className="item" key={a.id}><a target="_blank" rel="noreferrer" href={'https://t.me/'+a.username.slice(1)}>{a.username}</a><div className="profileLinks">{[a.channel,a.extra,a.third].map(c=>c&&<a key={c} target="_blank" rel="noreferrer" href={c}>{platform(c)==='instagram'?'Instagram':platform(c)==='youtube'?'YouTube':'TikTok'}</a>)}</div><b>{balance(d.videos.filter(v=>v.author===a.id).reduce((s,v)=>s+(v.verified||0),0),d.transfers.filter(p=>p.author===a.id)).available} USDT</b></div>)}</section>}
 {tab===3&&<Support {...props} staff/>}
 {tab===4&&<section className="sheet"><h3><ShieldCheck/>{t('Условия по странам','Country settings')}</h3>
 <p>{t('Регистрация и добавление роликов открыты только для доступных стран. Изменения не влияют на вывод заработанных средств.','Only available countries can register and submit videos. Changes do not affect withdrawals.')}</p>
 <form onSubmit={e=>{e.preventDefault();send({action:'region',country,status:new FormData(e.currentTarget).get('status')})}}>
 <Country value={country} set={region} en={en}/><select key={country} aria-label={t('Статус страны','Country status')} name="status" defaultValue={programStatus(country,d.rules)}><option value="unknown">{t('Уточнить условия','Unconfirmed')}</option><option value="allowed">{t('Доступно','Available')}</option><option value="blocked">{t('Недоступно','Unavailable')}</option></select><button className="primary">{t('Сохранить','Save')}</button></form>
 <h3 className="regionHeading">{t('Доступные страны','Available countries')} · {availableCountries(d.rules).length}</h3>
 {localizedCountries(availableCountries(d.rules),en).map(({code,name})=><div key={code} className="item"><b>{name}</b><span>{code}</span></div>)}
 {d.rules.filter(r=>r.status!=='allowed').map(r=><div key={r.country} className="item"><b>{localizedCountries([r.country],en)[0].name}</b><span>{r.status==='unknown'?t('Уточнить','Unconfirmed'):t('Недоступно','Unavailable')}</span></div>)}</section>}
 </>
}
