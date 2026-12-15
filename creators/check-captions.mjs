import assert from 'node:assert/strict'
import {caption,cleanTopic,platforms} from './src/app/captions.ts'

assert.equal(cleanTopic('Финал #тренды @user https://example.com/a name@host.ru t.me/channel'), 'Финал')
assert.equal(Array.from(cleanTopic('🌏'.repeat(120))).length,90)
for(const topic of ['','Финал матча','Новая история','Пенальти','киберспорт','Кот','Music']){
 for(const en of [false,true]){
  for(const network of platforms){
   const options=[0,1,2].map(i=>caption(topic,network,i,en))
   assert.equal(new Set(options).size,3)
   for(const text of options){
    const tags=text.split('\n\n')[1].split(' ')
    assert.equal(tags[0],en?'#ad':'#реклама')
    assert(tags.includes('#'+network))
    assert.equal(new Set(tags.map(t=>t.toLowerCase())).size,tags.length)
    assert(text.includes(topic))
   }
  }
 }
}
assert.match(caption('Гол в финале','TikTok',0,false),/#футбол/)
assert.match(caption('Киберспорт','Reels',1,false),/#гейминг/)
assert.match(caption('How to cook a recipe','Shorts',2,true),/#food/)
console.log('Caption generation PASS')
