"""Static multilingual discovery interface, using only existing reviewed catalogue facts."""
from pathlib import Path
import json,re,html
from verified_nightlife_search import LABELS, intervals, nightlife_facets, event_features
from section_routes import eventpaths
from intent_evidence import LABELS as INTENT_LABELS,PROFILE as INTENT_PROFILE,meal_price,event_price,EVIDENCE_NOTES
PATHS=['/recherche/','/en/search/','/ar/bahth/','/es/buscar/']
HUBS=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
HOMES=['/','/en/','/ar/','/es/']
TITLES=['Trouver une adresse à Guéliz','Find a place in Guéliz','اعثر على وجهتك في كيليز','Encuentra un lugar en Guéliz']
LEADS=['Un nom, une envie, un service ou un type de cuisine : trouvez les adresses de Guéliz qui correspondent à votre recherche.','A name, a cuisine, a service or something you feel like doing: find places in Guéliz that match your search.','ابحث عن اسم محل أو نوع مطبخ أو خدمة أو مكان يناسب ما تبحث عنه في كيليز.','Un nombre, un tipo de cocina, un servicio o un plan: encuentra los lugares de Guéliz que coinciden con tu búsqueda.']
UI=[
['Que recherchez-vous ?','Ex. dîner avec musique live à moins de 600 MAD ce soir','Rechercher','Près de moi','Choisir un point de départ','Effacer','Type de lieu','Adresses correspondant à votre recherche','Autres possibilités : critères non tous confirmés','Aucune adresse confirmée pour tous ces critères.','Distance à vol d’oiseau depuis','Votre position','Position non disponible. Choisissez un repère.','Fiche','Itinéraire','Adresse','Critères confirmés','La recherche utilise les informations disponibles sur les établissements. Vérifiez les détails directement avant votre visite.','Saisissez votre recherche','Rechercher un hôtel, riad ou repère','Voir les catégories','Recherche de proximité facultative. Votre position reste dans votre navigateur.','Pour connaître les horaires et les disponibilités en temps réel, contactez l’établissement.'],
['What are you looking for?','E.g. dinner with live music under 600 MAD tonight','Search','Near me','Choose a starting point','Clear','Place type','Places matching your search','Other options: not all requirements verified','No place is confirmed to match all these requirements.','Straight-line distance from','Your location','Location unavailable. Choose a landmark instead.','View profile','Directions','Address','Confirmed requirements','Search uses available establishment information. Check details directly before visiting.','Enter a search','Search for a hotel, riad or landmark','Browse categories','Nearby search is optional. Your location stays in your browser.','Contact the establishment for live opening hours and availability.'],
['عمّ تبحث؟','مثلاً عشاء مع موسيقى حية بأقل من 600 درهم الليلة','بحث','بالقرب مني','اختر نقطة الانطلاق','مسح','نوع المكان','أماكن تناسب بحثك','خيارات أخرى: بعض الشروط غير مؤكدة','لم نجد مكاناً مؤكداً يستوفي كل هذه الشروط.','المسافة المباشرة من','موقعك','الموقع غير متاح. اختر معلماً بدلاً منه.','عرض البطاقة','الاتجاهات','العنوان','الشروط المؤكدة','يعتمد البحث على المعلومات المتاحة عن المؤسسات. تحقق من التفاصيل مباشرة قبل الزيارة.','أدخل بحثك','ابحث عن فندق أو رياض أو معلم','تصفح الفئات','البحث بالقرب منك اختياري. يبقى موقعك في متصفحك.','تواصل مع المؤسسة لمعرفة مواعيد العمل والتوفر الفعلي.'],
['¿Qué buscas?','P. ej. cena con música en directo por menos de 600 MAD esta noche','Buscar','Cerca de mí','Elegir punto de partida','Borrar','Tipo de lugar','Lugares que coinciden con tu búsqueda','Otras opciones: no se confirman todos los requisitos','No hay lugares confirmados que cumplan todos estos requisitos.','Distancia en línea recta desde','Tu ubicación','Ubicación no disponible. Elige un punto de referencia.','Ver ficha','Cómo llegar','Dirección','Requisitos confirmados','La búsqueda utiliza la información disponible de los establecimientos. Consulta los detalles directamente antes de tu visita.','Introduce tu búsqueda','Busca un hotel, riad o lugar de referencia','Explorar categorías','La búsqueda cercana es opcional. Tu ubicación permanece en tu navegador.','Contacta con el establecimiento para consultar horarios y disponibilidad en tiempo real.']]
def esc(s):return html.escape(str(s),quote=True)
def build(root,origin,read,write,meta,lg,setgraph,data,new,row_facets,C,CUISINES,FEATURES,hotelinfo,decisions,offerings,indexed,lastmod):
 rows=[]
 for d in data:
  slug=d['slug'];cuisines,features=row_facets(d);features=list(dict.fromkeys(features+nightlife_facets(d)));offer=offerings['profiles'].get(slug,{}) if 'profiles' in offerings else offerings.get(slug,{})
  texts=[[] for _ in range(4)]
  for i in range(4):
   texts[i].append(d.get('profileServices',['']*4)[i])
   for v in decisions.get('serviceCatalog',{}).get(slug,[]):texts[i].append(v[i])
   for key,vals in hotelinfo.get(slug,{}).get('facts',{}).items():
    if isinstance(vals,list) and len(vals)==4:texts[i].append(str(vals[i]))
   for g in offer.get('groups',[]):
    for item in g.get('items',[]):
     if isinstance(item.get('name'),list):texts[i].append(item['name'][i])
   for kind in ['rooms','meetings']:
    for item in offer.get(kind,[]):
     v=item.get('name')
     if isinstance(v,list):texts[i].append(v[i])
     elif isinstance(v,str):texts[i].append(v)
  rows.append({'name':d['name'],'slug':slug,'category':d['category'],'type':d['type'],'labels':d['types'],'cuisines':cuisines,'features':features,'text':texts,'summary':d.get('profileServices',['']*4),'address':d['address'],'urls':[new(i,d) for i in range(4)],'coord':d['coord'],'stars':hotelinfo.get(slug,{}).get('stars'),'directions':d['mapurl'],'hours':intervals(d),'evidenceFeatures':INTENT_PROFILE.get(slug,[]),'mealPrice':meal_price(slug,offer),'evidenceNotes':EVIDENCE_NOTES.get(slug,{})})
 # Date-aware matching uses the same canonical calendar data, not a second feed.
 calendar=json.loads((root/'catalog/neighbourhood.json').read_text())
 events=[]
 places_by_slug={x['slug']:x for x in rows}
 for ev in calendar['events']:
  if ev.get('discoveryHold'):continue
  v=calendar['venues'][ev['venue']]
  place=places_by_slug.get(v['slug'])
  if not place:continue
  kind=ev.get('type') or 'ExhibitionEvent'
  events.append({'id':ev['id'],'title':ev['title'] if isinstance(ev['title'],list) else [ev['title']]*4,'description':ev.get('description',['']*4) if isinstance(ev.get('description',['']*4),list) else [ev.get('description','')]*4,'venue':v['name'],'coord':place['coord'],'category':place['category'],'type':kind,'features':event_features(ev),'nightlife':ev.get('discoveryCategory')=='nightlife','start':ev['start'],'end':ev['end'],'startTime':ev.get('startTime'),'endTime':ev.get('endTime'),'discoveryEndTime':ev.get('discoveryEndTime'),'urls':eventpaths(ev),'venueSlug':v['slug'],'price':event_price(ev)})
 index={'events':events,'rows':rows,'categories':{k:v[2] for k,v in C.items()},'cuisines':CUISINES,'features':{**FEATURES,**LABELS,**INTENT_LABELS},'kindLabels':{r['type']:r['labels'] for r in rows},'lang':['fr','en','ar','es']}
 (root/'public/assets/gueliz-search-index.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')))
 for j,path in enumerate(PATHS):
  s=read(HUBS[j]);u=UI[j];title=TITLES[j];desc=LEADS[j];s=meta(s,title+' | Guéliz Marrakech',desc,path,PATHS);s=lg(s,j,PATHS)
  for key,val in [('twitter:title',title+' | Guéliz Marrakech'),('twitter:description',desc)]:
   s=re.sub(r'(<meta name="'+key+r'" content=")[^"]*(">)',lambda m:m[1]+esc(val)+m[2],s)
  # Never manufacture indexable pages for the possible submitted queries.
  body=f'<main id="main" class="wrap smart-search"><header><h1>{esc(title)}</h1><p>{esc(desc)}</p></header><form id="smart-form"><label for="smart-query">{esc(u[0])}</label><div class="smart-input"><input type="search" id="smart-query" maxlength="240" placeholder="{esc(u[1])}" autocomplete="off" required><button type="submit">{esc(u[2])}</button></div></form><div class="smart-origin"><button type="button" id="smart-near">{esc(u[3])}</button><label for="smart-start">{esc(u[4])}</label><input id="smart-start" list="smart-origins" placeholder="{esc(u[19])}" autocomplete="off"><datalist id="smart-origins"></datalist><button type="button" id="smart-clear" hidden>{esc(u[5])}</button></div><p class="smart-note">{esc(u[21])}</p><p id="smart-location-status" role="status"></p><p id="smart-status" role="status"></p><div id="smart-results"></div><p class="smart-note">{esc(u[17])}</p><section class="smart-categories"><h2>{esc(u[20])}</h2><nav>'+''.join(f'<a href="/{["","en/","ar/","es/"][j]+v[0][j]}/">{esc(v[2][j])}</a>' for k,v in C.items())+'</nav></section></main>'
  s,count=re.subn(r'<main id="main"[^>]*>.*?</main>',lambda _:body,s,count=1,flags=re.S)
  assert count==1 and 'id="smart-query"' in s, (path, "Search form was not generated")
  s=re.sub(r'<script src="/assets/neighbourhood-events.js" defer></script>','',s)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/smart-search.css?v=3"></head>',1)
  s=s.replace('</body>','<script type="application/json" id="smart-ui">'+json.dumps(u,ensure_ascii=False).replace('</','<\\/')+'</script><script src="/assets/smart-search.js?v=1" defer></script></body>',1)
  s=setgraph(s,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech'},{'@type':'WebPage','@id':origin+path+'#webpage','url':origin+path,'name':title,'description':desc,'inLanguage':index['lang'][j],'isPartOf':{'@id':origin+'/#website'}}]})
  write(path,s);indexed.append(path);lastmod[path]='2026-12-24'
  hp=read(HOMES[j]);link=f'<section class="wrap smart-home"><h2>{esc(title)}</h2><p>{esc(desc)}</p><form action="{path}" method="get" class="smart-home-form"><label class="sr-only" for="smart-home-query">{esc(u[0])}</label><input id="smart-home-query" name="q" type="search" maxlength="240" placeholder="{esc(u[1])}" required><button type="submit">{esc(u[2])}</button></form></section>'
  marker='<section class="directory" id="adresses">';assert marker in hp
  hp=hp.replace(marker,link+marker,1).replace('</head>','<link rel="stylesheet" href="/assets/smart-search.css?v=3"></head>',1);write(HOMES[j],hp)
 indexed.sort()
 # The existing global search control opens the new dedicated result experience.
 for path in indexed:
  j=next((k for k in (1,2,3) if path.startswith(HOMES[k])),0)
  page=read(path)
  page=re.sub(r'(<a class="searchbtn" href=")[^"]+(")',lambda m:m[1]+PATHS[j]+m[2],page,count=1)
  if path in HOMES:
   page=page.replace("$('#searchTop').addEventListener('click',()=>{filter('all');setTimeout(()=>$('#query').focus({preventScroll:true}),350)})","$('#searchTop').addEventListener('click',()=>location.assign('"+PATHS[j]+"'))")
  page=re.sub(r'smart-search\.js\?v=\d+', 'smart-search.js?v=15', page)
  write(path,page)
