// Drafts are generated locally. Only a cleaned title or an author-supplied topic
// can become public text. Never use file paths, source URLs or account data.
export const platforms=['TikTok','Shorts','Reels'] as const
export type Platform=typeof platforms[number]
const categories:[RegExp,string[],string[]][]=[
 [/футбол|(?:^|\s)гол(?:а|ы|ом)?(?=\s|[.!?,]|$)|пенальти|football|soccer|penalty|goal\b/iu,['футбол','матч','спорт'],['football','matchday','sports']],
 [/баскетбол|(?<!кибер)спорт|матч|трениров|хокке|бокс|sport|basketball|hockey|workout/iu,['спорт','моменты','движение'],['sports','highlights','action']],
 [/стендап|юмор|комед|смешн|прикол|шутк|мем|comedy|funny|stand.?up|meme/iu,['юмор','шутки','комедия'],['comedy','humor','funny']],
 [/фильм|кино|сер(иал|ия)|акт[её]р|сцен[аыу]|movie|film|series|cinema/iu,['кино','сцена','киноклуб'],['cinema','film','scene']],
 [/подкаст|интервью|разговор|podcast|interview/iu,['подкаст','разговор','мнение'],['podcast','conversation','opinion']],
 [/музык|концерт|песн|гитар|трек|music|concert|song|guitar/iu,['музыка','ритм','звук'],['music','rhythm','sound']],
 [/путешеств|поездк|туризм|travel|trip\b/iu,['путешествия','маршрут','впути'],['travel','journey','explore']],
 [/кошк|(?:^|\s)кот(?=\s|[.!?,]|$)|котик|котён|котен|собак|щен|животн|\b(cat|dog|kitten|puppy|pets?)s?\b/iu,['животные','питомцы','лапки'],['animals','pets','paws']],
 [/рецепт|кухн|готовим|кулинар|cooking|recipe|food/iu,['кухня','еда','кулинария'],['food','cooking','kitchen']],
 [/игр[аыоуе]|гейм|киберспорт|gaming|gameplay|minecraft|dota|cs2/iu,['игры','гейминг','геймплей'],['gaming','gameplay','videogames']]
]
export function cleanTopic(input:string){
 return Array.from(input.replace(/(?:https?:\/\/|www\.|\bt\.me\/|\byoutu\.be\/|\b(?:youtube|tiktok|instagram)\.com\/)\S+|\S+@\S+|[@#][\p{L}\p{N}._-]+/giu,' ')
  .replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/gu,' ')
  .replace(/\s+/g,' ').trim().replace(/[|·—–\s-]+$/u,'')).slice(0,90).join('').trim()
}
const prompts=[
 ['Какой момент ты бы пересмотрел?','Which part would you replay?'],
 ['Как бы ты назвал этот фрагмент?','What would you call this clip?'],
 ['Что ты заметил первым?','What caught your eye first?']
]
const questions:Record<string,string[]>={
 'футбол':['Что бы ты сделал на месте игрока?','What would you do in the player’s shoes?'],
 'спорт':['Какой момент здесь самый сложный?','Which part looks the hardest?'],
 'юмор':['На какой секунде ты улыбнулся?','Which second made you smile?'],
 'кино':['Как бы ты закончил эту сцену?','How would you end this scene?'],
 'подкаст':['А что бы ты ответил?','What would your answer be?'],
 'музыка':['Что цепляет больше — ритм или мелодия?','Which grabs you more, the beat or the melody?'],
 'путешествия':['Что бы ты посмотрел здесь в первую очередь?','What would you explore here first?'],
 'животные':['Твой питомец тоже так делает?','Does your pet do this too?'],
 'кухня':['Какой ингредиент ты бы добавил?','What ingredient would you add?'],
 'игры':['Какой ход ты бы выбрал?','What move would you make?']
}
export function caption(topic:string,network:Platform,variant:number,en:boolean){
 const subject=cleanTopic(topic)
 const n=(variant+platforms.indexOf(network))%3
 const match=categories.find(([pattern])=>pattern.test(subject))
 const tags=match?match[en?2:1]:en?['clips','highlights','shortvideo']:['нарезка','моменты','короткиевидео']
 const parts=subject?subject.split(/[^\p{L}\p{N}]+/u).filter(v=>/^[\p{L}][\p{L}\p{N}]{3,19}$/u.test(v)&&!/^([a-z]*\d{4,}|когда|очень|этот|почему|после|только|тоже|тогда|будет|этого|about|with|that|this|from|what|when|your|shorts|tiktok|reels)$/iu.test(v)):[]
 const keywords=match?[tags[0],tags[1+n%2]]:[parts.length?parts[n%parts.length]:tags[n],tags[(n+1)%3]]
 const unique=new Map<string,string>()
 for(const tag of [en?'ad':'реклама',...keywords,network,en?'Raketka50':'Ракетка50'])unique.set(tag.toLowerCase(),tag)
 const question=(n===0&&match?questions[match[1][0]]:prompts[n])[en?1:0]
 const description=!subject?question:n===0?subject+'\n'+question:n===1?question+'\n'+subject:(en?'In focus — ':'В кадре — ')+subject+'\n'+question
 return description+'\n\n'+Array.from(unique.values(),t=>'#'+t).join(' ')
}
