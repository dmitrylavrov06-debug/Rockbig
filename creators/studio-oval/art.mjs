// Rebuild with node art.mjs > sheet.svg && inkscape sheet.svg -o orbit.png
// The top 1280 px form a frame. The next two 420 px strips are animated separately.
let seed=503
const rnd=()=>((seed=seed*16807%2147483647)/2147483647)
const many=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const sparkle=(x,y,r)=>`<path fill="white" transform="translate(${x} ${y}) scale(${r})" d="M0 -1 Q.08 -.06 .8 0 Q.08 .07 0 1 Q-.08 .07 -.8 0 Q-.08 -.06 0 -1"/>`
const trees=(offset,h,color)=>many(60,i=>{
 const x=i*13-20
 const y=offset+Math.sin(x/110)*24
 const s=(h*(.38+.72*rnd())*(.6+Math.abs(x-360)/440)).toFixed(2)
 return `<path fill="${color}" transform="translate(${x} ${y}) scale(${s})" d="M0 -1L.16 -.57 .08 -.6 .23 -.32 .13 -.35 .29 0 .07 -.03 .07 1H-.07V-.03L-.29 0 -.13 -.35 -.23 -.32 -.08 -.6 -.16 -.57Z"/>`
})
const badge=(i)=>`<g transform="translate(0 ${1280+420*i})">
<g transform="rotate(-5 360 210)">
<path id="burst${i}" d="M52 230L138 176 89 98 220 125 225 53 304 100 411 15 405 98 550 49 530 118 677 114 590 187 670 264 558 262 583 346 467 307 389 394 352 325 192 382 214 311 72 332 125 267Z" stroke="#1a1037" stroke-width="26" stroke-linejoin="round" fill="url(#red)"/>
<use xlink:href="#burst${i}" stroke="#ffdf3e" style="stroke-width:14px"/>
<path fill="url(#dots)" d="M88 228L163 180 134 130 251 155 331 100 393 50 390 122 521 75 480 201 633 256 500 249 541 317 397 288 236 340 248 280 114 312 152 253Z"/>
<g fill="white" font-family="Open Sans" font-weight="800" text-anchor="middle">
<g transform="translate(360 212) skewX(-9) scale(.92 1)">
${many(2,j=>`<text y="${j?0:7}" font-size="79" letter-spacing="-4" stroke="#221333" stroke-width="${j?0:16}" stroke-linejoin="round">РАКЕТКА<tspan fill="#ffe53c">50</tspan></text>`)}
</g>
<rect x="140" y="236" width="440" height="69" fill="#190e35" rx="34" stroke="white" stroke-width="5"/>
<circle cx="180" cy="270" r="25" fill="#23aeed"/><path d="M160 269L198 254 191 286 179 277 173 283 174 274 191 260 170 273Z"/>
<text x="386" y="284" font-size="${i?29:39}" letter-spacing="-1">${i?'СИГНАЛЫ В TELEGRAM':'@raketka50_bot'}</text></g>
<g transform="translate(${i?567:145} ${i?77:85}) rotate(${i?43:29}) scale(.64)" stroke-linejoin="round" stroke="#201238" stroke-width="8">
<path fill="#ffb51c" d="M-24 53Q-42 92 -4 138Q8 102 17 113Q44 67 20 48Z"/><path fill="#fff284" stroke="none" d="M-12 57Q-24 74 -4 104L14 61"/>
<path fill="#fe3151" d="M-34 0Q-80 24 -68 82L0 44 68 82Q80 24 34 0Z"/>
<path fill="white" d="M0 -110Q-70 -58 -32 53H32Q70 -58 0 -110Z"/>
<path fill="#ff3151" d="M0 -110Q-23 -92 -34 -61H34Q23 -92 0 -110Z"/>
<circle r="25" cy="-16" fill="#40dbff"/><path d="M-12 -19L-2 -29" stroke="white" stroke-linecap="round"/>
<path fill="#76649b" d="M-25 53H25L31 69H-31Z"/></g>
</g>${sparkle(75,180,24)}${sparkle(626,300,27)}${sparkle(510,68,17)}
</g>`
console.log(`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="720" height="2120">
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#110b35"/><stop offset=".34" stop-color="#492bb2"/><stop offset=".58" stop-color="#ff547e"/><stop offset=".83" stop-color="#ffbf6a"/><stop offset="1" stop-color="#ff7657"/></linearGradient>
<linearGradient id="red" x2="0" y2="1"><stop stop-color="#ff572b"/><stop offset="1" stop-color="#e80046"/></linearGradient>
<pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="3" fill="#940947" opacity=".36"/></pattern>
<clipPath id="frame"><path clip-rule="evenodd" d="M0 0H720V1280H0Z M12 764a348 292 0 1 0 696 0a348 292 0 1 0 -696 0Z"/></clipPath>
</defs>
<g clip-path="url(#frame)"><path fill="url(#sky)" d="M0 0H720V1280H0Z"/>
${many(270,()=>`<circle cx="${Math.round(rnd()*720)}" cy="${Math.round(rnd()*940)}" r="${(rnd()*2+.3).toFixed(1)}" fill="white" opacity="${rnd().toFixed(1)}"/>`)}
${many(22,()=>sparkle(Math.round(rnd()*720),Math.round(rnd()*900),Math.floor(rnd()*10+4)))}
<path d="M-10 173L174 36 6 168Z M538 456L758 282 549 454Z M-10 418L135 296 0 416Z" fill="#ffedd7"/>
<path fill="#ba447b" d="M0 935L97 1007 151 979 349 1122 530 1028 580 1040 720 931V1280H0Z"/>
<path fill="#743379" d="M0 990L95 1067 165 1048 245 1101 283 1092 401 1146 512 1071 560 1091 720 978V1280H0Z"/>
<path fill="#432365" d="M0 1040L156 1099 193 1095 322 1166 516 1128 720 1030V1280H0Z"/>
${trees(1210,152,'#2e1b58')}${trees(1250,199,'#191337')}${trees(1290,142,'#0d0a24')}
<ellipse cx="360" cy="764" rx="350" ry="294" stroke="#23113f" stroke-width="15" fill="none"/>
<ellipse cx="360" cy="764" rx="349" ry="293" stroke="#fff7df" stroke-width="6" fill="none"/>
</g>${badge(0)}${badge(1)}</svg>`.replace(/<use xlink:href="#burst(\d)"[^>]*\/>/g,(_,i)=>'<path d="'+badge(+i).split('id="burst'+i+'" d="')[1].split('"')[0]+'" fill="url(#red)" stroke="#ffe738" stroke-linejoin="round" stroke-width="13"/>'))
