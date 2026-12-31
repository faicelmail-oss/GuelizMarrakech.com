/* Guided visit discovery. All options derive from the verified M Avenue directory,
   never from a generic taxonomy. A cuisine and a craving can be chosen in either order. */
(() => {
'use strict';
const root = document.querySelector('#mav-finder');
const input = window.MAvenueIntentData;
const venueData = window.MAvenueData;
if (!root || !input || !Array.isArray(venueData)) return;
const lang=(document.documentElement.lang||'fr').slice(0,2);
const strings={
 fr:{eyebrow:'VOTRE VISITE',title:'Qu’avez-vous envie de faire ?',intro:'Choisissez ce qui vous intéresse. Retrouvez les adresses de M Avenue qui correspondent à votre envie.',all:'Toutes les adresses',reset:'Réinitialiser',typeFood:'Cuisine ou type de lieu',specificFood:'Une envie précise ?',typeShopping:'Type de boutique',specificShopping:'Que recherchez-vous ?',typeServices:'Type de service',specificServices:'Prestation recherchée',typeCulture:'Activité',specificCulture:'Que souhaitez-vous faire ?',typeStay:'Type de lieu',specificStay:'Votre besoin',allChoices:'Tout',results:'adresses correspondantes',open:'Voir la fiche',official:'Informations officielles',show:'Afficher toutes les adresses correspondantes',more:'Afficher davantage',back:'Réduire',empty:'Aucune adresse correspondante',choose:'Choisir une activité',verified:'Enseignes répertoriées à M Avenue',noStock:'Les services et les menus peuvent évoluer. Vérifiez les informations de l’établissement.',browse:'Consulter toutes les enseignes'},
 en:{eyebrow:'PLAN YOUR VISIT',title:'What would you like to do?',intro:'Choose what interests you and find the M Avenue establishments that match.',all:'All establishments',reset:'Start over',typeFood:'Cuisine or type of venue',specificFood:'What are you craving?',typeShopping:'Type of shop',specificShopping:'What are you looking for?',typeServices:'Type of service',specificServices:'Specific service',typeCulture:'Activity',specificCulture:'What would you like to do?',typeStay:'Type of place',specificStay:'What do you need?',allChoices:'All',results:'matching establishments',open:'View profile',official:'Official information',show:'Show all matching places',more:'Show more',back:'Show fewer',empty:'No matching establishments',choose:'Choose an activity',verified:'Establishments listed at M Avenue',noStock:'Menus and services may change. Check with the establishment.',browse:'Browse all brands'},
 ar:{eyebrow:'خطط لزيارتك',title:'ماذا ترغب في أن تفعل؟',intro:'اختر ما يهمك واعثر على المؤسسات المناسبة في إم أفنيو.',all:'جميع المؤسسات',reset:'ابدأ من جديد',typeFood:'المطبخ أو نوع المكان',specificFood:'ما الذي تشتهيه؟',typeShopping:'نوع المتجر',specificShopping:'عمّ تبحث؟',typeServices:'نوع الخدمة',specificServices:'الخدمة المطلوبة',typeCulture:'النشاط',specificCulture:'ما الذي ترغب في فعله؟',typeStay:'نوع المكان',specificStay:'ما الذي تحتاج إليه؟',allChoices:'الكل',results:'مؤسسات مطابقة',open:'عرض الصفحة',official:'المعلومات الرسمية',show:'عرض جميع المؤسسات المطابقة',more:'عرض المزيد',back:'عرض أقل',empty:'لا توجد مؤسسات مطابقة',choose:'اختر نشاطاً',verified:'المؤسسات المدرجة في إم أفنيو',noStock:'قد تتغير القوائم والخدمات. تحقق لدى المؤسسة.',browse:'تصفح جميع العلامات'},
 es:{eyebrow:'PLANIFICA TU VISITA',title:'¿Qué te apetece hacer?',intro:'Elige lo que te interesa y encuentra los establecimientos de M Avenue que se ajusten a tus preferencias.',all:'Todos los establecimientos',reset:'Empezar de nuevo',typeFood:'Cocina o tipo de local',specificFood:'¿Qué te apetece?',typeShopping:'Tipo de tienda',specificShopping:'¿Qué estás buscando?',typeServices:'Tipo de servicio',specificServices:'Servicio específico',typeCulture:'Actividad',specificCulture:'¿Qué quieres hacer?',typeStay:'Tipo de lugar',specificStay:'¿Qué necesitas?',allChoices:'Todos',results:'establecimientos coincidentes',open:'Ver ficha',official:'Información oficial',show:'Mostrar todos los lugares coincidentes',more:'Mostrar más',back:'Mostrar menos',empty:'No hay establecimientos coincidentes',choose:'Elige una actividad',verified:'Establecimientos registrados en M Avenue',noStock:'Los menús y servicios pueden cambiar. Consulta con el establecimiento.',browse:'Consultar todas las marcas'}
};
const t=strings[lang]||strings.fr;
const goals=['dining','shopping','culture','services','stay'];
const labels=input.labels||{};
const label=k=>labels[k]?.[lang]||labels[k]?.en||'';
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const safeUrl=url=>typeof url==='string' && (/^https:\/\//.test(url)||/^\/(?!\/)/.test(url)) ?url:'';
// Original miniature SVG illustrations: each depicts its actual discovery category.
const art={
 dining:'<circle cx="24" cy="24" r="13" fill="var(--mav-wash)" stroke="none"/><circle cx="24" cy="24" r="10"/><path d="M5 10v12c0 3 2 4 4 4s4-1 4-4V10M9 10v31M39 10c-4 5-5 9-5 15h7m0-15v31"/><path d="M21 21c-3-2-4 2-1 4s4 1 5 5m2-12c3 0 5 3 3 5"/>',
 shopping:'<path d="M10 15h28l3 26H7l3-26z" fill="var(--mav-wash)"/><path d="M17 17V12a7 7 0 0 1 14 0v5M14 30l6 4m9-7 6 4"/><path d="M14 11H7l-4 20m34-20h6l3 20"/>',
 culture:'<path d="M5 15 24 6l19 9H5z" fill="var(--mav-wash)"/><path d="M6 38h36m-33 4h30M12 18v15m8-15v15m8-15v15m8-15v15M24 10v1"/><path d="m3 7 2-2m39 0 2 2"/>',
 services:'<rect x="10" y="12" width="28" height="29" rx="6" fill="var(--mav-wash)"/><path d="M18 12V8h12v4M17 23h14M17 30h7m3 0 3 3 7-8"/><path d="M6 18v15m36-15v15"/>',
 stay:'<path d="M7 36V13m34 23V22M7 33h34M7 24h34v9H7z" fill="var(--mav-wash)"/><rect x="10" y="17" width="11" height="7" rx="2"/><path d="M21 24v-5h12a6 6 0 0 1 6 5M34 7a6 6 0 1 1-7 7 7 7 0 0 0 7-7z"/>',
 burger:'<path d="M5 19c0-6 7-10 15-10s15 4 15 10H5zm0 7h30M7 31h26a2 2 0 0 1 0 4H7a2 2 0 0 1 0-4zm0-8 7 2 6-2 7 2 6-2M16 14l1 1m5-2 1 1"/>',
 coffee:'<path d="M9 17h17v11a7 7 0 0 1-7 7h-3a7 7 0 0 1-7-7V17zm17 3h4a5 5 0 0 1 0 10h-4M7 37h24M14 7c-4 4 4 5 0 9m7-9c-4 4 4 5 0 9"/>',
 pizza:'<path d="M20 35 5 11a33 33 0 0 1 30 0L20 35zM8 16a27 27 0 0 1 24 0"/><circle cx="16" cy="22" r="2"/><circle cx="24" cy="20" r="2"/>',
 dessert:'<path d="M7 20h26v16H7zM7 29h26M20 20v-6m0 0c-4-3 0-7 0-7s4 4 0 7zM5 36h30"/>',
 fashion:'<path d="m13 7 7 4 7-4 9 6-5 9-5-3v17H14V19l-5 3-5-9 9-6z"/>',
 shoes:'<path d="M5 26c2-7 6-14 10-17l6 8 12 7c4 2 4 7-1 9H7c-3 0-4-3-2-7zM8 29h25m-13-8 4 1m-6 2 4 1"/>',
 beauty:'<path d="M10 15h9v18h-9zM12 8h5v7m-2-10v3M24 19h9v14h-9zM24 15h9v4M28 10v5m4-8 3 3m-7-6 1 4"/>',
 jewellery:'<path d="M8 8h24l5 8-17 19L3 16l5-8zM3 16h34M15 8l-5 8 10 19 10-19-5-8M10 16h20"/>',
 home:'<path d="M4 20v15m32-15v15M4 29h32M6 18v-5a3 3 0 0 1 3-3h22a3 3 0 0 1 3 3v5M6 19h28v10H6z"/>',
 technology:'<rect x="11" y="4" width="18" height="32" rx="3"/><path d="M16 8h8M18 32h4M5 13l-2 3m32-3 2 3"/>',
 health:'<rect x="5" y="5" width="30" height="30" rx="6"/><path d="M20 12v16m-8-8h16"/>',
 eyewear:'<path d="M5 18h13v6a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6V18zm17 0h13v6a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6v-6zm-4 2c1-3 3-3 4 0M5 18 2 13m33 5 3-5"/>',
 cars:'<path d="M5 18 10 9h20l5 9v12H5zM5 18h30M9 24h5m12 0h5M9 30v5m22-5v5"/>',
 arts:'<path d="M5 20C5 8 16 3 25 7s12 14 8 20c-4 6-13 9-17 4-2-3 1-6-2-7-4-1-9 1-9-4zM13 14h1m8-2h1m6 5h1"/>',
 money:'<rect x="4" y="9" width="32" height="23" rx="3"/><circle cx="20" cy="20" r="6"/><path d="M7 14c3 0 5-1 5-4m21 4c-3 0-5-1-5-4M7 27c3 0 5 1 5 4m21-4c-3 0-5 1-5 4"/>',
 generic:'<rect x="7" y="7" width="26" height="26" rx="8"/><path d="m15 20 4 4 8-9"/>'
};
const artFor=(id)=>{
 if(art[id])return id;
 const groups={
  burger:['sandwich','burger','kebab'],
  coffee:['coffee','roasted-coffee','bubble-tea','breakfast','brunch'],
  pizza:['pizza','pita','pasta','paella','tapas','tacos'],
  dessert:['desserts','ice-cream','bakeries','bread','pastries','chocolate','waffles','sweets','lukumades','pancakes','crepes','cheesecake'],
  fashion:['fashion','menswear','womenswear','kidswear','sportswear','suits','jeans','kaftans','lingerie','nightwear','swimwear','accessories','bags','luggage','leather-goods'],
  shoes:['shoes','sneakers','sports-goods'],beauty:['skin-care','fragrance','oud-incense','makeup','natural-beauty','haircare','bodycare','wellness','spa','barber','haircut','beard-care','aesthetic'],
  jewellery:['jewellery','diamond','watches','bracelets','rings','earrings'],home:['furniture','decor','lighting','candles','residences','real-estate','office'],
  technology:['technology','phones','televisions'],health:['health','pharmacy'],cars:['suv','sedans'],arts:['art','museum','theatre','classes','culinary','family','play-area','toys'],
  money:['banks','money-transfer'],stay:['hotel','pool'],dining:['american','tex-mex','japanese-korean','turkish','greek','spanish','mediterranean','moroccan','french','portuguese','international','sportsbar','vegetarian','italian','middle-eastern','japanese','thai','latin-american','belgian','gourmet','seafood','grills','steak','sushi','tempura','moussaka','tagine','couscous','cheese','charcuterie']
 };
 return Object.keys(groups).find(k=>groups[k].includes(id))||'generic';
};
function icon(id,large=false){const key=artFor(id);return '<svg viewBox="0 0 '+(['dining','shopping','culture','services','stay'].includes(key)?'48 48':'40 40')+'" fill="none" stroke="currentColor" stroke-width="'+(large?'1.7':'1.8')+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+art[key]+'</svg>';}
const arrow='<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10h11m-5-5 5 5-5 5"/></svg>';
const rows=venueData.map((e,i)=>{
 const key=e.officialId!=null?String(e.officialId):'cote-sud';
 const rec=input.records?.[key];
 // A safe broad path remains for an establishment whose specific offering was not verified.
 const paths=rec?.name===e.name && Array.isArray(rec.paths)?rec.paths.filter(p=>Array.isArray(p)&&p.length>=1&&p.length<=3&&goals.includes(p[0])&&p.every(k=>typeof k==='string'&&label(k))):[];
 return {...e,key,paths:paths.length?paths:[[e.category]],evidence:rec?.evidence||[],detailSource:rec?.detailSource||e.source};
});
let goal=null,group=null,leaf=null,expanded=false,showSpecific=false;
const valid=(p,ignoreGroup=false,ignoreLeaf=false)=>p[0]===goal&& (ignoreGroup||!group||p[1]===group) && (ignoreLeaf||!leaf||p[2]===leaf);
const chosenRows=()=>rows.filter(r=>r.paths.some(p=>valid(p)));
const options=(level)=>{
 let counts=new Map();
 for(const r of rows){
  const found=new Set(r.paths.filter(p=>valid(p,level===1,level===2)).map(p=>p[level]).filter(id=>id&&label(id)));
  for(const key of found)counts.set(key,(counts.get(key)||0)+1);
 }
 return [...counts].sort((a,b)=>b[1]-a[1]||label(a[0]).localeCompare(label(b[0]),lang));
};
const typeLabel=()=>({dining:t.typeFood,shopping:t.typeShopping,services:t.typeServices,culture:t.typeCulture,stay:t.typeStay})[goal];
const specificLabel=()=>({dining:t.specificFood,shopping:t.specificShopping,services:t.specificServices,culture:t.specificCulture,stay:t.specificStay})[goal];
function facet(level,name,opts,selected){
 if(!opts.length)return '';
 const className=level===1?'mav-stage-one':'mav-stage-two';
 return '<div class="mav-facet '+className+'" data-level="'+level+'"><div class="mav-stage-title"><span class="mav-step-index">'+(level+1)+'</span><h3>'+esc(name)+'</h3></div><div class="mav-choice-set" role="group" aria-label="'+esc(name)+'">'+
  '<button type="button" class="mav-choice mav-choice-all" data-step="'+level+'" data-value="" aria-pressed="'+String(selected==null)+'">'+icon('generic')+'<span>'+esc(t.allChoices)+'</span></button>'+
  opts.map(([id,n])=>'<button type="button" class="mav-choice" data-step="'+level+'" data-value="'+esc(id)+'" aria-pressed="'+String(selected===id)+'">'+icon(id)+'<span>'+esc(label(id))+'</span><small>'+n+'</small></button>').join('')+'</div></div>';
}
function result(r){
 const local=safeUrl(r.local?.[lang]);
 const url=local||safeUrl(r.detailSource);
 const mark=window.MAvenueLogoVariants?.[r.officialId]?.asset;
 const relevant=[...new Set(r.paths.filter(p=>valid(p)).flatMap(p=>p.slice(1)).filter(Boolean))].map(label).filter(Boolean).slice(0,4);
 const desc=relevant.join(' · ')||label(r.category);
 const body='<div class="mav-card-visual'+(mark?'':' mav-result-no-mark')+'">'+(mark?'<img src="'+esc(mark)+'" alt="" loading="lazy" decoding="async">':'<span class="mav-brand-name-mark">'+esc(r.name)+'</span>')+'</div><div class="mav-result-main">'+(mark?'<strong>'+esc(r.name)+'</strong>':'')+'<span>'+esc(desc)+'</span></div><footer class="mav-card-footer"><span>'+esc(local?t.open:t.official)+'</span>'+arrow+'</footer>';
 return url?'<a class="mav-result" data-result-id="'+esc(r.key)+'" href="'+esc(url)+'"'+(local?'':' target="_blank" rel="noopener noreferrer"')+'>'+body+'</a>':'<div class="mav-result" data-result-id="'+esc(r.key)+'">'+body+'</div>';
}
function render(){
 // Count only actual records: a facet can never lead to a knowingly empty branch.
 const results=goal?chosenRows():[];
 const groupOpts=goal?options(1):[],leafOpts=goal?options(2):[];
 const count=results.length;
 const size=expanded?count:Math.min(count,6);
 root.dataset.activeGoal=goal||'all';
 root.innerHTML='<header class="mav-finder-header"><div><span class="mv2-kicker">'+esc(t.eyebrow)+'</span><h2>'+esc(t.title)+'</h2><p>'+esc(t.intro)+'</p></div><a href="#mav-brands" class="mav-finder-all">'+esc(t.browse)+' <span>'+rows.length+'</span></a></header>'+
 '<div class="mav-purpose-heading"><span class="mav-step-index">1</span><h3>'+esc(t.choose)+'</h3></div><div class="mav-purpose" role="group" aria-label="'+esc(t.choose)+'">'+goals.map(id=>{
   const n=rows.filter(r=>r.paths.some(p=>p[0]===id)).length;
   if(!n)return '';
   return '<button type="button" data-goal="'+id+'" class="mav-purpose-button" aria-pressed="'+String(goal===id)+'"><span class="mav-purpose-art">'+icon(id,true)+'</span><span class="mav-purpose-text">'+esc(label(id))+'</span><small>'+n+'</small><span class="mav-purpose-next">'+arrow+'</span></button>';
 }).join('')+'</div>'+
 (goal?'<div class="mav-finder-body"><div class="mav-facet-panel">'+facet(1,typeLabel(),groupOpts,group)+(group||showSpecific?facet(2,specificLabel(),leafOpts,leaf):leafOpts.length?'<button type="button" class="mav-detail-toggle" data-specific>'+icon('generic')+'<span>'+esc(specificLabel())+'</span>'+arrow+'</button>':'')+'</div><div class="mav-results-head"><div class="mav-result-count" role="status" aria-live="polite">'+count+' '+esc(t.results)+'</div><button type="button" data-reset class="mav-finder-reset">'+esc(t.reset)+'</button></div><div class="mav-results">'+(count?results.slice(0,size).map(result).join(''):'<p>'+esc(t.empty)+'</p>')+'</div>'+(count>6?'<button type="button" class="mav-result-more" data-expand>'+esc(expanded?t.back:t.show)+(expanded?'':' ('+count+')')+'</button>':'')+'<p class="mav-finder-note">'+esc(t.noStock)+'</p></div>':'');
}
root.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b||!root.contains(b))return;
 const d=b.dataset;
 let restore='';
 if(d.goal){goal=d.goal;group=null;leaf=null;expanded=false;showSpecific=false;restore='[data-goal="'+goal+'"]';}
 else if(d.step){
  const v=d.value||null;
  if(d.step==='1'){group=v;showSpecific=true;}else leaf=v;
  expanded=false;restore='[data-step="'+d.step+'"][data-value="'+(v||'')+'"]';
  // If a selection could possibly leave the directory empty due to a future data change,
  // clear the other selection and retain the one the visitor actually clicked.
  if(!chosenRows().length){if(d.step==='1')leaf=null;else group=null;}
 }else if(d.specific!==undefined){showSpecific=true;restore='[data-step="2"]';}
 else if(d.reset!==undefined){goal=group=leaf=null;expanded=false;showSpecific=false;restore='[data-goal]';}
 else if(d.expand!==undefined){expanded=!expanded;restore='[data-expand]';}
 else return;
 render();if(restore){try{root.querySelector(restore)?.focus({preventScroll:true});}catch(_){}}
});
render();
})();
