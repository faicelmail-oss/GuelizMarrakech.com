"""Language-specific search metadata and US-English presentation, safely scoped."""
import re,html,json
# The public headline and the search title are deliberately independent.
WHAT_H1=['Sorties et événements à Guéliz','Events and things to do in Guéliz','فعاليات وأنشطة جليز','Eventos y planes en Guéliz']
WHAT_TITLE=['Sorties à Guéliz, Marrakech : agenda des événements','Events & Things to Do in Guéliz, Marrakech','فعاليات مراكش في جليز: معارض وسهرات وسينما','Agenda de Guéliz, Marrakech: eventos y planes']
WHAT_DESC=['Agenda des sorties à Guéliz et à l’Hivernage, Marrakech : concerts, discothèques, spectacles, cinéma, expositions et rencontres. Dates et réservations.','Find events in Guéliz and Hivernage, Marrakech: live music, nightlife, cinema showtimes, art exhibitions, book talks, and special dinners.','فعاليات اليوم والأسبوع في جليز والحي الشتوي بمراكش: حفلات موسيقية وسهرات وسينما ومعارض ولقاءات ثقافية، مع المواعيد ومعلومات الحجز.','Qué hacer en Guéliz e Hivernage, Marrakech: conciertos, discotecas, cine, exposiciones, encuentros culturales y cenas especiales. Fechas y entradas.']
WHAT_LEAD=['Quelque chose à faire aujourd’hui ou ce week-end à Guéliz ? Retrouvez les séances de cinéma, les expos, les spectacles, les rencontres et les soirées à venir.','Looking for something to do today or this weekend? Browse movie showtimes, exhibitions, comedy shows, book talks, and upcoming special dinners in Guéliz.','تعرّف على برنامج اليوم والأيام المقبلة في جليز بمراكش، من عروض السينما والمعارض الفنية إلى اللقاءات الثقافية والسهرات والمناسبات الخاصة.','Consulta los planes de hoy y de los próximos días en Guéliz: sesiones de cine, exposiciones, espectáculos, encuentros culturales y cenas especiales.']
# Explicit, locale-native metadata for major navigation pages with vague older titles.
HOME=[
 ('Guéliz Marrakech : restaurants, hôtels, commerces et sorties','Restaurants, hôtels, boutiques, sorties, culture, immobilier et services à Guéliz, Marrakech. Trouvez des adresses, horaires et informations utiles.'),
 ('Guéliz, Marrakech | Restaurants, Shopping & Things to Do','Explore Guéliz, Marrakech: restaurants, hotels, shopping, art, nightlife, real estate, and local businesses. Find addresses, hours, and events.'),
 ('جليز مراكش | مطاعم وفنادق وتسوق وأنشطة','تعرّف على حي جليز بمراكش: المطاعم والمقاهي والفنادق والتسوق والفعاليات والفن والثقافة والعقار والخدمات المحلية، مع العناوين ومواعيد العمل.'),
 ('Guéliz, Marrakech | Restaurantes, tiendas y qué hacer','Descubre Guéliz, Marrakech: restaurantes, hoteles, tiendas, ocio, arte, inmobiliarias y negocios locales. Consulta direcciones, horarios y eventos.')]
DIRECTORY=[
 ('Adresses à Guéliz, Marrakech : commerces et services','Retrouvez les restaurants, cafés, hôtels, commerces, galeries et professionnels de Guéliz, avec leurs adresses, coordonnées et horaires.'),
 ('Guéliz, Marrakech Business & Places Directory','Find restaurants, hotels, stores, galleries, healthcare providers, and local services in Guéliz, Marrakech. Browse addresses, contacts, and hours.'),
 ('عناوين ومحلات وخدمات جليز بمراكش','دليل عناوين مطاعم ومقاهي وفنادق ومتاجر وأروقة فنية وخدمات ومقاولات جليز بمراكش مع معلومات الاتصال ومواعيد العمل.'),
 ('Guía de comercios y servicios en Guéliz, Marrakech','Encuentra restaurantes, hoteles, tiendas, galerías, centros de salud y servicios de Guéliz. Direcciones, contactos y horarios.')]
