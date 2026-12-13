export const block=100000
export const rate=20
export function calculate(views:number){
 const blocks=Math.floor(views/block)
 return {blocks,amount:blocks*rate,remainder:views%block,needed:block-views%block}
}
export type Transfer={id:string,author:string,wallet:string,cents:number,state:string,created:number,tx:string|null}
export function balance(views:number,transfers:Transfer[]){
 const earned=calculate(views)
 const sum=(state:string)=>transfers.reduce((s,t)=>s+(t.state===state?t.cents:0),0)/100
 const pending=sum('pending'),paid=sum('paid')
 return {...earned,pending,paid,available:earned.amount-pending-paid}
}
