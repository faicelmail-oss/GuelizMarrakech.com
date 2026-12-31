(() => {
'use strict';
const root=document.querySelector('[data-m-avenue-experience]');if(!root||!window.MAvenueData)return;
const lang=(document.documentElement.lang||'fr').slice(0,2);
const strings={
en:{title:'Discover M Avenue',sub:'A 500-metre pedestrian promenade linking the Ménara area and Boulevard Mohammed VI.',explore:'Walk the avenue',aerial:'Aerial view',photos:'Real photographs',search:'Find a restaurant, shop or place',all:'All brands',shopping:'Shopping',dining:'Dining',culture:'Culture & leisure',stay:'Hotels & workspaces',services:'Services',menara:'Ménara entrance',square:'M Square',mohammed:'Mohammed VI',forward:'Walk forward',back:'Walk back',rotate:'Drag to look around',day:'Day',night:'Evening',fullscreen:'Full screen',map:'Official plan',concept:'Illustrative 3D reconstruction based on the published plan; not a surveyed digital twin. Storefront locations are approximate.',brands:'Find your next stop',choose:'Select a place to explore',unmapped:'Location not listed on the published plan',profile:'Explore on Guéliz',official:'Official listing',view:'Locate in 3D',practical:'Plan your visit',more:'Show more',less:'Previous',result:'places',no:'No matching places',photo:'M Square • June 2022',photo2:'M Avenue • May 2026',copyright:'Photographs',reset:'Start over',landmark:'Landmarks',walk:'Walk',fallback:'3D is unavailable on this device. Explore the real photographs, official plan and brand directory instead.',turn:'Turn around',position:'Avenue position',close:'Close',nearby:'Nearby storefronts',category:'Category',next:'Next',source:'Map and venue information',home:'M Avenue',open:'Opening and access'},
fr:{title:'Découvrir M Avenue',sub:'Une promenade piétonne de 500 mètres entre la Ménara et le boulevard Mohammed VI.',explore:'Parcourir l’avenue',aerial:'Vue aérienne',photos:'Photographies réelles',search:'Rechercher un restaurant, une boutique…',all:'Toutes les enseignes',shopping:'Shopping',dining:'Restaurants & cafés',culture:'Culture et loisirs',stay:'Hôtels et bureaux',services:'Services',menara:'Accès Ménara',square:'M Square',mohammed:'Mohammed VI',forward:'Avancer',back:'Reculer',rotate:'Glissez pour regarder autour',day:'Jour',night:'Soir',fullscreen:'Plein écran',map:'Plan officiel',concept:'Reconstitution 3D illustrative d’après le plan publié, sans relevé architectural. Les positions des boutiques sont approximatives.',brands:'Trouvez votre prochaine adresse',choose:'Sélectionnez un établissement',unmapped:'Emplacement non indiqué sur le plan publié',profile:'Découvrir sur Guéliz',official:'Fiche officielle',view:'Localiser en 3D',practical:'Préparer votre visite',more:'Afficher la suite',less:'Précédent',result:'adresses',no:'Aucun établissement trouvé',photo:'M Square • juin 2022',photo2:'M Avenue • mai 2026',copyright:'Photographies',reset:'Revenir au début',landmark:'Repères',walk:'Promenade',fallback:'La 3D n’est pas disponible sur cet appareil. Retrouvez les photographies réelles, le plan officiel et les enseignes.',turn:'Faire demi-tour',position:'Position sur l’avenue',close:'Fermer',nearby:'Enseignes à proximité',category:'Catégorie',next:'Suivant',source:'Plan et informations',home:'M Avenue',open:'Horaires et accès'},
es:{title:'Descubre M Avenue',sub:'Un paseo peatonal de 500 metros entre la Menara y el bulevar Mohammed VI.',explore:'Recorrer la avenida',aerial:'Vista aérea',photos:'Fotografías reales',search:'Busca un restaurante, tienda o lugar',all:'Todas las marcas',shopping:'Compras',dining:'Restaurantes y cafés',culture:'Cultura y ocio',stay:'Hoteles y oficinas',services:'Servicios',menara:'Acceso Ménara',square:'M Square',mohammed:'Mohammed VI',forward:'Avanzar',back:'Retroceder',rotate:'Arrastra para mirar alrededor',day:'Día',night:'Noche',fullscreen:'Pantalla completa',map:'Plano oficial',concept:'Reconstrucción 3D ilustrativa basada en el plano publicado, no en un levantamiento arquitectónico. Ubicaciones aproximadas.',brands:'Encuentra tu próxima parada',choose:'Selecciona un establecimiento',unmapped:'Ubicación no indicada en el plano publicado',profile:'Descubre en Guéliz',official:'Ficha oficial',view:'Localizar en 3D',practical:'Planifica tu visita',more:'Mostrar más',less:'Anterior',result:'lugares',no:'No hay resultados',photo:'M Square • junio 2022',photo2:'M Avenue • mayo 2026',copyright:'Fotografías',reset:'Volver al inicio',landmark:'Puntos de referencia',walk:'Paseo',fallback:'La vista 3D no está disponible en este dispositivo. Consulta las fotografías reales, el plano oficial y las marcas.',turn:'Dar media vuelta',position:'Posición en la avenida',close:'Cerrar',nearby:'Tiendas cercanas',category:'Categoría',next:'Siguiente',source:'Plano e información',home:'M Avenue',open:'Horarios y acceso'},
ar:{title:'اكتشف إم أفنيو',sub:'ممشى للمشاة بطول 500 متر بين المنارة وشارع محمد السادس في مراكش.',explore:'تجوّل في الممشى',aerial:'منظر جوي',photos:'صور حقيقية',search:'ابحث عن مطعم أو متجر أو مكان',all:'جميع العلامات',shopping:'التسوق',dining:'المطاعم والمقاهي',culture:'الثقافة والترفيه',stay:'الفنادق والمكاتب',services:'الخدمات',menara:'مدخل المنارة',square:'إم سكوير',mohammed:'محمد السادس',forward:'تقدّم',back:'ارجع',rotate:'اسحب لتغيير اتجاه النظر',day:'نهار',night:'مساء',fullscreen:'ملء الشاشة',map:'المخطط الرسمي',concept:'تصور توضيحي ثلاثي الأبعاد استناداً إلى المخطط المنشور وليس مسحاً معمارياً. مواقع المحلات تقريبية.',brands:'اختر وجهتك التالية',choose:'اختر مؤسسة',unmapped:'الموقع غير محدد على المخطط المنشور',profile:'اكتشف على جليز',official:'الصفحة الرسمية',view:'تحديد الموقع ثلاثي الأبعاد',practical:'خطط لزيارتك',more:'عرض المزيد',less:'السابق',result:'أماكن',no:'لا توجد نتائج',photo:'إم سكوير • يونيو 2022',photo2:'إم أفنيو • مايو 2026',copyright:'الصور',reset:'العودة إلى البداية',landmark:'معالم',walk:'جولة',fallback:'العرض ثلاثي الأبعاد غير متاح على هذا الجهاز. استكشف الصور الحقيقية والمخطط الرسمي والعلامات.',turn:'استدر',position:'الموقع على الممشى',close:'إغلاق',nearby:'متاجر قريبة',category:'الفئة',next:'التالي',source:'المخطط والمعلومات',home:'إم أفنيو',open:'المواعيد والوصول'}
};const t=strings[lang]||strings.fr;
const allLabels={
 fashion:['Fashion & clothing','Mode et vêtements','الأزياء والملابس','Moda y ropa'],
 shoes:['Shoes & leather goods','Chaussures et maroquinerie','الأحذية والمنتجات الجلدية','Calzado y marroquinería'],
 sport:['Sportswear','Vêtements de sport','الملابس الرياضية','Ropa deportiva'],
 children:['Kids & toys','Enfants et jouets','الأطفال والألعاب','Niños y juguetes'],
 beauty:['Beauty & fragrance','Beauté et parfums','الجمال والعطور','Belleza y perfumes'],
 jewelry:['Jewellery & accessories','Bijoux et accessoires','المجوهرات والإكسسوارات','Joyería y accesorios'],
 home:['Home & design','Maison et décoration','المنزل والديكور','Hogar y decoración'],
 technology:['Electronics','Électronique','الإلكترونيات','Electrónica'],
 coffee:['Coffee & cafés','Cafés','القهوة والمقاهي','Café y cafeterías'],
 bakery:['Bakeries & brunch','Boulangeries et brunch','المخابز والفطور','Panaderías y brunch'],
 desserts:['Desserts & chocolate','Desserts et chocolat','الحلويات والشوكولاتة','Postres y chocolate'],
 restaurants:['Restaurants','Restaurants','المطاعم','Restaurantes'],
 food:['Gourmet & food shops','Épiceries et gourmandises','متاجر الأغذية والحلويات','Tiendas gourmet y alimentación'],
 health:['Health & pharmacy','Santé et pharmacie','الصحة والصيدلية','Salud y farmacia'],
 wellness:['Salon & wellness','Coiffure et bien-être','التجميل والعافية','Salón y bienestar'],
 finance:['Banking & money services','Banques et services financiers','البنوك والخدمات المالية','Bancos y servicios financieros'],
 property:['Real estate & residence','Immobilier et résidences','العقارات والإقامات','Inmobiliaria y residencias'],
 hospitality:['Hotels','Hôtels','الفنادق','Hoteles'],
 business:['Business & offices','Affaires et bureaux','الأعمال والمكاتب','Negocios y oficinas'],
 arts:['Art & culture','Art et culture','الفن والثقافة','Arte y cultura'],
 education:['Education & training','Éducation et formation','التعليم والتكوين','Educación y formación'],
 entertainment:['Leisure & gaming','Loisirs et jeux','الترفيه والألعاب','Ocio y juegos'],
 services:['Visitor & local services','Accueil et services','الاستقبال والخدمات','Atención y servicios'],
 other:['Other shops & services','Autres commerces et services','متاجر وخدمات أخرى','Otros comercios y servicios']
};
const localeIndex={en:0,fr:1,ar:2,es:3}[lang]??0;
const intentIds={
 fashion:[15510,15573,15542,12400,15612,15600,15607,15568,15590,15617,13858,15595,13454,13870,13346,13767,13446,15622,13847,15627],
 shoes:[12404,15633,13864,13852,15578,13460],
 sport:[11849,13454,15584],
 children:[13682,13677,13644,15573],
 beauty:[15491,13760,15485,13754,13749,13839],
 jewelry:[15638,15504,15523,13773,15497],
 home:[15530,15807,15536,13658,13644],
 technology:[13257,15643,13256],
 coffee:[13100,15279,13130,9146,11419,15273,15249],
 bakery:[13100,11419],
 desserts:[13100,13125,13251,12967,15284],
 restaurants:[9719,13100,13118,9146,15255,15238,9648,13111,13135,15243,13142,13107,15260,11040],
 food:[13251,15337,13235,13228],
 health:[13189,15307],
 wellness:[13196,15323],
 finance:[13212,13206],
 property:[15314,13399,13434],
 hospitality:[13386],
 business:[13390,11436],
 arts:[10858,10310,11404],
 education:[],
 entertainment:[9893,13677],
 services:[13220,13241,14523,13246]
};
const data=window.MAvenueData.map((e,i)=>{const intent=Object.keys(intentIds).filter(k=>intentIds[k].includes(e.officialId));if(!e.officialId&&!e.former&&e.category==='dining')intent.push('restaurants');return {...e,viewId:e.officialId??-(i+1),intent:intent.length?intent:['other']};});
const filterCopy={en:['All specialties','Filter by specialty','On the official plan','Clear','Search by brand or what you need'],fr:['Toutes les spécialités','Filtrer par spécialité','Sur le plan officiel','Effacer','Rechercher une marque ou un besoin'],ar:['جميع التخصصات','تصفية حسب التخصص','على المخطط الرسمي','مسح','ابحث عن علامة أو خدمة'],es:['Todas las especialidades','Filtrar por especialidad','En el plano oficial','Borrar','Busca una marca o lo que necesitas']}[lang]??['All specialties','Filter by specialty','On the official plan','Clear','Search by brand or what you need'];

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
  <div class="mv2-cover-copy"><span>AVENUE DE LA MÉNARA · MARRAKECH</span><h2>${esc(t.title)}</h2><p>${esc(t.sub)}</p><a class="mv2-cover-action" href="#mav-finder">${esc(({fr:"Préparer votre visite",en:"Plan your visit",ar:"خطط لزيارتك",es:"Planifica tu visita"})[lang]||"Plan your visit")} <span aria-hidden="true">↓</span></a></div>
  <a class="mv2-credit" href="https://commons.wikimedia.org/wiki/File:M_Avenue_Marrakech.jpg" target="_blank" rel="noopener">YasmeenEly · CC BY-SA 4.0 · 2022</a>
</header>
<section id="mav-finder" class="mav-finder" aria-label="M Avenue"></section>
<section class="mv2-brands" id="mav-brands"><div class="mv2-brands-head"><div><span class="mv2-kicker">M AVENUE</span><h2>${esc(t.brands)}</h2></div><div class="mv2-search"><span aria-hidden="true">⌕</span><input type="search" placeholder="${esc(filterCopy[4])}" aria-label="${esc(filterCopy[4])}"></div></div>
<div class="mv2-filters" role="group" aria-label="${esc(t.category)}">${cat.map(k=>button(t[k], 'data-category="'+k+'" aria-pressed="'+(k==='all')+'"')).join('')}</div>
<div class="mv2-refine"><label><span>${esc(filterCopy[1])}</span><select class="mv2-specialty" aria-label="${esc(filterCopy[1])}"></select></label><label class="mv2-mapped-label"><input type="checkbox" class="mv2-mapped"> ${esc(filterCopy[2])}</label>${button(filterCopy[3],'data-clear')}</div><div class="mv2-brands-count" aria-live="polite"></div><div class="mv2-brand-grid"></div><div class="mv2-pages">${button(t.less,'data-prev')}${button(t.more,'data-more')}</div><div class="mv2-selection" aria-live="polite"><div class="mv2-selected-logo"></div><div><span class="mv2-selected-kind"></span><h3>${esc(t.choose)}</h3><div class="mv2-selected-info"></div></div><div class="mv2-selected-actions"></div></div></section>`;
root.prepend(wrap);root.classList.remove('mav-static');root.classList.add('mv2-ready');
const $=s=>wrap.querySelector(s), $$=s=>Array.from(wrap.querySelectorAll(s));
let selected=null,category='all',page=0,query='',specialty='all',mappedOnly=false;
const logo=(e)=>{let path=window.MAvenueLogoVariants?.[e.officialId]?.asset;if(!path)return '';return '<img loading="lazy" decoding="async" src="'+esc(path)+'" alt="">';};
const normalize=v=>String(v||'').normalize('NFD').replace(/\p{M}/gu,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim().toLowerCase();
function matches(x){const tokens=normalize(query).split(/\s+/).filter(Boolean),verified=window.MAvenueIntentData?.records?.[x.localKey||(x.officialId==null?'cote-sud':String(x.officialId))],terms=(verified?.paths||[]).flatMap(path=>path.flatMap(k=>Object.values(window.MAvenueIntentData?.labels?.[k]||{}))).join(' '),hay=normalize(x.name+' '+Object.values(strings).map(l=>l[x.category]).join(' ')+' '+x.intent.flatMap(k=>allLabels[k]||[]).join(' ')+' '+terms);return (category==='all'||(!x.former&&x.category===category))&&(specialty==='all'||x.intent.includes(specialty))&&(!mappedOnly||!!(x.side&&Number.isFinite(x.planY)))&&(tokens.every(v=>hay.includes(v))||!!query&&normalize(x.name).replace(/\s/g,'').includes(normalize(query).replace(/\s/g,'')));}
function refreshSpecialties(){let keys=Object.keys(allLabels).filter(k=>data.some(x=>(category==='all'||(!x.former&&x.category===category))&&x.intent.includes(k)));if(specialty!=='all'&&!keys.includes(specialty))specialty='all';$('.mv2-specialty').innerHTML='<option value="all">'+esc(filterCopy[0])+'</option>'+keys.map(k=>'<option value="'+k+'">'+esc(allLabels[k][localeIndex])+'</option>').join('');$('.mv2-specialty').value=specialty;}

const offsiteLabel={fr:'Médina · hors M Avenue',en:'Medina · outside M Avenue',ar:'المدينة العتيقة · خارج إم أفنيو',es:'Medina · fuera de M Avenue'}[lang];
const formerLabel={fr:'Ancienne adresse',en:'Former venue',ar:'عنوان سابق',es:'Antiguo establecimiento'}[lang];
const currentLabel={fr:'Voir Nāma Rooftop',en:'View Nāma Rooftop',ar:'عرض ناما روفتوب',es:'Ver Nāma Rooftop'}[lang];
function renderBrands(){
 let list=data.filter(matches);
 let total=list.length,size=matchMedia('(max-width:720px)').matches?10:20;page=Math.max(0,Math.min(page,Math.max(0,Math.ceil(total/size)-1)));
 $('.mv2-brands-count').textContent=total+' '+t.result+(total>size?' · '+(page+1)+' / '+Math.ceil(total/size):'');
 $('.mv2-brand-grid').innerHTML=list.slice(page*size,(page+1)*size).map(e=>'<button class="mv2-brand '+(logo(e)?'has-mark':'text-only')+'" type="button" data-brand="'+e.viewId+'" aria-pressed="'+(selected===e.viewId)+'"><span class="mv2-brand-logo">'+logo(e)+'</span><span class="mv2-brand-name">'+esc(e.name)+'</span><small>'+esc(e.offsite?offsiteLabel:e.former?formerLabel:(e.intent[0]==='other'?t[e.category]:(allLabels[e.intent[0]]?.[localeIndex]||t[e.category])))+'</small></button>').join('') || '<p>'+esc(t.no)+'</p>';
 $('[data-prev]').disabled=page===0;$('[data-more]').disabled=(page+1)*size>=total;
}
function choose(id,focus=false,scroll=false){
 const e=data.find(x=>x.viewId===id);if(!e)return;selected=id;
 $('.mv2-selected-logo').innerHTML=logo(e);
 $('.mv2-selected-kind').textContent=e.offsite?offsiteLabel:e.former?formerLabel:(e.intent[0]==='other'?t[e.category]:e.intent.map(k=>allLabels[k]?.[localeIndex]).filter(Boolean).join(' · '));
 $('.mv2-selection h3').textContent=e.name;
 const mapped=!!(e.side&&Number.isFinite(e.planY));
 $('.mv2-selected-info').textContent=e.offsite?offsiteLabel:e.former?formerLabel:(mapped?'':t.unmapped);
 const local=e.local?.[lang];const detailSource=e.offsite?e.source:window.MAvenueIntentData?.records?.[e.localKey||(e.officialId==null?'cote-sud':String(e.officialId))]?.detailSource||e.source;
 $('.mv2-selected-actions').innerHTML=e.former?((local?'<a href="'+esc(local)+'">'+esc(t.profile)+' ↗</a>':'')+'<a href="'+esc(e.replacement[lang])+'">'+esc(currentLabel)+' ↗</a>'):(local?'<a href="'+esc(local)+'">'+esc(t.profile)+' ↗</a>':'')+'<a href="'+esc(detailSource)+'" target="_blank" rel="noopener noreferrer">'+esc(t.official)+' ↗</a>'+(mapped?'<a href="https://m-avenue.ma/plan/" target="_blank" rel="noopener noreferrer">'+esc(t.map)+' ↗</a>':'');
 if(scroll){$('.mv2-selection').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'center'});}
 renderBrands();
}
wrap.addEventListener('click',e=>{
 let b=e.target.closest('button');if(!b)return;let d=b.dataset;
 if(d.category){category=d.category;specialty='all';page=0;$$('[data-category]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));refreshSpecialties();renderBrands();}
 if(d.clear!==undefined){category='all';specialty='all';mappedOnly=false;query='';page=0;$('.mv2-search input').value='';$('.mv2-mapped').checked=false;$$('[data-category]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.category==='all')));refreshSpecialties();renderBrands();}
 if(d.more!==undefined){page++;renderBrands();}
 if(d.prev!==undefined){page--;renderBrands();}
 if(d.brand)choose(Number(d.brand),false,true);
});
$('.mv2-search input').addEventListener('input',e=>{query=e.target.value.trim();page=0;renderBrands();});
$('.mv2-specialty').addEventListener('change',e=>{specialty=e.target.value;page=0;renderBrands();});$('.mv2-mapped').addEventListener('change',e=>{mappedOnly=e.target.checked;page=0;renderBrands();});
matchMedia('(max-width:720px)').addEventListener('change',()=>{page=0;renderBrands();});refreshSpecialties();renderBrands();
})();
