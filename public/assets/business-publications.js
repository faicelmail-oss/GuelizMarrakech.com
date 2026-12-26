/* Only approved, currently valid business publications are returned by the public API. */
(() => {
 'use strict';
 const nodes=document.querySelectorAll('[data-owner-publications]');
 if(!nodes.length)return;
 const lang=['fr','en','ar','es'].includes(document.documentElement.lang)?document.documentElement.lang:'fr';
 const copy={
  fr:['Publications de l’établissement','Publications des établissements pour aujourd’hui','Menu','Événement','Offre','Annonce','À partir de','Publié par l’établissement','Langue d’origine','Toutes les publications'],
  en:['Business publications','Business updates for today','Menu','Event','Offer','Announcement','From','Published by the business','Original language','All publications'],
  ar:['منشورات المؤسسة','مستجدات المؤسسات اليوم','قائمة','فعالية','عرض','إعلان','ابتداء من','منشور من المؤسسة','اللغة الأصلية','جميع المنشورات'],
  es:['Publicaciones del establecimiento','Novedades de los establecimientos para hoy','Carta','Evento','Oferta','Anuncio','Desde','Publicado por el establecimiento','Idioma original','Todas las publicaciones']
 }[lang], kind=['menu','event','offer','announcement'];
 function el(tag,cl,txt){let e=document.createElement(tag);if(cl)e.className=cl;if(txt!==undefined)e.textContent=txt;return e;}
 function date(s){if(!/^\d{4}-\d{2}-\d{2}$/.test(s||''))return '';return new Intl.DateTimeFormat(lang,{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(s+'T12:00:00Z'));}
 function card(p,global){
  if(!p||!kind.includes(p.kind)||typeof p.title!=='string'||!/^\/owner\/publication\/[A-Za-z0-9_-]{20,80}\?lang=(fr|en|ar|es)$/.test(p.url_detail||''))return null;
  let a=el('a','pub-card');a.href=p.url_detail;
  if(/^\/api\/photos\/[A-Za-z0-9_-]{1,80}$/.test(p.photo_url||'')){let im=el('img','pub-thumb');im.src=p.photo_url;im.loading='lazy';im.alt='';im.width=118;im.height=100;a.append(im);}
  let main=el('div','pub-main'), meta=el('span','pub-meta',copy[kind.indexOf(p.kind)+2]), title=el('h3','pub-title',p.title);
  title.dir='auto';if(['fr','en','ar','es'].includes(p.lang))title.lang=p.lang;
  main.append(meta,title);
  if(global && p.business)main.append(el('span','pub-place',p.business));
  let when=date(p.start_day)+(p.start_day!==p.end_day?' – '+date(p.end_day):'')+(p.start_time?' · '+p.start_time:'');
  if(when)main.append(el('small','pub-date',when));
  if(p.price!==undefined&&/^\d+(?:\.\d{1,2})?$/.test(p.price))main.append(el('strong','pub-price',(p.price_mode==='from'?copy[6]+' ':'')+p.price+' MAD'));
  if(p.lang!==lang && ['fr','en','ar','es'].includes(p.lang))main.append(el('small','pub-lang',copy[8]+' · '+p.lang.toUpperCase()));
  a.append(main);return a;
 }
 async function load(node){
  const place=node.dataset.ownerPublications, global=place==='today';
  if(!global&&!/^[a-z0-9-]+$/.test(place))return;
  try{
   const r=await fetch((global?'/api/publications':'/api/places/'+place+'/publications')+'?lang='+lang,{credentials:'omit',cache:'no-store',headers:{Accept:'application/json'}});
   if(!r.ok||!r.headers.get('content-type')?.includes('application/json'))return;
   const data=await r.json();if(!Array.isArray(data.publications)||!data.publications.length)return;
   const cards=data.publications.slice(0,global?6:20).map(p=>card(p,global)).filter(Boolean);if(!cards.length)return;
   const title=el('h2','pub-heading',copy[global?1:0]), list=el('div','pub-list');
   list.append(...cards);node.replaceChildren(title,list);node.hidden=false;
  }catch(_){}
 }
 for(const node of nodes)load(node);
})();
