async function ba(){
 if(x||pending)return
 if(!W.current)return prepare()
 m('')
 try{
  const promise=R50Transfer.send(W.current)
  S(true)
  await promise
  m(o('Заверши публикацию в приложении. Подпись копируется отдельно.','Finish in the app. Copy the caption separately.'))
 }catch(err){
  if(err.name!=='AbortError'){k(true);m(R50Transfer.explain(err,e,true))}
 }finally{S(false)}
}
