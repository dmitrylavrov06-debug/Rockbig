// Hook implementation inside the compiled ShareVideo closure. Capture the current
// video and download button before changing their URLs, including the series row.
const handle=(0,je.useRef)(null), [pending,setPending]=(0,je.useState)(false)
const mobileBox=(0,je.useRef)(null)
;(0,je.useEffect)(()=>{
 R50Transfer.controls(mobileBox.current,W.current,e)
})
;(0,je.useEffect)(()=>{
 const host=mobileBox.current
 return ()=>R50Transfer.controls(host,null)
},[])
function release(){
 const item=handle.current
 if(!item)return
 for(const [el,attr,original] of item.nodes)if(el.getAttribute(attr)===item.url)el.setAttribute(attr,original)
 URL.revokeObjectURL(item.url);handle.current=null
}
async function prepare(){
 if(!t||W.current)return
 D.current?.abort()
 const ctrl=new AbortController()
 D.current=ctrl;setPending(true);s(0);m('')
 try{
  const clip=await R50Transfer.load(t,u,ctrl.signal,s)
  if(ctrl.signal.aborted)return
  W.current=clip;h(true);k(false)
  const url=URL.createObjectURL(clip)
  const nodes=[]
  handle.current={url,nodes}
  const preview=t.replace('/file','/preview')
  for(const el of document.querySelectorAll('a[download],video')){
   const attr=el.tagName==='VIDEO'?'src':'href',src=el.getAttribute(attr)
   if(src!==preview&&src!==t)continue
   if(attr==='src'&&!el.paused)continue
   nodes.push([el,attr,src]);el.setAttribute(attr,url)
   if(el.dataset.r50Save){delete el.dataset.r50Save;el.click()}
  }
  if(!R50Transfer.can(clip))m(R50Transfer.explain(Error('unsupported'),e))
 }catch(err){
  if(ctrl.signal.aborted)return
  k(true);m(R50Transfer.explain(err,e))
 }finally{if(!ctrl.signal.aborted)setPending(false)}
}
;(0,je.useEffect)(()=>{
 W.current=a;h(!!a);s(0)
 if(!a&&t&&le)prepare()
 return ()=>{D.current?.abort();release();W.current=undefined}
},[a,t])
