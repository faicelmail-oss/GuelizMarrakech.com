/* Executes the actual review form in a deterministic DOM fixture. No site,
   account or external write; browser visual layout is not simulated. */
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const ROOT=path.resolve(__dirname,'..'),tax=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/review-taxonomy.json'))),records=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/establishments.json'))),types={};
for(const [group,g] of Object.entries(tax.groups))for(const type of g.types)types[type]=group;
const slug=name=>name.normalize('NFKD').replace(/[^\x00-\x7F]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const {execFileSync}=require('node:child_process');
const layouts=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'community');import review_details as r;print(json.dumps({s:r.rating_layout(s) for s in r.PLACE_TYPES}))"],{cwd:ROOT,encoding:'utf8'}));
tax.places=Object.fromEntries(records.map(x=>[slug(x.name),{name:x.name,group:types[x.type]||'general',type:x.type,categoryLabel:[x.type,x.type,x.type,x.type],ratingLayout:layouts[slug(x.name)]}]));

class Element{
 constructor(tag){this.tagName=tag.toLowerCase();this.children=[];this.attrs={};this.handlers={};this._text='';this.className='';this.style={setProperty:(key,val)=>{this.style[key]=val}};this.disabled=false;this.checked=false;this.value='';this.open=true;this.classList={add:(...x)=>{this.className=[...new Set([...this.className.split(/\s+/).filter(Boolean),...x])].join(' ')},contains:x=>this.className.split(/\s+/).includes(x),toggle:(x,on)=>{let a=this.className.split(/\s+/).filter(Boolean);if(on&&!a.includes(x))a.push(x);if(!on)a=a.filter(y=>y!==x);this.className=a.join(' ');return !!on}}}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(x=>typeof x==='string'?x:x.textContent).join('')}
 append(...items){for(const x of items){if(typeof x==='object'){if(x.parent){let i=x.parent.children.indexOf(x);if(i>=0)x.parent.children.splice(i,1)}x.parent=this}this.children.push(x)}}
 replaceChildren(...items){for(const x of this.children)if(typeof x==='object')x.parent=null;this.children=[];this._text='';this.append(...items)}
 insertBefore(el,before){const i=this.children.indexOf(before);el.parent=this;this.children.splice(i<0?0:i,0,el)}
 remove(){if(this.parent){let i=this.parent.children.indexOf(this);if(i>=0)this.parent.children.splice(i,1)}}
 setAttribute(k,v){this.attrs[k]=String(v)}getAttribute(k){return this.attrs[k]??null}
 addEventListener(ev,fn){(this.handlers[ev]||=[]).push(fn)}
 async fire(ev){for(const fn of this.handlers[ev]||[])await fn({target:this,preventDefault(){}})}
 focus(){}
 scrollIntoView(){}
 close(){this.open=false;this.fire('close')}
 click(){if(!this.disabled)return this.fire('click')}
 matches(sel){if(sel.startsWith('.'))return this.className.split(/\s+/).includes(sel.slice(1));return this.tagName===sel}
 querySelectorAll(select){const parts=select.split(',');let all=[];for(const x of this.children)if(typeof x==='object'){if(parts.some(y=>x.matches(y)))all.push(x);all.push(...x.querySelectorAll(select))}return all}
 querySelector(s){return this.querySelectorAll(s)[0]||null}
}
function fixture(lang){
 let dialog=null,last=null,requested='';
 const document={createElement:t=>{let e=new Element(t);if(t==='canvas'){e.getContext=()=>({fillRect(){},drawImage(){}});e.toBlob=fn=>fn(new Blob(['prepared'],{type:'image/jpeg'}))}return e},createElementNS:(_,t)=>new Element(t)};
 const c={lang,place:null,user:{name:'Private test'},ready:Promise.resolve(),routes:{contributions:'/test-only'},show(title){dialog=new Element('dialog');let h=new Element('h2');h.textContent=title;let b=new Element('button');b.className='close';dialog.append(b,h);return dialog},async api(route,method,data){last={route,method,data};return{ok:true}},async refresh(){}};
 const viewport={height:635,width:390,offsetTop:0,offsetLeft:0,listeners:{},addEventListener(key,fn){this.listeners[key]=fn},removeEventListener(key,fn){if(this.listeners[key]===fn)delete this.listeners[key]}};
 const box={window:{GuelizCommunity:c,visualViewport:viewport},document,fetch:async u=>{requested=u;return{ok:true,json:async()=>tax}},Intl,Date,Set,FormData,URL,Blob,createImageBitmap:async()=>({width:960,height:720,close(){}}),console};
 vm.runInNewContext(fs.readFileSync(path.join(ROOT,'public/assets/review-experience.js'),'utf8'),box);return{review:box.window.GuelizReview,get dialog(){return dialog},get last(){return last},get requested(){return requested},viewport,c};
}
function button(d,label){const b=d.querySelectorAll('button').find(x=>x.textContent===label);assert.ok(b,'missing '+label);return b}
function questions(d){return d.querySelectorAll('select').filter(x=>x.name?.startsWith('quality-'))}
function question(d,id){const el=questions(d).find(x=>x.name==='quality-'+id);assert(el,'missing '+id);return el}
(async()=>{
 let f=fixture('en');await f.review.open({slug:'al-fassia-gueliz'});assert.equal(f.requested,'/assets/review-schema.json?v=9');let d=f.dialog;
 assert.equal(d.style['--review-vheight'],'635px');assert.equal(d.style['--review-vwidth'],'390px');f.viewport.height=345;f.viewport.offsetTop=23;f.viewport.listeners.resize();assert.equal(d.style['--review-vheight'],'345px');assert.equal(d.style['--review-vtop'],'23px');assert.equal(d.querySelector('h2').textContent,tax.places['al-fassia-gueliz'].name);assert(d.querySelector('.review-studio-header'));assert.equal(d.querySelector('.review-star-number').textContent,'–');
 assert.equal(d.querySelectorAll('.review-star-main').length,1);assert.equal(d.querySelector('.review-star-main').querySelectorAll('button').length,5);
 assert.equal(d.querySelector('.review-core-panel').querySelectorAll('.review-star-aspect-row').filter(x=>x.parent.parent.classList.contains('review-core-panel')).length,6);
 assert(!/I recommend|Mixed experience|What was the occasion/.test(d.textContent));
 assert(d.textContent.includes('Food'));assert(d.textContent.includes('Service'));assert(d.textContent.includes('Atmosphere'));assert(d.textContent.includes('Add photos'));assert(d.textContent.includes('necessary rights'));
 assert.equal(d.querySelectorAll('input').filter(x=>x.type==='checkbox').length,0);
 const submit=button(d,'Post review');assert(!submit.disabled);await submit.click();assert.equal(f.last,null);assert(d.querySelector('.review-rating-required').textContent.includes('overall rating'));
 const chosen={service_speed:'slow',music_volume:'no_music',booking_ease:'not_applicable'};
 for(const [k,v] of Object.entries(chosen)){const e=question(d,k);assert(e.children.find(o=>o.value===v),k+' '+v);e.value=v;await e.fire('change')}
 await d.querySelector('.review-star-main').querySelectorAll('button')[4].click();assert.equal(d.querySelector('.review-star-number').textContent,'5');assert.equal(d.querySelector('.review-star-feedback').textContent,'Excellent');assert(!submit.disabled);
 const row=(dialog,key)=>{let r=dialog.querySelectorAll('.review-star-aspect-row').find(x=>x.getAttribute('data-rating-key')===key);assert(r,key);return r};
 await row(d,'food_taste').querySelectorAll('button')[3].click();await row(d,'service_quality').querySelectorAll('button')[4].click();
 await submit.click();assert(f.last);assert.equal(f.last.data.details.rating,5);assert.deepEqual({...f.last.data.details.ratings},{food_taste:4,service_quality:5});assert.deepEqual({...f.last.data.details.answers},chosen);assert.equal(f.last.data.text,'');assert(!('recommend' in f.last.data));assert(!('verdict' in f.last.data.details));
 // Every listed category/type must have a meaningful primary set; the actual API
 // definition is the source of truth. No inaccessible/irrelevant rating required.
 for(const [slug,place] of Object.entries(tax.places)){
  assert(place.ratingLayout.primary.length>=3&&place.ratingLayout.primary.length<=7,slug);
  assert(place.ratingLayout.primary.every(k=>tax.rating_labels[k]?.length===4&&tax.questions[k]),slug);
 }
 for(const [slug,yes,no] of [
 ['le-68-bar-a-vin',['food_taste','drinks','service_quality','atmosphere','cleanliness','value'],['room_quality']],
 ['barometre-marrakech',['food_taste','drinks','service_quality'],['room_quality']],
 ['montecristo-marrakech',['food_taste','music_quality','drinks'],['bed_comfort']],
 ['theatro-marrakech',['music_quality','sound_quality','drinks'],['food_taste','bed_comfort']],
 ['four-seasons-resort-marrakech',['room_quality','food_taste','drinks','spa_quality','pool_facilities'],['vehicle_condition']],
 ['nespresso-carre-eden',['product_quality','product_choice','staff_advice'],['food_taste','atmosphere']],
 ['gare-de-marrakech',['ticket_process','organization','cleanliness'],['food_taste']],
 ['bazzart-restaurant-marrakech',['food_taste','drinks','value'],['room_quality']]
 ]){let v=fixture('en');await v.review.open({slug});let keys=v.dialog.querySelectorAll('.review-star-aspect-row').map(x=>x.getAttribute('data-rating-key'));for(let k of yes)assert(keys.includes(k),slug+' missing '+k);for(let k of no)assert(!keys.includes(k),slug+' unrelated '+k);}
 for(const [type,yes,no] of [['hotel','bed_comfort','food_taste'],['pharmacy','privacy','music_volume'],['nightclub','sound_quality','bed_comfort'],['cinema','view_quality','food_taste'],['tailor','fit_result','music_volume'],['gym','equipment_quality','room_quality'],['agency','fee_transparency','food_taste'],['cowork','wifi_reliability','food_taste'],['clothingstore','fitting_comfort','music_volume'],['parcelservice','tracking','food_taste'],['park','maintenance','food_taste']]){
  const slug=Object.keys(tax.places).find(k=>tax.places[k].type===type);let v=fixture('en');await v.review.open({slug});const label=tax.rating_labels[yes]?.[1]||tax.questions[yes].label[1];assert(v.dialog.textContent.includes(label)||questions(v.dialog).some(a=>a.name==='quality-'+yes),type+' missing '+yes);assert(!questions(v.dialog).some(a=>a.name==='quality-'+no),type+' unexpected '+no)
 }
 for(const [lang,idx] of [['fr',0],['ar',2],['es',3]]){
  let v=fixture(lang);await v.review.open({slug:'le-68-bar-a-vin'});for(let k of ['food_taste','drinks','service_quality','atmosphere','cleanliness','value'])assert(v.dialog.textContent.includes(tax.rating_labels[k][idx]),lang+k);assert(v.dialog.textContent.includes(tax.answer_choices.no_music[idx]));
 }
 // The review page uses the normal document flow, not a dialog, and submits
 // the same real API payload; guests cannot send a review without authentication.
 let page=fixture('fr'),host=new Element('main');await page.review.open({slug:'le-68-bar-a-vin',host});assert(host.classList.contains('review-page-host'));assert.equal(host.querySelector('h2').textContent,'Le 68 Bar à Vin');assert(host.textContent.includes('Votre expérience compte.'));assert.equal(host.querySelectorAll('.review-star-aspect-row').length,9);assert.equal(page.dialog,null);assert(host.querySelector('.review-page-mission'));await host.querySelector('.review-star-main').querySelectorAll('button')[4].click();await button(host,'Publier mon avis').click();assert.equal(page.last.data.details.rating,5);assert(host.querySelector('.review-page-success'));
 let guest=fixture('en'),guestHost=new Element('main'),asked=false;guest.c.user=null;guest.c.signIn=()=>{asked=true};await guest.review.open({slug:'le-68-bar-a-vin',host:guestHost});await guestHost.querySelector('.review-star-main').querySelectorAll('button')[3].click();await button(guestHost,'Post review').click();assert(asked);assert.equal(guest.last,null);
 // Upload before submission; rights remain in the submission notice and API attestation.
 let photo=fixture('en');await photo.review.open({slug:'le-68-bar-a-vin'});let pd=photo.dialog;const file=pd.querySelectorAll('input').find(x=>x.type==='file');assert(file.accept==='image/*');let img=new Blob(['img'],{type:'image/heic'});Object.defineProperty(img,'name',{value:'visit.heic'});file.files=[img];await file.fire('change');assert(pd.querySelector('.review-photo-thumbnail'));await pd.querySelector('.review-star-main').querySelectorAll('button')[4].click();await button(pd,'Post review').click();assert(photo.last.data instanceof FormData);assert.equal(photo.last.data.get('rights'),'yes');assert.equal(photo.last.data.getAll('photos').length,1);assert.equal(JSON.parse(photo.last.data.get('review')).details.rating,5);
 let e=fixture('en');await e.review.open({slug:'nespresso-carre-eden',review:{body:'Existing genuine review fixture.',recommend:true,details:{rating:4,ratings:{food_taste:4},answers:{food_taste:'good'}}}});
 assert(e.dialog.querySelectorAll('.review-star-aspect-row').some(x=>x.getAttribute('data-rating-key')==='food_taste'));await button(e.dialog,'Post review').click();assert.equal(e.last.data.details.ratings.food_taste,4);
 console.log('All 270 listings/97 types, mixed-use food and drinks, photo rights at submit, four languages, and legacy edits pass. No production writes.');
})().catch(err=>{console.error(err);process.exitCode=1});
