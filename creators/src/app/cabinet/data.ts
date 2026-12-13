import {calculate, type Transfer} from '../rate'
export type User={id:string,username:string,channel:string,extra?:string|null,third?:string|null,status:string}
export type Video={created:number,id:string,url:string,author:string,claimed:number,verified:number,status:string}
export type Settings={nickname:string,country:string,avatar:string,extra:string,third:string,seen:number}
export type Ticket={id:string,author:string,body:string,created:number,thread:string,owner:number,closed:number}
export type Event={id:string,clip:string,delta:number,created:number}
export type Data={api:{youtube:boolean,tiktok:boolean,linked:boolean},counts:{clip:string,count:number,updated:number}[],settings?:Settings,saved?:string,threads:Ticket[],rules:{country:string,status:string}[],transfers:(Transfer&{resolved:number})[],me:User|null,owner:boolean,people:User[],videos:Video[],events:Event[],login?:boolean}
export type Lang=(a:string,b:string)=>string
export type Send=(body?:Record<string,unknown>,silent?:boolean)=>Promise<boolean>
export function entries(total:number,events:Event[]){
 let cumulative=total-events.reduce((s,e)=>s+e.delta,0)
 const opening=calculate(cumulative).amount
 const list=[...events].reverse().map(e=>{
  const before=calculate(cumulative).amount
  cumulative+=e.delta
  return {...e,earned:calculate(cumulative).amount-before}
 })
 return {opening,list}
}
export const fmt=(v:number,en:boolean)=>v.toLocaleString(en?'en-US':'ru-RU')
export const date=(v:number,en:boolean)=>new Date(v).toLocaleString(en?'en-GB':'ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
export const icon=['🚀','🪐','🛰️','🌙','👨‍🚀','☄️']
export const regionLabel=(state:string|undefined,t:Lang)=>state==='allowed'?t('Страна есть в списке программы. Перед публикацией проверь местные требования и правила площадки.','This country is on the program list. Check local requirements and platform rules before posting.'):state==='blocked'?t('Программа недоступна в этой стране.','The program is unavailable in this country.'):t('Условия для страны ещё не подтверждены. До публикации уточни их в поддержке.','Availability is unconfirmed. Contact support before publishing.')