FOOD=[
 ('Restaurants et cafés à Guéliz, Marrakech','Où manger ou prendre un café à Guéliz ? Restaurants marocains et internationaux, terrasses, cafés, boulangeries et pâtisseries de Marrakech.'),
 ('Restaurants & Cafes in Guéliz, Marrakech','Where to eat or get coffee in Guéliz, Marrakech: Moroccan and international restaurants, cafes, bakeries, pastry shops, and terraces.'),
 ('مطاعم ومقاهي جليز بمراكش','اكتشف مطاعم ومقاهي جليز في مراكش، من الفطور والحلويات والقهوة إلى الغداء والعشاء المغربي والعالمي، مع العناوين ومواعيد العمل.'),
 ('Restaurantes y cafeterías en Guéliz, Marrakech','Dónde comer y tomar café en Guéliz, Marrakech: restaurantes marroquíes e internacionales, terrazas, cafeterías, panaderías y pastelerías.')]
CATEGORY={
 'hotel':['Comparez les hôtels de Guéliz à Marrakech : catégories, chambres, piscines, spas, services et emplacement pour préparer votre séjour.','Find hotels in Guéliz, Marrakech: star ratings, rooms, pools, spas, amenities, and locations to plan your stay.','فنادق وشقق فندقية بجليز في مراكش: التصنيف والغرف والمسابح والسبا والخدمات والموقع لاختيار مكان الإقامة.','Encuentra hoteles en Guéliz, Marrakech: categoría, habitaciones, piscinas, spas, servicios y ubicación para tu estancia.'],
 'restaurant':['Où manger à Guéliz, Marrakech ? Restaurants marocains, italiens, français et internationaux, spécialités, menus, horaires et réservations.','Find restaurants in Guéliz, Marrakech: Moroccan, Italian, French, and contemporary cuisine. Explore menus, specialties, locations, and reservations.','مطاعم جليز بمراكش: مطاعم مغربية وفرنسية وإيطالية وعالمية، أطباق وتخصصات، قوائم الطعام والعناوين والحجز.','Dónde comer en Guéliz, Marrakech: restaurantes marroquíes, franceses, italianos y de cocina internacional. Menús, especialidades y reservas.'],
 'cafe':['Cafés, boulangeries et pâtisseries à Guéliz, Marrakech : petit-déjeuner, brunch, café, terrasses et desserts, avec adresses et horaires.','Find cafes, bakeries, and pastry shops in Guéliz for breakfast, brunch, coffee, and dessert, with hours and locations.','مقاهي ومخابز ومحلات حلويات جليز بمراكش للفطور والقهوة والحلويات، مع العناوين ومواعيد العمل.','Cafeterías, panaderías y pastelerías en Guéliz, Marrakech: desayunos, brunch, café, dulces, direcciones y horarios.'],
 'night':['Discothèques, bars, musique live, restaurants animés et dîners-spectacles à Guéliz et à l’Hivernage, Marrakech : sorties et réservations.','Explore nightlife in Guéliz and Hivernage, Marrakech: nightclubs, bars, live music, entertainment, dinner shows, and reservations.','أماكن السهر في جليز والحي الشتوي بمراكش: نوادٍ ليلية ومطاعم وعروض فنية وموسيقى حية، مع المواعيد ومعلومات الحجز.','Dónde salir de noche en Guéliz e Hivernage, Marrakech: discotecas, bares, música en directo, cenas con espectáculo y reservas.'],
 'culture':['Galeries d’art, musées, cinéma, théâtre et institutions culturelles de Guéliz à Marrakech : expositions, adresses et informations de visite.','Explore art and culture in Guéliz, Marrakech: art galleries, museums, movie theaters, performing arts, and cultural institutes.','الفن والثقافة في جليز بمراكش: المعارض الفنية والمتاحف والسينما والمسرح والمعاهد الثقافية، مع معلومات الزيارة.','Arte y cultura en Guéliz, Marrakech: galerías, museos, cine, teatro e institutos culturales, exposiciones y horarios.'],
 'shop':['Boutiques de mode, créateurs marocains, décoration, librairies et centres commerciaux : où faire du shopping à Guéliz, Marrakech.','Where to shop in Guéliz, Marrakech: fashion stores, Moroccan designers, home decor, bookstores, and shopping malls.','التسوق في جليز بمراكش: محلات الأزياء والمصممين المغاربة والديكور والمكتبات والمراكز التجارية.','Dónde ir de compras en Guéliz, Marrakech: moda, diseñadores marroquíes, decoración, librerías y centros comerciales.'],
 'health':['Dentistes, cliniques, cabinets médicaux et pharmacies à Guéliz, Marrakech : spécialités, adresses, contacts et rendez-vous.','Find dentists, clinics, medical offices, and pharmacies in Guéliz, Marrakech, with specialties, contact details, and appointment information.','أطباء وعيادات الأسنان والمصحات والصيدليات في جليز بمراكش: التخصصات والعناوين والاتصال والمواعيد.','Dentistas, clínicas, consultas médicas y farmacias en Guéliz, Marrakech: especialidades, direcciones, contactos y citas.'],
 'wellness':['Salles de sport, hammams, spas, instituts de beauté et salons de coiffure à Guéliz, Marrakech : activités, soins et équipements.','Find gyms, spas, hammams, beauty salons, and fitness studios in Guéliz, Marrakech, with services and facilities.','قاعات الرياضة والحمامات والسبا وصالونات الحلاقة والتجميل في جليز بمراكش، مع الخدمات والمرافق.','Gimnasios, spas, hammams, centros de belleza y peluquerías de Guéliz, Marrakech: servicios e instalaciones.'],
 'cowork':['Espaces de coworking à Guéliz, Marrakech : bureaux partagés, postes à la journée, bureaux privés et salles de réunion.','Find coworking spaces in Guéliz, Marrakech: day passes, shared desks, private offices, meeting rooms, and access options.','فضاءات العمل المشترك في جليز بمراكش: مكاتب مشتركة وخاصة، اشتراكات يومية وقاعات الاجتماعات.','Espacios de coworking en Guéliz, Marrakech: puestos por día, oficinas compartidas y privadas, salas de reuniones y acceso.'],
 'property':['Agences immobilières et professionnels de l’immobilier à Guéliz, Marrakech : vente, location, investissement et locaux commerciaux.','Find real estate agencies in Guéliz, Marrakech, for residential and commercial sales, rentals, and property investment.','وكالات عقارية في جليز بمراكش: بيع وكراء الشقق والعقارات والمحلات التجارية والاستثمار العقاري، مع العناوين والاتصال.','Agencias inmobiliarias en Guéliz, Marrakech: compraventa, alquiler, inversión y locales comerciales.'],
 'services':['Entreprises et professionnels à Guéliz, Marrakech : bureaux, services aux entreprises, imprimeries, prestataires et contacts.','Find businesses and professional services in Guéliz, Marrakech: offices, business services, printing, and local providers.','المقاولات والخدمات المهنية في جليز بمراكش: المكاتب والخدمات والمطابع ومزودو الخدمات المحلية وبيانات الاتصال.','Empresas y servicios profesionales en Guéliz, Marrakech: oficinas, servicios empresariales, imprentas y proveedores locales.'],
 'walk':['Que voir à Guéliz, Marrakech ? Jardins, avenues, architecture Art déco et lieux emblématiques du quartier moderne.','Explore Guéliz, Marrakech: parks, architecture, key streets, and landmarks in the modern district of Marrakech.','اكتشف حدائق جليز وشوارعه ومعالمه المعمارية في مراكش وأبرز الأماكن التي تستحق الزيارة.','Qué ver en Guéliz, Marrakech: jardines, avenidas, arquitectura y lugares emblemáticos del barrio moderno.']}
