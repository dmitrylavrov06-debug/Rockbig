export const countries='AW AF AO AI AX AL AD AE AR AM AS AQ TF AG AU AT AZ BI BE BJ BQ BF BD BG BH BS BA BL BY BZ BM BO BR BB BN BT BV BW CF CA CC CH CL CN CI CM CD CG CK CO KM CV CR CU CW CX KY CY CZ DE DJ DM DK DO DZ EC EG ER EH ES EE ET FI FJ FK FR FO FM GA GB GE GG GH GI GN GP GM GW GQ GR GD GL GT GF GU GY HK HM HN HR HT HU ID IM IN IO IE IR IQ IS IL IT JM JE JO JP KZ KE KG KH KI KN KR KW LA LB LR LY LC LI LK LS LT LU LV MO MF MA MC MD MG MV MX MH MK ML MT MM ME MN MP MZ MR MS MQ MU MW MY YT NA NC NE NF NG NI NU NL NO NP NR NZ OM PK PA PN PE PH PW PG PL PR KP PT PY PS PF QA RE RO RU RW SA SD SN SG GS SH SJ SB SL SV SM SO PM RS SS ST SR SK SI SE SZ SX SC SY TC TD TG TH TJ TK TM TL TO TT TN TR TV TW TZ UG UA UM UY US UZ VA VC VE VG VI VN VU WF WS YE ZA ZM ZW'.split(' ')

// Program availability. An explicit administrator setting supersedes the default.
export const programCountries='AR AM AZ BD BY BJ BR BO BF KH CM CL CO CG CR CI EC EG GH GL GT IN ID JP KE KG MO MY ML MX MD NE NG PK PE PH PL QA RU RW SN ZA KR LK TJ TH TG TR TM UG AE UZ VE VN ZM ZW UA'.split(' ')
export type RegionRule={country:string,status:string}
export function programStatus(code:string,rules:RegionRule[]){
 const override=rules.find(r=>r.country===code)
 return override?.status??(programCountries.includes(code)?'allowed':'blocked')
}
export function availableCountries(rules:RegionRule[]){
 return countries.filter(c=>programStatus(c,rules)==='allowed')
}
export function localizedCountries(codes:string[],en:boolean){
 const lang=en?'en':'ru',display=typeof Intl.DisplayNames==='function'?new Intl.DisplayNames([lang],{type:'region'}):null
 const names:Record<string,string>=en?{CG:'Republic of the Congo',MO:'Macao',KR:'South Korea'}:{CG:'Республика Конго',KG:'Кыргызстан',KR:'Южная Корея',ZA:'Южная Африка',MO:'Макао',CD:'ДР Конго'}
 return codes.map(code=>({code,name:names[code]||display?.of(code)||code})).sort((a,b)=>a.name.localeCompare(b.name,lang))
}
