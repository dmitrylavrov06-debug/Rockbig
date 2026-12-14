import {useMemo,useRef,useState} from 'react'
import {Check,Search,X} from 'lucide-react'
import {localizedCountries} from '../countries'

const aliases:Record<string,string[]>={RU:['рф','россия','russia'],UA:['украина','україна','ukraine'],CG:['конго'],KG:['киргизия','кыргызстан'],KR:['корея','южная корея'],AE:['оаэ','uae','эмираты','объединённые арабские эмираты'],ZA:['юар'],CI:['кот д ивуар'],BY:['белоруссия'],MD:['молдавия']}
const fold=(s:string)=>s.toLowerCase().replace(/ё/g,'е').normalize('NFD').replace(/[\u0300-\u036f\s’'.-]/g,'')

export function CountryPicker({choices,value,set,en}:{choices:string[],value:string,set:(v:string)=>void,en:boolean}){
 const [query,search]=useState(''),[open,show]=useState(false)
 const field=useRef<HTMLInputElement>(null),list=useRef<HTMLDivElement>(null),previous=useRef(value)
 const options=useMemo(()=>{
  const alt=new Map(localizedCountries(choices,!en).map(c=>[c.code,c.name]))
  return localizedCountries(choices,en).map(c=>({...c,terms:[c.code,c.name,alt.get(c.code)!,...(aliases[c.code]||[])].map(fold)}))
 },[choices,en])
 const word=fold(query)
 const results=options.filter(c=>c.terms.some(v=>v.includes(word)))
 results.sort((a,b)=>Number(b.terms.includes(word))-Number(a.terms.includes(word)))
 function close(){show(false);search('')}
 function cancel(){
  if(!value&&choices.includes(previous.current))set(previous.current)
  close()
 }
 function choose(code:string){set(code);close()}
 function filter(text:string){
  search(text)
  if(list.current)list.current.scrollTop=0
  const key=fold(text)
  const exact=options.find(c=>c.terms.includes(key))
  set(exact?.code||(text?'':previous.current))
 }
 const title=en?'Country of residence':'Страна проживания'
 return <div className="countryPicker">
  <div className="countryLabel">
   <label htmlFor="author-country">{title}</label>
   <button type="button" aria-expanded={open} aria-controls="country-search" onClick={()=>{
    if(open)cancel()
    else {previous.current=value;show(true);requestAnimationFrame(()=>field.current?.focus())}
   }}>{open?<><X size={16}/>{en?'Close':'Закрыть'}</>:<><Search size={16}/>{en?'Search':'Поиск'}</>}</button>
  </div>
  <select data-country id="author-country" name="country" required autoComplete="country" value={value}
   disabled={!choices.length} onChange={e=>choose(e.currentTarget.value)}>
   <option value="" disabled>{choices.length?(en?'Choose a country':'Выбери страну'):(en?'No countries available':'Нет доступных стран')}</option>
   {options.map(c=><option key={c.code} value={c.code}>{c.name}</option>)}
  </select>
  {open&&<div className="countryMenu" id="country-search" onKeyDown={e=>{
   if(e.key==='Escape'){e.preventDefault();cancel()}
  }}>
   <div className="countrySearch"><Search size={18}/><input ref={field} type="search" autoComplete="off" enterKeyHint="done"
    aria-label={en?'Search countries':'Поиск страны'} placeholder={en?'Name or country code':'Название или код страны'} value={query}
    onChange={e=>filter(e.currentTarget.value)}
    onKeyDown={e=>{
     if(e.key==='Enter'&&!e.nativeEvent.isComposing){
      e.preventDefault()
      if(results.length===1||results[0]?.terms.includes(word))choose(results[0].code)
     }
    }}/>
   </div>
   <div className="countryRows" ref={list}>{results.map(c=><button key={c.code} type="button" aria-pressed={value===c.code} onClick={()=>choose(c.code)}>
    <small>{c.code}</small><span>{c.name}</span>{value===c.code&&<Check size={18}/>}
   </button>)}
   {!results.length&&<p role="status">{en?'No matching countries available.':'Нет совпадений среди доступных стран.'}</p>}</div>
  </div>}
 </div>
}
