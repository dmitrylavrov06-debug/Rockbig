const net=require('node:net')
function choose(port){
 if(port>13099)throw Error('No unused local port in 13090–13099')
 const s=net.createServer()
 s.once('error',err=>{if(err.code==='EADDRINUSE')choose(port+1);else throw err})
 s.listen(port,'127.0.0.1',()=>s.close(()=>console.log(port)))
}
choose(13090)
