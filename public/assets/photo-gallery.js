'use strict';
(()=>{
const lang=(document.documentElement.lang||'en').slice(0,2);
const words={
fr:{all:'Toutes les photos',business:'Photos de l’établissement',visitor:'Photos des visiteurs',photo:'Photo',date:'Ajoutée le',close:'Fermer',prev:'Photo précédente',next:'Photo suivante',view:'Voir la photo',count:'sur',unavailable:'Date non disponible'},
en:{all:'All photos',business:'Photos from the business',visitor:'Visitor photos',photo:'Photo',date:'Uploaded on',close:'Close',prev:'Previous photo',next:'Next photo',view:'View photo',count:'of',unavailable:'Date unavailable'},
ar:{all:'جميع الصور',business:'صور المؤسسة',visitor:'صور الزوار',photo:'صورة',date:'أضيفت في',close:'إغلاق',prev:'الصورة السابقة',next:'الصورة التالية',view:'عرض الصورة',count:'من',unavailable:'التاريخ غير متاح'},
es:{all:'Todas las fotos',business:'Fotos del establecimiento',visitor:'Fotos de visitantes',photo:'Foto',date:'Subida el',close:'Cerrar',prev:'Foto anterior',next:'Foto siguiente',view:'Ver foto',count:'de',unavailable:'Fecha no disponible'}
}[lang]||{};
const el=(tag,cls='',txt='')=>{let n=document.createElement(tag);if(cls)n.className=cls;if(txt)n.textContent=txt;return n};
const button=(txt,cls,fn)=>{const b=el('button',cls,txt);b.type='button';b.addEventListener('click',fn);return b};
const icon=(name)=>{let n=document.createElementNS('http://www.w3.org/2000/svg','svg');n.setAttribute('viewBox','0 0 24 24');n.setAttribute('fill','none');n.setAttribute('stroke','currentColor');n.setAttribute('stroke-width','1.8');n.setAttribute('stroke-linecap','round');n.setAttribute('stroke-linejoin','round');n.setAttribute('aria-hidden','true');n.innerHTML={close:'<path d="m6 6 12 12M18 6 6 18"/>',prev:'<path d="m15 6-6 6 6 6"/>',next:'<path d="m9 6 6 6-6 6"/>'}[name];return n};
const safePhoto=p=>p&&typeof p.id==='string'&&/^[a-zA-Z0-9_-]{1,80}$/.test(p.id);
const list=photos=>Array.isArray(photos)?photos.filter(safePhoto).map(p=>({id:p.id,source:p.source==='business'?'business':'visitor',date:p.date||''})):[];
const url=p=>'/api/photos/'+encodeURIComponent(p.id);
function dateText(value){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return words.unavailable;const d=new Date(value+'T12:00:00Z');if(Number.isNaN(+d))return words.unavailable;return new Intl.DateTimeFormat(lang,{year:'numeric',month:'long',day:'numeric',timeZone:'UTC'}).format(d)}
let dialog=null;
function viewer(photos,index,placeName='',origin){
 const items=list(photos);if(!items.length)return;
 if(dialog?.open){const old=dialog;old.close();old.remove()}dialog=el('dialog','gueliz-photo-viewer');dialog.setAttribute('aria-label',placeName||words.all);dialog.dir=document.documentElement.dir||'ltr';let i=Math.max(0,Math.min(index,items.length-1));
 const header=el('header','gpv-header'),identity=el('div','gpv-title'),title=el('h2','',placeName||words.all),counter=el('span','gpv-counter'),close=button('','gpv-close',()=>dialog.close());close.append(icon('close'));close.setAttribute('aria-label',words.close);identity.append(title,counter);header.append(identity,close);
 const stage=el('div','gpv-stage'),figure=el('figure','gpv-figure'),img=el('img','gpv-image'),source=el('strong','gpv-source'),date=el('time','gpv-date'),footer=el('footer','gpv-footer'),nav=el('div','gpv-nav');
 const prev=button('','gpv-arrow',()=>step(-1)),next=button('','gpv-arrow',()=>step(1));prev.append(icon('prev'));next.append(icon('next'));prev.setAttribute('aria-label',words.prev);next.setAttribute('aria-label',words.next);nav.append(prev,counter.cloneNode(),next);
 const navCounter=nav.children[1];figure.append(img);stage.append(figure);const details=el('div','gpv-details');details.append(source,date);footer.append(details,nav);dialog.append(header,stage,footer);
 function paint(){const p=items[i],num=(i+1)+' '+words.count+' '+items.length;img.src=url(p);img.alt=words.photo+' '+(i+1)+' — '+(placeName||words[p.source]);counter.textContent=num;navCounter.textContent=num;source.textContent=words[p.source];date.textContent=words.date+' '+dateText(p.date);if(p.date)date.setAttribute('datetime',p.date);else date.removeAttribute('datetime');prev.disabled=i===0;next.disabled=i===items.length-1}
 function step(n){const k=i+n;if(k>=0&&k<items.length){i=k;paint()}}
 let touch=0;stage.addEventListener('touchstart',e=>{touch=e.changedTouches[0].clientX},{passive:true});stage.addEventListener('touchend',e=>{const delta=e.changedTouches[0].clientX-touch;if(Math.abs(delta)>45)step(delta<0?1:-1)},{passive:true});
 dialog.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();step(1)}if(e.key==='ArrowLeft'){e.preventDefault();step(-1)}});
 const thisDialog=dialog;dialog.addEventListener('close',()=>{thisDialog.remove();if(dialog===thisDialog){dialog=null;origin?.focus?.()}},{once:true});document.body.append(dialog);paint();if(typeof dialog.showModal==='function'){dialog.showModal();close.focus()}else{dialog.remove();dialog=null;window.location.assign(url(items[i]))}
}
function thumbnail(p,items,i,placeName){const a=el('a','gueliz-photo-thumb');a.href=url(p);a.target='_blank';a.rel='noopener';a.setAttribute('aria-label',words.view+' '+(i+1));const img=el('img');img.src=url(p);img.alt=words.photo+' '+(i+1);img.loading='lazy';a.append(img);a.addEventListener('click',e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button>0)return;e.preventDefault();viewer(items,i,placeName,a)});return a}
function reviewPhotos(photos,placeName){const items=list(photos),wrap=el('div','review-published-photos gueliz-review-photo-grid');items.forEach((p,i)=>wrap.append(thumbnail(p,items,i,placeName)));return wrap}
function render(container,photos,placeName){
 const items=list(photos);container.replaceChildren();if(!items.length)return;
 const owners=items.filter(p=>p.source==='business'),visitors=items.filter(p=>p.source==='visitor'),both=owners.length&&visitors.length;
 let groups=el('div','gueliz-photo-groups'),tabs=el('nav','gueliz-photo-tabs'),selected='all';
 function paint(key){selected=key;groups.replaceChildren();
 const sets=(key==='all'?(owners.length&&visitors.length?[['business',owners],['visitor',visitors]]:owners.length?[['business',owners]]:[['visitor',visitors]]):[[key,key==='business'?owners:visitors]]);
 for(const [kind,ps] of sets){if(!ps.length)continue;const section=el('section','gueliz-photo-group');if(both||kind==='business'){section.append(el('h3','gueliz-photo-group-heading',words[kind]+' · '+ps.length))}
 const grid=el('div','gueliz-photo-grid');ps.forEach((p,i)=>grid.append(thumbnail(p,ps,i,placeName)));section.append(grid);groups.append(section)}
 for(const b of tabs.children)b.setAttribute('aria-pressed',String(b.dataset.category===selected))}
 if(both){for(const [key,name,n] of [['all',words.all,items.length],['business',words.business,owners.length],['visitor',words.visitor,visitors.length]]){const b=button(name+' · '+n,'gueliz-photo-tab',()=>paint(key));b.dataset.category=key;tabs.append(b)}container.append(tabs)}
 container.append(groups);paint('all');
}
window.GuelizPhotoGallery=Object.freeze({render,reviewPhotos,viewer});
})();
