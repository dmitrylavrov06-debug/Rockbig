function r50Region(input){
 if(input?.mode==='off')return {mode:'off'}
 if(input?.mode!=='manual')return {mode:'auto'}
 const out={mode:'manual'}
 for(const k of ['x','y','w','h','from','to']){
  const n=input[k]
  if(!Number.isFinite(n)||n<0||n>(k.length===1?100:7200))throw Error('region')
  out[k]=Math.round(n*100)/100
 }
 if(!out.w||!out.h||(out.to&&out.from>=out.to))throw Error('region')
 return out
}
