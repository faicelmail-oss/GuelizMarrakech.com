const assert=require('node:assert/strict');
const {parse,searchEvents,search}=require('../public/assets/smart-search.js');
const i=require('../public/assets/gueliz-search-index.json');
const c={date:'2026-12-26',minute:600,day:5};
const ids=(q,clock=c)=>searchEvents(i,q,parse(q),clock).map(x=>x.id);
const evt=id=>i.events.find(e=>e.id===id);
for(const q of ['DJ tonight','DJ ce soir','DJ esta noche','دي جي الليلة']){
 const a=ids(q); assert(a.includes('leone-cartoon-record-dimmish-20261226'),q+': '+a);
 assert(a.includes('comptoir-darna-dj-amine-k-20261226'),q+': '+a);
 assert(a.includes('lenvers-rikku-20261226'),q+': '+a);
 assert(!a.includes('leone-notre-dame-20261227'),q);
}
for(const q of ['DJ tomorrow','DJ demain','DJ mañana','دي جي غدا']){assert(ids(q).includes('leone-notre-dame-20261227'),q+': '+ids(q));assert(ids(q).includes('lenvers-azzeddine-20261227'),q+': '+ids(q))}
for(const [id,flags] of Object.entries({
 'folk-nye-2027':['dinner_show','dj','live_music'],
 'ikoya-nye-2027':['dinner_show'],
 'le-douar-nye-2027':['dinner_show','live_music'],
 'noto-nye-2027':['dinner_show','dj','live_music'],
 'ofrenchy-nye-2027':['dinner_show','dj','live_music'],
 'the-mix-nye-2027':['dinner_show','live_music']
})){
 const e=evt(id);for(const f of flags)assert(e.features.includes(f),id+': '+f);
 assert(!e.features.includes('nightclub_access'),id);
}
assert(!evt('le-douar-nye-2027').features.includes('rooftop'),'NYE dinner is in the immersive space, not the rooftop');
assert(!evt('le-palace-nye-2027').features.includes('nightclub_access'),'Dinner reservation not proof of club access');
assert(!evt('so-lounge-oriental-nye-2027').features.includes('nightclub_access'),'Dinner reservation not proof of club access');
assert(!evt('theatro-hangover-20270103').features.includes('dj'),'Unannounced lineup');
assert(!evt('yslm-otello-20270424').features.includes('live_music'),'Screened opera, no live musicians on site');
assert(!evt('elisa-tovati-booklore').features.includes('live_music'),'Book event');
for(const q of ['New Year nightclub','réveillon boîte de nuit','nochevieja discoteca','رأس السنة نادي ليلي']){
 const a=ids(q);assert(a.includes('leone-paloma-20261231'),q+': '+a);assert(a.includes('lenvers-nye-mendy-uma-20261231'),q+': '+a);
 for(const id of ['noto-nye-2027','folk-nye-2027','le-palace-nye-2027','so-lounge-oriental-nye-2027'])assert(!a.includes(id),q+': '+id);
}
console.log('Verified dated DJ, dinner/show, nightclub and recorded-program exclusion checks in four locales passed.');
