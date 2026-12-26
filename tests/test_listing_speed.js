'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const root=__dirname+'/..';
class E {
 constructor(){this.children=[];this.attrs={};this.hidden=false;this.dataset={};this.textContent='';this.nodeType=1;this.className=''}
 append(...x){this.children.push(...x)} replaceChildren(){this.children=[]}
 setAttribute(k,v){this.attrs[k]=v} querySelector(){return null} querySelectorAll(){return []}
 matches(){return false} addEventListener(){}
}
const next=()=>new Promise(r=>setImmediate(r));
async function run(lang){
 const slug='le-68-bar-a-vin',events={},list=new E(),parent=new E(),gallery=new E(),status=new E(),stat=new E(),photoStatus=new E(),save=new E(),heading=new E();
 heading.dataset.place=slug;gallery.parentElement=parent;
 const elements={'community-copy':{textContent:JSON.stringify(Array.from({length:50},(_,i)=>'label '+i))},'review-list':list,'community-gallery':gallery,'community-status':status,'community-stat':stat,'photo-status':photoStatus};
 let sessionResolve,labelsResolve,placeResolve,requests=[],galleryRendered=0;
 const session=new Promise(r=>sessionResolve=r),label=new Promise(r=>labelsResolve=r),place=new Promise(r=>placeResolve=r);
 const response=d=>({ok:true,headers:{get:()=> 'application/json'},json:async()=>d});
 const document={documentElement:{lang},readyState:'loading',getElementById:id=>elements[id],querySelector:s=>s==='[data-place]'?heading:null,querySelectorAll:s=>s==='[data-action=save]'?[save]:[],addEventListener:(e,fn)=>(events[e]||=[]).push(fn),createElement:()=>new E(),body:new E(),createTreeWalker:()=>({nextNode:()=>false})};
 const window={addEventListener(){},GuelizInitialPlace:{slug,data:place,labels:label},GuelizPhotoGallery:{render:(g,photos)=>{galleryRendered++;g.append(...photos)}},GuelizReview:{ready:label,renderInsights:()=>null,renderCard:r=>r}};
 const box={document,window,location:{hash:'',search:''},URL,URLSearchParams,Intl,FormData,MutationObserver:class{observe(){}},NodeFilter:{SHOW_TEXT:4},fetch:async(url)=>{requests.push(url);if(url==='/api/session')return session;if(url==='/api/places/'+slug)throw Error('duplicate place request');throw Error(url)}};
 vm.runInNewContext(fs.readFileSync(root+'/public/assets/community.js','utf8'),box);
 for(const fn of events.DOMContentLoaded)fn();
 const sample={likes:2,mine:{save:true},ratedReviewCount:1,averageRating:5,reviews:[{text:'fixture'}],photos:[{id:'one'},{id:'two'}]};
 placeResolve(sample);
 await next();assert.equal(galleryRendered,1);assert.equal(gallery.children.length,2);assert.equal(stat.hidden,false);assert.equal(save.attrs['aria-pressed'],'true');assert.equal(photoStatus.hidden,true);assert.equal(list.children.length,0);
 labelsResolve({});await next();assert.equal(list.children.length,1);assert.equal(list.children[0].text,'fixture');
 sessionResolve(response({enabled:true,user:null,csrf:'test'}));await window.GuelizCommunity.ready;await next();
 assert.deepEqual(requests,['/api/session']);assert.equal(galleryRendered,1);
}
(async()=>{for(const lang of ['fr','en','ar','es'])await run(lang);console.log('All languages: approved photo gallery, rating and review render before blocked session; no duplicate fetch.')})().catch(e=>{console.error(e);process.exit(1)});
