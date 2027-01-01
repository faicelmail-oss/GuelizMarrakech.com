/* Exercise the actual built agenda JavaScript over all localized card markup.
   Lightweight DOM fixture makes clock/range regressions repeatable without relying
   on a real-time browser or a timezone-specific host. */
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const catalogue=require('../catalog/neighbourhood.json');
const {parse,searchEvents}=require('../public/assets/smart-search.js');
const {classify}=require('../public/assets/gueliz-live.js');
const index=require('../public/assets/gueliz-search-index.json');
const cutoffIDs=catalogue.events.filter(e=>e.discoveryEndTime).map(e=>e.id);
assert.equal(cutoffIDs.length,28);
const overnightIDs=catalogue.events.filter(e=>e.start==='2026-12-31'&&e.end==='2027-01-01').map(e=>e.id);
assert.equal(overnightIDs.length,40);
const newIDs=['institut-francais-tasuta-n-imal-20270123','institut-francais-clair-de-lune-guillaume-diop-20270131'];
const attrs=s=>Object.fromEntries([...s.matchAll(/([\w-]+)(?:="([^"]*)")?/g)].map(m=>[m[1],m[2]??'']));
const dataset=a=>Object.fromEntries(Object.entries(a).filter(([k])=>k.startsWith('data-')).map(([k,v])=>[k.slice(5).replace(/-([a-z])/g,(_,s)=>s.toUpperCase()),v]));
const node=(a={})=>({hidden:false,textContent:'',events:{},children:[],dataset:{},addEventListener(k,f){this.events[k]=f;},setAttribute(){},append(x){this.children.push(x);},querySelectorAll(){return[]},querySelector(){return node()},scrollIntoView(){},...a});
function testMarkup(path,lang){
 const html=fs.readFileSync(path,'utf8');
 const cards=[...html.matchAll(/<article\b([^>]*\bdata-wo-item\b[^>]*)>(.*?)<\/article>/gs)].map(m=>{const a=attrs(m[1]);return node({id:a.id,dataset:dataset(a),textContent:m[2].replace(/<[^>]*>/g,' ')})});
 assert.equal(cards.length,164,path);assert.equal(new Set(cards.map(c=>c.id)).size,164);
 for(const id of cutoffIDs){const d=cards.find(c=>c.id===id).dataset;assert.equal(d.discoveryEndTime,'06:00');assert(!d.endTime)}
 for(const id of newIDs)assert(cards.some(c=>c.id===id));
 const period=node({value:'today'}),search=node({value:''}),grid=node(),archiveGrid=node(),archive=node({querySelector(){return archiveGrid}}),empty=node(),section=node(),feature=node({dataset:dataset(attrs(html.match(/<article\b([^>]*\bdata-wo-feature\b[^>]*)>/)[1]))}),cinema=node({dataset:{expiry:'2027-01-03T20:00:00Z'}});
 const selectors={'#wo-period':period,'#wo-search':search,'#wo-grid':grid,'#wo-archive':archive,'#wo-empty':empty,'.wo-discovery':section,'[data-wo-feature]':feature,'[data-wo-cinema]':cinema};
 const p=node({querySelector:s=>selectors[s]||node(),querySelectorAll:s=>s==='[data-wo-item]'?cards:[]});
 let now='2027-01-01T10:00:00Z';
 class ClockDate extends Date {constructor(...a){super(...(a.length?a:[now]));}static now(){return Date.parse(now);}}
 const doc={documentElement:{lang},querySelector:s=>s==='.wo-page'?p:null};
 vm.runInNewContext(fs.readFileSync('public/assets/whats-on.js','utf8'),{document:doc,Date:ClockDate,Intl,Object,console,setInterval(){}});
 function visible(){return cards.filter(c=>!c.hidden).map(c=>c.id)}
 let v=visible();for(const id of overnightIDs)assert(!v.includes(id),path+' expired '+id);
 for(const id of newIDs)assert(!v.includes(id),path+' future visible today '+id);
 for(const e of catalogue.events.filter(e=>e.start==='2027-01-01'&&!e.discoveryHold))assert(v.includes(e.id),path+' Jan1 missing '+e.id);
 period.value='all';period.events.change();v=visible();
 for(const id of overnightIDs)assert(!v.includes(id),path+' expired in upcoming '+id);
 for(const id of newIDs)assert(v.includes(id),path+' missing '+id);
 period.value='archive';period.events.change();v=visible();
 for(const id of overnightIDs)assert(v.includes(id),path+' archive missing '+id);
 for(const id of newIDs)assert(!v.includes(id),path+' upcoming in archive '+id);
 period.value='today';now='2027-01-01T03:00:00Z';period.events.change();v=visible();
 for(const id of cutoffIDs)assert(v.includes(id),path+' missing still discoverable overnight '+id);
 console.log(path+': Today, all upcoming, archives, and pre-cutoff regression passed');
}
for(const [p,l] of [['public/agenda/index.html','fr'],['public/en/whats-on/index.html','en'],['public/ar/faaliyat/index.html','ar'],['public/es/agenda/index.html','es']])testMarkup(p,l);
const c={date:'2027-01-01',time:'10:00',minute:600,day:4};
for(const id of overnightIDs){
 const evt=index.events.find(e=>e.id===id);
 if(evt)for(const title of evt.title)assert(!searchEvents(index,title,parse(title),c).some(e=>e.id===id),id);
}
const current=classify(index,c).today;assert(!current.some(e=>overnightIDs.includes(e.id)));
for(const id of newIDs){const e=index.events.find(e=>e.id===id);assert(e,id);for(const title of e.title)assert(searchEvents(index,title,parse(title),c).some(e=>e.id===id),title)}
console.log('Smart search and live classification respect archived events and include verified future activities.');
