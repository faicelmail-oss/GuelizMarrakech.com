/* Local DOM fixture: no production posts, no fetched customer image content. */
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
class E{
 constructor(tag){this.tagName=tag;this.children=[];this.handlers={};this.attrs={};this.dataset={};this.className='';this.classList={toggle:(c,on)=>{let l=this.className.split(' ').filter(Boolean).filter(x=>x!==c);if(on)l.push(c);this.className=l.join(' ');return !!on}};this._text='';this.disabled=false;this.open=false}
 get textContent(){return this._text+this.children.map(x=>x.textContent).join('')}set textContent(v){this._text=v;this.children=[]}
 append(...nodes){for(const x of nodes){x.parent=this;this.children.push(x)}}
 replaceChildren(...nodes){this.children=[];this._text='';this.append(...nodes)}
 setAttribute(k,v){this.attrs[k]=String(v)}removeAttribute(k){delete this.attrs[k]}
 addEventListener(ev,fn){(this.handlers[ev]||=[]).push(fn)}
 fire(ev,o={}){for(const fn of this.handlers[ev]||[])fn({preventDefault(){},...o})}
 click(){if(!this.disabled)this.fire('click',{button:0})}
 cloneNode(){return new E(this.tagName)}
 focus(){}showModal(){this.open=true}close(){this.open=false;this.fire('close')}remove(){if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this)}
 find(cls){if(this.className.split(' ').includes(cls))return this;return this.children.map(x=>x.find(cls)).find(Boolean)}
 all(cls){return [...(this.className.split(' ').includes(cls)?[this]:[]),...this.children.flatMap(x=>x.all(cls))]}
}
const visitors=[{id:'one',date:'2026-12-25',source:'visitor'},{id:'two',date:'2026-12-26',source:'visitor',rotation:270,orientationChecked:true}],owners=[{id:'three',date:'2026-12-24',source:'business'}];
for(const lang of ['fr','en','ar','es']){
 const body=new E('body'),document={documentElement:{lang,dir:lang==='ar'?'rtl':'ltr'},body,createElement:t=>new E(t),createElementNS:(_,t)=>new E(t)},box={document,window:{},Intl,Date};
 vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'../public/assets/photo-gallery.js'),'utf8'),box);
 const g=box.window.GuelizPhotoGallery,root=new E('div');g.render(root,visitors,'Test venue');assert.equal(root.all('gueliz-photo-tab').length,0);assert.equal(root.all('gueliz-photo-thumb').length,2);
 root.all('gueliz-photo-thumb')[0].click();let dlg=body.find('gueliz-photo-viewer');assert(dlg.open);assert.equal(dlg.find('gpv-image').src,'/api/photos/one');assert.equal(dlg.find('gpv-image').attrs['data-rotation'],'0');dlg.find('gpv-rotate').click();assert.equal(dlg.find('gpv-image').attrs['data-rotation'],'90');assert(dlg.className.includes('gpv-focus'));dlg.find('gpv-expand').click();assert(!dlg.className.includes('gpv-focus'));dlg.find('gpv-expand').click();assert(dlg.className.includes('gpv-focus'));assert(dlg.find('gpv-date').textContent.includes('2026')||lang==='ar');dlg.all('gpv-arrow')[1].click();assert.equal(dlg.find('gpv-image').src,'/api/photos/two');assert.equal(dlg.find('gpv-image').attrs['data-rotation'],'270');dlg.all('gpv-arrow')[0].click();assert.equal(dlg.find('gpv-image').attrs['data-rotation'],'90');dlg.find('gpv-close').click();assert(!body.find('gueliz-photo-viewer'));
 g.render(root,[...visitors,...owners],'Test venue');assert.equal(root.all('gueliz-photo-tab').length,3);assert.equal(root.all('gueliz-photo-thumb')[0].href,'/api/photos/three');root.all('gueliz-photo-tab')[2].click();assert.equal(root.all('gueliz-photo-thumb').length,2);
 g.render(root,Array.from({length:8},(_,i)=>({id:'p'+i,source:'visitor'})),'Test venue');assert.deepEqual(root.all('gueliz-photo-thumb').map(x=>x.children[0].loading),['eager','eager','eager','eager','lazy','lazy','lazy','lazy']);
 const review=g.reviewPhotos(visitors,'Test venue');review.all('gueliz-photo-thumb')[1].click();dlg=body.find('gueliz-photo-viewer');assert.equal(dlg.find('gpv-image').src,'/api/photos/two');dlg.find('gpv-close').click();
}
console.log('Photo gallery: four languages, no empty owner section, business-first grouping, filter, image modal, date, navigation, and review thumbnails passed.');
