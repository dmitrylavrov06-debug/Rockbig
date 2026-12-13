'use client'
import {useState} from 'react'
import {fmt,type Event,type Lang} from './data'
import {ChartNoAxesCombined} from 'lucide-react'
export default function Chart({list,en,t}:{list:(Event&{earned:number})[],en:boolean,t:Lang}){
 const [period,set]=useState(7),[money,toggle]=useState(false),[hover,point]=useState(-1)
 const today=new Date()
 const days=Array.from({length:period},(_,i)=>{
 const day=new Date(today.getFullYear(),today.getMonth(),today.getDate()+i-period+1)
 return {date:day.toLocaleDateString(en?'en-GB':'ru-RU',{day:'numeric',month:'short'}),value:list.filter(e=>new Date(e.created).toDateString()===day.toDateString()).reduce((s,e)=>s+(money?e.earned:e.delta),0)}
 })
 const max=Math.max(...days.map(d=>d.value),1),sum=days.reduce((s,d)=>s+d.value,0)
 const selected=days[hover]
 return <section className="sheet chart"><div className="row"><h3><ChartNoAxesCombined/>{t('Динамика','Performance')}</h3>
 <div className="seg">{[7,30,90].map(n=><button key={n} aria-pressed={period===n} onClick={()=>{set(n);point(-1)}}>{n}{t(' дн.','d')}</button>)}</div></div>
 <div className="row plotLegend"><div className="lineTabs">{[t('Просмотры','Views'),t('Начисления','Earnings')].map((v,i)=><button key={v} aria-pressed={money===!!i} onClick={()=>toggle(!!i)}>{v}</button>)}</div>
 <b>{selected?selected.date+' · ':''}{fmt(selected?.value??sum,en)}{money?' USDT':''}</b></div>
 <div className="bars" onPointerLeave={()=>point(-1)}>{days.map((d,i)=><button key={i} onFocus={()=>point(i)} onBlur={()=>point(-1)} onClick={()=>point(i)} onPointerEnter={()=>point(i)} aria-label={d.date+' · '+d.value} className={i===hover?'current':''}><i style={{height:d.value?Math.max(4,100*d.value/max)+'%':'2px'}}/></button>)}
 {!sum&&<div className="emptyChart">{t('За этот период пока нет данных','No entries for this period')}</div>}</div>
 <div className="row ticks">{days.filter((_,i)=>period===7||i===0||i===period-1||i===Math.floor(period/2)).map(d=><small key={d.date}>{d.date}</small>)}</div>
 <small className="sub">{t('Прирост по дате подтверждения просмотров.','Growth by the date views were verified.')}</small></section>
}
