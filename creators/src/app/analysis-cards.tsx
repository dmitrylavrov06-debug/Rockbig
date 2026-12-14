import {useEffect,useRef} from 'react'
import {MessageSquareText} from 'lucide-react'

export const emptyCards={intro:'',outro:'',credit:''}
type Draft=typeof emptyCards
export type Cards={intro?:string,outro?:string}
export const extraTime=(draft:Draft)=>4*(Number(!!draft.intro.trim())+Number(!!(draft.outro.trim()||draft.credit.trim())))
const width=576,height=216
function paint(canvas:HTMLCanvasElement,title:string,text:string,credit:string){
 canvas.width=width;canvas.height=height
 const ctx=canvas.getContext('2d')!
 ctx.fillStyle='#111116';ctx.fillRect(0,0,width,height)
 ctx.fillStyle='#ff5941';ctx.fillRect(0,0,6,height)
 ctx.font='bold 17px Text, sans-serif';ctx.fillStyle='#ff876c'
 ctx.fillText(title.toUpperCase(),28,35)
 const chars=Array.from(text.trim().replace(/\s+/g,' '))
 let lines:string[]=[],size=36
 for(;size>=16;size--){
  ctx.font='bold '+size+'px Text, sans-serif'
  lines=[]
  let line=''
  for(const c of chars){
   if(ctx.measureText(line+c).width>520){
    const i=line.lastIndexOf(' ')
    if(i>line.length*.45){lines.push(line.slice(0,i));line=line.slice(i+1)}
    else {lines.push(line);line=''}
   }
   line=(line+c).trimStart()
  }
  if(line)lines.push(line)
  if(lines.length*size*1.16<=(credit?120:144))break
 }
 const spacing=Math.min(1.16*size,118/Math.max(1,lines.length))
 ctx.fillStyle='#fff';ctx.textBaseline='middle'
 lines.forEach((line,i)=>ctx.fillText(line,28,(credit?109:126)+(i-(lines.length-1)/2)*spacing,520))
 if(credit){ctx.fillStyle='#cccbd3';ctx.font='19px Text, sans-serif';ctx.fillText(credit,28,187,520)}
}
function titles(draft:Draft,en:boolean){
 const credit=draft.credit.trim(),intro=draft.intro.trim(),end=draft.outro.trim()
 return {
  intro:intro?[en?'My take':'Мой разбор',intro,'']:null,
  outro:end?[en?'Takeaway':'Вывод',end,credit?(en?'Source · ':'Источник · ')+credit:'']:credit?[en?'Source':'Источник',credit,'']:null
 }
}
// Fixed-size RGB frames keep user input out of filter expressions and shell commands.
export function frames(draft:Draft,en:boolean){
 const cards:Cards={}
 const content=titles(draft,en)
 for(const key of ['intro','outro'] as const){
  const row=content[key]
  if(!row)continue
  const canvas=document.createElement('canvas')
  paint(canvas,row[0],row[1],row[2])
  const rgba=canvas.getContext('2d')!.getImageData(0,0,width,height).data
  const rgb=new Uint8Array(width*height*3)
  for(let i=0,j=0;i<rgba.length;i+=4){rgb[j++]=rgba[i];rgb[j++]=rgba[i+1];rgb[j++]=rgba[i+2]}
  let raw=''
  for(let i=0;i<rgb.length;i+=8192)raw+=String.fromCharCode(...rgb.subarray(i,i+8192))
  cards[key]=btoa(raw)
 }
 return cards
}
function Preview({row}:{row:string[]}){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{if(ref.current)paint(ref.current,row[0],row[1],row[2])},[row])
 return <canvas ref={ref} role="img" aria-label={row.join(' ')}/>
}
export function AnalysisCards({en,draft,change,disabled=false}:{en:boolean,draft:Draft,change:(v:Draft)=>void,disabled?:boolean}){
 const t=(a:string,b:string)=>en?b:a
 const {intro,outro}=titles(draft,en)
 const seconds=extraTime(draft)
 return <details className="authorCards">
  <summary><MessageSquareText size={18}/>{t('Авторский разбор','My commentary')}{seconds>0&&<span>+{seconds} {t('с','s')}</span>}</summary>
  <div className="cardFields">
   <small>{t('Напиши, на что обратить внимание и что ты об этом думаешь. Каждый титр длится 4 секунды. Все поля необязательны.','Each title card lasts 4 seconds. Leave unused fields blank.')}</small>
   {(['intro','outro','credit'] as const).map(key=>{
    const max=key==='credit'?42:72
    const label=key==='intro'?t('Вступление','Opening'):key==='outro'?t('Вывод','Takeaway'):t('Источник','Source')
    return <label key={key}><span>{label}<small>{draft[key].length}/{max}</small></span>
     <textarea rows={key==='credit'?1:2} aria-label={label} maxLength={max} value={draft[key]} disabled={disabled}
      placeholder={key==='credit'?'@channel':key==='intro'?t('Что заметить в этом фрагменте?','What should we look for?'):t('Что это меняет?','Why does it matter?')}
      onChange={e=>change({...draft,[key]:e.target.value})}/>
    </label>
   })}
   {intro&&<Preview row={intro}/>}
   {outro&&<Preview row={outro}/>}
   {!!seconds&&<button type="button" className="plain" disabled={disabled} onClick={()=>change(emptyCards)}>{t('Убрать титры','Clear cards')}</button>}
  </div>
 </details>
}
