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
const refineLabel={fr:'Affiner',en:'Refine',ar:'تصفية',es:'Refinar'}[lang]||'Affiner';
const goals=['dining','shopping','culture','services','stay'];
const labels=input.labels||{};
const label=k=>labels[k]?.[lang]||labels[k]?.en||'';
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const safeUrl=url=>typeof url==='string' && (/^https:\/\//.test(url)||/^\/(?!\/)/.test(url)) ?url:'';
// A bespoke editorial pictogram language inspired by the Guéliz homepage:
// solid silhouettes, vibrant accents, purposeful highlights, and no icon-font substitutions.
const largeArt={
 dining:'<ellipse cx="48" cy="82" rx="35" ry="5" fill="#e8e4dc"/><circle cx="48" cy="47" r="31" fill="#192d28"/><circle cx="48" cy="46" r="27" fill="#efb140"/><circle cx="48" cy="46" r="21" fill="#fffdf7"/><path d="M37 50c-6-8 1-17 10-17 10-2 17 7 11 17-4 9-16 13-21 0Z" fill="#de583b"/><path d="M47 36c-4-10 3-14 10-11-2 8-7 12-10 11Z" fill="#37765b"/><path d="M16 20h4v22c0 3-2 6-5 7v28h-5V49c-4-1-6-4-6-7V20h4v18h3V20h3v18h2zM84 19c-10 5-13 18-13 28h7v30h6z" fill="#192d28"/><path d="M31 30a22 22 0 0 1 11-6M59 60l4-6" fill="none" stroke="#fff9dc" stroke-width="3" stroke-linecap="round"/>',
 shopping:'<ellipse cx="48" cy="83" rx="35" ry="5" fill="#e8e4dc"/><path d="M36 28c0-15 8-23 18-23 13 0 20 9 20 23h-5c0-10-5-17-15-17-8 0-13 7-13 17Z" fill="#182d29"/><path d="m28 25 51 3 8 52H22z" fill="#192d28"/><path d="m26 25 42 3 8 50H18z" fill="#246d77"/><path d="m68 28 11 0 8 52-11-2Z" fill="#184850"/><path d="m13 39 36-2 6 43H7z" fill="#d55a3d"/><path d="M21 39V29a10 10 0 0 1 20 0v9" fill="none" stroke="#182d29" stroke-width="4" stroke-linecap="round"/><path d="m49 37 6 43-7-2-6-40z" fill="#b94331"/><path d="M57 39h4v17h-4z" fill="#f3c45a"/><circle cx="57" cy="37" r="3" fill="#f3c45a"/>',
 culture:'<ellipse cx="48" cy="83" rx="37" ry="5" fill="#e8e4dc"/><path d="M10 79V42C10 22 26 10 48 5c22 5 38 17 38 37v37Z" fill="#192d28"/><path d="M18 77V43c0-15 12-26 30-31 18 5 30 16 30 31v34Z" fill="#dfaa45"/><path d="M27 77V44c0-12 8-22 21-27 13 5 21 15 21 27v33Z" fill="#fffdf6"/><path d="M35 72V51l12-10 14 10v21Z" fill="#cf5d42"/><path d="M35 72h26v6H35zM45 55h6v17h-6z" fill="#192d28"/><circle cx="55" cy="35" r="5" fill="#377d89"/><path d="M15 42h9m48 0h9M10 79h76v5H10z" fill="#192d28"/><path d="M49 10 51 16l-3 5-3-5Z" fill="#fff7d9"/>',
 services:'<ellipse cx="48" cy="80" rx="33" ry="6" fill="#e8e4dc"/><rect x="22" y="12" width="53" height="66" rx="10" transform="rotate(6 48 45)" fill="#192d28"/><rect x="16" y="11" width="53" height="64" rx="9" fill="#277d71"/><rect x="25" y="20" width="35" height="44" rx="5" fill="#fffdf7"/><rect x="33" y="12" width="20" height="12" rx="4" fill="#efb140"/><path d="M33 35h19v4H33zm0 10h11v4H33z" fill="#192d28"/><circle cx="61" cy="60" r="19" fill="#192d28"/><circle cx="61" cy="60" r="15" fill="#e36844"/><path d="m53 60 6 6 10-13" stroke="#fffdf7" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
 stay:'<ellipse cx="48" cy="83" rx="38" ry="5" fill="#e8e4dc"/><path d="M21 43V26C21 13 33 8 48 8s27 5 27 18v17Z" fill="#192d28"/><path d="M27 43V27c0-11 9-14 21-14s21 3 21 14v16Z" fill="#b7d9d4"/><path d="M31 35c0-9 6-13 15-13v13zm18-13c9 0 16 6 16 13H49z" fill="#fffdf7"/><path d="M9 49h78v28H9z" fill="#192d28"/><rect x="12" y="43" width="72" height="24" rx="7" fill="#d96043"/><path d="M12 61h72v7H12z" fill="#aa422f"/><rect x="16" y="37" width="28" height="11" rx="4" fill="#fffdf7" stroke="#192d28" stroke-width="2.5"/><rect x="48" y="37" width="28" height="11" rx="4" fill="#fffdf7" stroke="#192d28" stroke-width="2.5"/><path d="M8 48v33h5v-8h70v8h5V48Z" fill="#192d28"/><g class="mav-spark"><circle cx="80" cy="12" r="7" fill="#efb140"/><circle cx="80" cy="12" r="3" fill="#192d28"/><path d="M80 19v13h6v-4h-3v-4h3v-5z" fill="#efb140"/></g>'
};
const mini={
 dining:'<circle cx="20" cy="20" r="14" fill="#edae43"/><circle cx="20" cy="20" r="10" fill="#fff"/><path d="M3 5h4v12h3V5h3v15l-4 3v14H5V23l-2-3zM36 5c-6 4-7 10-7 16h3v16h4z" fill="#192d28"/><path d="M15 20c0-7 10-8 11 0s-10 8-11 0z" fill="#ce553d"/>',
 burger:'<path d="M4 16c0-8 7-13 16-13s16 5 16 13z" fill="#edb24c"/><path d="M6 17h28v5H6z" fill="#326e55"/><path d="M6 23h28v6H6z" fill="#59382c"/><path d="M4 29h32c0 5-4 8-9 8H13c-5 0-9-3-9-8z" fill="#edb24c"/><path d="m12 10 2 2m4-4 2 1m5 1 2 2" stroke="#fff6d2" stroke-width="2.5" stroke-linecap="round"/>',
 coffee:'<path d="M8 15h22v13c0 6-5 9-11 9S8 34 8 28z" fill="#277d71"/><path d="M30 19h3a6 6 0 0 1 0 12h-4" stroke="#192d28" stroke-width="4" fill="none"/><ellipse cx="19" cy="15" rx="11" ry="3" fill="#573b2c"/><path d="M15 10c-4-4 4-5 0-9m7 9c-4-4 4-5 0-9" stroke="#d76043" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
 pizza:'<path d="M20 38 3 8c9-7 25-7 34 0Z" fill="#efb140"/><path d="M3 8c9-7 25-7 34 0l-4 7c-8-5-18-5-26 0Z" fill="#ba5937"/><circle cx="14" cy="20" r="3.5" fill="#d85239"/><circle cx="24" cy="17" r="3.5" fill="#d85239"/><circle cx="21" cy="28" r="3" fill="#d85239"/><path d="m22 13 2 4-3 1z" fill="#346e56"/>',
 dessert:'<path d="M4 15h32v21H4z" fill="#efbd67"/><path d="M4 25h32v5H4z" fill="#d65b45"/><path d="M1 15h38l-8-5-8-3-8 3z" fill="#fff1d2" stroke="#192d28" stroke-width="2"/><circle cx="22" cy="5" r="4" fill="#d4553c"/>',
 pancakes:'<ellipse cx="20" cy="32" rx="19" ry="5" fill="#192d28"/><ellipse cx="20" cy="28" rx="15" ry="5" fill="#c58635"/><ellipse cx="20" cy="24" rx="15" ry="5" fill="#efb140"/><ellipse cx="20" cy="20" rx="14" ry="5" fill="#c58635"/><ellipse cx="20" cy="16" rx="14" ry="5" fill="#efb140"/><path d="m18 10 8 2-4 5-8-2z" fill="#fff2b5"/><path d="M22 18v8l4 4v-9l-3-4" fill="#9c512b"/>',
 sushi:'<rect x="3" y="12" width="34" height="24" rx="9" fill="#1d342e"/><ellipse cx="20" cy="13" rx="17" ry="11" fill="#fffdf7" stroke="#1d342e" stroke-width="4"/><ellipse cx="20" cy="13" rx="8" ry="6" fill="#df6c51"/><path d="M14 13h12" stroke="#f6c063" stroke-width="3"/>',
 seafood:'<path d="M6 20c7-12 18-13 25-4l8-6v20l-8-6C24 33 13 32 6 20z" fill="#277d71"/><circle cx="13" cy="18" r="2" fill="#fff"/><path d="M18 9 23 3l5 8M18 31l5 6 4-6" fill="#192d28"/>',
 steak:'<path d="M6 12c5-7 14-7 25-3 8 5 9 16 0 22-10 6-22 3-26-6-2-5-3-9 1-13z" fill="#9c533c"/><path d="M9 13c6-4 14-3 19 0 6 3 6 11 1 15-7 4-17 3-21-3-2-5-2-8 1-12z" fill="#d7795d"/><path d="m13 14 11 13m-4-14 11 12m-20-4 9 11" stroke="#703f32" stroke-width="3" stroke-linecap="round"/>',
 fashion:'<path d="m11 5 9 5 9-5 10 7-5 10-6-3v18H12V19l-6 3-5-10z" fill="#277d71"/><path d="M15 7q5 8 10 0" fill="none" stroke="#fff5da" stroke-width="3"/><path d="M25 14h5v7h-5z" fill="#efb140"/>',
 shoes:'<path d="M4 23 12 7l7 10 17 8c5 3 4 9-1 10H6c-5 0-6-5-2-12z" fill="#d65b45"/><path d="M3 31h34v5H3z" fill="#192d28"/><path d="m15 17 5 3m-7 1 5 3" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/>',
 beauty:'<rect x="6" y="13" width="13" height="24" rx="3" fill="#d95f46"/><rect x="9" y="5" width="7" height="9" rx="1" fill="#192d28"/><rect x="23" y="19" width="14" height="18" rx="4" fill="#eab650"/><rect x="25" y="14" width="10" height="5" fill="#192d28"/><path d="M26 26h8v4h-8z" fill="#fffdf7"/>',
 jewellery:'<path d="m9 6 22 0 8 12-19 20L1 18z" fill="#eab650"/><path d="m1 18 19 20-9-20zM39 18 20 38l9-20z" fill="#bd8835"/><path d="m9 6 2 12 9-12 9 12 2-12z" fill="#fff0b4"/><path d="M11 18h18L20 38z" fill="#f7cc63"/>',
 home:'<path d="M8 18V11q0-5 5-5h14q5 0 5 5v7h5v14H3V18z" fill="#277d71"/><path d="M8 20h24v7H8z" fill="#b8dbd2"/><path d="M4 32h32v4H4z" fill="#192d28"/><path d="M5 31v6h4v-6m22 0v6h4v-6" fill="#192d28"/>',
 technology:'<rect x="9" y="2" width="22" height="36" rx="4" fill="#192d28"/><rect x="12" y="6" width="16" height="27" rx="2" fill="#7cb6c1"/><path d="m12 29 16-20v6L14 33z" fill="#b2d8d8"/><circle cx="20" cy="35" r="1.5" fill="#fff"/>',
 health:'<rect x="3" y="3" width="34" height="34" rx="8" fill="#277d71"/><path d="M16 9h8v7h7v8h-7v7h-8v-7H9v-8h7z" fill="#fffdf7"/>',
 eyewear:'<path d="M3 14h14v4h6v-4h14l-2 13q-2 5-7 5t-7-5l-1-5-1 5q-2 5-7 5t-7-5z" fill="#192d28"/><path d="M7 18h9l-1 8q-2 4-6 2zM24 18h9l-2 10q-4 2-6-2z" fill="#7cbdc0"/>',
 cars:'<path d="m7 14 6-10h14l6 10 5 5v13H2V19z" fill="#d65b45"/><path d="m10 14 5-8h10l5 8z" fill="#b8dcda"/><rect x="5" y="28" width="30" height="5" fill="#192d28"/><circle cx="10" cy="32" r="5" fill="#192d28"/><circle cx="30" cy="32" r="5" fill="#192d28"/><path d="M6 20h6v4H6zm22 0h6v4h-6z" fill="#fff3c8"/>',
 arts:'<path d="M20 3C10 3 2 10 2 20s8 17 18 17c5 0 5-6 2-8s0-5 4-4c8 2 13-4 11-11C34 7 28 3 20 3z" fill="#efb140"/><circle cx="10" cy="17" r="3.4" fill="#d95f46"/><circle cx="20" cy="10" r="3.4" fill="#267b71"/><circle cx="29" cy="15" r="3.4" fill="#192d28"/>',
 money:'<rect x="2" y="8" width="36" height="25" rx="4" fill="#277d71"/><rect x="5" y="11" width="30" height="19" rx="3" fill="#b7d9d4"/><circle cx="20" cy="20" r="7" fill="#efb140"/><path d="M17 20h6m-3-4v8" stroke="#192d28" stroke-width="2" stroke-linecap="round"/>',
 stay:'<path d="M5 16V4h5v14h25q3 0 3 5v11H3V16z" fill="#192d28"/><rect x="10" y="10" width="10" height="8" rx="2" fill="#efb140"/><path d="M20 17h12q4 0 4 6v6H10V19h10z" fill="#d95f46"/><path d="M5 32h5v6H5zm28 0h5v6h-5z" fill="#192d28"/>',
 generic:'<rect x="5" y="5" width="30" height="30" rx="9" fill="#277d71"/><path d="m12 20 5 5 11-12" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
};
const artFor=(id)=>{
 if(mini[id])return id;
 const groups={
 burger:['sandwich','burger','kebab'],
 coffee:['coffee','roasted-coffee','bubble-tea','breakfast','brunch'],
 pizza:['pizza','pita','pasta','paella','tapas','tacos'],
 dessert:['desserts','ice-cream','bakeries','bread','pastries','chocolate','waffles','sweets','lukumades','crepes','cheesecake'],
 sushi:['japanese','japanese-korean','tempura','thai'],
 steak:['grills','steak','charcuterie'],seafood:['seafood'],
 fashion:['fashion','menswear','womenswear','kidswear','sportswear','suits','jeans','kaftans','lingerie','nightwear','swimwear','accessories','bags','luggage','leather-goods'],
 shoes:['shoes','sneakers','sports-goods'],beauty:['skin-care','fragrance','oud-incense','makeup','natural-beauty','haircare','bodycare','wellness','spa','barber','haircut','beard-care','aesthetic'],
 jewellery:['jewellery','diamond','watches','bracelets','rings','earrings'],home:['furniture','decor','lighting','candles','residences','real-estate','office'],
 technology:['technology','phones','televisions'],health:['health','pharmacy'],cars:['suv','sedans'],arts:['art','museum','theatre','classes','culinary','family','play-area','toys'],
 money:['banks','money-transfer'],stay:['hotel','pool'],dining:['american','tex-mex','turkish','greek','spanish','mediterranean','moroccan','french','portuguese','international','eurasian','sportsbar','vegetarian','italian','middle-eastern','latin-american','belgian','gourmet','moussaka','tagine','couscous','cheese']
 };
 return Object.keys(groups).find(k=>groups[k].includes(id))||'generic';
};
function icon(id,large=false){return large?'<svg viewBox="0 0 96 96" aria-hidden="true">'+largeArt[id]+'</svg>':'<svg viewBox="0 0 40 40" aria-hidden="true">'+mini[artFor(id)]+'</svg>';}
const arrow='<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10h11m-5-5 5 5-5 5"/></svg>';
const rows=venueData.filter(e=>!e.offsite&&!e.former).map((e,i)=>{
 const key=e.localKey||(e.officialId!=null?String(e.officialId):'cote-sud');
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
 const mark=window.MAvenueLogoVariants?.[r.key]?.asset;
 const relevant=[...new Set(r.paths.filter(p=>valid(p)).flatMap(p=>p.slice(1)).filter(Boolean))].map(label).filter(Boolean).slice(0,4);
 const desc=relevant.join(' · ')||label(r.category);
 const body='<div class="mav-card-visual'+(mark?'':' mav-result-no-mark')+'">'+(mark?'<img src="'+esc(mark)+'" alt="" loading="lazy" decoding="async">':'<span class="mav-brand-name-mark">'+esc(r.name)+'</span>')+'</div><div class="mav-result-main">'+(mark?'<strong>'+esc(r.name)+'</strong>':'')+'<span>'+esc(desc)+'</span></div><footer class="mav-card-footer"><span>'+esc(local?t.open:t.official)+'</span>'+arrow+'</footer>';
 return url?'<a class="mav-result" data-result-id="'+esc(r.key)+'" href="'+esc(url)+'"'+(local?'':' target="_blank" rel="noopener noreferrer"')+'>'+body+'</a>':'<div class="mav-result" data-result-id="'+esc(r.key)+'">'+body+'</div>';
}
function render(){
 // Count only actual records: a facet can never lead to a knowingly empty branch.
 // Every matching result remains reachable, with authentic-mark entries leading the preview.
 const results=goal?chosenRows().sort((a,b)=>Number(!!window.MAvenueLogoVariants?.[b.key]?.asset)-Number(!!window.MAvenueLogoVariants?.[a.key]?.asset)):[];
 const groupOpts=goal?options(1):[],leafOpts=goal?options(2):[];
 const count=results.length;
 const size=expanded?count:Math.min(count,6);
 root.dataset.activeGoal=goal||'all';
 root.innerHTML='<header class="mav-finder-header"><div><span class="mv2-kicker">'+esc(t.eyebrow)+'</span><h2>'+esc(t.title)+'</h2><p>'+esc(t.intro)+'</p></div><a href="#mav-brands" class="mav-finder-all">'+esc(t.browse)+' <span>'+venueData.length+'</span></a></header>'+
 '<div class="mav-purpose-heading"><span class="mav-step-index">1</span><h3>'+esc(t.choose)+'</h3></div><div class="mav-purpose" role="group" aria-label="'+esc(t.choose)+'">'+goals.map(id=>{
   const n=rows.filter(r=>r.paths.some(p=>p[0]===id)).length;
   if(!n)return '';
   return '<button type="button" data-goal="'+id+'" class="mav-purpose-button" aria-pressed="'+String(goal===id)+'"><span class="mav-purpose-art">'+icon(id,true)+'</span><span class="mav-purpose-text">'+esc(label(id))+'</span><small>'+n+'</small><span class="mav-purpose-next">'+arrow+'</span></button>';
 }).join('')+'</div>'+
 (goal?'<div class="mav-finder-body"><div class="mav-facet-panel" id="mav-facets">'+facet(1,typeLabel(),groupOpts,group)+(group||showSpecific?facet(2,specificLabel(),leafOpts,leaf):leafOpts.length?'<button type="button" class="mav-detail-toggle" data-specific>'+icon('generic')+'<span>'+esc(specificLabel())+'</span>'+arrow+'</button>':'')+'</div><div class="mav-results-head"><div class="mav-result-count" role="status" aria-live="polite">'+count+' '+esc(t.results)+'</div><div class="mav-result-actions">'+(groupOpts.length||leafOpts.length?'<button type="button" data-refine class="mav-finder-reset" aria-controls="mav-facets">'+esc(refineLabel)+'</button>':'')+'<button type="button" data-reset class="mav-finder-reset">'+esc(t.reset)+'</button></div></div><div class="mav-results">'+(count?results.slice(0,size).map(result).join(''):'<p>'+esc(t.empty)+'</p>')+'</div>'+(count>6?'<button type="button" class="mav-result-more" data-expand>'+esc(expanded?t.back:t.show)+(expanded?'':' ('+count+')')+'</button>':'')+'<p class="mav-finder-note">'+esc(t.noStock)+'</p></div>':'');
}
// The finder replaces its own markup on every selection. Do not rely on the
// browser's restored focus or scroll anchor, which may keep the visitor on the
// old illustration or move to the directory below a substantially taller panel.
let revealFrame=0;
function reveal(selector,focusSelector=selector){
 cancelAnimationFrame(revealFrame);
 revealFrame=requestAnimationFrame(()=>{
  const target=root.querySelector(selector);
  if(!target)return;
  const focus=root.querySelector(focusSelector)||target;
  if(!focus.matches('button,a[href],input,select,textarea,[tabindex]'))focus.setAttribute('tabindex','-1');
  try{focus.focus({preventScroll:true});}catch(_){try{focus.focus();}catch(__){}}
  // A deliberate, local reveal also overrides browser scroll anchoring, without
  // changing the hash, following a link, or scrolling to the separate directory.
  target.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'});
 });
}
root.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b||!root.contains(b))return;
 const d=b.dataset;
 let target='.mav-results-head',focus='.mav-result-count';
 if(d.goal){goal=d.goal;group=null;leaf=null;expanded=false;showSpecific=false;}
 else if(d.step){
  const v=d.value||null;
  if(d.step==='1'){group=v;showSpecific=true;}else leaf=v;
  expanded=false;
  // If a selection could possibly leave the directory empty due to a future data change,
  // clear the other selection and retain the one the visitor actually clicked.
  if(!chosenRows().length){if(d.step==='1')leaf=null;else group=null;}
 }else if(d.specific!==undefined){showSpecific=true;target='.mav-stage-two';focus='[data-step="2"]';}
 else if(d.reset!==undefined){goal=group=leaf=null;expanded=false;showSpecific=false;target='.mav-purpose-heading';focus='[data-goal]';}
 else if(d.refine!==undefined){reveal('.mav-facet-panel','.mav-choice[aria-pressed="true"],.mav-detail-toggle');return;}
 else if(d.expand!==undefined){expanded=!expanded;if(expanded){target=focus='.mav-results > .mav-result:nth-child(7)';}}
 else return;
 render();reveal(target,focus);
});
render();
})();
