const assert=require('node:assert/strict');
const {parse,searchEvents,search}=require('../public/assets/smart-search.js');
const i=require('../public/assets/gueliz-search-index.json');
const c={date:'2026-12-26',minute:600,day:5};
const ids=q=>searchEvents(i,q,parse(q),c).map(x=>x.id);
const evt=id=>i.events.find(e=>e.id===id);
for(const [id,flags] of Object.entries({
 'nama-rooftop-nye-2027':['rooftop'],
 'nosh-nye-2027':['dinner_show','live_music'],
 'zama-zama-nye-2027':['dinner_show','dj','live_music'],
 'patron-de-la-mer-nye-2027':['dinner_show','live_music']
})){
 const e=evt(id);assert(e,id);for(const f of flags)assert(e.features.includes(f),id+': '+f);
 assert(!e.features.includes('nightclub_access'),id);
}
for(const q of ['new year dinner nama','réveillon dîner nama','nochevieja cena nama'])assert(ids(q).includes('nama-rooftop-nye-2027'),q+': '+ids(q));
for(const q of ['new year dinner nosh','réveillon dîner nosh','nochevieja cena nosh'])assert(ids(q).includes('nosh-nye-2027'),q+': '+ids(q));
for(const q of ['new year dinner zama','réveillon dîner zama','nochevieja cena zama'])assert(ids(q).includes('zama-zama-nye-2027'),q+': '+ids(q));
for(const r of i.rows)for(const cuisine of r.cuisines)assert(i.cuisines[cuisine],r.slug+': '+cuisine);
for(const slug of ['nama-rooftop-marrakech','zama-zama-marrakech','nosh-marrakech'])assert(i.rows.find(r=>r.slug===slug).coord,slug);
console.log('Four distinct festive experiences, venue-specific search and verified mapped profiles passed.');
