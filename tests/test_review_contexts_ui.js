/* Executes the actual review form in a deterministic DOM fixture. No site,
   account or external write; browser visual layout is not simulated. */
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const ROOT=path.resolve(__dirname,'..'),tax=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/review-taxonomy.json'))),records=JSON.parse(fs.readFileSync(path.join(ROOT,'catalog/establishments.json'))),types={};
for(const [group,g] of Object.entries(tax.groups))for(const type of g.types)types[type]=group;
const slug=name=>name.normalize('NFKD').replace(/[^\x00-\x7F]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
tax.places=Object.fromEntries(records.map(x=>[slug(x.name),{name:x.name,group:types[x.type]||'general',type:x.type}]));
class Element{
 constructor(tag){this.tagName=tag.toLowerCase();this.children=[];this.attrs={};this.handlers={};this._text='';this.className='';this.style={};this.disabled=false;this.checked=false;this.value='';this.open=true;this.classList={add:(...x)=>{this.className=[...new Set([...this.className.split(/\s+/).filter(Boolean),...x])].join(' ')},contains:x=>this.className.split(/\s+/).includes(x)}}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(x=>typeof x==='string'?x:x.textContent).join('')}
 append(...items){for(const x of items){if(typeof x==='object'){if(x.parent){let i=x.parent.children.indexOf(x);if(i>=0)x.parent.children.splice(i,1)}x.parent=this}this.children.push(x)}}
 replaceChildren(...items){for(const x of this.children)if(typeof x==='object')x.parent=null;this.children=[];this._text='';this.append(...items)}
 insertBefore(el,before){const i=this.children.indexOf(before);el.parent=this;this.children.splice(i<0?0:i,0,el)}
 remove(){if(this.parent){let i=this.parent.children.indexOf(this);if(i>=0)this.parent.children.splice(i,1)}}
 setAttribute(k,v){this.attrs[k]=String(v)}getAttribute(k){return this.attrs[k]??null}
 addEventListener(ev,fn){(this.handlers[ev]||=[]).push(fn)}
 async fire(ev){for(const fn of this.handlers[ev]||[])await fn({target:this,preventDefault(){}})}
 focus(){}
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
function options(d){return d.querySelectorAll('.review-context-choice').map(x=>x.textContent)}
(async()=>{
 let f=fixture('en');await f.review.open({slug:'al-fassia-gueliz'});assert.equal(f.requested,'/assets/review-schema.json?v=4');let d=f.dialog;const restaurant=options(d);assert(restaurant.length>=40);for(const v of ['Lunch','Dinner','Brunch','Ramadan iftar','Business meal','Birthday','With children','Takeout','Delivery'])assert(restaurant.includes(v),v);assert(!restaurant.includes('Dancing'));
 for(const v of ['Lunch','Dinner','Brunch'])await button(d,v).click();
 assert(button(d,'Breakfast').disabled);assert.equal(button(d,'Lunch').getAttribute('aria-pressed'),'true');
 await button(d,'Dinner').click();assert(!button(d,'Breakfast').disabled);await button(d,'Birthday').click();await button(d,'Family visit').click();await button(d,'With children').click();await button(d,'Dined in').click();
 await button(d,'I recommend it').click();d.querySelector('textarea').value='Private fixture draft, never published.';await d.querySelector('textarea').fire('input');
 const consensus=d.querySelectorAll('input').find(x=>x.type==='checkbox'&&!x.parent.hidden);consensus.checked=true;await consensus.fire('change');
 await button(d,'Add more details').click();d=f.dialog;await button(d,'Back').click();d=f.dialog;assert.equal(button(d,'Lunch').getAttribute('aria-pressed'),'true');assert.equal(button(d,'Birthday').getAttribute('aria-pressed'),'true');
 await button(d,'Submit my review').click();assert(f.last);assert.deepEqual([...f.last.data.details.contexts].sort(),['birthday','brunch','children','dining','family','lunch'].sort());assert.equal(f.last.method,'POST');
 for(const [type,yes,no] of [['nightclub','Dancing','Breakfast'],['pharmacy','Prescription pickup','Date night'],['cinema','Movie screening','Cocktails'],['tailor','Custom tailoring','Prescription pickup'],['hotel','Short stay','Movie screening']]){
  let s=Object.keys(tax.places).find(k=>tax.places[k].type===type);let v=fixture('en');await v.review.open({slug:s});let values=options(v.dialog);assert(values.includes(yes),type+' missing '+yes);assert(!values.includes(no),type+' unexpected '+no)
 }
 for(const [lang,idx] of [['fr',0],['ar',2],['es',3]]){
  let v=fixture(lang);await v.review.open({slug:'al-fassia-gueliz'});let values=options(v.dialog);assert.equal(values.length,restaurant.length);assert(values.includes(tax.labels.iftar[idx]));assert(values.includes(tax.labels.business_meal[idx]))
 }
 console.log('Actual review JS: 40 restaurant options, independent multi-selection, caps, back navigation, submitted payload, five specialized types, all four translations pass. No production writes.');
})().catch(err=>{console.error(err);process.exitCode=1});
