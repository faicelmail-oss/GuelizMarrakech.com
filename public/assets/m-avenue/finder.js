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
const icons={
 dining:'<path d="M6 3v8c0 2 2 3 3 3s3-1 3-3V3M9 3v18M18 3c-3 3-4 7-4 11h4m0-11v18"/>',
 shopping:'<path d="M5 8h14l2 13H3L5 8zM9 9V6a3 3 0 0 1 6 0v3"/>',
 culture:'<path d="M3 9l9-5 9 5M3 20h18M5 17h14M7 10v7m5-7v7m5-7v7M2 9h20"/>',
 services:'<path d="M4 5h16v15H4zM8 5V3m8 2V3M8 11h8m-8 4h5"/>',
 stay:'<path d="M3 5v16m18-8v8M3 17h18M3 10h6a4 4 0 0 1 4 4v3m0-4h5a3 3 0 0 1 3 3"/>'
};
const rows=venueData.map((e,i)=>{
 const key=e.officialId!=null?String(e.officialId):'cote-sud';
 const rec=input.records?.[key];
 // A safe broad path remains for an establishment whose specific offering was not verified.
 const paths=rec?.name===e.name && Array.isArray(rec.paths)?rec.paths.filter(p=>Array.isArray(p)&&p.length>=1&&p.length<=3&&goals.includes(p[0])&&p.every(k=>typeof k==='string'&&label(k))):[];
 return {...e,key,paths:paths.length?paths:[[e.category]],evidence:rec?.evidence||[],detailSource:rec?.detailSource||e.source};
});
let goal=null,group=null,leaf=null,expanded=false;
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
 return '<div class="mav-facet" data-level="'+level+'"><h3>'+esc(name)+'</h3><div class="mav-choice-set" role="group" aria-label="'+esc(name)+'">'+
  '<button type="button" class="mav-choice mav-choice-all" data-step="'+level+'" data-value="" aria-pressed="'+String(selected==null)+'">'+esc(t.allChoices)+'</button>'+
  opts.map(([id,n])=>'<button type="button" class="mav-choice" data-step="'+level+'" data-value="'+esc(id)+'" aria-pressed="'+String(selected===id)+'"><span>'+esc(label(id))+'</span><small>'+n+'</small></button>').join('')+'</div></div>';
}
function result(r){
 const local=safeUrl(r.local?.[lang]);
 const url=local||safeUrl(r.detailSource);
 const mark=window.MAvenueLogoVariants?.[r.officialId]?.asset;
 const relevant=[...new Set(r.paths.filter(p=>valid(p)).flatMap(p=>p.slice(1)).filter(Boolean))].map(label).filter(Boolean).slice(0,4);
 const desc=relevant.join(' · ')||label(r.category);
 const body='<div class="mav-result-mark'+(mark?'':' mav-result-no-mark')+'">'+(mark?'<img src="'+esc(mark)+'" alt="" loading="lazy" decoding="async">':'')+'</div><div class="mav-result-main"><strong>'+esc(r.name)+'</strong><span>'+esc(desc)+'</span><small>'+esc(local?t.open:t.official)+'</small></div><span class="mav-result-arrow" aria-hidden="true">↗</span>';
 return url?'<a class="mav-result" data-result-id="'+esc(r.key)+'" href="'+esc(url)+'"'+(local?'':' target="_blank" rel="noopener noreferrer"')+'>'+body+'</a>':'<div class="mav-result" data-result-id="'+esc(r.key)+'">'+body+'</div>';
}
function render(){
 // Count only actual records: a facet can never lead to a knowingly empty branch.
 const results=goal?chosenRows():[];
 const groupOpts=goal?options(1):[],leafOpts=goal?options(2):[];
 const count=results.length;
 const size=expanded?count:Math.min(count,6);
 root.innerHTML='<header class="mav-finder-header"><div><span class="mv2-kicker">'+esc(t.eyebrow)+'</span><h2>'+esc(t.title)+'</h2><p>'+esc(t.intro)+'</p></div><a href="#mav-brands" class="mav-finder-all">'+esc(t.browse)+' <span>'+rows.length+'</span></a></header>'+
 '<div class="mav-purpose" role="group" aria-label="'+esc(t.choose)+'">'+goals.map(id=>{
   const n=rows.filter(r=>r.paths.some(p=>p[0]===id)).length;
   if(!n)return '';
   return '<button type="button" data-goal="'+id+'" class="mav-purpose-button" aria-pressed="'+String(goal===id)+'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[id]+'</svg><span>'+esc(label(id))+'</span><small>'+n+'</small></button>';
 }).join('')+'</div>'+
 (goal?'<div class="mav-finder-body"><div class="mav-facet-panel">'+facet(1,typeLabel(),groupOpts,group)+facet(2,specificLabel(),leafOpts,leaf)+'</div><div class="mav-results-head"><div class="mav-result-count" role="status" aria-live="polite">'+count+' '+esc(t.results)+'</div><button type="button" data-reset class="mav-finder-reset">'+esc(t.reset)+'</button></div><div class="mav-results">'+(count?results.slice(0,size).map(result).join(''):'<p>'+esc(t.empty)+'</p>')+'</div>'+(count>6?'<button type="button" class="mav-result-more" data-expand>'+esc(expanded?t.back:t.show)+(expanded?'':' ('+count+')')+'</button>':'')+'<p class="mav-finder-note">'+esc(t.noStock)+'</p></div>':'');
}
root.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b||!root.contains(b))return;
 const d=b.dataset;
 let restore='';
 if(d.goal){goal=d.goal;group=null;leaf=null;expanded=false;restore='[data-goal="'+goal+'"]';}
 else if(d.step){
  const v=d.value||null;
  if(d.step==='1')group=v;else leaf=v;
  expanded=false;restore='[data-step="'+d.step+'"][data-value="'+(v||'')+'"]';
  // If a selection could possibly leave the directory empty due to a future data change,
  // clear the other selection and retain the one the visitor actually clicked.
  if(!chosenRows().length){if(d.step==='1')leaf=null;else group=null;}
 }else if(d.reset!==undefined){goal=group=leaf=null;expanded=false;restore='[data-goal]';}
 else if(d.expand!==undefined){expanded=!expanded;restore='[data-expand]';}
 else return;
 render();if(restore){try{root.querySelector(restore)?.focus({preventScroll:true});}catch(_){}}
});
render();
})();