# Preserve real names and URLs, not British spellings in prose.
US={'neighbourhood':'neighborhood','neighbourhoods':'neighborhoods','speciality':'specialty','specialities':'specialties','centre':'center','centres':'centers','programme':'program','programmes':'programs','theatre':'theater','theatres':'theaters','colour':'color','colours':'colors','bookshop':'bookstore','bookshops':'bookstores','organisation':'organization','organisations':'organizations','organiser':'organizer','organisers':'organizers','organised':'organized','organise':'organize','organising':'organizing','favourite':'favorite','favourites':'favorites','travelling':'traveling','traveller':'traveler','travellers':'travelers','jewellery':'jewelry','metre':'meter','metres':'meters','kilometre':'kilometer','kilometres':'kilometers','litre':'liter','litres':'liters','catalogue':'catalog','catalogues':'catalogs','recognised':'recognized','recognise':'recognize','customised':'customized','customise':'customize','personalised':'personalized','personalise':'personalize','stylised':'stylized','specialised':'specialized','specialise':'specialize','focussed':'focused','licence':'license','licences':'licenses','holiday rentals':'vacation rentals','car park':'parking lot','car parks':'parking lots','underground parking lot':'underground parking garage','two lifts':'two elevators','one lift':'one elevator','lift access':'elevator access','lettings':'rentals','flats':'apartments','flat':'apartment'}
# "Flat" and "flats" can denote shoes or flat surfaces, so do not global-rewrite them.
for x in ('flat','flats'):US.pop(x)
PAT=re.compile(r'\b(?:'+'|'.join(re.escape(x) for x in sorted(US,key=len,reverse=True))+r')\b',re.I)
def us_text(s,names=()):
 if not isinstance(s,str) or not PAT.search(s):return s
 protected=[]
 for name in sorted(set(names),key=len,reverse=True):
  if name and PAT.search(name):
   for form in {name,html.escape(name,quote=True)}:
    if form in s:
     protected.append(form);s=s.replace(form,'\x00'+str(len(protected)-1)+'\x00')
 def sub(m):
  v=US[m[0].lower()]
  return v.upper() if m[0].isupper() else v.capitalize() if m[0][0].isupper() else v
 s=PAT.sub(sub,s)
 s=re.sub(r'\b[Ll]ift\b',lambda m:'Elevator' if m[0]=='Lift' else 'elevator',s) if s.strip() in ('Lift','lift') else s
 return re.sub(r'\x00(\d+)\x00',lambda m:protected[int(m[1])],s)
