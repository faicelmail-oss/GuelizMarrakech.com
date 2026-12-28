/* Local intent matching, typo tolerance, explicit evidence and optional device-only origin. */
(function(){
'use strict';
const arabicDigits=s=>String(s||'').replace(/[٠-٩]/g,c=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(c))).replace(/[۰-۹]/g,c=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(c)));
const normalize=s=>arabicDigits(s).normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/\u0643\u064a\u0644\u064a\u0632|\u062c\u064a\u0644\u064a\u0632|\u0643\u0644\u064a\u0632/g,'جليز').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const tokens=s=>normalize(s).split(/\s+/).filter(Boolean);
const vocab={
 category:{restaurant:'restaurant|restaurants|resto|restaurante|restaurantes|مطعم|مطاعم|اكل|ماكله|eat|dining',cafe:'cafe|cafes|cafeteria|coffee|coffee shop|bakery|boulangerie|patisserie|pasteleria|مقهى|مقاهي|قهوه|حلويات|مخبزه',hotel:'hotel|hotels|hostel|hoteles|hebergement|accommodation|فندق|فنادق|اقامه',night:'bar|bars|nightlife|sortir|vie nocturne|ocio nocturno|salir de noche|السهر|سهر|السهرات|سهرة|ملهى|حانه',culture:'gallery|galleries|galerie|galerias|museum|musee|museo|cinema|theatre|art|معرض|رواق|متحف|سينما|مسرح',shop:'shop|shopping|magasin|boutique|tienda|compras|store|محل|متجر|تسوق',health:'pharmacy|pharmacie|farmacia|clinic|clinique|doctor|medecin|dentiste|dentist|صيدليه|طبيب|عياده',wellness:'spa|hammam|massage|salon|beauty|gimnasio|fitness|gym|coiffeur|hammam|حمام|مساج|حلاق|رياضه',cowork:'coworking|cowork|workspace|bureau partage|espacio de trabajo|عمل مشترك',property:'real estate|immobilier|inmobiliaria|agence immobiliere|عقار|عقارات|وكاله عقاريه',services:'service|services|professional|professionnel|servicios|خدمات|مهني',worship:'places of worship|place of worship|lieux de culte|lieu de culte|lugares de culto|lugar de culto|أماكن العبادة|مكان عبادة',walk:'garden|park|jardin|parque|حديقه|منتزه'},
 cuisine:{moroccan:'moroccan|marocain|marocaine|marroqui|مغربي|مغربيه',french:'french|francais|francaise|frances|فرنسي|فرنسيه',italian:'italian|italien|italienne|italiano|italiana|ايطالي|ايطاليه',spanish:'spanish|espagnol|espagnole|espanol|espanola|اسباني|اسبانيه|paella',portuguese:'portuguese|portugais|portugaise|portugues|portuguesa|برتغالي|برتغاليه|cataplana',lebanese:'lebanese|libanais|libanaise|libanes|libanesa|لبناني|لبنانيه',fusion:'fusion|international|internacional|عالمي',mediterranean:'mediterranean|mediterraneen|mediterraneenne|mediterraneo|متوسطي',japanese:'japanese|japonais|japonaise|japones|ياباني|يابانيه|sushi',asian:'asian|asiatique|asiatico|asiatica|اسيوي|اسيويه',thai:'thai|thailandais|thailandaise|tailandes|tailandesa|تايلاندي|تايلانديه',turkish:'turkish|turc|turque|turco|تركي|تركيه',vietnamese:'vietnamese|vietnamien|vietnamienne|vietnamita|فيتنامي',australian:'australian|australien|australienne|australiano|استرالي'},
 feature:{terrace:'terrace|terrasse|terraza|تراس|شرفه',vegetarian:'vegetarian|vegetarien|vegetarienne|vegetariano|vegetariana|نباتي|نباتيه',family:'family|families|children|kids|enfants|famille|familia|ninos|اطفال|عائله|عائلات',reservation:'reservation|reservations|booking|reservar|حجز',lunch:'lunch|dejeuner|almuerzo|غداء|الغداء',dinner:'dinner|diner|cena|عشاء|العشاء',breakfast:'breakfast|petit dejeuner|desayuno|فطور|الفطور',pool:'pool|swimming pool|piscine|piscina|مسبح',wifi:'wifi|wi fi|internet|واي فاي',parking:'parking|car park|aparcamiento|موقف سيارات',meeting_room:'meeting room|meeting rooms|salle de reunion|sala de reuniones|قاعه اجتماعات',accessible_room:'accessible room|wheelchair accessible room|chambre adaptee|habitacion adaptada|غرفه مهيأه',airport_transfer:'airport transfer|airport shuttle|navette aeroport|traslado aeropuerto|نقل المطار',bespoke:'made to measure|bespoke|sur mesure|a medida|حسب القياس',alterations:'alterations|retouches|arreglos|تعديلات الملابس',rental:'clothing rental|location de vetements|alquiler de ropa|كراء الملابس',uniforms:'uniforms|uniformes|ملابس موحده'}
};
Object.assign(vocab.feature,{
 nightclub_access:'nightclub|nightclubs|night club|night clubs|club|clubs|discotheque|discotheques|boite de nuit|boites de nuit|discoteca|discotecas|ناد ليلي|نادي ليلي|النادي الليلي|نوادي ليليه|النوادي الليليه|ملهى ليلي|علب ليليه',
 dinner_show:'dinner show|dinner shows|diner spectacle|diners spectacles|cena con espectaculo|cena espectaculo|cenas con espectaculo|عشاء عرض|عشاء مع عرض|عشاء مع عروض|عشاء استعراضي',
 live_music:'live music|live bands|live band|musique live|musique en direct|concert|concerts|musica en directo|musica en vivo|موسيقى حيه|حفله موسيقيه|فرق موسيقيه',
 rooftop:'rooftop|rooftops|rooftop bar|rooftop bars|toit terrasse|bar en azotea|azotea|تراس على السطح|سطح',
 cocktail_bar:'cocktail bar|cocktail bars|cocktails|bar a cocktails|cocteleria|coctelerias|بار كوكتيل|كوكتيلات',
 wine_bar:'wine bar|wine bars|bar a vin|bars a vin|bar de vinos|حانه نبيذ|بار نبيذ',
 dj:'dj|djs|dj sets|dj set|soiree dj|دي جي|ديجي',karaoke:'karaoke|كاريوكي'
});
Object.assign(vocab.feature,{
 romantic:'romantic|romantique|romantica|romantico|رومانسي|رومانسيه',
 jazz:'live jazz|jazz live|jazz en direct|jazz en vivo|jazz|جاز حي|جاز',
 wheelchair:'wheelchair accessible|wheelchair access|wheelchair|accessible en fauteuil roulant|fauteuil roulant|accessible pmr|silla de ruedas|acceso para silla de ruedas|كرسي متحرك|الكراسي المتحركه',
 gluten_free:'gluten free|sans gluten|sin gluten|بدون غلوتين|دون غلوتين',
 vegan:'vegan|vegane|vegetalien|vegana|vegano|نباتي صرف|نباتيه صرفه',
 quiet:'quiet|calm|calme|tranquilo|tranquila|هادئ|هادئه'
});
const advancedFeatures=new Set(['romantic','jazz','wheelchair','gluten_free','vegan','quiet']);
function extractBudget(q){
 const raw=arabicDigits(q).replace(/€\s*(\d+)/g,'$1 EUR').replace(/\$\s*(\d+)/g,'$1 USD').replace(/€/g,' EUR ').replace(/\$/g,' USD ').replace(/(\d{1,2})[,\s](\d{3})(?=\s*(?:MAD|DH|dirhams?|EUR|euros?|USD|درهم|دراهم))/gi,'$1$2'),n=normalize(raw);
 // Explicit money only, not a hotel star, date, phone, street number or group size.
 const m=n.match(/(?:\b(?:under|less than|up to|max(?:imum)?|budget|moins de|maximum|jusqu a|menos de|hasta|presupuesto)\s+|(?:اقل من|اقل|حتى|ميزانيه|باقل من)\s*)(\d{1,5})(?:\s*(mad|dh|dhs|dirhams?|eur|euros?|usd|dollars?|درهم|دراهم))?(?=\s|$)|\b(\d{1,5})\s*(mad|dh|dhs|dirhams?|eur|euros?|usd|dollars?|درهم|دراهم)\s*(?:max(?:imum)?|or less|ou moins|o menos)?/u);
 if(!m)return {text:n,budget:null};
 const amount=Number(m[1]||m[3]),unit=(m[2]||m[4]||'mad'),currency=/eur|euro/.test(unit)?'EUR':/usd|dollar/.test(unit)?'USD':'MAD';
 const each=/\b(?:per person|per guest|each|par personne|par convive|por persona|cada persona)\b|للشخص|للفرد|لكل شخص/u.test(n);
 const total=/\b(?:total|for two|for 2|pour deux|pour 2|para dos|para 2|for all|en tout|en total)\b|المجموع|لشخصين/u.test(n);
 const strict=/\b(?:under|less than|moins de|menos de)\b|اقل من|باقل من/u.test(m[0]);
 return {text:n.replace(m[0],' ').replace(/\b(?:per person|per guest|each|par personne|par convive|por persona|cada persona|total|for two|for 2|pour deux|pour 2|para dos|para 2|for all|en tout|en total)\b|للشخص|للفرد|لكل شخص|المجموع|لشخصين/gu,' '),budget:{amount,currency,scope:total?'total':each?'person':'person',strict}};
}
function budgetFits(price,budget){return !!(price&&budget&&price.currency===budget.currency&&budget.scope==='person'&&(budget.strict?price.amount<budget.amount:price.amount<=budget.amount))}
const yearEndRe=/\b(?:new year(?: s)?(?: eve)?|nye|reveillon(?! (?:de )?noel)|nochevieja|fin de ano|ano nuevo|nouvel an)\b|راس السنه|السنه الجديده/u;
const eventIntentRe=/\b(?:what s on|whats on|things to do|events?|evenements?|agenda|eventos?)\b|الفعاليات|فعاليات|احداث/u;
const dateWords={tonight:/\b(?:tonight|this evening|ce soir|esta noche)\b|الليله|هاد الليله/u,tomorrow:/\b(?:tomorrow|demain|manana)\b|غدا/u,today:/\b(?:today|aujourd hui|hoy)\b|اليوم/u};
const stop=new Set(tokens('a an the i me my want need looking look find where is are can you for with in on at to of and or some place places please good best around near nearby close from us it would like at least what do there restaurant in gueliz marrakech guéliz marrakesh je veux cherche trouver ou un une des du de le la les l d et avec sans dans sur pour au aux près proche moi mon ma endroit qui quelle quel en a el la los las un una unos unas quiero buscar donde con cerca de mi para por y o lugar lugares en favor que es مكان اريد بغيت ابحث على عن في من الى مع بالقرب قريب لي انا واش فين شي ديال مراكش جليز'));
/* The word restaurant is a category and is consumed before stopword filtering. */
function dist(a,b){const x=[...a],y=[...b];let prev=Array.from({length:y.length+1},(_,i)=>i),prevprev=null;for(let i=1;i<=x.length;i++){let cur=[i];for(let j=1;j<=y.length;j++){cur[j]=Math.min(cur[j-1]+1,prev[j]+1,prev[j-1]+(x[i-1]===y[j-1]?0:1));if(i>1&&j>1&&x[i-1]===y[j-2]&&x[i-2]===y[j-1])cur[j]=Math.min(cur[j],prevprev[j-2]+1)}prevprev=prev;prev=cur}return prev[y.length]}
function fuzzy(a,b){if(a===b)return true;if(Math.min(a.length,b.length)<4)return false;return dist(a,b)<= (Math.max(a.length,b.length)>=8?2:1)}
vocab.kind={'worship-0':'mosque|mosques|mosquee|mosquees|mezquita|mezquitas|مسجد|مساجد','worship-1':'church|churches|eglise|eglises|iglesia|iglesias|كنيسة|كنائس','worship-2':'synagogue|synagogues|sinagoga|sinagogas|معبد يهودي|معابد يهودية',pharmacy:'pharmacy|pharmacie|farmacia|صيدليه',dentist:'dentist|dentiste|dentista|طبيب اسنان',clinic:'clinic|clinique|clinica|عياده',optician:'optician|opticien|optica|نظارات|بصريات',medicallab:'medical laboratory|laboratoire analyse|laboratorio medico|مختبر تحاليل',bookshop:'bookshop|bookstore|librairie|libreria|مكتبه',tailor:'tailor|tailleur|sastre|خياط',printshop:'print shop|printer|imprimerie|imprenta|مطبعه',bank:'bank|banque|banco|بنك',bakery:'bakery|boulangerie|panaderia|مخبزه',bakerycafe:'patisserie|pastry shop|pasteleria|حلويات',museum:'museum|musee|museo|متحف',gallery:'gallery|galerie|galeria|رواق|معرض',cinema:'cinema|سينما',theatre:'theatre|teatro|مسرح',gym:'gym|fitness|gimnasio|salle de sport|رياضه',spa:'spa|hammam|حمام',salon:'salon|coiffeur|hairdresser|peluqueria|حلاق',garden:'garden|jardin|حديقه',park:'park|parque|منتزه',furniture:'furniture|meubles|muebles|اثاث',shoestore:'shoe shop|chaussures|zapateria|احذيه',mall:'shopping mall|centre commercial|centro comercial|مركز تجاري',supermarket:'supermarket|supermarche|supermercado|سوبر ماركت',cowork:'coworking|cowork|عمل مشترك'};
const terms=Object.entries(vocab).flatMap(([kind,obj])=>Object.entries(obj).flatMap(([code,s])=>s.split('|').map(v=>({kind,code,parts:tokens(v)})))).sort((a,b)=>b.parts.length-a.parts.length||(({kind:0,feature:1,cuisine:2,category:3}[a.kind]??4)-({kind:0,feature:1,cuisine:2,category:3}[b.kind]??4)));
function parse(q){
 let parsedBudget=extractBudget(q),cleaned=parsedBudget.text,when=null;for(const [k,re] of Object.entries(dateWords))if(re.test(cleaned)){when=k;cleaned=cleaned.replace(re,' ');break}const yearEnd=yearEndRe.test(cleaned);let wantEvents=!!when||yearEnd||eventIntentRe.test(cleaned);if(yearEnd)cleaned=cleaned.replace(yearEndRe,' ').replace(/حفله|احتفال/g,' ');cleaned=cleaned.replace(eventIntentRe,' ');let arr=tokens(cleaned.replace(/\bnear my (?:riad|hotel)\b|\bpres de mon (?:riad|hotel)\b/g,'nearby')), used=new Set, groups={category:[],kind:[],cuisine:[],feature:[],excluded:[]}, near=/(\bnear me\b|\bnearby\b|\bnear my (?:riad|hotel)\b|\bpres de moi\b|\bproche de moi\b|\bpres de mon (?:riad|hotel)\b|\bcerca de mi\b|بالقرب مني|قريب مني)/u.test(normalize(q)), star=null,live=/\b(open now|ouvert maintenant|abierto ahora)\b|مفتوح الان/u.test(normalize(q));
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
 return {...groups,terms:[...new Set(rest)],near,star,live,when,wantEvents,yearEnd,budget:parsedBudget.budget}
}
function km(a,b){const rad=x=>x*Math.PI/180;const dlat=rad(a[0]-b[0]),dlon=rad(a[1]-b[1]);const h=Math.sin(dlat/2)**2+Math.cos(rad(a[0]))*Math.cos(rad(b[0]))*Math.sin(dlon/2)**2;return 6371*2*Math.asin(Math.min(1,Math.sqrt(h)))}
function localClock(now=new Date()){
 const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:+now>=Date.parse('2026-09-20T01:00:00Z')?'UTC':'Africa/Casablanca',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23',weekday:'short'}).formatToParts(now).map(x=>[x.type,x.value]));
 return {date:p.year+'-'+p.month+'-'+p.day,minute:Number(p.hour)*60+Number(p.minute),day:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].indexOf(p.weekday)};
}
function scheduledOpen(hours,clock){
 if(!Array.isArray(hours)||!hours.length)return null;
 return hours.some(([d,a,b])=>(d===clock.day&&clock.minute>=a&&clock.minute<b)||(d===(clock.day+6)%7&&b>1440&&clock.minute<b-1440))?true:null;
}
function nextDate(d){const t=new Date(d+'T12:00:00Z');t.setUTCDate(t.getUTCDate()+1);return t.toISOString().slice(0,10)}
function searchEvents(index,q,p,clock=localClock()){
 if(advancedIntent(p))return eventAdvanced(index,q,p,null,clock).exact;
 const source=index.events||[],clean=normalize(q),target=p.when==='tomorrow'?nextDate(clock.date):p.when?clock.date:null;
 if(p.excluded.length||p.live||p.star||p.cuisine.length||p.kind.length||p.near)return [];
 const relevant=p.wantEvents||p.category.includes('night')||p.feature.some(x=>['nightclub_access','live_music','dinner_show','rooftop','dj'].includes(x));
 return source.filter(e=>{
  if(p.yearEnd&&!/nye|new-year|sultanoel/.test(e.id)&&!yearEndRe.test(normalize([e.id,...(Array.isArray(e.title)?e.title:[e.title])].join(' ')))&&e.id!=='four-seasons-zest-sundown-20261231')return false;
  if(e.end<clock.date||(e.end===clock.date&&e.endTime&&Number(e.endTime.slice(0,2))*60+Number(e.endTime.slice(3,5))<=clock.minute))return false;
  const exact=(Array.isArray(e.title)?e.title:[e.title]).some(t=>normalize(t)===clean)||normalize(e.id)===clean;
  if(!relevant&&!exact)return false;
  if(target&&(e.start>target||e.end<target))return false;
  // Tonight is the local evening, not the current daytime or generic multi-day exhibitions.
  const evening=e.nightlife||((e.startTime||'')>='17:00')||(e.type==='FoodEvent'&&/nye|new-year-eve/i.test(e.id));
  if(p.when==='tonight'&&(!evening||e.start!==target))return false;
  if(!exact){
   const cats=[e.category];if(e.nightlife||(evening&&(e.category==='night'||e.type==='FoodEvent')))cats.push('night');if(e.type==='FoodEvent')cats.push('restaurant');if(e.type==='ExhibitionEvent'||e.type==='ComedyEvent'||e.type==='MusicEvent')cats.push('culture');
   if(p.category.length&&!p.category.some(c=>cats.includes(c)))return false;
   if(p.feature.some(x=>!e.features.includes(x)&&!(x==='dinner'&&e.type==='FoodEvent'&&!/brunch|برانش/.test(normalize((Array.isArray(e.title)?e.title:[e.title]).join(' ')))&&(e.features.includes('dinner_show')||/\b(?:dinner|diner|cena)\b|عشاء/.test(normalize([...(Array.isArray(e.title)?e.title:[e.title]),...(Array.isArray(e.description)?e.description:[e.description])].join(' ')))))))return false;
   const hay=tokens([e.id,e.venue,...(Array.isArray(e.title)?e.title:[e.title]),...(Array.isArray(e.description)?e.description:[e.description])].join(' '));
   if(p.terms.some(x=>!hay.some(y=>fuzzy(x,y))))return false;
  }
  return true;
 }).sort((a,b)=>a.start.localeCompare(b.start)||(a.startTime||'').localeCompare(b.startTime||'')||a.id.localeCompare(b.id)).slice(0,12);
}

