/* Localized urgent-service routing; no real-time availability implied. */
(function(root){
'use strict';
const normalize=s=>String(s||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const terms={
 duty:'on duty pharmacy|on duty pharmacies|duty pharmacy|duty pharmacies|pharmacy on duty|pharmacies on duty|night pharmacy|night pharmacies|pharmacy open tonight|pharmacy open now|open pharmacy|pharmacies open now|pharmacy open late|24 hour pharmacy|24h pharmacy|late night pharmacy|pharmacie de garde|pharmacies de garde|pharmacie ouverte|pharmacie ouverte maintenant|pharmacie de nuit|farmacia de guardia|farmacias de guardia|farmacia guardia|farmacia abierta|farmacia de turno|farmacia nocturna|farmacia 24 horas|صيدلية الحراسة|صيدليات الحراسة|صيدلية المداومة|صيدليات المداومة|صيدلية مداومة|صيدلية المناوبة|صيدليات المناوبة|صيدلية مفتوحة|صيدلية الليل|صيدلية حراسة|صيدليات حراسة|فارماسيا دي كارد',
 dental:'dental emergency|emergency dentist|urgent dentist|dental emergencies|urgence dentaire|urgences dentaires|dentiste de garde|dentiste urgence|urgencia dental|urgencias dentales|dentista de urgencias|dentista de guardia|طوارئ الأسنان|مستعجلات الأسنان|طبيب أسنان مستعجل',
 emergency:'emergency|emergencies|emergency services|emergency number|emergency numbers|emergency help|urgence|urgences|numéro urgence|numéros urgence|numéros utiles|emergencia|emergencias|urgencia|urgencias|número de emergencias|números de emergencia|الطوارئ|طوارئ|المستعجلات|مستعجلات|حالة طارئة|حالات طارئة|نجدة|أرقام الطوارئ',
 medical:'medical emergency|medical emergencies|emergency room|emergency department|urgent care|ambulance|ambulances|er|a&e|hospital emergency|urgence médicale|urgences médicales|service des urgences|samu|ambulancia|ambulancias|emergencia médica|emergencias médicas|urgencia médica|urgencias médicas|servicio de urgencias|إسعاف|الإسعاف|سيارة إسعاف|طوارئ طبية|حالة طبية مستعجلة|قسم المستعجلات|قسم الطوارئ|المساعدة الطبية المستعجلة',
 hospital:'hospital|hospitals|clinic|clinics|hôpital|hôpitaux|clinique|cliniques|hospitales|clínica|clínicas|مستشفى|مستشفيات|مصحة|مصحات',
 police:'police emergency|police number|police secours|numéro police|police|policía|número de policía|شرطة|الشرطة|نجدة الشرطة',
 fire:'fire emergency|fire department|fire brigade|fire service|firefighters|pompiers|sapeurs pompiers|incendie|bomberos|incendio|إطفاء|وقاية مدنية|الوقاية المدنية',
 pharmacy:'pharmacy|pharmacies|pharmacie|farmacia|farmacias|صيدلية|صيدليات'
};
const aliases=Object.fromEntries(Object.entries(terms).map(([k,v])=>[k,v.split('|').map(normalize)]));
const exact=(q,list)=>list.some(x=>x&&(' '+q+' ').includes(' '+x+' '));
const prefix=(q,list)=>q.length>=3&&list.some(x=>x.startsWith(q));
function classify(raw,partial=false){
 const q=normalize(raw);if(!q)return null;
 // Specific service outranks generic matches. Don't send a dental emergency to general dentistry.
 for(const k of ['dental','duty','medical','police','fire','emergency'])if(exact(q,aliases[k]))return k;
 if(aliases.hospital.includes(q)||aliases.hospital.some(v=>q===v+' in gueliz'||q===v+' in marrakech'||q===v+' a gueliz'||q===v+' en marrakech'||q===v+' في جليز'))return 'hospital';
 if(exact(q,aliases.pharmacy))return 'pharmacy';
 if(partial)for(const k of ['duty','dental','medical','emergency','hospital','pharmacy','police','fire'])if(prefix(q,aliases[k]))return k;
 return null;
}
const langs=['fr','en','ar','es'];
const paths={
 duty:['/sante/pharmacies-de-garde/','/en/health/duty-pharmacies/','/ar/sihha/saydaliyat-al-hirasa/','/es/salud/farmacias-de-guardia/'],
 hospital:['/sante/hopitaux-cliniques/','/en/health/hospitals-clinics/','/ar/sihha/moustachfayat-wa-massahat/','/es/salud/hospitales-clinicas/'],
 dental:['/sante/urgence-dentaire-marrakech/','/en/health/urgence-dentaire-marrakech/','/ar/sihha/urgence-dentaire-marrakech/','/es/salud/urgence-dentaire-marrakech/'],
 search:['/recherche/','/en/search/','/ar/bahth/','/es/buscar/']
};
const labels={
 duty:['Pharmacies de garde','On-duty pharmacies','صيدليات الحراسة','Farmacias de guardia'],
 hospital:['Hôpitaux et cliniques','Hospitals and clinics','المستشفيات والمصحات','Hospitales y clínicas'],
 medical:['Urgences médicales','Medical emergencies','المستعجلات الطبية','Urgencias médicas'],
 emergency:['Numéros d’urgence','Emergency services','أرقام الطوارئ','Servicios de emergencia'],
 dental:['Urgences dentaires','Dental emergencies','مستعجلات الأسنان','Urgencias dentales'],
 police:['Police – secours','Police emergency','الشرطة – النجدة','Policía – emergencias'],
 fire:['Pompiers et secours','Fire and rescue service','الوقاية المدنية','Bomberos y rescate']
};
const lead={
 duty:['Service de garde : horaires, téléphones et itinéraires.','On-duty roster, contact numbers and directions.','جدول الحراسة وأرقام الاتصال والاتجاهات.','Turnos de guardia, teléfonos y rutas.'],
 hospital:['Cliniques, urgences et coordonnées.','Clinics, emergency departments and contact numbers.','المصحات والمستعجلات وأرقام الاتصال.','Clínicas, servicios de urgencias y teléfonos.'],
 dental:['Soins dentaires urgents et coordonnées.','Urgent dental care and contact numbers.','العلاج المستعجل للأسنان وأرقام الاتصال.','Atención dental urgente y teléfonos.'],
 medical:['SAMU 141 · Ambulance 150','SAMU 141 · Ambulance 150','المساعدة الطبية المستعجلة 141 · الإسعاف 150','SAMU 141 · Ambulancia 150'],
 emergency:['Urgences médicales, police et secours.','Medical emergencies, police and rescue.','المستعجلات الطبية والشرطة والإنقاذ.','Urgencias médicas, policía y rescate.'],
 police:['Police : 190 depuis un mobile.','Police: 190 from a mobile phone.','الشرطة: 190 من الهاتف المحمول.','Policía: 190 desde un móvil.'],
 fire:['Pompiers et secours : 150 depuis un mobile.','Fire and rescue: 150 from a mobile phone.','الوقاية المدنية: 150 من الهاتف المحمول.','Bomberos y rescate: 150 desde un móvil.']
};
const phoneLabels=[
 ['SAMU · 141','Ambulance / pompiers · 150','Police · 190'],
 ['SAMU medical emergency · 141','Ambulance / fire · 150','Police · 190'],
 ['المساعدة الطبية المستعجلة · 141','الإسعاف والإطفاء · 150','الشرطة · 190'],
 ['SAMU urgencias médicas · 141','Ambulancia / bomberos · 150','Policía · 190']
];
function info(code,lang,q=''){
 const j=Math.max(0,langs.indexOf(lang));const path=paths[code]?.[j]||(code==='medical'?paths.hospital[j]:paths.search[j]+'?'+new URLSearchParams({q:q||labels[code][j]}));
 return {code,name:labels[code][j],href:path,lead:lead[code][j]};
}
function suggestions(q,lang){const code=classify(q,true);if(!code)return [];
 return (code==='pharmacy'?['duty']:code==='medical'?['medical']: [code]).map(c=>info(c,lang,q));}
const api={normalize,classify,info,suggestions,phoneLabels,paths};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.GuelizHealthSearch=api;
})(typeof globalThis!=='undefined'?globalThis:this);
