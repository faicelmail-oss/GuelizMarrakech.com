(() => {
'use strict';
const root=document.querySelector('[data-m-avenue-experience]');if(!root||!window.MAvenueData)return;
const lang=(document.documentElement.lang||'fr').slice(0,2);
const strings={
en:{title:'Discover M Avenue',sub:'A 500-metre promenade through Marrakech’s contemporary Hivernage.',explore:'Walk the avenue',aerial:'Aerial view',photos:'Real photographs',search:'Find a restaurant, shop or place',all:'All brands',shopping:'Shopping',dining:'Dining',culture:'Culture & leisure',stay:'Hotels & workspaces',services:'Services',menara:'Ménara entrance',square:'M Square',mohammed:'Mohammed VI',forward:'Walk forward',back:'Walk back',rotate:'Drag to look around',day:'Day',night:'Evening',fullscreen:'Full screen',map:'Official 3D plan',concept:'Illustrative 3D reconstruction based on the published plan; not a surveyed digital twin. Storefront locations are approximate.',brands:'Find your next stop',choose:'Select a place to explore',unmapped:'Location not listed on the published plan',profile:'Explore on Guéliz',official:'Official listing',view:'Locate in 3D',practical:'Plan your visit',more:'Show more',less:'Previous',result:'places',no:'No matching places',photo:'M Square • June 2022',photo2:'M Avenue • May 2026',copyright:'Photographs',reset:'Start over',landmark:'Landmarks',walk:'Walk',fallback:'3D is unavailable on this device. Explore the real photographs, official plan and brand directory instead.',turn:'Turn around',position:'Avenue position',close:'Close',nearby:'Nearby storefronts',category:'Category',next:'Next',source:'Map and venue information',home:'M Avenue',open:'Opening and access'},
fr:{title:'Découvrir M Avenue',sub:'Une promenade de 500 mètres au cœur de l’Hivernage, à Marrakech.',explore:'Parcourir l’avenue',aerial:'Vue aérienne',photos:'Photographies réelles',search:'Rechercher un restaurant, une boutique…',all:'Toutes les enseignes',shopping:'Shopping',dining:'Restaurants & cafés',culture:'Culture et loisirs',stay:'Hôtels et bureaux',services:'Services',menara:'Accès Ménara',square:'M Square',mohammed:'Mohammed VI',forward:'Avancer',back:'Reculer',rotate:'Glissez pour regarder autour',day:'Jour',night:'Soir',fullscreen:'Plein écran',map:'Plan 3D officiel',concept:'Reconstitution 3D illustrative d’après le plan publié, sans relevé architectural. Les positions des boutiques sont approximatives.',brands:'Trouvez votre prochaine adresse',choose:'Sélectionnez un établissement',unmapped:'Emplacement non indiqué sur le plan publié',profile:'Découvrir sur Guéliz',official:'Fiche officielle',view:'Localiser en 3D',practical:'Préparer votre visite',more:'Afficher la suite',less:'Précédent',result:'adresses',no:'Aucun établissement trouvé',photo:'M Square • juin 2022',photo2:'M Avenue • mai 2026',copyright:'Photographies',reset:'Revenir au début',landmark:'Repères',walk:'Promenade',fallback:'La 3D n’est pas disponible sur cet appareil. Retrouvez les photographies réelles, le plan officiel et les enseignes.',turn:'Faire demi-tour',position:'Position sur l’avenue',close:'Fermer',nearby:'Enseignes à proximité',category:'Catégorie',next:'Suivant',source:'Plan et informations',home:'M Avenue',open:'Horaires et accès'},
es:{title:'Descubre M Avenue',sub:'Un paseo de 500 metros en el corazón de Hivernage, Marrakech.',explore:'Recorrer la avenida',aerial:'Vista aérea',photos:'Fotografías reales',search:'Busca un restaurante, tienda o lugar',all:'Todas las marcas',shopping:'Compras',dining:'Restaurantes y cafés',culture:'Cultura y ocio',stay:'Hoteles y oficinas',services:'Servicios',menara:'Acceso Ménara',square:'M Square',mohammed:'Mohammed VI',forward:'Avanzar',back:'Retroceder',rotate:'Arrastra para mirar alrededor',day:'Día',night:'Noche',fullscreen:'Pantalla completa',map:'Plano 3D oficial',concept:'Reconstrucción 3D ilustrativa basada en el plano publicado, no en un levantamiento arquitectónico. Ubicaciones aproximadas.',brands:'Encuentra tu próxima parada',choose:'Selecciona un establecimiento',unmapped:'Ubicación no indicada en el plano publicado',profile:'Descubre en Guéliz',official:'Ficha oficial',view:'Localizar en 3D',practical:'Planifica tu visita',more:'Mostrar más',less:'Anterior',result:'lugares',no:'No hay resultados',photo:'M Square • junio 2022',photo2:'M Avenue • mayo 2026',copyright:'Fotografías',reset:'Volver al inicio',landmark:'Puntos de referencia',walk:'Paseo',fallback:'La vista 3D no está disponible en este dispositivo. Consulta las fotografías reales, el plano oficial y las marcas.',turn:'Dar media vuelta',position:'Posición en la avenida',close:'Cerrar',nearby:'Tiendas cercanas',category:'Categoría',next:'Siguiente',source:'Plano e información',home:'M Avenue',open:'Horarios y acceso'},
ar:{title:'اكتشف إم أفنيو',sub:'ممشى بطول 500 متر في قلب الحي الشتوي بمراكش.',explore:'تجوّل في الممشى',aerial:'منظر جوي',photos:'صور حقيقية',search:'ابحث عن مطعم أو متجر أو مكان',all:'جميع العلامات',shopping:'التسوق',dining:'المطاعم والمقاهي',culture:'الثقافة والترفيه',stay:'الفنادق والمكاتب',services:'الخدمات',menara:'مدخل المنارة',square:'إم سكوير',mohammed:'محمد السادس',forward:'تقدّم',back:'ارجع',rotate:'اسحب لتغيير اتجاه النظر',day:'نهار',night:'مساء',fullscreen:'ملء الشاشة',map:'الخريطة الرسمية ثلاثية الأبعاد',concept:'تصور توضيحي ثلاثي الأبعاد استناداً إلى المخطط المنشور وليس مسحاً معمارياً. مواقع المحلات تقريبية.',brands:'اختر وجهتك التالية',choose:'اختر مؤسسة',unmapped:'الموقع غير محدد على المخطط المنشور',profile:'اكتشف على جليز',official:'الصفحة الرسمية',view:'تحديد الموقع ثلاثي الأبعاد',practical:'خطط لزيارتك',more:'عرض المزيد',less:'السابق',result:'أماكن',no:'لا توجد نتائج',photo:'إم سكوير • يونيو 2022',photo2:'إم أفنيو • مايو 2026',copyright:'الصور',reset:'العودة إلى البداية',landmark:'معالم',walk:'جولة',fallback:'العرض ثلاثي الأبعاد غير متاح على هذا الجهاز. استكشف الصور الحقيقية والمخطط الرسمي والعلامات.',turn:'استدر',position:'الموقع على الممشى',close:'إغلاق',nearby:'متاجر قريبة',category:'الفئة',next:'التالي',source:'المخطط والمعلومات',home:'إم أفنيو',open:'المواعيد والوصول'}
};const t=strings[lang]||strings.fr;
const data=window.MAvenueData;
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const cat=['all','shopping','dining','culture','stay','services'];
const button=(txt,attr='')=>'<button type="button" '+attr+'>'+esc(txt)+'</button>';
const hero=root.querySelector('.mav-hero');if(hero)hero.remove();
const staticInfo=root.querySelector('.mav-practical');if(staticInfo)staticInfo.classList.add('mav-fallback-info');
let wrap=document.createElement('div');wrap.className='mv2';
wrap.innerHTML=`
<header class="mv2-cover">
  <img src="/assets/m-avenue/m-square-2022.webp" alt="" width="1800" height="811" loading="eager" decoding="async">
  <div class="mv2-cover-shade"></div>
  <div class="mv2-cover-copy"><span>HIVERNAGE · MARRAKECH</span><h2>${esc(t.title)}</h2><p>${esc(t.sub)}</p><a class="mv2-cover-action" href="#mav-spatial">${esc(t.explore)} <span aria-hidden="true">↓</span></a></div>
  <a class="mv2-credit" href="https://commons.wikimedia.org/wiki/File:M_Avenue_Marrakech.jpg" target="_blank" rel="noopener">YasmeenEly · CC BY-SA 4.0 · 2022</a>
</header>
<section class="mv2-spatial" id="mav-spatial" aria-label="${esc(t.explore)}">
<div class="mv2-head"><div class="mv2-modes" role="group" aria-label="${esc(t.explore)}">${button(t.explore,'data-mode="walk" aria-pressed="true"')}${button(t.aerial,'data-mode="aerial" aria-pressed="false"')}${button(t.photos,'data-mode="photo" aria-pressed="false"')}</div><a href="https://m-avenue.ma/plan/" target="_blank" rel="noopener noreferrer">${esc(t.map)} ↗</a></div>
<div class="mv2-viewer">
  <canvas class="mv2-canvas" tabindex="0" aria-label="${esc(t.explore)}" role="img"></canvas>
  <div class="mv2-labels" aria-hidden="false"></div>
  <div class="mv2-photo" hidden><img src="/assets/m-avenue/m-square-2022.webp" alt="${esc(t.photo)}" width="1800" height="811"><div class="mv2-photo-controls">${button(t.photo,'data-photo="0" aria-pressed="true"')}${button(t.photo2,'data-photo="1" aria-pressed="false"')}</div><div class="mv2-photo-zoom"><button type="button" data-photo-out aria-label="Zoom out">−</button><button type="button" data-photo-in aria-label="Zoom in">+</button><button type="button" data-full aria-label="${esc(t.fullscreen)}">⛶</button></div><a href="https://commons.wikimedia.org/wiki/File:M_Avenue_Marrakech.jpg" target="_blank" rel="noopener" class="mv2-photo-credit">YasmeenEly · CC BY-SA 4.0</a></div>
  <div class="mv2-top-controls"><span class="mv2-model-badge">3D</span><div class="mv2-light">${button(t.day,'data-light="day" aria-pressed="true"')}${button(t.night,'data-light="night" aria-pressed="false"')}</div>${button('⛶','data-full aria-label="'+esc(t.fullscreen)+'" title="'+esc(t.fullscreen)+'"')}</div>
  <div class="mv2-walker"><div class="mv2-hint">${esc(t.rotate)}</div><div class="mv2-motion">${button('↓','data-back aria-label="'+esc(t.back)+'" title="'+esc(t.back)+'"')}${button('↻','data-turn aria-label="'+esc(t.turn)+'" title="'+esc(t.turn)+'"')}${button('↑','data-forward aria-label="'+esc(t.forward)+'" title="'+esc(t.forward)+'"')}</div></div>
  <div class="mv2-fail" hidden>${esc(t.fallback)}</div>
</div>
<div class="mv2-progress"><div class="mv2-stops">${button(t.menara,'data-stop="0"')}${button(t.square,'data-stop="286"')}${button(t.mohammed,'data-stop="494"')}</div><input type="range" min="5" max="494" value="32" step="1" aria-label="${esc(t.position)}" class="mv2-range"></div>
<div class="mv2-disclaimer">${esc(t.concept)}</div>
<div class="mv2-selection" aria-live="polite"><div class="mv2-selected-logo"></div><div><span class="mv2-selected-kind"></span><h3>${esc(t.choose)}</h3><div class="mv2-selected-info"></div></div><div class="mv2-selected-actions"></div></div>
</section>
<section class="mv2-brands"><div class="mv2-brands-head"><div><span class="mv2-kicker">M AVENUE</span><h2>${esc(t.brands)}</h2></div><div class="mv2-search"><span aria-hidden="true">⌕</span><input type="search" placeholder="${esc(t.search)}" aria-label="${esc(t.search)}"></div></div>
<div class="mv2-filters" role="group" aria-label="${esc(t.category)}">${cat.map(k=>button(t[k], 'data-category="'+k+'" aria-pressed="'+(k==='all')+'"')).join('')}</div>
<div class="mv2-brands-count" aria-live="polite"></div><div class="mv2-brand-grid"></div><div class="mv2-pages">${button(t.less,'data-prev')}${button(t.more,'data-more')}</div></section>`;
root.prepend(wrap);root.classList.remove('mav-static');root.classList.add('mv2-ready');
const $=s=>wrap.querySelector(s), $$=s=>Array.from(wrap.querySelectorAll(s));
let scene=null,mode='walk',selected=null,category='all',page=0,query='',lastLabels='',photoZoom=1,photoX=50,photoY=50;
function photoView(){let im=$('.mv2-photo img');im.style.transform='scale('+photoZoom+')';im.style.transformOrigin=photoX+'% '+photoY+'%';}
const logo=(e)=>e.logoLocal?'<img loading="lazy" decoding="async" src="'+esc(e.logoLocal)+'" alt="" class="'+(e.logoTone==='dark'?'mv2-logo-dark':'')+'">':'<span>'+esc(e.name.slice(0,2))+'</span>';
function drawLabels(s){
  if(mode==='photo'){ $('.mv2-labels').replaceChildren();lastLabels='';return;}
  $('.mv2-range').value=Math.round(-s.z);
  let rows=s.stores.map(x=>({...x,p:s.project(x.x,x.y,x.z)})).filter(x=>x.p&&x.p.x>5&&x.p.x<95&&x.p.y>8&&x.p.y<88);
  if(s.mode==='walk')rows=rows.filter(x=>x.p.depth<42).sort((a,b)=>a.p.depth-b.p.depth).slice(0,7);
  else rows=rows.filter(x=>x.entry.officialId===selected||['Meydene','PESTANA CR7 HOTEL','M BUSINESS','M CLINIC'].includes(x.entry.name)).slice(0,6);
  let shown=[];for(let x of rows){if(shown.some(y=>Math.abs(y.p.x-x.p.x)<11&&Math.abs(y.p.y-x.p.y)<7))continue;shown.push(x);}
  let key=shown.map(x=>x.entry.officialId).join(',');
  const parent=$('.mv2-labels');
  if(key!==lastLabels){parent.innerHTML=shown.map(x=>'<button type="button" data-pin="'+x.entry.officialId+'" class="mv2-pin" aria-label="'+esc(x.entry.name)+'">'+(x.entry.logoLocal?'<span class="mv2-pin-logo">'+logo(x.entry)+'</span>':'')+'<span>'+esc(x.entry.name)+'</span></button>').join('');lastLabels=key;}
  shown.forEach(x=>{let b=parent.querySelector('[data-pin="'+x.entry.officialId+'"]');if(b){b.style.left=x.p.x+'%';b.style.top=x.p.y+'%';b.classList.toggle('is-selected',x.entry.officialId===selected);}});
}
function switchMode(next){
 mode=next;wrap.dataset.view=next;$$('[data-mode]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.mode===next)));
 let spatial=next==='walk'||next==='aerial';$('.mv2-photo').hidden=next!=='photo';$('.mv2-canvas').hidden=!spatial;$('.mv2-top-controls').hidden=!spatial;$('.mv2-walker').hidden=!spatial;$('.mv2-progress').hidden=!spatial;$('.mv2-labels').hidden=!spatial;
 if(scene&&spatial){scene.setMode(next);scene.resize();}
}
try{scene=new MAvenueScene($('.mv2-canvas'),data,drawLabels);}
catch(e){$('.mv2-fail').hidden=false;switchMode('photo');$$('[data-mode="walk"],[data-mode="aerial"]').forEach(x=>x.disabled=true);}
const normalize=v=>v.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function renderBrands(){
 let list=data.filter(x=>(category==='all'||x.category===category)&&(!query||normalize(x.name+' '+t[x.category]).includes(normalize(query))));
 let total=list.length,size=12;page=Math.max(0,Math.min(page,Math.max(0,Math.ceil(total/size)-1)));
 $('.mv2-brands-count').textContent=total+' '+t.result+(total>size?' · '+(page+1)+' / '+Math.ceil(total/size):'');
 $('.mv2-brand-grid').innerHTML=list.slice(page*size,(page+1)*size).map(e=>'<button class="mv2-brand" type="button" data-brand="'+e.officialId+'" aria-pressed="'+(selected===e.officialId)+'"><span class="mv2-brand-logo">'+logo(e)+'</span><span class="mv2-brand-name">'+esc(e.name)+'</span><small>'+esc(t[e.category]||'')+'</small></button>').join('') || '<p>'+esc(t.no)+'</p>';
 $('[data-prev]').disabled=page===0;$('[data-more]').disabled=(page+1)*size>=total;
}
function choose(id,focus=false,scroll=false){
 let e=data.find(x=>x.officialId===id);if(!e)return;selected=id;
 $('.mv2-selected-logo').innerHTML=logo(e);$('.mv2-selected-kind').textContent=t[e.category]||'';$('.mv2-selection h3').textContent=e.name;
 let mapped=!!(e.side&&Number.isFinite(e.planY));
 let info=mapped?'':t.unmapped;
 $('.mv2-selected-info').textContent=info;
 let local=e.local?.[lang];$('.mv2-selected-actions').innerHTML=(local?'<a href="'+esc(local)+'">'+esc(t.profile)+' ↗</a>':'')+'<a href="'+esc(e.source)+'" target="_blank" rel="noopener noreferrer">'+esc(t.official)+' ↗</a>'+(mapped&&scene?button(t.view,'data-locate="'+id+'"'):'');
 if(focus&&mapped&&scene){switchMode('walk');scene.focus(id);}
 if(scroll){$('.mv2-selection').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'center'});}
 renderBrands();if(scene)scene.dirty=true;
}
wrap.addEventListener('click',e=>{
 let b=e.target.closest('button');if(!b)return;let d=b.dataset;
 if(d.mode)switchMode(d.mode);
 if(d.category){category=d.category;page=0;$$('[data-category]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));renderBrands();}
 if(d.more!==undefined){page++;renderBrands();}
 if(d.prev!==undefined){page--;renderBrands();}
 if(d.pin)choose(Number(d.pin));
 if(d.brand)choose(Number(d.brand),false,true);
 if(d.locate){choose(Number(d.locate),true,false);$('.mv2-viewer').scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
 if(d.photoIn!==undefined){photoZoom=Math.min(3,photoZoom+.3);photoView();}if(d.photoOut!==undefined){photoZoom=Math.max(1,photoZoom-.3);photoView();}
 if(d.photo){photoZoom=1;photoX=50;photoY=50;photoView();let second=d.photo==='1';$('.mv2-photo img').src='/assets/m-avenue/'+(second?'m-avenue-2026.webp':'m-square-2022.webp');$('.mv2-photo img').alt=second?t.photo2:t.photo;let c=$('.mv2-photo-credit');c.href=second?'https://commons.wikimedia.org/wiki/File:M_Avenue_Marrakech_(63932).jpg':'https://commons.wikimedia.org/wiki/File:M_Avenue_Marrakech.jpg';c.textContent=second?'راشراش · CC BY-SA 3.0':'YasmeenEly · CC BY-SA 4.0';$$('[data-photo]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));}
 if(d.full!==undefined){let viewer=$('.mv2-viewer');if(document.fullscreenElement)document.exitFullscreen?.();else if(viewer.requestFullscreen)viewer.requestFullscreen().catch(()=>viewer.classList.toggle('mv2-expanded'));else viewer.classList.toggle('mv2-expanded');}
 if(!scene)return;
 if(d.light){scene.dusk=d.light==='night';scene.dirty=true;$$('[data-light]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));}
 if(d.back!==undefined){if(mode==='aerial'){scene.zoom=Math.max(.65,scene.zoom-.2);scene.dirty=true;}else scene.walk(12);}if(d.forward!==undefined){if(mode==='aerial'){scene.zoom=Math.min(2.5,scene.zoom+.2);scene.dirty=true;}else scene.walk(-12);}if(d.turn!==undefined)scene.rotate(Math.PI,0);
 if(d.stop!==undefined){scene.target=null;scene.z=-Math.max(5,Number(d.stop));scene.yaw=0;scene.pitch=0;scene.dirty=true;}
});
$('.mv2-search input').addEventListener('input',e=>{query=e.target.value.trim();page=0;renderBrands();});
$('.mv2-range').addEventListener('input',e=>{if(scene){scene.target=null;scene.z=-Number(e.target.value);scene.dirty=true;}});
let photopointer=null;const photoimg=$('.mv2-photo img');photoimg.addEventListener('pointerdown',e=>{photopointer={x:e.clientX,y:e.clientY};photoimg.setPointerCapture(e.pointerId);});photoimg.addEventListener('pointermove',e=>{if(photopointer&&photoZoom>1){let r=photoimg.getBoundingClientRect();photoX=Math.max(0,Math.min(100,photoX-(e.clientX-photopointer.x)/r.width*100));photoY=Math.max(0,Math.min(100,photoY-(e.clientY-photopointer.y)/r.height*100));photopointer={x:e.clientX,y:e.clientY};photoView();}});for(let n of ['pointerup','pointercancel','lostpointercapture'])photoimg.addEventListener(n,()=>photopointer=null);
let pointer=null;const canvas=$('.mv2-canvas');canvas.addEventListener('pointerdown',e=>{if(!scene)return;pointer={x:e.clientX,y:e.clientY,id:e.pointerId};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!pointer||!scene)return;scene.rotate((pointer.x-e.clientX)*.006,(pointer.y-e.clientY)*.003);pointer.x=e.clientX;pointer.y=e.clientY;});
for(let evt of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(evt,()=>pointer=null);
canvas.addEventListener('wheel',e=>{if(!scene||!canvas.matches(':focus'))return;e.preventDefault();if(mode==='aerial'){scene.zoom=Math.max(.65,Math.min(2.5,scene.zoom-e.deltaY*.001));scene.dirty=true;}else scene.walk(Math.sign(e.deltaY)*8);},{passive:false});
canvas.addEventListener('keydown',e=>{if(!scene)return;let op={ArrowUp:()=>scene.walk(-9),ArrowDown:()=>scene.walk(9),ArrowLeft:()=>scene.rotate(-.16,0),ArrowRight:()=>scene.rotate(.16,0)}[e.key];if(op){e.preventDefault();op();}});
renderBrands();
})();
