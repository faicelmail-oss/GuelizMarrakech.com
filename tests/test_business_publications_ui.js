'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
class E{
 constructor(tag){this.tag=tag;this.children=[];this.hidden=true;this.dataset={};this.textContent='';}
 append(...c){this.children.push(...c)} replaceChildren(...c){this.children=c}
}
const src=fs.readFileSync(__dirname+'/../public/assets/business-publications.js','utf8');
const item={kind:'event',title:'Fixture <not markup>',lang:'fr',start_day:'2026-12-26',end_day:'2026-12-26',start_time:'20:00',business:'Fixture venue',price:'120',price_mode:'from',url_detail:'/owner/publication/abcdefghij1234567890?lang=en',photo_url:'/api/photos/fixture-one'};
async function test(lang,place,items,expect){
 const n=new E('section');n.dataset.ownerPublications=place;let requested;
 const document={documentElement:{lang},querySelectorAll:()=>[n],createElement:t=>new E(t)};
 vm.runInNewContext(src,{document,Intl,Date,fetch:async(url)=>{requested=url;return {ok:true,headers:{get:()=> 'application/json'},json:async()=>({publications:items})}}});
 await new Promise(r=>setImmediate(r));
 assert.equal(requested,(place==='today'?'/api/publications':'/api/places/'+place+'/publications')+'?lang='+lang);
 assert.equal(n.hidden,!expect);
 if(expect){assert.equal(n.children[1].children.length,1);const c=n.children[1].children[0];assert.equal(c.href,item.url_detail);assert.equal(c.children[0].src,item.photo_url);assert.equal(c.children[1].children[1].textContent,item.title);}
}
(async()=>{for(const lang of ['fr','en','ar','es']){await test(lang,'alpha',[item,{...item,url_detail:'javascript:alert(1)'}],true);await test(lang,'today',[],false);}console.log('Publications UI: locale, safe links, exact text, approved photo, no empty module.');})().catch(e=>{console.error(e);process.exit(1)});
