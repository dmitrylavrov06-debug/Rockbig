import {useEffect,useRef,useState} from 'react'
import {Check,ChevronDown,Search,X} from 'lucide-react'
import {localizedCountries} from '../countries'
const aliases:Record<string,string>={RU:'рф россия russia',UA:'украина україна ukraine',CG:'конго',KG:'киргизия кыргызстан',KR:'корея',AE:'оаэ uae эмираты',ZA:'юар',CI:'кот д ивуар'}
const fold=(s:string)=>s.toLowerCase().replace(/ё/g,'е').normalize('NFD').replace(/[\u0300-\u036f\s’'.-]/g,'')
export function CountryPicker({choices,value,set,en}:{choices:string[],value:string,set:(v:string)=>void,en:boolean}){
 const [query,search]=useState(''),[open,show]=useState(false)
 const ref=useRef<HTMLDivElement>(null),trigger=useRef<HTMLButtonElement>(null)
 const options=localizedCountries(choices,en)
 const alt=new Map(localizedCountries(choices,!en).map(c=>[c.code,c.name]))
 const name=options.find(c=>c.code===value)?.name
 const word=fold(query)
 const results=options.filter(c=>[c.name,alt.get(c.code)||'',c.code,aliases[c.code]||''].some(v=>fold(v).includes(word)))
 if(word.length===2)results.sort((a,b)=>Number(fold(b.code)===word)-Number(fold(a.code)===word))
 function close(){show(false);search('');trigger.current?.focus({preventScroll:true});requestAnimationFrame(()=>trigger.current?.scrollIntoView({block:'nearest',behavior:'instant'}))}
 function choose(code:string){set(code);close()}
 useEffect(()=>{
  if(!open)return
  const dismiss=(e:PointerEvent)=>{if(!ref.current?.contains(e.target as Node)){show(false);search('')}}
  document.addEventListener('pointerdown',dismiss)
  ref.current?.scrollIntoView({block:'nearest',behavior:'instant'})
  return ()=>document.removeEventListener('pointerdown',dismiss)
 },[open])
 return <div ref={ref} className="countryPicker" onKeyDown={e=>{
   if(e.key==='Escape'&&open){e.preventDefault();close()}
 }}>
  <input type="hidden" name="country" value={value}/>
  <button type="button" ref={trigger} data-country aria-expanded={open} aria-label={(en?'Country':'Страна')+(name?', '+name:'')} onClick={()=>open?close():show(true)}>
   <span>{name||(en?'Select your country':'Выбери страну')}</span>{open?<X size={19}/>:<ChevronDown size={19}/>}
  </button>
  {open&&<div className="countryMenu">
   <div className="countrySearch"><Search size={18}/><input type="search" autoComplete="off" aria-label={en?'Search countries':'Поиск страны'} placeholder={en?'Name or country code':'Название или код страны'} value={query}
    onChange={e=>{search(e.target.value);const list=ref.current?.querySelector('.countryRows');if(list)list.scrollTop=0}}
    onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();if(results.length===1||(word&&results[0]&&fold(results[0].code)===word))choose(results[0].code)}}}/>
   </div>
   <div className="countryRows">{results.map(c=><button key={c.code} type="button" aria-pressed={value===c.code} onClick={()=>choose(c.code)}>
    <small>{c.code}</small><span>{c.name}</span>{value===c.code&&<Check size={18}/>}
   </button>)}
   {!results.length&&<p role="status">{en?'No matching countries available.':'Нет совпадений среди доступных стран.'}</p>}</div>
  </div>}
 </div>
}