TEXT_FIELDS={'name','description','headline','alternateName','text','serviceType','category','slogan','caption','title','keywords','disambiguatingDescription','articleBody'}
def normalize_json(x,names,k=None):
 if isinstance(x,list):return [normalize_json(v,names,k) for v in x]
 if isinstance(x,dict):return {key:normalize_json(v,names,key) for key,v in x.items()}
 if isinstance(x,str) and k in TEXT_FIELDS:return us_text(x,names)
 return x
TOK=re.compile(r'(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<!--.*?-->|<[^>]+>)',re.I|re.S)
def us_html(s,names):
 s=s.replace('en_GB','en_US')
 out=[]
 for p in TOK.split(s):
  if not p:continue
  if p.startswith('<script'):
   if 'application/ld+json' in p:
    m=re.match(r'(<script\b[^>]*>)(.*?)(</script>)',p,re.S)
    if m:
     g=json.loads(m[2]);p=m[1]+json.dumps(normalize_json(g,names),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+m[3]
   # Do not touch executable JavaScript, route IDs, or inline data.
  elif p.startswith('<'):
   if not p.startswith(('<style','<!--')):
    p=re.sub(r'(\b(?:alt|title|aria-label|placeholder)=")([^"]*)(")',lambda m:m[1]+us_text(m[2],names)+m[3],p)
    if p.startswith('<meta') and re.search(r'(?:description|og:title|twitter:title|twitter:description|og:site_name)',p):
     p=re.sub(r'(\bcontent=")([^"]*)(")',lambda m:m[1]+us_text(m[2],names)+m[3],p)
  else:p=us_text(p,names)
  out.append(p)
 return ''.join(out)
def metadata(s,title,desc,graph,setgraph):
 def e(t):return html.escape(t,quote=True)
 s=re.sub(r'<title>.*?</title>',lambda m:'<title>'+e(title)+'</title>',s,count=1,flags=re.S)
 for attr,k,val in [('name','description',desc),('property','og:title',title),('property','og:description',desc),('name','twitter:title',title),('name','twitter:description',desc)]:
  pattern=rf'(<meta {attr}="{k}" content=")[^"]*(")'
  s=re.sub(pattern,lambda m:m[1]+e(val)+m[2],s,count=1)
 g=graph(s)
 if g:
  for n in g['@graph']:
   if n.get('@type') in ('WebPage','CollectionPage','AboutPage','SearchResultsPage'):n.update(name=title,description=desc)
  s=setgraph(s,g)
 return s
def audit_apply(indexed,read,write,graph,setgraph,data):
 names=[d['name'] for d in data]+[d.get('address','') for d in data]+['Centre d’affaires',"Centre d'affaires",'Centre culturel français','Centre de formation','Petit Théâtre de la Rôtisserie de la Paix','Institut Cervantes','Theatro Marrakech','Centre Commercial','Centre Guéliz','Théâtre Royal']
 homes=['/','/en/','/ar/','/es/'];dirs=['/adresses/','/en/places/','/ar/dalil/','/es/lugares/'];food=['/restaurants-cafes/','/en/food-and-drink/','/ar/mataem-wa-maqahi/','/es/restaurantes-cafes/']
 for u in indexed:
  s=read(u)
  for paths,entries in ((homes,HOME),(dirs,DIRECTORY),(food,FOOD)):
   if u in paths:s=metadata(s,*entries[paths.index(u)],graph,setgraph)
  if u.startswith('/en/'):s=us_html(s,names)
  else:s=s.replace('en_GB','en_US')
  write(u,s)

EVENT_TITLES={
 'a-moroccan-passion':['A Moroccan Passion : bijoux à Marrakech','A Moroccan Passion: Jewelry Exhibition in Marrakech','معرض مجوهرات مارجوري غوردون بمراكش','A Moroccan Passion: joyería en Marrakech'],
 'silent-layers':['Reda Boudina : exposition Silent Layers à Marrakech','Reda Boudina: Silent Layers in Marrakech','معرض رضا بودينة Silent Layers بمراكش','Reda Boudina: exposición Silent Layers en Marrakech'],
 'loeil-le-bulldozer':['Nabil Himich : L’œil, le bulldozer à Marrakech','Nabil Himich: L’œil, le bulldozer in Marrakech','معرض نبيل حميش L’œil, le bulldozer بمراكش','Nabil Himich: L’œil, le bulldozer en Marrakech'],
 'ihen':['Khadija El Abyad : exposition IHEN à Marrakech','Khadija El Abyad: IHEN Exhibition in Marrakech','معرض إحن لخديجة الأبيض بمراكش','Khadija El Abyad: exposición IHEN en Marrakech'],
 'les-sentiers-de-lintranquillite':['Hassan Bourkia : Les Sentiers de l’Intranquillité','Hassan Bourkia Exhibition in Marrakech','معرض حسن بورقية Les Sentiers de l’Intranquillité','Hassan Bourkia: exposición en Marrakech'],
 'faiza-guene-booklore':['Faïza Guène à Marrakech : Salam Manifesto, Booklore','Faïza Guène Book Talk in Marrakech: Salam Manifesto','لقاء فائزة غين في بوكلور مراكش: Salam Manifesto','Faïza Guène en Marrakech: Salam Manifesto en Booklore'],
 'elisa-tovati-booklore':['Elisa Tovati à Marrakech : Merci pour le non','Elisa Tovati Book Talk in Marrakech: Merci pour le non','إليسا توفاتي بمراكش: لقاء Merci pour le non','Elisa Tovati en Marrakech: Merci pour le non'],
 'azar-nye-2027':['Réveillon 2027 chez Azar Marrakech : dîner et spectacle','Azar Marrakech New Year’s Eve 2027: Dinner & Show','سهرة رأس السنة 2027 في أزار مراكش','Nochevieja 2027 en Azar Marrakech: cena y espectáculo'],
 'tapero-nye-2027':['Réveillon 2027 à Tapero Marrakech : menu et soirée','Tapero Marrakech New Year’s Eve 2027: Dinner & Live Music','سهرة رأس السنة 2027 في تابيرو مراكش','Nochevieja 2027 en Tapero Marrakech: cena y música'],
 'mb-nye-2027':['Réveillon 2027 au Restaurant MB Marrakech','Restaurant MB Marrakech: New Year’s Eve Dinner 2027','عشاء رأس السنة 2027 في مطعم MB مراكش','Cena de Nochevieja 2027 en Restaurante MB Marrakech'],
 'booklore-petit-prince-2026':['Club de lecture à Marrakech : Le Petit Prince, Booklore','The Little Prince Book Club at Booklore Marrakech','نادي القراءة في بوكلور مراكش: الأمير الصغير','Club de lectura en Booklore Marrakech: El principito'],
 'tindouf-berhiss-seeds-stars-2026':['Abdelmalek Berhiss : exposition à la Galerie Tindouf','Abdelmalek Berhiss Exhibition at Galerie Tindouf','معرض عبد المالك برحيس برواق تندوف مراكش','Abdelmalek Berhiss: exposición en Galerie Tindouf'],
 'djamil-le-shlag-salaam-2026':['Djamil Le Shlag à Marrakech | Exode(s), 26 décembre','Djamil Le Shlag in Marrakech | Exode(s), Dec. 26','جميل لو شلاغ بمراكش | عرض Exode(s) يوم 26 دجنبر','Djamil Le Shlag en Marrakech | Exode(s), 26 de diciembre'],
 'matisse-signatures-2026':['Signatures : exposition à la Matisse Art Gallery Marrakech','Signatures: Matisse Art Gallery Exhibition in Marrakech','معرض Signatures برواق ماتيس للفن في مراكش','Signatures: exposición en Matisse Art Gallery Marrakech'],
 'lao-nye-2027':['Réveillon 2027 à LaÔ Marrakech : dîner panoramique','LaÔ Marrakech New Year’s Eve 2027: Panoramic Dinner','عشاء وسهرة رأس السنة 2027 في لا أو مراكش','Nochevieja 2027 en LaÔ Marrakech: cena panorámica'],
 'auberge-nye-2027':['Réveillon 2027 à L’Auberge Espagnole Marrakech','L’Auberge Espagnole Marrakech New Year’s Eve 2027','سهرة رأس السنة 2027 في لوبيرج إسبانيول مراكش','Nochevieja 2027 en L’Auberge Espagnole Marrakech'],
 'rotisserie-nye-2027':['Réveillon 2027 à la Rôtisserie de la Paix Marrakech','Rôtisserie de la Paix Marrakech New Year’s Eve 2027','عشاء رأس السنة 2027 في روتيسري دو لا بي مراكش','Nochevieja 2027 en Rôtisserie de la Paix Marrakech']
}
EVENT_DESC={
 'djamil-le-shlag-salaam-2026':['Djamil Le Shlag joue Exode(s) le 26 décembre à 19 h au Petit Théâtre de la Rôtisserie de la Paix, Guéliz. Billets dès 300 MAD.','See Djamil Le Shlag’s solo comedy show Exode(s) at Salaam Guéliz in Marrakech on December 26 at 7 PM. Tickets from MAD 300.','عرض جميل لو شلاغ Exode(s) يوم 26 دجنبر على الساعة 19:00 في المسرح الصغير لروتيسري دو لا بي بجليز. التذاكر ابتداء من 300 درهم.','Djamil Le Shlag presenta Exode(s) el 26 de diciembre a las 19:00 en el Petit Théâtre de la Rôtisserie de la Paix. Entradas desde 300 MAD.'],
 'silent-layers':['Exposition personnelle de Reda Boudina à Comptoir des Mines Galerie, Guéliz, jusqu’au 10 février 2027 : peinture, sculpture et installations.','Explore Reda Boudina’s paintings, sculpture, and installation at Comptoir des Mines Galerie in Guéliz, through February 10, 2027.','معرض فردي لرضا بودينة برواق كونتوار دي مين في جليز، إلى 10 فبراير 2027، يضم لوحات ومنحوتات وتركيبات فنية.','Exposición de pintura, escultura e instalación de Reda Boudina en Comptoir des Mines Galerie, Guéliz, hasta el 10 de febrero de 2027.'],
 'faiza-guene-booklore':['Rencontre littéraire avec Faïza Guène autour de Salam Manifesto à la librairie Booklore, Guéliz, le 25 décembre de 19 h 30 à 20 h 30.','Join a literary conversation with Faïza Guène about Salam Manifesto at Booklore in Guéliz on December 25, 7:30–8:30 PM.','لقاء أدبي مع فائزة غين حول كتاب Salam Manifesto في مكتبة بوكلور بجليز يوم 25 دجنبر من 19:30 إلى 20:30.','Encuentro literario con Faïza Guène sobre Salam Manifesto en Booklore, Guéliz, el 25 de diciembre de 19:30 a 20:30.']
}
EVENT_DESC.update({
 'a-moroccan-passion':['Bijoux de Marjorie Gordon au Comptoir des Mines Galerie, Guéliz, jusqu’au 26 décembre : argent ancien, pierres et savoir-faire marocain.','Discover Marjorie Gordon’s jewelry exhibition at Comptoir des Mines Galerie in Guéliz through December 26: antique silver, stones, and Moroccan craftsmanship.','معرض مجوهرات مارجوري غوردون برواق كونتوار دي مين في جليز حتى 26 دجنبر، يجمع الفضة القديمة والأحجار والحرف المغربية.','Exposición de joyería de Marjorie Gordon en Comptoir des Mines Galerie, Guéliz, hasta el 26 de diciembre: plata antigua, piedras y artesanía marroquí.'],
 'loeil-le-bulldozer':['Exposition de Nabil Himich au Comptoir des Mines Galerie, Guéliz, du 27 décembre au 10 février 2027 : dessins, peinture et transformations urbaines.','See Nabil Himich’s drawings and paintings about urban change at Comptoir des Mines Galerie, Guéliz, from December 27 through February 10, 2027.','معرض نبيل حميش في رواق كونتوار دي مين بجليز من 27 دجنبر إلى 10 فبراير 2027: رسوم ولوحات عن تحولات المدينة.','Exposición de Nabil Himich en Comptoir des Mines Galerie, Guéliz, del 27 de diciembre al 10 de febrero de 2027: dibujo, pintura y cambios urbanos.'],
 'ihen':['Exposition IHEN de Khadija El Abyad à Loft Art Gallery, Marrakech, du 29 décembre au 28 janvier : henné, dessins, textile, sculpture et installation.','Khadija El Abyad’s solo exhibition IHEN at Loft Art Gallery, Marrakech, December 29–January 28, explores henna through drawing, textiles, and sculpture.','معرض إحن لخديجة الأبيض في لوفت آرت غاليري بمراكش من 29 دجنبر إلى 28 يناير: الحناء والرسم والنسيج والنحت والتركيبات الفنية.','IHEN, exposición de Khadija El Abyad en Loft Art Gallery, Marrakech, del 29 de diciembre al 28 de enero: henna, dibujo, textiles y escultura.'],
 'tindouf-berhiss-seeds-stars-2026':['When Seeds Become Stars, exposition d’Abdelmalek Berhiss à la Galerie Tindouf, Marrakech, du 29 décembre au 30 janvier : peinture et imaginaire cosmique.','See Abdelmalek Berhiss’s paintings in When Seeds Become Stars at Galerie Tindouf, Marrakech, December 29–January 30.','معرض When Seeds Become Stars للفنان عبد المالك برحيس برواق تندوف مراكش من 29 دجنبر إلى 30 يناير، لوحات تستلهم الطبيعة والكون.','When Seeds Become Stars, exposición de pinturas de Abdelmalek Berhiss en Galerie Tindouf, Marrakech, del 29 de diciembre al 30 de enero.']
})
def event_metadata(x,j,v,desc):
 title=EVENT_TITLES.get(x['id'],[x['title'] if isinstance(x['title'],str) else x['title'][i] for i in range(4)])[j]
 if x['id'] not in EVENT_TITLES:title+=' · '+v['name']
 if x.get('metaTitle'):title=x['metaTitle'][j]
 if x['id'] in EVENT_DESC:return title,EVENT_DESC[x['id']][j]
 # Retain useful facts, not the old repeated title/date plus hundreds of characters.
 parts=re.split(r'(?<=[.!?؟])\s+',desc)
 chosen=''
 for part in parts:
  if len(chosen)+len(part)+1>165:break
  chosen=(chosen+' '+part).strip()
 if not chosen:
  chosen=desc[:158].rsplit(' ',1)[0].rstrip(' ,;:.')+'…' if len(desc)>165 else desc
 return title,chosen
