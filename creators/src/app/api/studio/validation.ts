export async function validTron(value:string){
 const alphabet='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
 if(!/^T[1-9A-HJ-NP-Za-km-z]{33}$/.test(value))return false
 const a=new Uint8Array(25)
 for(const c of value){
  let carry=alphabet.indexOf(c)
  for(let i=a.length-1;i>=0;i--){carry+=58*a[i];a[i]=carry&255;carry>>=8}
  if(carry)return false
 }
 if(a[0]!==65)return false
 const first=await crypto.subtle.digest('SHA-256',a.slice(0,21))
 const check=new Uint8Array(await crypto.subtle.digest('SHA-256',first))
 return a.slice(21).every((b,i)=>b===check[i])
}