function advancedIntent(p){return !!(p.budget||p.feature.some(x=>advancedFeatures.has(x))||(p.when&&(p.cuisine.length||p.kind.length||p.near)))}
function eventAdvanced(index,q,p,origin,clock=localClock()){
 const target=p.when==='tomorrow'?nextDate(clock.date):p.when?clock.date:null;
 const bySlug=new Map(index.rows.map(r=>[r.slug,r]));
 const results=[];
 for(const e of index.events||[]){
  if(e.end<clock.date||(e.end===clock.date&&e.endTime&&e.endTime<=String(Math.floor(clock.minute/60)).padStart(2,'0')+':'+String(clock.minute%60).padStart(2,'0')))continue;
  if(target&&(e.start>target||e.end<target))continue;
  if(p.yearEnd&&!/nye|new-year|sultanoel/.test(e.id)&&!yearEndRe.test(normalize(e.title.join(' '))))continue;
  const evening=e.nightlife||((e.startTime||'')>='17:00')||(e.type==='FoodEvent'&&/nye|new-year-eve/i.test(e.id));
  if(p.when==='tonight'&&(!evening||e.start!==target))continue;
  if(!p.wantEvents&&!p.feature.some(x=>['dj','dinner_show','live_music','jazz','nightclub_access'].includes(x)))continue;
  const venue=bySlug.get(e.venueSlug),cats=[e.category];if(e.type==='FoodEvent')cats.push('restaurant');if(e.nightlife||evening&&e.type==='FoodEvent')cats.push('night');if(['ExhibitionEvent','ComedyEvent','MusicEvent','ScreeningEvent'].includes(e.type))cats.push('culture');
  if(p.category.length&&!p.category.some(c=>cats.includes(c)))continue;
  const hay=normalize([e.id,e.venue,...e.title,...e.description].join(' ')),words=tokens(hay);
  const hits=[],missing=[];let incompatible=false;
  for(const f of new Set(p.feature)){
   let has=e.features.includes(f);
   if(f==='dinner')has=e.type==='FoodEvent'&&!/brunch|برانش/.test(normalize(e.title.join(' ')))&&(e.features.includes('dinner_show')||/\b(?:dinner|diner|cena)\b|عشاء/.test(hay));
   if(f==='jazz')has=/\bjazz\b|جاز/.test(hay)&&e.type!=='ExhibitionEvent';
   // Venue facilities, dietary choices and atmosphere don't establish the event's arrangements.
   if(has)hits.push(f);else{missing.push(f);if(['dinner','nightclub_access'].includes(f))incompatible=true;}
  }
  if(incompatible)continue;
  if(p.kind.length){if(venue&&p.kind.includes(venue.type))hits.push(...p.kind);else continue;}
  if(p.cuisine.length){if(venue&&p.cuisine.some(x=>venue.cuisines.includes(x)))missing.push(...p.cuisine.map(x=>'event:'+x));else continue;}
  if(p.budget){if(e.price&&e.price.currency===p.budget.currency&&p.budget.scope==='person'&&!budgetFits(e.price,p.budget))continue;if(budgetFits(e.price,p.budget))hits.push('budget');else missing.push('budget')}
  if(p.near){if(origin&&e.coord)hits.push('distance');else missing.push('origin')}
  p.excluded.forEach(x=>missing.push('not:'+x));if(p.star)missing.push(p.star+'star');if(p.live)missing.push('live');
  const absent=p.terms.filter(x=>!words.some(y=>fuzzy(x,y)));missing.push(...absent);
  // Free-text query is a strict relevance gate, not license to return arbitrary events.
  if(p.terms.length&&absent.length===p.terms.length&&!hits.length)continue;
  if(p.category.length||p.feature.length||p.kind.length||p.budget||p.wantEvents)results.push({...e,matches:hits,missing,distance:origin&&e.coord?km(origin,e.coord):null});
 }
 const order=(a,b)=>a.missing.length-b.missing.length||b.matches.length-a.matches.length||(a.distance!=null&&b.distance!=null?a.distance-b.distance:0)||a.start.localeCompare(b.start)||(a.startTime||'').localeCompare(b.startTime||'');
 return {exact:results.filter(x=>!x.missing.length).sort(order).slice(0,12),other:results.filter(x=>x.missing.length).sort(order).slice(0,8)};
}
function search(index,q,origin,clock=localClock()){
 const p=parse(q), clean=normalize(q), rows=index.rows;
 const compactName=x=>normalize(String(x).replace(/[’']/g,''));
 const exactName=rows.filter(r=>normalize(r.name)===clean||normalize(r.slug)===clean||(/[’']/.test(r.name)&&compactName(q).length>=4&&((compactName(r.name)===compactName(q))||((compactName(r.name)+' ').startsWith(compactName(q)+' ')&&compactName(r.name).split(' ')[0]===compactName(q).split(' ')[0]&&/[’']/.test(r.name.split(' ')[0])))));
 if(exactName.length&&!p.budget){return {p,exact:exactName.map(r=>({...r,score:100,matches:[],missing:[],distance:origin&&r.coord?km(origin,r.coord):null})),other:[]}}
 const score=rows.filter(r=>!advancedIntent(p)||!p.category.length||p.category.includes(r.category)||(p.category.includes('restaurant')&&r.category==='cafe'&&(r.evidenceFeatures||[]).includes('dinner'))).map(r=>{
  const name=tokens(r.name), hay=tokens([r.name,r.address,r.labels.join(' '),r.text.flat().join(' ')].join(' '));
  let required=0, matched=0, points=0, matches=[],missing=[];
  function group(kind,codes,values){codes=[...new Set(codes)];if(!codes.length)return;required++;const found=codes.filter(x=>values.includes(x));if(found.length){matched++;points+=8;matches.push(...found)}else missing.push(...codes)}
  const categories=[r.category];if(r.category==='cafe'&&(r.evidenceFeatures||[]).includes('dinner'))categories.push('restaurant');group('category',p.category,categories);const types=[r.type];if(r.type==='bakerycafe')types.push('bakery');if(r.type==='bakery')types.push('bakerycafe');if(['gymspa','wellnesscowork'].includes(r.type))types.push('gym');if(['gymspa','salonspa','hotelspa'].includes(r.type))types.push('spa');if(r.type==='salonspa')types.push('salon');group('kind',p.kind,types);group('cuisine',p.cuisine,r.cuisines);
  for(const x of new Set(p.feature)){required++;if(r.features.includes(x)||(r.evidenceFeatures||[]).includes(x)){matched++;points+=6;matches.push(x)}else missing.push(x)}
  if(p.when&&p.feature.includes('jazz')&&(r.evidenceFeatures||[]).includes('jazz')){required++;missing.push('event:jazz')}
  if(p.budget){required++;if(budgetFits(r.mealPrice,p.budget)&&(['restaurant','night','cafe'].includes(r.category))){matched++;points+=8;matches.push('budget')}else missing.push('budget')}
  if(p.star){required++;if(r.stars===p.star){matched++;points+=5;matches.push(p.star+'star')}else missing.push(p.star+'star')}
  for(const x of p.terms){required++;if(name.some(y=>fuzzy(x,y))){matched++;points+=10;matches.push(x)}else if(hay.some(y=>fuzzy(x,y))){matched++;points+=3;matches.push(x)}else missing.push(x)}
  if(p.excluded.length){required++;missing.push(...p.excluded.map(x=>'not:'+x))} // Absence not inferred from missing data.
  if(p.live){required++;if(scheduledOpen(r.hours,clock)){matched++;points+=6;matches.push('scheduled_open')}else missing.push('live')}
  if(p.near){required++;if(origin&&r.coord){matched++;points+=1}else missing.push('origin')}
  if(!required&&clean){if(p.near&&origin&&r.coord){required=1;matched=1;points=1}else if(p.near&&!origin){required=1;missing.push('origin')}else return null}
  return {...r,score:points,required,matched,matches,missing,distance:origin&&r.coord?km(origin,r.coord):null}
 }).filter(Boolean).filter(r=>r.score>0);
 const compare=(a,b)=>{if(origin&&a.distance!=null&&b.distance!=null&&a.distance!==b.distance)return a.distance-b.distance;if(origin&&a.distance!=null&&b.distance==null)return -1;if(origin&&a.distance==null&&b.distance!=null)return 1;return b.score-a.score||a.name.localeCompare(b.name)};
 return {p,exact:score.filter(r=>r.required===r.matched).sort(compare),other:score.filter(r=>r.required!==r.matched).sort((a,b)=>b.matched-a.matched||b.score-a.score||compare(a,b)).slice(0,8)}
}
// The homepage's structured experience filters select exactly the same reviewed rows in full results.
function experienceResults(index,preset,origin,clock){
 const ids=new Set(preset.slugs),p={when:preset.kind==='tonight'?'tonight':null,nightlife:true,category:['night'],feature:[],kind:[],cuisine:[],excluded:[],terms:[],near:false,live:false,star:null,wantEvents:preset.kind==='tonight'};
 const exact=index.rows.filter(r=>ids.has(r.slug)).map(r=>({...r,matches:[],missing:[],distance:origin&&r.coord?km(origin,r.coord):null})).sort((a,b)=>a.distance!=null&&b.distance!=null?a.distance-b.distance:a.name.localeCompare(b.name));
 const events=p.when?searchEvents(index,'nightlife tonight',p,clock):[];
 return {p,exact,other:[],events};
}
if(typeof module!=='undefined'&&module.exports){module.exports={normalize,parse,search,km,localClock,scheduledOpen,searchEvents,experienceResults,extractBudget,budgetFits,eventAdvanced,advancedIntent};return}
const init=async()=>{
 const form=document.querySelector('#smart-form');if(!form)return;const u=JSON.parse(document.querySelector('#smart-ui').textContent),lang=document.documentElement.lang,j=['fr','en','ar','es'].indexOf(lang);
 const $=s=>document.querySelector(s),query=$('#smart-query'),result=$('#smart-results'),status=$('#smart-status'),near=$('#smart-near'),start=$('#smart-start'),locStatus=$('#smart-location-status'),clear=$('#smart-clear'),origins=$('#smart-origins');
 let index,point=null,originLabel='',points=[],last='',ignoreTypedOrigin='',autoOrigin=false,experience=null,initialPhrase='';
 function el(tag,text,cls){let n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n}
 function a(text,link){const n=el('a',text);n.href=link;return n}
 const extraUI={
  fr:['Événements programmés','Horaires habituels annoncés : ouverture prévue','Adresses proposant cette expérience','Horaires habituels publiés ; confirmez avec le lieu, notamment les jours fériés.','Aucun événement correspondant n’est confirmé pour cette date.','Détails de l’événement'],
  en:['Scheduled events','Scheduled open under published hours','Places offering this experience','Based on published regular hours, not real-time availability. Confirm with the venue, especially on holidays.','No matching event is confirmed for this date.','Event details'],
  ar:['الفعاليات المبرمجة','مفتوح حسب الساعات المعتادة المعلنة','أماكن تقدم هذه التجربة','وفق مواعيد العمل المعتادة المعلنة وليس التوفر الفعلي. تحقق مع المكان خاصة في العطل.','لا توجد فعالية مؤكدة مطابقة لهذا التاريخ.','تفاصيل الفعالية'],
  es:['Eventos programados','Abierto según el horario habitual publicado','Lugares que ofrecen esta experiencia','Según el horario habitual publicado, no la disponibilidad en tiempo real. Confirma con el local, especialmente en festivos.','No hay eventos confirmados que coincidan con esta fecha.','Detalles del evento']
 }[lang]||['Scheduled events','Scheduled open under published hours','Places offering this experience','Based on published regular hours; confirm with the venue.','No matching event is confirmed for this date.','Event details'];
 const advancedUI={
 fr:['Votre recherche','Budget par personne','Budget total : non vérifiable','Menu publié : exemple de trois plats','Buffet dîner publié, hors boissons','À partir de (prix publié)','Événements proches de votre recherche : critères à vérifier','Budget et disponibilités à confirmer','Prix et conditions à vérifier auprès du lieu','Distance','Programme exact à confirmer'],
 en:['Your search','Budget per person','Total budget: not verified','Published menu: example three-course meal','Published dinner buffet, drinks extra','From (advertised price)','Related events: requirements to verify','Budget and availability to confirm','Confirm prices and conditions with the venue','Distance','Exact program to confirm'],
 ar:['بحثك','ميزانية للفرد','الميزانية الإجمالية غير مؤكدة','مثال وجبة من ثلاثة أطباق من القائمة المنشورة','بوفيه عشاء منشور دون المشروبات','ابتداء من (سعر منشور)','فعاليات قريبة من بحثك: شروط تحتاج التأكد','أكد الميزانية والتوفر','تحقق من السعر والشروط لدى المكان','المسافة','تحقق من البرنامج المحدد'],
 es:['Tu búsqueda','Presupuesto por persona','Presupuesto total: no verificado','Carta publicada: ejemplo de tres platos','Bufé de cena publicado, bebidas aparte','Desde (precio publicado)','Eventos relacionados: requisitos por confirmar','Confirma presupuesto y disponibilidad','Confirma precios y condiciones con el local','Distancia','Confirma el programa exacto']
 }[lang];
 function label(code){if(code==='budget')return advancedUI[7];if(code==='distance')return advancedUI[9];if(code.startsWith('event:'))return label(code.slice(6))+' · '+advancedUI[10];if(code==='scheduled_open')return extraUI[1];return index.categories[code]?.[j]||index.cuisines[code]?.[j]||index.features[code]?.[j]||index.kindLabels?.[code]?.[j]||code}
 function row(v,partial){const out=el('article','','smart-row'),main=el('div'),action=el('div','','smart-actions');
  main.append(el('p',v.labels[j]||v.labels[0],'smart-type'));let h=el('h3');h.append(a(v.name,v.urls[j]||v.urls[0]));main.append(h,el('p',v.summary[j]||v.summary[0]),el('p',v.address,'smart-note'));
  for(const code of v.matches){const note=v.evidenceNotes?.[code]?.[j];if(note)main.append(el('p',note,'smart-note'))}
  if(v.mealPrice&&v.matches.includes('budget')){const pr=v.mealPrice,txt=(pr.kind==='example_meal'?advancedUI[3]:advancedUI[4])+' · '+pr.amount+' '+pr.currency;main.append(el('p',txt,'smart-budget'));if(pr.items.length)main.append(el('p',pr.items.map(x=>x.name[j]+' ('+x.price+' MAD)').join(' + '),'smart-note'));main.append(a(advancedUI[8],pr.source))}
  if(v.matches.some(x=>x!=='budget'))main.append(el('p',u[16]+': '+v.matches.filter(x=>x!=='budget').map(label).join(' · '),'smart-note'));if(partial&&v.missing.length){const unavailable={fr:'Non confirmé',en:'Not confirmed',ar:'غير مؤكد',es:'No confirmado'}[lang];const names=v.missing.map(c=>c==='origin'?u[4]:c==='live'?u[22]:c.startsWith('not:')?c.slice(4):c).map(label);main.append(el('p',unavailable+': '+names.join(' · '),'smart-note'))}
  if(v.distance!=null)main.append(el('p',u[10]+' '+originLabel+': '+new Intl.NumberFormat(lang,{maximumFractionDigits:2}).format(v.distance)+' km','smart-note'));
  action.append(a(u[13],v.urls[j]),a(u[14],v.directions));out.append(main,action);return out
 }
 function renderEvent(ev){
  const out=el('article','','smart-row smart-event'),main=el('div'),action=el('div','','smart-actions');
  const date=new Intl.DateTimeFormat(lang,{dateStyle:'medium',timeZone:'UTC'}).format(new Date(ev.start+'T12:00:00Z'));
  main.append(el('p',date+(ev.startTime?' · '+ev.startTime:''),'smart-type'));
  let h=el('h3');h.append(a(Array.isArray(ev.title)?ev.title[j]||ev.title[0]:ev.title,ev.urls[j]||ev.urls[0]));
  main.append(h,el('p',ev.venue,'smart-note'),el('p',Array.isArray(ev.description)?ev.description[j]||ev.description[0]||'':ev.description||''));
  if(ev.price)main.append(el('p',advancedUI[5]+': '+ev.price.amount+' '+ev.price.currency,'smart-budget'));
  if(ev.missing?.length)main.append(el('p',({fr:'Non confirmé : ',en:'Not confirmed: ',ar:'غير مؤكد: ',es:'No confirmado: '})[lang]+ev.missing.map(label).join(' · '),'smart-note'));
  if(ev.distance!=null)main.append(el('p',u[10]+' '+originLabel+': '+new Intl.NumberFormat(lang,{maximumFractionDigits:2}).format(ev.distance)+' km','smart-note'));
  action.append(a(extraUI[5],ev.urls[j]||ev.urls[0]));out.append(main,action);return out;
 }
 function run(q){last=q;result.replaceChildren();if(!q.trim()){status.textContent=u[18];return}const health=window.GuelizHealthSearch,healthIntent=health?.classify(q);if(healthIntent&&healthIntent!=='pharmacy'){const detail=health.info(healthIntent,lang,q),h=el('h2');h.append(a(detail.name,healthIntent==='emergency'||healthIntent==='police'||healthIntent==='fire'?health.paths.hospital[j]:detail.href));if(['emergency','medical','police','fire'].includes(healthIntent)){const panel=el('section','','hospital-emergency');const text=el('div');text.append(el('strong',detail.name),el('p',detail.lead));panel.append(text);const actions=el('div','','hospital-emergency-actions');const codes=healthIntent==='police'?[2]:healthIntent==='fire'?[1]:healthIntent==='medical'?[0,1]:[0,1,2];for(const k of codes){const link=a(health.phoneLabels[j][k],'tel:'+['141','150','190'][k]);link.className='hospital-samu';link.dir='ltr';actions.append(link)}panel.append(actions);result.append(panel);if(healthIntent!=='police'&&healthIntent!=='fire'){const clinic=health.info('hospital',lang);const c=el('h2');c.append(a(clinic.name,clinic.href));result.append(c,el('p',clinic.lead,'smart-note'));}}else result.append(h,el('p',detail.lead,'smart-note'));status.textContent='';return}if(!index){status.textContent=u[18];return}if(healthIntent==='pharmacy'){const duty=health.info('duty',lang),h=el('h2');h.append(a(duty.name,duty.href));result.append(h,el('p',duty.lead,'smart-note'))}let phrase=q;const nearQuery=normalize(q.replace(/€/g,' EUR ').replace(/\$/g,' USD '));const nearMatch=nearQuery.match(/^(.*?)\b(?:near|close to|pres de|proche de|cerca de|junto a)\s+(.+)$/u)||nearQuery.match(/^(.*?)(?:بالقرب من|قريب من)\s+(.+)$/u);if(autoOrigin){point=null;originLabel='';start.value='';locStatus.textContent='';clear.hidden=true;autoOrigin=false}if(nearMatch&&ignoreTypedOrigin!==q){const target=nearMatch[2], candidates=points.flatMap(p=>[p.n,...(p.a||[])].map(normalize).filter(a=>a.length>=3&&(target===a||target.startsWith(a+' '))).map(a=>({p,a}))).sort((a,b)=>b.a.length-a.a.length);const best=candidates[0];if(best&&!candidates.some(x=>x.a.length===best.a.length&&x.p!==best.p&&km(x.p.c,best.p.c)>0.02)){const p=best.p;point=p.c;originLabel=p.n;locStatus.textContent=p.n;start.value=p.n;clear.hidden=false;autoOrigin=true;phrase=nearMatch[1]+' nearby '+target.slice(best.a.length)}}const clock=localClock(),preset=experience&&q===initialPhrase?experience:null,r=preset?experienceResults(index,preset,point,clock):search(index,phrase,point,clock),advanced=!preset&&advancedIntent(r.p)?eventAdvanced(index,phrase,r.p,point,clock):null,events=preset?r.events:advanced?advanced.exact:searchEvents(index,phrase,r.p,clock);status.textContent=r.exact.length&&!r.p.when?u[7]+' ('+r.exact.length+')':events.length?'':r.p.when?extraUI[4]:u[9];
 const civicCodes=[...r.p.kind.filter(x=>x.startsWith('worship-')),...r.p.category.filter(x=>x==='worship'&&!r.p.kind.some(k=>k.startsWith('worship-')))];for(const code of [...new Set(civicCodes)]){const link=index.categoryLinks?.[code];if(link){const heading=el('h2');heading.append(a(link.labels[j],link.urls[j]));result.append(heading);}}
 if(advanced){const p=r.p,arr=[...p.category,...p.kind,...p.cuisine,...p.feature].map(label);if(p.when)arr.push(({fr:{tonight:'Ce soir',today:'Aujourd’hui',tomorrow:'Demain'},en:{tonight:'Tonight',today:'Today',tomorrow:'Tomorrow'},ar:{tonight:'الليلة',today:'اليوم',tomorrow:'غداً'},es:{tonight:'Esta noche',today:'Hoy',tomorrow:'Mañana'}})[lang][p.when]);if(p.budget)arr.push((p.budget.scope==='total'?advancedUI[2]:advancedUI[1])+': '+(p.budget.strict?'< ':'≤ ')+p.budget.amount+' '+p.budget.currency);if(p.near)arr.push(originLabel||u[4]);if(p.terms.length)arr.push(...p.terms);const block=el('div','','smart-criteria');block.append(el('strong',advancedUI[0]));for(const t of [...new Set(arr.filter(Boolean))])block.append(el('span',t));result.append(block)}
 if(events.length){result.append(el('h2',extraUI[0]+' ('+events.length+')'));events.forEach(ev=>result.append(renderEvent(ev)))}
 if(advanced?.other.length){result.append(el('h2',advancedUI[6]));advanced.other.forEach(ev=>result.append(renderEvent(ev)))}

 if(r.p.live)result.append(el('p',extraUI[3],'smart-note'));
 if(r.p.near&&!point)result.append(el('p',u[4],'smart-note'));
 if(r.p.when&&r.exact.length){result.append(el('h2',extraUI[2]));result.append(el('p',({fr:'Offres habituelles publiées ; confirmez la disponibilité pour votre date.',en:'Regular published offerings; confirm availability for your date.',ar:'العروض المعتادة المنشورة؛ تحقق من التوفر في التاريخ المطلوب.',es:'Ofertas habituales publicadas; confirma la disponibilidad para tu fecha.'})[lang],'smart-note'))}
 else if(events.length&&r.exact.length)result.append(el('h2',u[7]+' ('+r.exact.length+')'));
 r.exact.slice(0,80).forEach(v=>result.append(row(v,false)));if((!r.exact.length||advanced)&&r.other.length){result.append(el('h2',u[8]));r.other.forEach(v=>result.append(row(v,true)))} }
 function setPoint(p,name){if(km(p,[31.6333,-8.0073])>30){locStatus.textContent={fr:'Vous êtes loin de Marrakech. Choisissez un hôtel ou un repère local.',en:'You are away from Marrakech. Choose a hotel or a local landmark.',ar:'أنت بعيد عن مراكش. اختر فندقاً أو معلماً محلياً.',es:'Estás lejos de Marrakech. Elige un hotel o un punto de referencia local.'}[lang]||u[12];return}ignoreTypedOrigin=last;autoOrigin=false;point=p;originLabel=name;locStatus.textContent=name;clear.hidden=false;run(last)}
 clear.addEventListener('click',()=>{ignoreTypedOrigin=last;autoOrigin=false;point=null;originLabel='';start.value='';locStatus.textContent='';clear.hidden=true;run(last)});
 near.addEventListener('click',()=>{if(!navigator.geolocation){locStatus.textContent=u[12];return}near.disabled=true;navigator.geolocation.getCurrentPosition(pos=>{near.disabled=false;setPoint([pos.coords.latitude,pos.coords.longitude],u[11])},()=>{near.disabled=false;locStatus.textContent=u[12]},{enableHighAccuracy:false,timeout:10000,maximumAge:60000})});
 let typing;form.addEventListener('submit',e=>{e.preventDefault();clearTimeout(typing);run(query.value);});query.addEventListener('input',()=>{clearTimeout(typing);typing=setTimeout(()=>run(query.value),250)});
 start.addEventListener('change',()=>{const v=normalize(start.value),p=points.find(p=>normalize(p.n)===v||(p.a||[]).some(a=>normalize(a)===v));if(p)setPoint(p.c,p.n);else if(v)locStatus.textContent=u[12]});
 const initialQ=new URLSearchParams(location.search).get('q');if(initialQ){query.value=initialQ.slice(0,240);run(query.value)}
 try{const rr=await fetch('/assets/gueliz-search-index.json?v=13',{credentials:'omit'});index=await rr.json();const data=await fetch('/assets/journey-origins.json',{credentials:'omit'}).then(r=>r.json()).catch(()=>({points:[]}));points=[...data.points,...index.rows.filter(r=>r.coord).map(r=>({n:r.name,c:r.coord,a:[]}))];for(const p of points){const o=el('option');o.value=p.n;origins.append(o)}const params=new URLSearchParams(location.search),q=params.get('q'),code=params.get('experience');if(q)query.value=q.slice(0,240);initialPhrase=query.value;if(code&&/^f[0-3]-\d{1,2}$/.test(code)){try{const all=await fetch('/assets/gueliz-experience-index.json',{credentials:'omit'}).then(r=>r.json());experience=all[code]||null}catch(e){experience=null}}if(query.value)run(query.value)}catch(e){if(!window.GuelizHealthSearch?.classify(query.value)||window.GuelizHealthSearch.classify(query.value)==='pharmacy')status.textContent=u[9]}
};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
