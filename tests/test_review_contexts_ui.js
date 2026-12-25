/* Executes the actual review form in a deterministic DOM fixture. No site,
   account or external write; browser visual layout is not simulated. */
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const ROOT=path.resolve(__dirname,'..'),tax=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/review-taxonomy.json'))),records=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/establishments.json'))),types={};
for(const [group,g] of Object.entries(tax.groups))for(const type of g.types)types[type]=group;
const slug=name=>name.normalize('NFKD').replace(/[^\x00-\x7F]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
tax.places=Object.fromEntries(records.map(x=>[slug(x.name),{name:x.name,group:types[x.type]||'general',type:x.type}]));
class Element{
 constructor(tag){this.tagName=tag.toLowerCase();this.children=[];this.attrs={};this.handlers={};this._text='';this.className='';this.style={};this.disabled=false;this.checked=false;this.value='';this.open=true;this.classList={add:(...x)=>{this.className=[...new Set([...this.className.split(/\s+/).filter(Boolean),...x])].join(' ')},contains:x=>this.className.split(/\s+/).includes(x),toggle:(x,on)=>{let a=this.className.split(/\s+/).filter(Boolean);if(on&&!a.includes(x))a.push(x);if(!on)a=a.filter(y=>y!==x);this.className=a.join(' ');return !!on}}}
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
 const document={createElement:t=>new Element(t),createElementNS:(_,t)=>new Element(t)};
 const c={lang,place:null,user:{name:'Private test'},ready:Promise.resolve(),routes:{contributions:'/test-only'},show(title){dialog=new Element('dialog');let h=new Element('h2');h.textContent=title;let b=new Element('button');b.className='close';dialog.append(b,h);return dialog},async api(route,method,data){last={route,method,data};return{ok:true}},async refresh(){}};
 const box={window:{GuelizCommunity:c},document,fetch:async u=>{requested=u;return{ok:true,json:async()=>tax}},Intl,Date,Set,FormData,URL,console};
 vm.runInNewContext(fs.readFileSync(path.join(ROOT,'public/assets/review-experience.js'),'utf8'),box);return{review:box.window.GuelizReview,get dialog(){return dialog},get last(){return last},get requested(){return requested}};
}
function button(d,label){const b=d.querySelectorAll('button').find(x=>x.textContent===label);assert.ok(b,'missing '+label);return b}
function questions(d){return d.querySelectorAll('select').filter(x=>x.name?.startsWith('quality-'))}
function question(d,id){const el=questions(d).find(x=>x.name==='quality-'+id);assert(el,'missing '+id);return el}
(async()=>{
 let f=fixture('en');await f.review.open({slug:'al-fassia-gueliz'});assert.equal(f.requested,'/assets/review-schema.json?v=6');let d=f.dialog;
 assert.equal(d.querySelector('h2').textContent,tax.places['al-fassia-gueliz'].name);assert(d.querySelector('.review-studio-header'));assert.equal(d.querySelector('.review-star-number').textContent,'–');
 assert.equal(d.querySelectorAll('.review-star-main').length,1);assert.equal(d.querySelector('.review-star-main').querySelectorAll('button').length,5);
 assert.equal(d.querySelectorAll('.review-star-aspect-row').length,6);
 assert(!/I recommend|Mixed experience|What was the occasion/.test(d.textContent));
 assert(d.textContent.includes('Food'));assert(d.textContent.includes('Service'));assert(d.textContent.includes('Atmosphere'));assert(d.textContent.includes('Add photos')||d.textContent.includes('Choose photos'));
 const chosen={service_speed:'slow',staff_friendliness:'friendly',music_volume:'no_music',seating:'comfortable',booking_ease:'not_applicable'};
 for(const [k,v] of Object.entries(chosen)){const e=question(d,k);assert(e.children.find(o=>o.value===v),k+' '+v);e.value=v;await e.fire('change')}
 await d.querySelector('.review-star-main').querySelectorAll('button')[4].click();assert.equal(d.querySelector('.review-star-number').textContent,'5');assert.equal(d.querySelector('.review-star-feedback').textContent,'Excellent');
 const aspects=d.querySelectorAll('.review-star-aspect-row');
 await aspects[0].querySelectorAll('button')[3].click();await aspects[1].querySelectorAll('button')[4].click();
 const consensus=d.querySelectorAll('input').find(x=>x.type==='checkbox'&&!x.parent.hidden);consensus.checked=true;await consensus.fire('change');
 await button(d,'Post review').click();assert(f.last);assert.equal(f.last.data.details.rating,5);assert.deepEqual({...f.last.data.details.ratings},{food_taste:4,service_quality:5});assert.deepEqual({...f.last.data.details.answers},chosen);assert.equal(f.last.data.text,'');assert(!('recommend' in f.last.data));assert(!('verdict' in f.last.data.details));
 for(const [type,yes,no] of [['hotel','bed_comfort','food_taste'],['pharmacy','privacy','music_volume'],['nightclub','sound_quality','bed_comfort'],['cinema','view_quality','food_taste'],['tailor','fit_result','music_volume'],['gym','equipment_quality','room_quality'],['agency','fee_transparency','food_taste'],['cowork','wifi_reliability','food_taste'],['clothingstore','fitting_comfort','music_volume'],['parcelservice','tracking','food_taste'],['park','maintenance','food_taste']]){
  const slug=Object.keys(tax.places).find(k=>tax.places[k].type===type);let v=fixture('en');await v.review.open({slug});
  const label=tax.rating_labels[yes]?.[1]||tax.questions[yes].label[1];assert(v.dialog.textContent.includes(label)||questions(v.dialog).some(a=>a.name==='quality-'+yes),type+' missing '+yes);assert(!questions(v.dialog).some(a=>a.name==='quality-'+no),type+' unexpected '+no)
 }
 for(const [lang,idx] of [['fr',0],['ar',2],['es',3]]){
  let v=fixture(lang);await v.review.open({slug:'al-fassia-gueliz'});assert.equal(v.dialog.querySelectorAll('.review-star-aspect-row').length,6);assert(v.dialog.textContent.includes(tax.rating_labels.food_taste[idx]));assert(v.dialog.textContent.includes(tax.answer_choices.no_music[idx]));
 }
 let e=fixture('en');await e.review.open({slug:'al-fassia-gueliz',review:{body:'Existing genuine review fixture.',recommend:true,details:{context:'family',contexts:['lunch'],aspects:{food:'good'},answers:{food_taste:'good'}}}});
 await e.dialog.querySelector('.review-star-main').querySelectorAll('button')[3].click();await button(e.dialog,'Post review').click();assert.deepEqual([...e.last.data.details.contexts],['lunch']);assert.equal(e.last.data.details.context,'family');assert.equal(e.last.data.details.aspects.food,'good');assert.equal(e.last.data.details.rating,4);
 console.log('Stars, rating-only submission, subtype-specific questions, four languages, and legacy edit pass. No production writes.');
})().catch(err=>{console.error(err);process.exitCode=1});
