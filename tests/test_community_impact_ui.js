'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
class E{
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.hidden=false;this.disabled=false;this.textContent='';this.events={}}
 append(...x){this.children.push(...x)}setAttribute(k,v){this.attrs[k]=v}addEventListener(k,f){this.events[k]=f}
}
const src=fs.readFileSync(__dirname+'/../public/assets/community-impact.js','utf8');
(async()=>{for(const lang of ['fr','en','ar','es']){
 let calls=[],c={user:{name:'Fixture'},ready:Promise.resolve(),api:async(path,method,payload)=>{calls.push({path,method,payload});return{helpful:{ref:payload.ref,count:payload.helpful?1:0,voted:payload.helpful,own:false}}}};
 const document={documentElement:{lang},createElement:t=>new E(t),createElementNS:(_,t)=>new E(t)};
 let window={GuelizCommunity:c};vm.runInNewContext(src,{document,window,Intl});const i=window.GuelizImpact;
 let item={id:'photo-x',helpful:{ref:'a'.repeat(48),count:0,voted:false,own:false}};
 let root=i.control('photo',item,'alpha'),btn=root.children[0];assert.equal(btn.attrs['aria-pressed'],'false');
 await btn.events.click();assert.equal(btn.attrs['aria-pressed'],'true');assert.equal(btn.children[2].textContent,new Intl.NumberFormat(lang).format(1));assert.equal(calls[0].payload.id,'photo-x');assert.equal(calls[0].path,'places/alpha/helpful/photo');
 await btn.events.click();assert.equal(btn.attrs['aria-pressed'],'false');assert.equal(calls[1].payload.helpful,false);
 let own=i.control('review',{helpful:{ref:'b'.repeat(48),count:0,voted:false,own:true}},'alpha');assert.equal(own.hidden,true);assert.equal(own.children[0].disabled,true);
 assert.equal(i.control('question',{helpful:{ref:'invalid',count:0}},'alpha'),null);
 assert(i.recognition(2).textContent.includes(new Intl.NumberFormat(lang).format(2)));assert.equal(i.recognition(0),null);
 assert.equal(i.summary({reviews:2,photos:1,questions:0}).children[1].children.length,3);
 let pref=i.preferences({showReviewCount:false},v=>{calls.push(v)}),checkbox=pref.children[0].children[0];checkbox.checked=true;checkbox.events.change();assert.equal(calls.at(-1),true);
 }console.log('Community impact UI: four locales, real count, toggle, self suppression, recognition and opt-in.');})().catch(e=>{console.error(e);process.exit(1)});
