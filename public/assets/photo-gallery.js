'use strict';
(()=>{
const lang=(document.documentElement.lang||'en').slice(0,2);
const words={
fr:{all:'Toutes les photos',business:'Photos de l’établissement',visitor:'Photos des visiteurs',photo:'Photo',date:'Ajoutée le',close:'Fermer',prev:'Photo précédente',next:'Photo suivante',view:'Voir la photo',count:'sur',unavailable:'Date non disponible',rotate:'Faire pivoter',expand:'Agrandir la photo',reduce:'Réduire la photo',corrected:'Orientation corrigée automatiquement'},
en:{all:'All photos',business:'Photos from the business',visitor:'Visitor photos',photo:'Photo',date:'Uploaded on',close:'Close',prev:'Previous photo',next:'Next photo',view:'View photo',count:'of',unavailable:'Date unavailable',rotate:'Rotate photo',expand:'Enlarge photo',reduce:'Reduce photo',corrected:'Orientation corrected automatically'},
ar:{all:'جميع الصور',business:'صور المؤسسة',visitor:'صور الزوار',photo:'صورة',date:'أضيفت في',close:'إغلاق',prev:'الصورة السابقة',next:'الصورة التالية',view:'عرض الصورة',count:'من',unavailable:'التاريخ غير متاح',rotate:'تدوير الصورة',expand:'تكبير الصورة',reduce:'تصغير الصورة',corrected:'تم تصحيح الاتجاه تلقائياً'},
es:{all:'Todas las fotos',business:'Fotos del establecimiento',visitor:'Fotos de visitantes',photo:'Foto',date:'Subida el',close:'Cerrar',prev:'Foto anterior',next:'Foto siguiente',view:'Ver foto',count:'de',unavailable:'Fecha no disponible',rotate:'Girar foto',expand:'Ampliar foto',reduce:'Reducir foto',corrected:'Orientación corregida automáticamente'}
}[lang]||{};
const el=(tag,cls='',txt='')=>{let n=document.createElement(tag);if(cls)n.className=cls;if(txt)n.textContent=txt;return n};
const button=(txt,cls,fn)=>{const b=el('button',cls,txt);b.type='button';b.addEventListener('click',fn);return b};
const icon=(name)=>{let n=document.createElementNS('http://www.w3.org/2000/svg','svg');n.setAttribute('viewBox','0 0 24 24');n.setAttribute('fill','none');n.setAttribute('stroke','currentColor');n.setAttribute('stroke-width','1.8');n.setAttribute('stroke-linecap','round');n.setAttribute('stroke-linejoin','round');n.setAttribute('aria-hidden','true');n.innerHTML={close:'<path d="m6 6 12 12M18 6 6 18"/>',prev:'<path d="m15 6-6 6 6 6"/>',next:'<path d="m9 6 6 6-6 6"/>',rotate:'<path d="M4 11a8 8 0 1 1 2.3 5.7M4 4v7h7"/>',expand:'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5"/>',reduce:'<path d="M3 8h5V3m8 0v5h5M8 21v-5H3m18 0h-5v5"/>'}[name];return n};
const safePhoto=p=>p&&typeof p.id==='string'&&/^[a-zA-Z0-9_-]{1,80}$/.test(p.id);
const list=photos=>Array.isArray(photos)?photos.filter(safePhoto).map(p=>({id:p.id,source:p.source==='business'?'business':'visitor',date:p.date||'',helpful:p.helpful,orientationChecked:!!p.orientationChecked,rotation:p.orientationChecked&&[0,90,180,270].includes(p.rotation)?p.rotation:null})):[];
const url=p=>'/api/photos/'+encodeURIComponent(p.id);
function dateText(value){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return words.unavailable;const d=new Date(value+'T12:00:00Z');if(Number.isNaN(+d))return words.unavailable;return new Intl.DateTimeFormat(lang,{year:'numeric',month:'long',day:'numeric',timeZone:'UTC'}).format(d)}
let dialog=null;const autoAngles=new Map(),manualAngles=new Map(),pendingAngles=new Map();
function viewer(photos,index,placeName='',origin){
 const items=list(photos);if(!items.length)return;
 if(dialog?.open){const old=dialog;old.close();old.remove()}dialog=el('dialog','gueliz-photo-viewer gpv-focus');dialog.setAttribute('aria-label',placeName||words.all);dialog.dir=document.documentElement.dir||'ltr';let i=Math.max(0,Math.min(index,items.length-1)),angle=0,focused=true,observer=null;
 const header=el('header','gpv-header'),identity=el('div','gpv-title'),title=el('h2','',placeName||words.all),counter=el('span','gpv-counter'),close=button('','gpv-close',()=>dialog.close());close.append(icon('close'));close.setAttribute('aria-label',words.close);identity.append(title,counter);const actions=el('div','gpv-actions'),rotate=button('','gpv-control gpv-rotate',()=>{angle=(angle+90)%360;manualAngles.set(items[i].id,angle);applyAngle()});rotate.append(icon('rotate'));rotate.setAttribute('aria-label',words.rotate);rotate.title=words.rotate;const expand=button('','gpv-control gpv-expand',()=>{focused=!focused;dialog.classList.toggle('gpv-focus',focused);expand.replaceChildren(icon(focused?'reduce':'expand'));expand.setAttribute('aria-label',focused?words.reduce:words.expand);expand.title=focused?words.reduce:words.expand;layout()});expand.append(icon('reduce'));expand.setAttribute('aria-label',words.reduce);expand.title=words.reduce;actions.append(rotate,expand,close);header.append(identity,actions);
 const stage=el('div','gpv-stage'),figure=el('figure','gpv-figure'),img=el('img','gpv-image'),source=el('strong','gpv-source'),date=el('time','gpv-date'),footer=el('footer','gpv-footer'),nav=el('div','gpv-nav');
 const prev=button('','gpv-arrow',()=>step(-1)),next=button('','gpv-arrow',()=>step(1));prev.append(icon('prev'));next.append(icon('next'));prev.setAttribute('aria-label',words.prev);next.setAttribute('aria-label',words.next);nav.append(prev,counter.cloneNode(),next);
 const navCounter=nav.children[1],hint=el('small','gpv-orientation-note');figure.append(img);stage.append(figure);const details=el('div','gpv-details');const voteHolder=el('div','gpv-helpful');details.append(source,date,hint,voteHolder);footer.append(details,nav);dialog.append(header,stage,footer);
 function layout(){if(!img.naturalWidth||!img.naturalHeight||!figure.clientWidth||!figure.clientHeight||!img.style?.setProperty)return;const w=img.naturalWidth,h=img.naturalHeight,sideways=angle%180!==0,scale=Math.min(figure.clientWidth/(sideways?h:w),figure.clientHeight/(sideways?w:h));img.style.setProperty('width',w*scale+'px','important');img.style.setProperty('height',h*scale+'px','important');img.style.transform='translate(-50%, -50%) rotate('+angle+'deg)'}
 function applyAngle(){img.setAttribute('data-rotation',String(angle));hint.textContent=angle&&!manualAngles.has(items[i].id)?words.corrected:'';layout()}
 function orientation(p){
  if(typeof fetch!=='function'||autoAngles.has(p.id)||manualAngles.has(p.id))return;
  if(!pendingAngles.has(p.id)){
   const task=fetch(url(p)+'/orientation',{credentials:'same-origin',headers:{Accept:'application/json'}}).then(r=>r.ok?r.json():null).then(d=>{if(d&&!d.pending){autoAngles.set(p.id,d.confident&&[0,90,180,270].includes(d.angle)?d.angle:0)}return autoAngles.get(p.id)}).catch(()=>undefined).finally(()=>pendingAngles.delete(p.id));pendingAngles.set(p.id,task)
  }pendingAngles.get(p.id)?.then(a=>{if(a!==undefined&&thisDialog.open&&items[i].id===p.id&&!manualAngles.has(p.id)){angle=a;applyAngle()}})
 }
 function paint(){const p=items[i],num=(i+1)+' '+words.count+' '+items.length;if(p.rotation!==null&&!autoAngles.has(p.id))autoAngles.set(p.id,p.rotation);angle=manualAngles.get(p.id)??autoAngles.get(p.id)??0;if(img.style?.removeProperty){img.style.removeProperty('width');img.style.removeProperty('height');img.style.removeProperty('transform')}img.src=url(p);img.alt=words.photo+' '+(i+1)+' — '+(placeName||words[p.source]);counter.textContent=num;navCounter.textContent=num;source.textContent=words[p.source];date.textContent=words.date+' '+dateText(p.date);if(p.date)date.setAttribute('datetime',p.date);else date.removeAttribute('datetime');prev.disabled=i===0;next.disabled=i===items.length-1;applyAngle();orientation(p);voteHolder.replaceChildren();if(window.GuelizImpact){const vote=window.GuelizImpact.control('photo',p,window.GuelizCommunity?.place);if(vote)voteHolder.append(vote)}}
 function step(n){const k=i+n;if(k>=0&&k<items.length){i=k;paint()}}
 let touch=0;stage.addEventListener('touchstart',e=>{touch=e.changedTouches[0].clientX},{passive:true});stage.addEventListener('touchend',e=>{const delta=e.changedTouches[0].clientX-touch;if(Math.abs(delta)>45)step(delta<0?1:-1)},{passive:true});
 img.addEventListener('load',layout);dialog.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();step(1)}if(e.key==='ArrowLeft'){e.preventDefault();step(-1)}});
 const thisDialog=dialog;dialog.addEventListener('close',()=>{observer?.disconnect();thisDialog.remove();if(dialog===thisDialog){dialog=null;origin?.focus?.()}},{once:true});document.body.append(dialog);paint();if(typeof dialog.showModal==='function'){dialog.showModal();if(typeof ResizeObserver==='function'){observer=new ResizeObserver(layout);observer.observe(figure)}layout();close.focus()}else{dialog.remove();dialog=null;window.location.assign(url(items[i]))}
}
function thumbnail(p,items,i,placeName,eager=false){const a=el('a','gueliz-photo-thumb');a.href=url(p);a.target='_blank';a.rel='noopener';a.setAttribute('aria-label',words.view+' '+(i+1));const img=el('img');img.loading=eager?'eager':'lazy';img.decoding='async';if(eager)img.fetchPriority='high';img.src=url(p);img.alt=words.photo+' '+(i+1);a.append(img);a.addEventListener('click',e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button>0)return;e.preventDefault();viewer(items,i,placeName,a)});return a}
function reviewPhotos(photos,placeName){const items=list(photos),wrap=el('div','review-published-photos gueliz-review-photo-grid');items.forEach((p,i)=>wrap.append(thumbnail(p,items,i,placeName)));return wrap}
function render(container,photos,placeName){
 const items=list(photos);container.replaceChildren();if(!items.length)return;
 const owners=items.filter(p=>p.source==='business'),visitors=items.filter(p=>p.source==='visitor'),both=owners.length&&visitors.length;
 let groups=el('div','gueliz-photo-groups'),tabs=el('nav','gueliz-photo-tabs'),selected='all';
 function paint(key){selected=key;groups.replaceChildren();let warm=0;
 const sets=(key==='all'?(owners.length&&visitors.length?[['business',owners],['visitor',visitors]]:owners.length?[['business',owners]]:[['visitor',visitors]]):[[key,key==='business'?owners:visitors]]);
 for(const [kind,ps] of sets){if(!ps.length)continue;const section=el('section','gueliz-photo-group');if(both||kind==='business'){section.append(el('h3','gueliz-photo-group-heading',words[kind]+' · '+ps.length))}
 const grid=el('div','gueliz-photo-grid');ps.forEach((p,i)=>grid.append(thumbnail(p,ps,i,placeName,warm++<4)));section.append(grid);groups.append(section)}
 for(const b of tabs.children)b.setAttribute('aria-pressed',String(b.dataset.category===selected))}
 if(both){for(const [key,name,n] of [['all',words.all,items.length],['business',words.business,owners.length],['visitor',words.visitor,visitors.length]]){const b=button(name+' · '+n,'gueliz-photo-tab',()=>paint(key));b.dataset.category=key;tabs.append(b)}container.append(tabs)}
 container.append(groups);paint('all');
}
window.GuelizPhotoGallery=Object.freeze({render,reviewPhotos,viewer});
})();
