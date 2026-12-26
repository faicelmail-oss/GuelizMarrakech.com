const assert=require('node:assert/strict');
const {parse,searchEvents,search}=require('../public/assets/smart-search.js');
const i=require('../public/assets/gueliz-search-index.json');
const c={date:'2026-12-26',minute:600,day:5};
const ids=q=>searchEvents(i,q,parse(q),c).map(x=>x.id);
const evt=id=>i.events.find(e=>e.id===id);
for(const [id,flags] of Object.entries({
 'kechmara-nye-2027':['rooftop','dj'],
 'mizaan-nye-2027':['dinner_show','live_music','dj'],
 'buddha-bar-midnight-circus-2027':['dinner_show'],
 'table-du-marche-moulin-rouge-2027':['dinner_show','dj','live_music'],
 'vita-nova-nye-2027':[]
})){
 const e=evt(id);assert(e,id);for(const f of flags)assert(e.features.includes(f),id+': '+f);
 assert(!e.features.includes('nightclub_access'),id);
}
for(const q of ['new year rooftop','réveillon rooftop','nochevieja azotea','رأس السنة سطح'])assert(ids(q).includes('kechmara-nye-2027'),q+': '+ids(q));
for(const q of ['new year dinner mizaan','réveillon dîner mizaan','nochevieja cena mizaan'])assert(ids(q).includes('mizaan-nye-2027'),q+': '+ids(q));
for(const r of i.rows)for(const cuisine of r.cuisines)assert(i.cuisines[cuisine],r.slug+': '+cuisine);
for(const q of ['Thai restaurant','restaurant thaïlandais','restaurante tailandés','مطعم تايلاندي'])assert(parse(q).cuisine.includes('thai'),q);
assert(i.rows.find(r=>r.slug==='la-table-du-marche-hivernage').cuisines.includes('fusion'));
console.log('Five holiday events, intent matching, all cuisine keys and Thai four-language parsing passed.');
