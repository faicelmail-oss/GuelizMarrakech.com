const assert=require('node:assert/strict');
const {parse,searchEvents,search}=require('../public/assets/smart-search.js');
const i=require('../public/assets/gueliz-search-index.json');
const clock={date:'2026-12-26',minute:600,day:5};
const ids=q=>searchEvents(i,q,parse(q),clock).map(x=>x.id);
for(const q of ['New Year’s Eve dinner show','réveillon dîner spectacle','nochevieja cena espectáculo','حفلة رأس السنة عشاء عرض'])assert(ids(q).includes('four-seasons-gala-nye-2027'),q);
for(const q of ['New Year family','réveillon enfants','fin de año niños','رأس السنة أطفال']){const a=ids(q);assert(a.includes('four-seasons-kids-nye-2027')&&a.includes('movenpick-sultanoel-2027'),q);assert(!a.includes('four-seasons-gala-nye-2027'),q)}
for(const q of ['New Year nightclub','réveillon boîte de nuit','nochevieja discoteca','رأس السنة نادي ليلي'])assert(!ids(q).some(x=>x.startsWith('four-seasons-')),q);
assert(ids('réveillon rooftop').includes('four-seasons-zest-sundown-20261231'));
assert.equal(parse('réveillon de Noël').yearEnd,false);
for(const q of ['new year dinner mövenpick','réveillon dîner mövenpick','new year dinner es saadi'])assert(!ids(q).some(x=>x.includes('brunch')),q);
assert(ids('new year dinner mövenpick').includes('movenpick-royal-ballroom-nye-2027'));
for(const q of ['Bazzart','Bazz’art','Bazz’art restaurant','international restaurant','restaurant international','restaurante internacional','مطعم عالمي'])assert(search(i,q).exact.some(x=>x.slug==='bazzart-restaurant-marrakech'),q);
console.log('Holiday event intent, four locales, family versus adult nightlife, apostrophe names, international food passed.');
