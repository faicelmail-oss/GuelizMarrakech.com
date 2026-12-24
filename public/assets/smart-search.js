/* Local intent matching, typo tolerance, explicit evidence and optional device-only origin. */
(function(){
'use strict';
const normalize=s=>String(s||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/\u0643\u064a\u0644\u064a\u0632|\u062c\u064a\u0644\u064a\u0632|\u0643\u0644\u064a\u0632/g,'جليز').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const tokens=s=>normalize(s).split(/\s+/).filter(Boolean);
const vocab={
 category:{restaurant:'restaurant|restaurants|resto|restaurante|restaurantes|مطعم|مطاعم|اكل|ماكله|eat|dining',cafe:'cafe|cafes|cafeteria|coffee|coffee shop|bakery|boulangerie|patisserie|pasteleria|مقهى|مقاهي|قهوه|حلويات|مخبزه',hotel:'hotel|hotels|hostel|hoteles|hebergement|accommodation|فندق|فنادق|اقامه',night:'bar|bars|nightlife|discotheque|cocktail|nightclub|ocio nocturno|سهر|ملهى|حانه',culture:'gallery|galleries|galerie|galerias|museum|musee|museo|cinema|theatre|art|معرض|رواق|متحف|سينما|مسرح',shop:'shop|shopping|magasin|boutique|tienda|compras|store|محل|متجر|تسوق',health:'pharmacy|pharmacie|farmacia|clinic|clinique|doctor|medecin|dentiste|dentist|صيدليه|طبيب|عياده',wellness:'spa|hammam|massage|salon|beauty|gimnasio|fitness|gym|coiffeur|hammam|حمام|مساج|حلاق|رياضه',cowork:'coworking|cowork|workspace|bureau partage|espacio de trabajo|عمل مشترك',property:'real estate|immobilier|inmobiliaria|agence immobiliere|عقار|عقارات|وكاله عقاريه',services:'service|services|professional|professionnel|servicios|خدمات|مهني',walk:'garden|park|jardin|parque|حديقه|منتزه'},
 cuisine:{moroccan:'moroccan|marocain|marocaine|marroqui|مغربي|مغربيه',french:'french|francais|francaise|frances|فرنسي|فرنسيه',italian:'italian|italien|italienne|italiano|italiana|ايطالي|ايطاليه',fusion:'fusion|international|internacional|عالمي',mediterranean:'mediterranean|mediterraneen|mediterraneenne|mediterraneo|متوسطي',japanese:'japanese|japonais|japonaise|japones|ياباني|يابانيه|sushi',turkish:'turkish|turc|turque|turco|تركي|تركيه',vietnamese:'vietnamese|vietnamien|vietnamienne|vietnamita|فيتنامي',australian:'australian|australien|australienne|australiano|استرالي'},
 feature:{terrace:'terrace|terrasse|terraza|تراس|شرفه',vegetarian:'vegetarian|vegetarien|vegetarienne|vegetariano|vegetariana|نباتي|نباتيه',family:'family|families|children|kids|enfants|famille|familia|ninos|اطفال|عائله|عائلات',reservation:'reservation|reservations|booking|reservar|حجز',lunch:'lunch|dejeuner|almuerzo|غداء|الغداء',dinner:'dinner|diner|cena|عشاء|العشاء',breakfast:'breakfast|petit dejeuner|desayuno|فطور|الفطور',pool:'pool|swimming pool|piscine|piscina|مسبح',wifi:'wifi|wi fi|internet|واي فاي',parking:'parking|car park|aparcamiento|موقف سيارات',meeting_room:'meeting room|meeting rooms|salle de reunion|sala de reuniones|قاعه اجتماعات',accessible_room:'accessible room|wheelchair accessible room|chambre adaptee|habitacion adaptada|غرفه مهيأه',airport_transfer:'airport transfer|airport shuttle|navette aeroport|traslado aeropuerto|نقل المطار',bespoke:'made to measure|bespoke|sur mesure|a medida|حسب القياس',alterations:'alterations|retouches|arreglos|تعديلات الملابس',rental:'clothing rental|location de vetements|alquiler de ropa|كراء الملابس',uniforms:'uniforms|uniformes|ملابس موحده'}
};
const stop=new Set(tokens('a an the i me my want need looking look find where is are can you for with in on at to of and or some place places please good best around near nearby close from us it would like at least what do there restaurant in gueliz marrakech guéliz marrakesh je veux cherche trouver ou un une des du de le la les l d et avec sans dans sur pour au aux près proche moi mon ma endroit qui quelle quel en a el la los las un una unos unas quiero buscar donde con cerca de mi para por y o lugar lugares en favor que es مكان اريد بغيت ابحث على عن في من الى مع بالقرب قريب لي انا واش فين شي ديال مراكش جليز'));
/* The word restaurant is a category and is consumed before stopword filtering. */
function dist(a,b){const x=[...a],y=[...b];let prev=Array.from({length:y.length+1},(_,i)=>i),prevprev=null;for(let i=1;i<=x.length;i++){let cur=[i];for(let j=1;j<=y.length;j++){cur[j]=Math.min(cur[j-1]+1,prev[j]+1,prev[j-1]+(x[i-1]===y[j-1]?0:1));if(i>1&&j>1&&x[i-1]===y[j-2]&&x[i-2]===y[j-1])cur[j]=Math.min(cur[j],prevprev[j-2]+1)}prevprev=prev;prev=cur}return prev[y.length]}
function fuzzy(a,b){if(a===b)return true;if(Math.min(a.length,b.length)<4)return false;return dist(a,b)<= (Math.max(a.length,b.length)>=8?2:1)}
vocab.kind={pharmacy:'pharmacy|pharmacie|farmacia|صيدليه',dentist:'dentist|dentiste|dentista|طبيب اسنان',clinic:'clinic|clinique|clinica|عياده',optician:'optician|opticien|optica|نظارات|بصريات',medicallab:'medical laboratory|laboratoire analyse|laboratorio medico|مختبر تحاليل',bookshop:'bookshop|bookstore|librairie|libreria|مكتبه',tailor:'tailor|tailleur|sastre|خياط',printshop:'print shop|printer|imprimerie|imprenta|مطبعه',bank:'bank|banque|banco|بنك',bakery:'bakery|boulangerie|panaderia|مخبزه',bakerycafe:'patisserie|pastry shop|pasteleria|حلويات',museum:'museum|musee|museo|متحف',gallery:'gallery|galerie|galeria|رواق|معرض',cinema:'cinema|سينما',theatre:'theatre|teatro|مسرح',gym:'gym|fitness|gimnasio|salle de sport|رياضه',spa:'spa|hammam|حمام',salon:'salon|coiffeur|hairdresser|peluqueria|حلاق',garden:'garden|jardin|حديقه',park:'park|parque|منتزه',furniture:'furniture|meubles|muebles|اثاث',shoestore:'shoe shop|chaussures|zapateria|احذيه',mall:'shopping mall|centre commercial|centro comercial|مركز تجاري',supermarket:'supermarket|supermarche|supermercado|سوبر ماركت',cowork:'coworking|cowork|عمل مشترك'};
const terms=Object.entries(vocab).flatMap(([kind,obj])=>Object.entries(obj).flatMap(([code,s])=>s.split('|').map(v=>({kind,code,parts:tokens(v)})))).sort((a,b)=>b.parts.length-a.parts.length||(a.kind==='kind'?-1:b.kind==='kind'?1:0));
function parse(q){
 let arr=tokens(normalize(q).replace(/\bnear my (?:riad|hotel)\b|\bpres de mon (?:riad|hotel)\b/g,'nearby')), used=new Set, groups={category:[],kind:[],cuisine:[],feature:[],excluded:[]}, near=/(\bnear me\b|\bnearby\b|\bnear my (?:riad|hotel)\b|\bpres de moi\b|\bproche de moi\b|\bpres de mon (?:riad|hotel)\b|\bcerca de mi\b|بالقرب مني|قريب مني)/u.test(normalize(q)), star=null,live=/\b(open now|ouvert maintenant|abierto ahora)\b|مفتوح الان/u.test(normalize(q));
 const n=normalize(q).match(/\b([1-5])\s*(?:stars?|etoiles?|estrellas?)\b|([1-5])\s*نجوم/u);if(n)star=Number(n[1]||n[2]);
 const neg=new Set(['not','without','sans','sin','لا','بدون']);
 for(let i=0;i<arr.length;i++){
  if(used.has(i))continue;
  const options=terms.filter(t=>t.parts.every((p,k)=>!used.has(i+k)&&arr[i+k]===p));
  const f=options[0]||terms.find(t=>t.parts.length===1&&fuzzy(arr[i],t.parts[0]));
  if(!f)continue;
  const excluded=neg.has(arr[i-1])||(arr[i-1]==='no');
  (excluded?groups.excluded:groups[f.kind]).push(f.code);
  for(let k=0;k<f.parts.length;k++)used.add(i+k);if(excluded)used.add(i-1)
 }
 let rest=arr.filter((w,i)=>!used.has(i)&&!stop.has(w)&&!['no','not','without','sin','بدون','لا','open','now','ouvert','maintenant','abierto','ahora','مفتوح','الان','star','stars','etoile','etoiles','estrellas','نجوم'].includes(w)&&!(star&&String(star)===w));
 return {...groups,terms:[...new Set(rest)],near,star,live}
}
function km(a,b){const rad=x=>x*Math.PI/180;const dlat=rad(a[0]-b[0]),dlon=rad(a[1]-b[1]);const h=Math.sin(dlat/2)**2+Math.cos(rad(a[0]))*Math.cos(rad(b[0]))*Math.sin(dlon/2)**2;return 6371*2*Math.asin(Math.min(1,Math.sqrt(h)))}
function search(index,q,origin){
 const p=parse(q), clean=normalize(q), rows=index.rows;
 const exactName=rows.filter(r=>normalize(r.name)===clean||normalize(r.slug)===clean);
 if(exactName.length){return {p,exact:exactName.map(r=>({...r,score:100,matches:[],missing:[],distance:origin&&r.coord?km(origin,r.coord):null})),other:[]}}
 const score=rows.map(r=>{
  const name=tokens(r.name), hay=tokens([r.name,r.address,r.labels.join(' '),r.text.flat().join(' ')].join(' '));
  let required=0, matched=0, points=0, matches=[],missing=[];
  function group(kind,codes,values){codes=[...new Set(codes)];if(!codes.length)return;required++;const found=codes.filter(x=>values.includes(x));if(found.length){matched++;points+=8;matches.push(...found)}else missing.push(...codes)}
  group('category',p.category,[r.category]);const types=[r.type];if(r.type==='bakerycafe')types.push('bakery');if(r.type==='bakery')types.push('bakerycafe');if(['gymspa','wellnesscowork'].includes(r.type))types.push('gym');if(['gymspa','salonspa','hotelspa'].includes(r.type))types.push('spa');if(r.type==='salonspa')types.push('salon');group('kind',p.kind,types);group('cuisine',p.cuisine,r.cuisines);
  for(const x of new Set(p.feature)){required++;if(r.features.includes(x)){matched++;points+=6;matches.push(x)}else missing.push(x)}
  if(p.star){required++;if(r.stars===p.star){matched++;points+=5;matches.push(p.star+'star')}else missing.push(p.star+'star')}
  for(const x of p.terms){required++;if(name.some(y=>fuzzy(x,y))){matched++;points+=10;matches.push(x)}else if(hay.some(y=>fuzzy(x,y))){matched++;points+=3;matches.push(x)}else missing.push(x)}
  if(p.excluded.length){required++;missing.push(...p.excluded.map(x=>'not:'+x))} // Absence not inferred from missing data.
  if(p.live){required++;missing.push('live')}
  if(p.near){required++;if(origin&&r.coord){matched++;points+=1}else missing.push('origin')}
  if(!required&&clean){if(p.near&&origin&&r.coord){required=1;matched=1;points=1}else if(p.near&&!origin){required=1;missing.push('origin')}else return null}
  return {...r,score:points,required,matched,matches,missing,distance:origin&&r.coord?km(origin,r.coord):null}
 }).filter(Boolean).filter(r=>r.score>0);
 const compare=(a,b)=>{if(origin&&a.distance!=null&&b.distance!=null&&a.distance!==b.distance)return a.distance-b.distance;if(origin&&a.distance!=null&&b.distance==null)return -1;if(origin&&a.distance==null&&b.distance!=null)return 1;return b.score-a.score||a.name.localeCompare(b.name)};
 return {p,exact:score.filter(r=>r.required===r.matched).sort(compare),other:score.filter(r=>r.required!==r.matched).sort((a,b)=>b.matched-a.matched||b.score-a.score||compare(a,b)).slice(0,8)}
}
if(typeof module!=='undefined'&&module.exports){module.exports={normalize,parse,search,km};return}
const init=async()=>{
 const form=document.querySelector('#smart-form');if(!form)return;const u=JSON.parse(document.querySelector('#smart-ui').textContent),lang=document.documentElement.lang,j=['fr','en','ar','es'].indexOf(lang);
 const $=s=>document.querySelector(s),query=$('#smart-query'),result=$('#smart-results'),status=$('#smart-status'),near=$('#smart-near'),start=$('#smart-start'),locStatus=$('#smart-location-status'),clear=$('#smart-clear'),origins=$('#smart-origins');
 let index,point=null,originLabel='',points=[],last='',ignoreTypedOrigin='',autoOrigin=false;
 function el(tag,text,cls){let n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n}
 function a(text,link){const n=el('a',text);n.href=link;return n}
 function label(code){return index.categories[code]?.[j]||index.cuisines[code]?.[j]||index.features[code]?.[j]||index.kindLabels?.[code]?.[j]||code}
 function row(v,partial){const out=el('article','','smart-row'),main=el('div'),action=el('div','','smart-actions');
  main.append(el('p',v.labels[j]||v.labels[0],'smart-type'));let h=el('h3');h.append(a(v.name,v.urls[j]||v.urls[0]));main.append(h,el('p',v.summary[j]||v.summary[0]),el('p',v.address,'smart-note'));
  if(v.matches.length)main.append(el('p',u[16]+': '+v.matches.map(label).join(' · '),'smart-note'));if(partial&&v.missing.length){const unavailable={fr:'Non confirmé',en:'Not confirmed',ar:'غير مؤكد',es:'No confirmado'}[lang];const names=v.missing.map(c=>c==='origin'?u[4]:c==='live'?u[22]:c.startsWith('not:')?c.slice(4):c).map(label);main.append(el('p',unavailable+': '+names.join(' · '),'smart-note'))}
  if(v.distance!=null)main.append(el('p',u[10]+' '+originLabel+': '+new Intl.NumberFormat(lang,{maximumFractionDigits:2}).format(v.distance)+' km','smart-note'));
  action.append(a(u[13],v.urls[j]),a(u[14],v.directions));out.append(main,action);return out
 }
 function run(q){last=q;result.replaceChildren();if(!index){status.textContent=u[18];return}if(!q.trim()){status.textContent=u[18];return}let phrase=q;const nearMatch=normalize(q).match(/^(.*?)\b(?:near|close to|pres de|proche de|cerca de|junto a)\s+(.+)$/u)||normalize(q).match(/^(.*?)(?:بالقرب من|قريب من)\s+(.+)$/u);if(autoOrigin){point=null;originLabel='';start.value='';locStatus.textContent='';clear.hidden=true;autoOrigin=false}if(nearMatch&&ignoreTypedOrigin!==q){const target=nearMatch[2], candidates=points.filter(p=>normalize(p.n)===target||(p.a||[]).some(a=>normalize(a)===target));if(candidates.length===1){const p=candidates[0];point=p.c;originLabel=p.n;locStatus.textContent=p.n;start.value=p.n;clear.hidden=false;autoOrigin=true;phrase=nearMatch[1]+' nearby'}}const r=search(index,phrase,point);status.textContent=r.exact.length?u[7]+' ('+r.exact.length+')':u[9]; if(r.p.live)result.append(el('p',u[22],'smart-note'));if(r.p.near&&!point)result.append(el('p',u[4],'smart-note'));r.exact.slice(0,80).forEach(v=>result.append(row(v,false)));if(!r.exact.length&&r.other.length){result.append(el('h2',u[8]));r.other.forEach(v=>result.append(row(v,true)))} }
 function setPoint(p,name){if(km(p,[31.6333,-8.0073])>30){locStatus.textContent={fr:'Vous êtes loin de Marrakech. Choisissez un hôtel ou un repère local.',en:'You are away from Marrakech. Choose a hotel or a local landmark.',ar:'أنت بعيد عن مراكش. اختر فندقاً أو معلماً محلياً.',es:'Estás lejos de Marrakech. Elige un hotel o un punto de referencia local.'}[lang]||u[12];return}ignoreTypedOrigin=last;autoOrigin=false;point=p;originLabel=name;locStatus.textContent=name;clear.hidden=false;run(last)}
 clear.addEventListener('click',()=>{ignoreTypedOrigin=last;autoOrigin=false;point=null;originLabel='';start.value='';locStatus.textContent='';clear.hidden=true;run(last)});
 near.addEventListener('click',()=>{if(!navigator.geolocation){locStatus.textContent=u[12];return}near.disabled=true;navigator.geolocation.getCurrentPosition(pos=>{near.disabled=false;setPoint([pos.coords.latitude,pos.coords.longitude],u[11])},()=>{near.disabled=false;locStatus.textContent=u[12]},{enableHighAccuracy:false,timeout:10000,maximumAge:60000})});
 let typing;form.addEventListener('submit',e=>{e.preventDefault();clearTimeout(typing);run(query.value);});query.addEventListener('input',()=>{clearTimeout(typing);typing=setTimeout(()=>run(query.value),250)});
 start.addEventListener('change',()=>{const v=normalize(start.value),p=points.find(p=>normalize(p.n)===v||(p.a||[]).some(a=>normalize(a)===v));if(p)setPoint(p.c,p.n);else if(v)locStatus.textContent=u[12]});
 try{const rr=await fetch('/assets/gueliz-search-index.json',{credentials:'omit'});index=await rr.json();const data=await fetch('/assets/journey-origins.json',{credentials:'omit'}).then(r=>r.json()).catch(()=>({points:[]}));points=[...data.points,...index.rows.filter(r=>r.coord).map(r=>({n:r.name,c:r.coord,a:[]}))];for(const p of points){const o=el('option');o.value=p.n;origins.append(o)}const q=new URLSearchParams(location.search).get('q');if(q)query.value=q.slice(0,240);if(query.value)run(query.value)}catch(e){status.textContent=u[9]}
};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
