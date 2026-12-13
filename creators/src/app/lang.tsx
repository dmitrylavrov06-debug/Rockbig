'use client'
import {useState,useEffect} from 'react'
export function useLang(){
 const [en,setEn]=useState(false)
 useEffect(()=>{try{setEn(localStorage.getItem('r50-language')==='en')}catch{}},[])
 useEffect(()=>{document.documentElement.lang=en?'en':'ru';document.title=en?'Ракетка50 • Creator program':'Ракетка50 • Программа для авторов'},[en])
 function toggle(){try{localStorage.setItem('r50-language',en?'ru':'en')}catch{}setEn(!en)}
 return {en,toggle,t:(ru:string,eng:string)=>en?eng:ru}
}
