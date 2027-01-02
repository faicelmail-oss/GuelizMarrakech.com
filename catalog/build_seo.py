"""Generate canonical, localized Guéliz category routes at deploy time.

Source HTML remains in public/ in Git; Render runs this on a fresh checkout.
No content is removed from the source repository. Legacy profile URLs remain
working through instantaneous HTML redirects (canonical targets included).
"""
from pathlib import Path
import json,re,html,unicodedata,os,urllib.parse,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'public'
ORIGIN=os.environ.get('GUELIZ_CANONICAL_ORIGIN','https://guelizmarrakech.com').rstrip('/')
OLD_ORIGIN='https://gueliz-marrakech.onrender.com'
LANG=['fr','en','ar','es']; PREFIX=['','en/','ar/','es/']; OLD_PROFILE=['etablissement','place','makan','establecimiento']
DIRECTORY=['adresses','places','dalil','lugares']; HOME=['Accueil','Home','الرئيسية','Inicio']
from m_avenue_profiles import prepare as prepare_m_avenue_profiles, build_related as build_m_avenue_related, MAV_PARENT, verified_brand_assets, add_brand_mark
prepare_m_avenue_profiles(ROOT)
from m_avenue_location import Correction, is_m_avenue
m_avenue_location=Correction();m_avenue_location.prepare(ROOT)
from profile_content_updates import prepare as prepare_profile_content_updates
profile_updates=prepare_profile_content_updates(ROOT)
from m_avenue_current_rooftop import prepare as prepare_current_rooftop, former_schema, former_page
prepare_current_rooftop(ROOT)
from locales import T,ADVICE
from decision_data import D as DECISIONS, EXTRA_FEATURES, meal_codes, meal_filter, meal_section, service_section, related_section, structured
from profile_offerings import DATA as OFFERINGS, section as offering_section, schema as offering_schema
from profile_hotel_info import decorate as refresh_hotel_amenities
from retail_profiles import schema as retail_schema, enrich as enrich_retail_profile
from editorial_profile import enrich as enrich_editorial_profile
from restaurant_dining_details import has as has_dining_details, render as render_dining_details, apply_schema as dining_schema
from restaurant_illustrated_offerings import render as render_restaurant_illustrated
from verified_service_offerings import render as render_verified_service_offerings
from visitor_profiles import build as build_visitor_profiles
build_visitor_profiles()
data=json.loads((ROOT/'catalog/establishments.json').read_text())
hotelinfo=json.loads((ROOT/'catalog/hotel-info.json').read_text())
def slug(x):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower()).strip('-')
def esc(x):return html.escape(str(x),quote=True)
def js(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def path_url(j,k):return '/'+PREFIX[j]+k+'/'
def file(u):return OUT/u.lstrip('/')/'index.html'
def write(u,s):p=file(u);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def read(u):return file(u).read_text()
def old(j,d):return path_url(j,OLD_PROFILE[j]+'/'+d['slug'])
# Specific categories support real discovery, not thin pages for individual subtypes.
C={
 'hotel':(['hotels','hotels','fanadiq','hoteles'],['Hôtels à Guéliz, Marrakech','Hotels in Guéliz, Marrakech','فنادق جليز، مراكش','Hoteles en Guéliz, Marrakech'],['Hôtels','Hotels','فنادق','Hoteles'],['Hôtels, boutiques-hôtels et appart-hôtels du quartier. Comparez les catégories, chambres, piscines et services, puis situez chaque adresse par rapport aux principaux repères de Marrakech.','Hotels, boutique hotels and apartment hotels in Guéliz. Compare hotel classes, rooms, pools and services, then locate each address relative to Marrakech landmarks.','فنادق وشقق فندقية في جليز. قارن التصنيف والغرف والمسابح والخدمات، وتعرّف على موقع كل فندق بالنسبة لأهم معالم مراكش.','Hoteles, hoteles boutique y apartahoteles de Guéliz. Compara categorías, habitaciones, piscinas y servicios y sitúa cada alojamiento respecto a los principales lugares de Marrakech.']),
 'restaurant':(['restaurants','restaurants','mataem','restaurantes'],['Restaurants à Guéliz, Marrakech','Restaurants in Guéliz, Marrakech','مطاعم جليز، مراكش','Restaurantes en Guéliz, Marrakech'],['Restaurants','Restaurants','مطاعم','Restaurantes'],['Cuisine marocaine, française, italienne et contemporaine : les restaurants de Guéliz, leurs spécialités, coordonnées, horaires et emplacements.','Moroccan, French, Italian and contemporary dining in Guéliz: explore restaurants, specialities, contact details, hours and locations.','مطاعم جليز: المطبخ المغربي والفرنسي والإيطالي والعصري، مع التخصصات والعناوين ومعلومات الزيارة.','Cocina marroquí, francesa, italiana y contemporánea en Guéliz: restaurantes, especialidades, contactos, horarios y ubicación.']),
 'cafe':(['cafes','cafes','maqahi','cafes'],['Cafés et pâtisseries à Guéliz, Marrakech','Cafés and bakeries in Guéliz, Marrakech','مقاهي ومخابز وحلويات جليز، مراكش','Cafés y pastelerías en Guéliz, Marrakech'],['Cafés & pâtisseries','Cafés & bakeries','مقاه وحلويات','Cafés y pastelerías'],['Cafés, boulangeries et pâtisseries de Guéliz, du petit-déjeuner aux pauses gourmandes. Retrouvez les adresses et leurs services.','Cafés, bakeries and pastry shops in Guéliz, from breakfast to a coffee break. Explore addresses and their services.','مقاهي ومخابز ومحلات حلويات جليز، من الفطور إلى استراحة القهوة، مع العناوين والخدمات.','Cafés, panaderías y pastelerías de Guéliz, desde desayunos hasta meriendas: direcciones y servicios.']),
 'night':(['sortir','nightlife','sahar','ocio-nocturno'],['Bars et sorties à Guéliz, Marrakech','Bars and nightlife in Guéliz, Marrakech','السهر والخروج في جليز، مراكش','Bares y ocio nocturno en Guéliz, Marrakech'],['Sorties & bars','Bars & nightlife','السهر والخروج','Bares y ocio'],['Bars à vin, restaurants-bars et lieux de soirée de Guéliz. Consultez les programmes, la restauration et les conditions de réservation dans chaque fiche.','Wine bars, restaurant-bars and evening venues in Guéliz. Check dining, programmes and booking details in each profile.','حانات ومطاعم وأماكن السهر في جليز. اكتشف برامجها ومعلومات الطعام والحجز في كل بطاقة.','Bares de vinos, restaurantes con bar y locales de ocio nocturno de Guéliz: programación, gastronomía y reservas.']),
 'culture':(['art-culture','art-and-culture','fann-wa-thaqafa','arte-y-cultura'],['Art et culture à Guéliz, Marrakech','Art and culture in Guéliz, Marrakech','الفن والثقافة في جليز، مراكش','Arte y cultura en Guéliz, Marrakech'],['Art & culture','Art & culture','الفن والثقافة','Arte y cultura'],['Galeries d’art, musées, théâtre et institutions culturelles de Guéliz. Retrouvez les lieux, les contacts et les informations de visite.','Art galleries, museums, theatre and cultural institutions in Guéliz. Find venues, contacts and visitor information.','أروقة الفن والمتاحف والمسرح والمؤسسات الثقافية في جليز، مع العناوين ومعلومات الزيارة.','Galerías de arte, museos, teatro e instituciones culturales de Guéliz: lugares, contactos e información de visita.']),
 'shop':(['shopping','shopping','tasawwoq','compras'],['Shopping et boutiques à Guéliz, Marrakech','Shops and shopping in Guéliz, Marrakech','التسوق والمتاجر في جليز، مراكش','Tiendas y compras en Guéliz, Marrakech'],['Shopping','Shopping','التسوق','Compras'],['Boutiques de mode et de design, librairies, magasins de décoration et centres commerciaux de Guéliz.','Fashion and design boutiques, bookshops, home stores and shopping centres in Guéliz.','محلات الأزياء والتصميم والمكتبات ومحلات الديكور والمراكز التجارية في جليز.','Tiendas de moda y diseño, librerías, decoración y centros comerciales de Guéliz.']),
 'health':(['sante','health','sihha','salud'],['Santé et professionnels de santé à Guéliz, Marrakech','Healthcare in Guéliz, Marrakech','الصحة والمهنيون الصحيون في جليز، مراكش','Salud y profesionales sanitarios en Guéliz, Marrakech'],['Santé','Healthcare','الصحة','Salud'],['Cabinets dentaires, cliniques et pharmacies de Guéliz. Retrouvez les coordonnées, spécialités publiées et informations de rendez-vous.','Dental practices, clinics and pharmacies in Guéliz. Find contact details, published specialities and appointment information.','عيادات الأسنان والمصحات والصيدليات في جليز، مع معلومات الاتصال والتخصصات المعلنة والمواعيد.','Clínicas dentales, centros sanitarios y farmacias de Guéliz: contactos, especialidades publicadas y citas.']),
 'wellness':(['sport-bien-etre','fitness-wellness','riyada-wa-rafah','deporte-bienestar'],['Sport et bien-être à Guéliz, Marrakech','Fitness and wellness in Guéliz, Marrakech','الرياضة والعناية في جليز، مراكش','Deporte y bienestar en Guéliz, Marrakech'],['Sport & bien-être','Fitness & wellness','الرياضة والعناية','Deporte y bienestar'],['Salles de sport, spas, hammams et salons de Guéliz. Retrouvez les activités, équipements et conditions d’accès publiées.','Gyms, spas, hammams and salons in Guéliz: find activities, facilities and published access conditions.','القاعات الرياضية والسبا والحمامات وصالونات العناية في جليز، مع الأنشطة والمرافق وشروط الدخول المعلنة.','Gimnasios, spas, hammams y salones de Guéliz: actividades, instalaciones y condiciones de acceso publicadas.']),
 'cowork':(['espaces-coworking','coworking-spaces','fadaat-al-amal','espacios-coworking'],['Espaces de coworking à Guéliz, Marrakech','Coworking spaces in Guéliz, Marrakech','فضاءات العمل المشترك في جليز، مراكش','Espacios de coworking en Guéliz, Marrakech'],['Coworking','Coworking','العمل المشترك','Coworking'],['Espaces de travail partagé, bureaux et salles de réunion de Guéliz. Retrouvez les offres, horaires et conditions d’accès lorsqu’ils sont publiés.','Shared workspaces, offices and meeting rooms in Guéliz. Explore published offers, hours and access conditions.','فضاءات العمل المشترك والمكاتب وقاعات الاجتماعات في جليز، مع العروض والمواعيد وشروط الدخول المنشورة.','Espacios de trabajo compartido, oficinas y salas de reuniones de Guéliz, con ofertas, horarios y acceso publicados.']),
 'property':(['immobilier','property','aqarat','inmobiliaria'],['Immobilier à Guéliz, Marrakech : vente et location','Real estate in Guéliz, Marrakech: property for sale and rent','عقارات جليز مراكش للبيع والكراء','Inmuebles en Guéliz, Marrakech: venta y alquiler'],['Immobilier','Real estate','العقار','Inmobiliaria'],['Agences immobilières et spécialistes de l’immobilier résidentiel ou professionnel de Guéliz. Contacts, activités et emplacements.','Real estate agencies and residential or commercial property specialists in Guéliz. Contacts, services and locations.','وكالات العقار والمتخصصون في العقارات السكنية والمهنية بجليز، مع بيانات الاتصال والخدمات والمواقع.','Agencias inmobiliarias y especialistas en inmuebles residenciales y comerciales en Guéliz: contactos, servicios y ubicación.']),
 'services':(['entreprises','business','aamal','negocios'],['Entreprises et services à Guéliz, Marrakech','Businesses and services in Guéliz, Marrakech','المقاولات والخدمات في جليز، مراكش','Empresas y servicios en Guéliz, Marrakech'],['Entreprises & services','Business & services','المقاولات والخدمات','Empresas y servicios'],['Entreprises et professionnels de Guéliz : services, bureaux et activités locales, coordonnées et emplacements.','Businesses and professionals in Guéliz: local services, offices, contact details and locations.','المقاولات والمهنيون في جليز: الخدمات والمكاتب والأنشطة المحلية والعناوين.','Empresas y profesionales de Guéliz: servicios locales, oficinas, contactos y ubicaciones.']),
 'walk':(['decouvrir','explore','iktashif','descubrir'],['Découvrir Guéliz à Marrakech','Explore Guéliz in Marrakech','اكتشف جليز في مراكش','Descubre Guéliz en Marrakech'],['Découvrir Guéliz','Explore Guéliz','اكتشف جليز','Descubrir Guéliz'],['Jardins, architecture et lieux emblématiques du quartier moderne de Marrakech. Découvrez Guéliz et ses repères.','Gardens, architecture and landmarks of modern Marrakech. Explore Guéliz and its surroundings.','حدائق وعمارة ومعالم الحي العصري بمراكش. اكتشف جليز وأبرز نقاطه المرجعية.','Jardines, arquitectura y lugares emblemáticos del Marrakech moderno. Descubre Guéliz y sus alrededores.'])
}

from seo_quality import CATEGORY as SEARCH_CATEGORY
for _key,_descs in SEARCH_CATEGORY.items():C[_key][3][:]=_descs
from nightlife_discovery import TITLES as NIGHT_TITLES, HEADINGS as NIGHT_HEADINGS, INTRO as NIGHT_INTRO, DESCS as NIGHT_DESCS, section as nightlife_section, linked_venue_section
C["night"][1][:]=NIGHT_TITLES
C["night"][3][:]=NIGHT_DESCS

# Editorial category introductions are distinct from profile pages and SEO metadata.
HUB_COPY={
'hotel':["Les hôtels de Guéliz couvrent plusieurs façons de séjourner à Marrakech : boutiques-hôtels, établissements avec spa et piscine, hôtels classiques et appart-hôtels. Les classifications et équipements permettent de choisir une adresse dans le quartier.","Guéliz offers several ways to stay in Marrakech, from boutique hotels and hotels with pools and spas to apartment hotels. Explore hotel classifications, facilities and locations across the neighbourhood.","تتنوع خيارات الإقامة في جليز بين الفنادق البوتيكية والفنادق المزودة بمسابح ومراكز عناية والشقق الفندقية. اكتشف تصنيف كل فندق ومرافقه وموقعه في الحي.","Guéliz ofrece distintas formas de alojarse en Marrakech: hoteles boutique, establecimientos con piscina y spa y apartahoteles. Consulta la categoría, los servicios y la ubicación de cada alojamiento."],
'restaurant':["Des tables marocaines aux brasseries historiques, en passant par les restaurants italiens et contemporains, Guéliz se découvre aussi à table.","From Moroccan kitchens and historic brasseries to Italian and contemporary restaurants, Guéliz is a neighbourhood worth exploring at the table.","من المطاعم المغربية والبراسري العريقة إلى المطابخ الإيطالية والعصرية، يقدم حي جليز خيارات متنوعة لمحبي الطعام.","De las mesas marroquíes y las brasseries históricas a los restaurantes italianos y contemporáneos, Guéliz también se descubre a través de su gastronomía."],
'cafe':["Du café de quartier aux pâtisseries et boulangeries, les adresses de Guéliz accompagnent la journée, du petit-déjeuner à la pause de l’après-midi. Retrouvez leurs spécialités, terrasses et horaires.","From neighbourhood cafés to bakeries and pastry shops, Guéliz has plenty of stops for breakfast and an afternoon coffee. Discover their specialities, terraces and opening hours.","من مقاهي الحي إلى المخابز ومحلات الحلويات، تنتشر في جليز عناوين للفطور واستراحة القهوة بعد الظهر. تعرّف على تخصصاتها وتراساتها ومواعيد عملها.","De los cafés de barrio a las panaderías y pastelerías, Guéliz cuenta con lugares para desayunar y hacer una pausa por la tarde. Conoce sus especialidades, terrazas y horarios."],
'night':["Bars à vin, tables animées et dîners-spectacles font partie des soirées de Guéliz. Découvrez les lieux, leur ambiance et leur programmation, avec les horaires et modalités de réservation disponibles.","Wine bars, lively restaurants and dinner shows are part of Guéliz after dark. Explore the venues, their atmosphere and entertainment, with available hours and booking details.","تتنوع أمسيات جليز بين حانات النبيذ والمطاعم النابضة بالحياة وأماكن العشاء المصحوب بالعروض. اكتشف أجواءها وبرامجها ومواعيدها وطرق الحجز.","Bares de vinos, restaurantes animados y cenas con espectáculo forman parte de las noches de Guéliz. Descubre los locales, su ambiente y programación, así como los horarios y reservas disponibles."],
'culture':["L’Art déco, les galeries d’art contemporain, les musées et les institutions culturelles font de Guéliz un centre de création à part entière. Découvrez les lieux et les expositions qui animent le quartier.","Art Deco architecture, contemporary galleries, museums and cultural institutions make Guéliz a creative centre in its own right. Discover the venues and exhibitions shaping the neighbourhood.","تمنح عمارة الآرت ديكو وأروقة الفن المعاصر والمتاحف والمؤسسات الثقافية جليز مكانة خاصة في المشهد الإبداعي بمراكش. اكتشف فضاءاته ومعارضه.","La arquitectura art déco, las galerías de arte contemporáneo, los museos y las instituciones culturales hacen de Guéliz un centro creativo por derecho propio. Conoce sus espacios y exposiciones."],
'shop':["Les grandes avenues de Guéliz réunissent boutiques de mode, décoration, librairies et centres commerciaux. La diversité des adresses fait du quartier un lieu de shopping à part entière, des enseignes aux créateurs indépendants.","Guéliz’s main avenues bring together fashion boutiques, homeware stores, bookshops and shopping centres. Explore a retail scene that spans established brands and independent designers.","تجمع شوارع جليز بين متاجر الأزياء والديكور والمكتبات والمراكز التجارية. اكتشف عناوين التسوق في الحي، من العلامات التجارية المعروفة إلى المصممين المستقلين.","Las principales avenidas de Guéliz reúnen tiendas de moda, decoración, librerías y centros comerciales. Descubre una oferta que abarca desde marcas consolidadas hasta diseñadores independientes."],
'health':["Cliniques, cabinets dentaires et pharmacies sont implantés dans plusieurs rues de Guéliz. Retrouvez les coordonnées, spécialités annoncées et informations utiles pour contacter les professionnels de santé.","Clinics, dental practices and pharmacies are located across Guéliz. Find contact details, published specialities and practical information for reaching local healthcare professionals.","تتوزع المصحات وعيادات الأسنان والصيدليات في شوارع جليز. تجد هنا بيانات الاتصال والتخصصات المعلنة والمعلومات العملية للتواصل مع مهنيي الصحة.","Clínicas, consultas dentales y farmacias se distribuyen por Guéliz. Consulta los contactos, especialidades publicadas e información práctica para localizar a profesionales sanitarios."],
'wellness':["Salles d’entraînement, studios, hammams, spas et instituts de beauté composent l’offre sportive et bien-être de Guéliz. Découvrez les activités, équipements et formules d’accès annoncés par les établissements.","Gyms, training studios, hammams, spas and beauty salons make up Guéliz’s fitness and wellness scene. Explore activities, facilities and published access options.","تضم جليز قاعات رياضية واستوديوهات تدريب وحمامات ومراكز سبا ومعاهد تجميل. اكتشف الأنشطة والمرافق وصيغ الاشتراك والدخول المعلنة.","Gimnasios, estudios de entrenamiento, hammams, spas y salones de belleza forman la oferta deportiva y de bienestar de Guéliz. Consulta sus actividades, instalaciones y modalidades de acceso publicadas."],
'cowork':["Guéliz accueille des espaces de travail partagé aux profils variés : postes à la journée, bureaux privés, salles de réunion et communautés professionnelles. Retrouvez les formules et services disponibles dans chaque lieu.","Guéliz is home to varied shared workspaces, from day desks and private offices to meeting rooms and professional communities. Explore the services and access options at each location.","تضم جليز فضاءات عمل مشترك متنوعة، من المكاتب اليومية والمكاتب الخاصة إلى قاعات الاجتماعات والمجتمعات المهنية. اكتشف الخدمات وصيغ العمل المتاحة في كل فضاء.","Guéliz cuenta con espacios de trabajo compartido muy variados: puestos por día, despachos privados, salas de reuniones y comunidades profesionales. Consulta sus servicios y modalidades de acceso."],
'property':["L’immobilier de Guéliz réunit des agences spécialisées dans les appartements, résidences, locaux commerciaux et investissements à Marrakech. Retrouvez leurs activités et coordonnées dans le quartier.","Guéliz brings together real estate agencies specialising in apartments, residences, commercial premises and property investment in Marrakech. Explore their services and neighbourhood offices.","تجمع جليز وكالات عقارية متخصصة في الشقق والمساكن والمحلات التجارية والاستثمار العقاري بمراكش. تعرّف على خدماتها وبيانات الاتصال بها في الحي.","Guéliz reúne agencias inmobiliarias especializadas en apartamentos, residencias, locales comerciales e inversión inmobiliaria en Marrakech. Conoce sus servicios y oficinas en el barrio."],
'services':["Cabinets, bureaux et professionnels de Guéliz participent à l’activité économique de la ville nouvelle. Retrouvez les services proposés, les coordonnées et les lieux d’activité.","Offices, practices and independent professionals are part of Guéliz’s local economy. Explore their services, contact details and business addresses.","تساهم المكاتب والمهنيون المستقلون في النشاط الاقتصادي لحي جليز. تعرّف على الخدمات وعناوين العمل وبيانات الاتصال.","Oficinas, despachos y profesionales independientes forman parte de la economía local de Guéliz. Consulta sus servicios, contactos y direcciones."],
'walk':["Des grands boulevards aux jardins et rues commerçantes, Guéliz raconte l’histoire du Marrakech moderne. Explorez ses repères architecturaux, ses adresses culturelles et les lieux qui structurent le quartier.","From wide boulevards to gardens and shopping streets, Guéliz tells the story of modern Marrakech. Explore its architecture, cultural addresses and neighbourhood landmarks.","من الشوارع الواسعة إلى الحدائق والشوارع التجارية، يروي جليز قصة مراكش الحديثة. اكتشف معالمه المعمارية والثقافية والأماكن التي ترسم ملامح الحي.","De los grandes bulevares a los jardines y calles comerciales, Guéliz cuenta la historia del Marrakech moderno. Descubre sus hitos arquitectónicos, culturales y lugares emblemáticos."]
}
HUB_COPY["night"]=NIGHT_INTRO
HUB_ICONS={
'hotel':'M17 51V14h30v37M11 51h42M23 22h3m12 0h3m-18 9h3m12 0h3M27 51V39h10v12',
'restaurant':'M13 13v15c0 6 8 8 8 1V13m-4 0v15m0 7v17M46 52V13c-9 7-11 13-11 22h11M25 43h8',
'cafe':'M12 25h34v11c0 8-7 14-17 14S12 44 12 36Zm34 3h7a6 6 0 0 1 0 12h-7M9 55h45M22 18c-4-4 5-6 1-11m13 11c-4-4 5-6 1-11',
'night':'M20 10h24v13a12 12 0 0 1-24 0Zm12 25v17m-11 0h22M20 22h24',
'culture':'M9 15h46v34H9Zm5 29 13-15 9 10 7-7 9 12M40 23a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
'shop':'M11 24h42l-4 30H15Zm12 0V17a9 9 0 0 1 18 0v7',
'health':'M26 10h12v16h16v12H38v16H26V38H10V26h16Z',
'wellness':'M8 28v8m5-15v22m9-26v30M22 32h20m0-15v30m9-26v22m5-15v8',
'cowork':'M9 17h46v30H9Zm10 39h26m-13-9v9M22 31h20',
'property':'M9 30 32 10l23 20v24H9Zm15 24V37h16v17',
'services':'M9 22h46v31H9Zm13 0V12h20v10M9 35h46m-27 0v6h8v-6',
'walk':'M32 54V35m0 8C15 49 9 28 32 11c23 17 17 38 0 32Z'
}
def hub_intro(j,k,title,items,photo='',credit=''):
 # A true editorial masthead: one undiminished title, one useful paragraph, original photographs retained.
 if k=='restaurant':
  icon='<svg class="discovery-illustration" viewBox="0 0 128 90" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="64" cy="45" r="31"/><circle cx="64" cy="45" r="22"/><path d="M17 13v21c0 5 4 9 9 9s9-4 9-9V13M23 13v22m6-22v22m-3 8v33M108 76V13c-10 6-14 17-14 30h14"/><circle cx="64" cy="45" r="13" stroke="currentColor" stroke-width="1.5"/></svg>'
 else:icon=f'<svg class="discovery-illustration" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{HUB_ICONS[k]}"/></svg>'
 image=f'<div class="discovery-photo">{photo}{credit}</div>' if photo else f'<div class="discovery-art">{icon}</div>'
 heading=esc(NIGHT_HEADINGS[j] if k=="night" else title)
 return f'<section class="hub-intro hub-intro-{k}"><div class="hub-intro-copy"><h1>{heading}</h1><p>{esc(HUB_COPY[k][j])}</p></div></section>'
def category(d):
 group=T[d['type']][0]
 if group=='food':return 'cafe' if d['type'] in ('cafe','bakery','bakerycafe','icecream') else 'restaurant'
 if d['type'] in ('cowork','wellnesscowork'):return 'cowork'
 return group
for d in data:
 d['slug']=slug(d['name']);d['category']=category(d);d['types']=T[d['type']][2].split('|')
def hub(j,k):return path_url(j,C[k][0][j])
def new(j,d):return MAV_PARENT[j]+d['mavenueChildSlug']+'/' if d.get('mavenueChildSlug') else hub(j,d['category'])+d['slug']+'/'
active_data=[d for d in data if not d.get('formerVenue')]
mapping={old(j,d):new(j,d) for j in range(4) for d in data}
assert len(mapping)==len(set(mapping.values()))==4*len(data)
# Consolidated duplicate shopping complex: preserve all eight prior paths.
plaza=next(d for d in data if d['slug']=='marrakech-plaza')
aliases={}
for j in range(4):
 for path in (path_url(j,OLD_PROFILE[j]+'/centre-commercial-du-16-novembre'),hub(j,'shop')+'centre-commercial-du-16-novembre/'):
  aliases[path]=new(j,plaza)
mavenue_redirects=json.loads((ROOT/'catalog/m_avenue_nested_redirects.json').read_text())
all_redirects={**mapping,**aliases,**mavenue_redirects}
oldrx=re.compile('|'.join(re.escape(x) for x in sorted(all_redirects,key=len,reverse=True)))
def rewrite(s):return oldrx.sub(lambda m:all_redirects[m[0]],s)
# Coordinates sourced from the existing homepage pins and independent verified hotel references.
home=read('/')
points=json.loads(re.search(r'const data=(.*?);\nconst cats=',home,re.S)[1])
coords=json.loads(re.search(r'const coords=([^;]*);',home)[1])
assert len(points)==len(coords)
geo={p['n']:c for p,c in zip(points,coords) if c}
geo.pop('David Bloch Gallery',None)
extra=json.loads((ROOT/'catalog/seo-landmarks.json').read_text())
for name,o in extra['businesses'].items():geo[name]=o['coordinates']
landmarks=extra['landmarks']
for d in data:
 d['coord']=None if d.get('mapUnverified') else geo.get(d['name'])
 d['mapurl']='https://www.google.com/maps/search/?api=1&query='+urllib.parse.quote(d['name']+' '+d['address'])
 if d.get('id','').startswith('ChIJ'):d['mapurl']+='&query_place_id='+d['id']
for d in data:
 p=next((x for x in points if x['n']==d['name']),None)
 if p and p.get('mapurl') and not d.get('mapUnverified'):d['mapurl']=p['mapurl']
def graph(s):
 m=re.search(r'<script type="application/ld\+json">(.*?)</script>',s,re.S);return json.loads(m[1]) if m else None
def setgraph(s,g):
 return re.sub(r'<script type="application/ld\+json">.*?</script>',lambda m:'<script type="application/ld+json">'+js(g)+'</script>',s,count=1,flags=re.S)
def meta(s,title,desc,canonical,alts):
 s=re.sub(r'<title>.*?</title>',lambda m:'<title>'+esc(title)+'</title>',s,count=1,flags=re.S)
 for key,value in [('name="description"',desc),('property="og:title"',title),('property="og:description"',desc),('property="og:url"',ORIGIN+canonical)]:
  s=re.sub(r'(<meta '+key+r' content=")[^"]*(")',lambda m:m[1]+esc(value)+m[2],s,count=1)
 s=re.sub(r'<link rel="canonical" href="[^"]*">',lambda m:f'<link rel="canonical" href="{ORIGIN+canonical}">',s,count=1)
 s=re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]+">','',s)
 alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{ORIGIN+u}">' for l,u in zip(LANG,alts))+f'<link rel="alternate" hreflang="x-default" href="{ORIGIN+alts[0]}">'
 s=s.replace('</head>',alt+'</head>',1)
 return s
def crumbs(j,u,title,category=None):
 vals=[(HOME[j],'/'+PREFIX[j])]
 if u.startswith(MAV_PARENT[j]) and u!=MAV_PARENT[j]:vals.extend([(C['shop'][2][j],hub(j,'shop')),('M Avenue',MAV_PARENT[j])])
 elif category:vals.append((C[category][2][j],hub(j,category)))
 vals.append((title,u))
 return {'@type':'BreadcrumbList','@id':ORIGIN+u+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':ORIGIN+p} for i,(n,p) in enumerate(vals)]}
def navcrumb(j,u,title,k=None):
 parts=[f'<a href="/{PREFIX[j]}">{HOME[j]}</a>']
 if u.startswith(MAV_PARENT[j]) and u!=MAV_PARENT[j]:parts.extend([f'<a href="{hub(j,'shop')}">{esc(C['shop'][2][j])}</a>',f'<a href="{MAV_PARENT[j]}">M Avenue</a>'])
 elif k:parts.append(f'<a href="{hub(j,k)}">{esc(C[k][2][j])}</a>')
 parts.append(f'<span aria-current="page">{esc(title)}</span>')
 return '<nav class="crumbs" aria-label="'+['Fil d’Ariane','Breadcrumb','مسار التنقل','Ruta de navegación'][j]+'">'+' <span aria-hidden="true">/</span> '.join(parts)+'</nav>'
def lg(s,j,alts):
 nav=''.join(f'<a href="{u}" hreflang="{l}" lang="{l}"'+(' aria-current="page"' if i==j else '')+'>'+['Français','English','العربية','Español'][i]+'</a>' for i,(l,u) in enumerate(zip(LANG,alts)))
 return re.sub(r'<nav class="lang-options">.*?</nav>',lambda m:'<nav class="lang-options">'+nav+'</nav>',s,count=1,flags=re.S)
def full_desc(d,j,s):
 # A real, complete opening sentence is preferable to a truncated keyword block.
 m=re.search(r'<p class="description">(.*?)</p>',s,re.S)
 value=html.unescape(re.sub('<[^>]+>','',m[1])) if m else ''
 if d['slug']=='bazzart-restaurant-marrakech' and d.get('editorialProfile',{}).get('about'): value=d['editorialProfile']['about'][j]
 if d.get('profileReviewed') and value and not d['slug'].startswith('amandine-'):
  sentences=re.split(r'(?<=[.!?؟])\s+',value)
  chosen=''
  for sent in sentences:
   if len(chosen)+len(sent)+1<=185:chosen=(chosen+' '+sent).strip()
   else:break
  if len(chosen)>65:return chosen
 name=d['name'];typ=d['types'][j];address=d['address'].split(', Marrakech')[0].split(', Marrakesh')[0].split(', Maroc')[0].strip()
 stars=hotelinfo.get(d['slug'],{}).get('stars')
 if stars:
  typ=[f'Hôtel {stars} étoiles',f'{stars}-star hotel',f'فندق {stars} نجوم',f'Hotel de {stars} estrellas'][j]
 # Keep the location and useful navigation rather than make unverified marketing claims.
 safeaddr=address[:100] if len(address)<=100 else address.rsplit(' ',1)[0][:100]
 services=d.get('profileServices',[])
 service=services[j] if len(services)==4 else ''
 details='; '.join(x.strip() for x in re.split(r' • | · |; ',service)[:3] if x.strip())
 out=[f'{name} : {typ.lower()} à Guéliz, Marrakech. {safeaddr}.',f'{name}: {typ.lower()} in Guéliz, Marrakech. {safeaddr}.',f'{name}، {typ} في جليز بمراكش. {safeaddr}.',f'{name}: {typ.lower()} en Guéliz, Marrakech. {safeaddr}.'][j]
 if details:
  candidate=[f'{name}, {typ.lower()} à Guéliz, Marrakech. {details}.',f'{name}, {typ.lower()} in Guéliz, Marrakech. {details}.',f'{name}، {typ} في جليز بمراكش. {details}.',f'{name}, {typ.lower()} en Guéliz, Marrakech. {details}.'][j]
  if len(candidate)<=185:out=candidate
 if len(out)>185:return out[:182].rsplit(' ',1)[0].rstrip(' .,:;')+'…'
 return out
def profile_title(d,j):
 n=d['name'];typ=d['types'][j];star=hotelinfo.get(d['slug'],{}).get('stars')
 if d.get('formerVenue'):return [f'{n} – ancienne adresse à M Avenue',f'{n} – former venue at M Avenue',f'{n} – عنوان سابق في إم أفنيو',f'{n} – antiguo establecimiento en M Avenue'][j]
 if star:typ=[f'{star} étoiles',f'{star}-star hotel',f'{star} نجوم',f'{star} estrellas'][j]
 if is_m_avenue(d):return [f'{n} – {typ} sur l’avenue de la Ménara, Marrakech',f'{n} – {typ} on Avenue de la Ménara, Marrakech',f'{n} – {typ} في شارع المنارة، مراكش',f'{n} – {typ} en la avenida de la Menara, Marrakech'][j]
 if 'hivernage' in d.get('address','').casefold():return [f'{n} – {typ} à l’Hivernage, Marrakech',f'{n} – {typ} in Hivernage, Marrakech',f'{n} – {typ} في الحي الشتوي، مراكش',f'{n} – {typ} en Hivernage, Marrakech'][j]
 return [f'{n} – {typ} à Guéliz, Marrakech',f'{n} – {typ} in Guéliz, Marrakech',f'{n} – {typ} في جليز، مراكش',f'{n} – {typ} en Guéliz, Marrakech'][j]
# Snapshot entire sitemap before moving paths. The old source is untouched in git.
sm=ET.parse(OUT/'sitemap.xml');ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
existing=[urllib.parse.urlparse(x.text).path for x in sm.findall('.//s:loc',ns)]
lastmod={urllib.parse.urlparse(x.find('s:loc',ns).text).path:x.findtext('s:lastmod',default='',namespaces=ns) for x in sm.findall('s:url',ns)}
for a,b in mapping.items():lastmod[b]=lastmod.get(a,'')
for d in data:
 if profile_updates.get(d['slug']):
  for j in range(4):lastmod[new(j,d)]=profile_updates[d['slug']]
assert all(file(p).exists() for p in existing)
original={u:read(u) for u in existing}
from similar_addresses import render as similar_addresses
from m_avenue_explorer import embed_m_avenue
mavenue_brand_assets=verified_brand_assets(ROOT)
from m_avenue_location_content import LocationContent
mavenue_location_content=LocationContent(ROOT)
# Build new profile pages, update all URL references + breadcrumb.
for j in range(4):
 for d in data:
  src=old(j,d);u=new(j,d);s=rewrite(original[src]);title=profile_title(d,j);desc=full_desc(d,j,s)
  s=meta(s,title,desc,u,[new(i,d) for i in range(4)])
  s=re.sub(r'<nav class="(?:crumbs|breadcrumb)"[^>]*>.*?</nav>',lambda m:navcrumb(j,u,d['name'],d['category']),s,count=1,flags=re.S)
  g=graph(s)
  assert g,'Missing profile JSON-LD '+src
  for i,node in enumerate(g['@graph']):
   if node.get('@type')=='BreadcrumbList':g['@graph'][i]=crumbs(j,u,d['name'],d['category'])
   elif node.get('@type')=='WebPage':node.update({'name':title,'description':desc,'url':ORIGIN+u,'@id':ORIGIN+u+'#webpage','breadcrumb':{'@id':ORIGIN+u+'#breadcrumb'}})
   elif node.get('@id','').endswith('#place'):
    if d['coord']:node['geo']={'@type':'GeoCoordinates','latitude':d['coord'][0],'longitude':d['coord'][1]}
    else:node.pop('geo',None)
  # One business identity across all four localized WebPages; never merge different branches.
  stable_id=ORIGIN+new(0,d)+'#place'
  business=next((x for x in g['@graph'] if x.get('@id','').endswith('#place')),None)
  if business:
   old_id=business['@id']
   def reidentify(x):
    if isinstance(x,dict):
     return {k:(stable_id if k=='@id' and v==old_id else reidentify(v)) for k,v in x.items()}
    if isinstance(x,list):return [reidentify(v) for v in x]
    return x
   g=reidentify(g)
   business=next(x for x in g['@graph'] if x.get('@id')==stable_id)
   if 'guéliz' in d['address'].casefold() or 'gueliz' in d['address'].casefold():
    business.setdefault('containedInPlace',{'@id':ORIGIN+'/#gueliz'})
   structured(business,d,j)
   # This rebrand retains the established community and canonical identity; remove stale legacy email.
   if d['slug']=='lardoise-du-marche':
    business.pop('email',None)
    business['alternateName']=d['name']
    business['name']='Le Vinøkech by L’Ardoise du Marché'
   if d.get("editorialProfile",{}).get("about"):business["description"]=d["editorialProfile"]["about"][j]
   if not (has_dining_details(d) and OFFERINGS.get(d['slug'],{}).get('kind')=='menu'):offering_schema(business,d,j)
   retail_schema(business,d,j)
   dining_schema(business,d,j)
  if d.get('formerVenue'):g=former_schema(g,j,d['profileDescriptions'][j])
  s=setgraph(s,g)
  # New sections remain within the existing established-profile content column.
  additions=meal_section(d['slug'],j)+service_section(d['slug'],j)+related_section(d,j,active_data,new)+linked_venue_section(d,j,active_data,new)
  if additions:
   s=s.replace('href="/assets/catalog.css"','href="/assets/catalog.css?v=street3"')
   m=re.search(r'<section\b[^>]*id="practical"[^>]*>.*?</section>',s,re.S)
   if m:s=s[:m.end()]+additions+s[m.end():]
   else:s=s.replace('</main>',additions+'</main>',1)
  # Original, selected product/room facts belong on the establishment profile, not the category.
  catalogue='' if has_dining_details(d) and OFFERINGS.get(d['slug'],{}).get('kind')=='menu' else offering_section(d,j,data,new)
  if catalogue:
   m=re.search(r'<section\b[^>]*id="about"[^>]*>.*?</section>',s,re.S)
   if m:s=s[:m.end()]+catalogue+s[m.end():]
   else:s=s.replace('</main>',catalogue+'</main>',1)
   if 'data-offer-search' in catalogue:s=s.replace('</body>','<script src="/assets/profile-offerings.js?v=1" defer></script></body>',1)
   # Integrate new sections into the existing scrollable jump navigation.
   links=[]
   if 'id="products-menu"' in catalogue:
    label=(['Carte et prix','Menu and prices','القائمة والأسعار','Carta y precios'] if OFFERINGS[d['slug']]['kind']=='menu' else ['Produits','Products','المنتجات','Productos'])[j]
    links.append(('#products-menu',label))
   if 'id="room-types"' in catalogue:links.append(('#room-types',['Chambres','Rooms','الغرف','Habitaciones'][j]))
   if 'id="event-spaces"' in catalogue:links.append(('#event-spaces',['Réunions et événements','Meetings and events','الاجتماعات والفعاليات','Reuniones y eventos'][j]))
   if 'id="visit-questions"' in catalogue:links.append(('#visit-questions',['Questions pratiques','Good to know','معلومات عملية','Preguntas prácticas'][j]))
   def navadd(m):
    content=m[0];a=re.search(r'<a href="#about">.*?</a>',content,re.S)
    if a:return content[:a.end()]+''.join('<a href="'+h+'">'+esc(n)+'</a>' for h,n in links)+content[a.end():]
    return content
   s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',navadd,s,count=1,flags=re.S)
   # Avoid repeated heading/row label (business activity) on these enhanced profiles.
   s=re.sub(r'<h3>([^<]+)</h3>(?=<dl class="detail-list"><div class="detail-row"><dt>\1</dt>)','',s,count=1)
  s=enrich_retail_profile(s,d,j)
  s=enrich_editorial_profile(s,d,j)
  s=render_dining_details(s,d,j)
  # Remove legacy generic category advice from previously generated source HTML too.
  for advice in ADVICE.values():
   s=re.sub(r'<p(?:\\s[^>]*)?>'+re.escape(esc(advice[j]))+r'</p>','',s)
   s=s.replace(esc(advice[j]),'')
  s=re.sub(r'<section class="information-section related">.*?</section>',lambda _:similar_addresses(d,j,active_data,new,hub),s,count=1,flags=re.S)
  if d['slug']=='m-avenue-marrakech':s=embed_m_avenue(s,LANG[j])
  elif d.get('mavenueChildSlug') and not d.get('mavenueSupplement'):
   s=add_brand_mark(s,d,mavenue_brand_assets)
   s=mavenue_location_content.enrich(s,d,j)
  s=render_restaurant_illustrated(s,d,j,mavenue_location_content)
  s=render_verified_service_offerings(s,d,j,mavenue_location_content)
  # Refresh the independently reviewed hotel facts on these exact canonical profiles.
  if d['slug'] in {'hotel-meriem','hotel-el-andalous-lounge-spa','hotel-oudaya-spa','le-meridien-nfis-marrakech'}:s=refresh_hotel_amenities(s,d['slug'],j)
  write(u,s)
  # Google treats a zero-second HTML refresh as a permanent redirect signal;
  # keep one destination link and self-explanatory canonical, never a duplicate page.
  msg=['Cette fiche a déménagé.','This profile has moved.','انتقلت هذه الصفحة.','Esta ficha se ha trasladado.'][j]
  write(src,f'<!doctype html><html lang="{LANG[j]}" dir="{"rtl" if j==2 else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(d["name"])}</title><link rel="canonical" href="{ORIGIN+u}"><meta http-equiv="refresh" content="0;url={u}"></head><body><p>{msg} <a href="{u}">{esc(d["name"])}</a></p></body></html>')
# Redirect the two previous URL families for the confirmed duplicate.
for a,u in aliases.items():
 j=next((i for i in [1,2,3] if a.startswith('/'+PREFIX[i])),0)
 msg=['Voir Marrakech Plaza','View Marrakech Plaza','عرض مراكش بلازا','Ver Marrakech Plaza'][j]
 write(a,f'<!doctype html><html lang="{LANG[j]}" dir="{"rtl" if j==2 else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Marrakech Plaza</title><link rel="canonical" href="{ORIGIN+u}"><meta http-equiv="refresh" content="0;url={u}"></head><body><p><a href="{u}">{msg}</a></p></body></html>')
# Exact legacy category URLs for M Avenue child profiles.
for a,u in mavenue_redirects.items():
 j=next((i for i in [1,2,3] if a.startswith('/'+PREFIX[i])),0)
 moved=['Cette fiche a déménagé.','This profile has moved.','انتقلت هذه الصفحة.','Esta ficha se ha trasladado.'][j]
 write(a,f'<!doctype html><html lang="{LANG[j]}" dir="{"rtl" if j==2 else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{moved}</title><link rel="canonical" href="{ORIGIN+u}"><meta http-equiv="refresh" content="0;url={u}"><meta name="robots" content="noindex,follow"></head><body><p>{moved} <a href="{u}">M Avenue</a></p></body></html>')
# Category directory and map. Visible list remains fully crawlable, even without JS.
def category_links(j,keys=None):
 keys=keys or list(C.keys());heading=['Explorer par catégorie','Explore by category','تصفح حسب الفئة','Explorar por categoría'][j]
 return '<section class="category-hubs"><h2>'+heading+'</h2><nav aria-label="'+heading+'">'+''.join(f'<a href="{hub(j,k)}">{esc(C[k][2][j])}<span>{sum(x["category"]==k for x in active_data)}</span></a>' for k in keys)+'</nav></section>'
UI=[['Voir la fiche','Itinéraire','Partager','Carte','Adresses','Sur la carte','Repères de Marrakech','Les adresses sans position vérifiée restent accessibles ci-dessous.','Choisir une adresse','Carte des établissements','Rechercher un nom ou une rue','Lien copié','Fiche','Tous les classements','Sans classement confirmé'],
['View profile','Directions','Share','Map','Places','On the map','Marrakech landmarks','Places without a verified position are listed below.','Choose a place','Map of establishments','Search name or street','Link copied','Profile','All classifications','Unconfirmed classification'],
['عرض البطاقة','الاتجاهات','مشاركة','الخريطة','العناوين','على الخريطة','معالم مراكش','العناوين التي لم يُتحقق من موقعها مدرجة أدناه.','اختر مكاناً','خريطة المؤسسات','ابحث بالاسم أو الشارع','تم نسخ الرابط','البطاقة','جميع التصنيفات','تصنيف غير مؤكد'],
['Ver ficha','Cómo llegar','Compartir','Mapa','Direcciones','En el mapa','Lugares de Marrakech','Las direcciones sin posición verificada figuran abajo.','Elegir un lugar','Mapa de establecimientos','Buscar nombre o calle','Enlace copiado','Ficha','Todas las categorías','Categoría sin confirmar']]
# Facets only use the published category or positively stated, reviewed services.
CUISINES={'australian':['Australienne','Australian','أسترالية','Australiana'],'moroccan':['Marocaine','Moroccan','مغربية','Marroquí'],'french':['Française','French','فرنسية','Francesa'],'italian':['Italienne','Italian','إيطالية','Italiana'],'fusion':['Fusion & internationale','Fusion & international','عالمية ودمج المطابخ','Fusión e internacional'],'mediterranean':['Méditerranéenne','Mediterranean','متوسطية','Mediterránea']}
CUISINES.update({'asian':['Asiatique','Asian','آسيوية','Asiática'],'thai':['Thaïlandaise','Thai','تايلاندية','Tailandesa'],'portuguese':['Portugaise','Portuguese','برتغالية','Portuguesa'],'lebanese':['Libanaise','Lebanese','لبنانية','Libanesa'],'spanish':['Espagnole','Spanish','إسبانية','Española'],'japanese':['Japonaise','Japanese','يابانية','Japonesa'],'turkish':['Turque','Turkish','تركية','Turca'],'vietnamese':['Vietnamienne','Vietnamese','فيتنامية','Vietnamita']})
FEATURES={
 'terrace':['Terrasse','Terrace','تراس','Terraza'],
 'vegetarian':['Options végétariennes','Vegetarian options','خيارات نباتية','Opciones vegetarianas'],
 'family':['Familles et enfants','Families and children','العائلات والأطفال','Familias y niños'],
 'reservation':['Réservation','Reservations','الحجز','Reservas'],
 'lunch':['Déjeuner','Lunch','الغداء','Almuerzo'],
 'dinner':['Dîner','Dinner','العشاء','Cena'],
 'pool':['Piscine annoncée','Pool listed','مسبح معلن','Piscina anunciada'],
 'wifi':['Wi-Fi','Wi-Fi','واي فاي','Wi-Fi'],
 'parking':['Parking sur place annoncé','On-site parking listed','موقف سيارات في الفندق معلن','Aparcamiento en el hotel anunciado'],
 'breakfast':['Petit-déjeuner','Breakfast','فطور','Desayuno']
}
FEATURES.update(EXTRA_FEATURES)
def row_facets(d):
 typ=d['type'];services=d.get('profileServices',['','','',''])[0].casefold();service_search=re.sub(r'petit[- ]déjeuner','',services)
 cuisines=[]
 if typ in CUISINES:cuisines.append(typ)
 # Brasserie is a style, not automatically a national cuisine. Explicitly published cuisine determines the facet.
 if typ=='brasserie' and ('française' in services or 'français' in services):cuisines.append('french')
 if 'marocaine' in services and typ=='fusion':cuisines.append('moroccan')
 # Amal is classified as a social restaurant; its actual Moroccan cooking is documented in its profile data.
 if typ=='socialrestaurant' and ('marocaine' in services or 'marocain' in services):cuisines.append('moroccan')
 if typ=='socialrestaurant' and d['slug']=='amal-centre-gueliz':cuisines.append('moroccan')
 features=[]
 if d['category']=='restaurant':
  checks={'terrace':['terrasse'],'vegetarian':['végétarien','végétalien'],'family':['menu enfant','espace de jeux','familles'],'reservation':['réservation'],'lunch':['déjeuner'],'dinner':['dîner']}
  features=[key for key,vals in checks.items() if any(t in service_search for t in vals)]
  # Source-verified official restaurant menu/service facts, including researched entries not yet rewritten.
  verified={'bagatelle':(['french','moroccan'],['terrace','reservation','lunch','dinner']), 'amal-centre-gueliz':(['moroccan'],['reservation','lunch']), 'ya-habbibi-marrakech-restaurant-marocain':(['moroccan','fusion'],[])}
  verified.update({'rotisserie-de-la-paix':(['moroccan'],['terrace','family','reservation','lunch','dinner']), 'little-italy-marrakech':(['italian'],['reservation','lunch','dinner','vegetarian']), 'le-petit-paris':(['french'],['reservation','breakfast','lunch','dinner'])})
  c,f=verified.get(d['slug'],([],[]));cuisines.extend(c);features.extend(f)
 if d['category']=='hotel':
  fr=hotelinfo.get(d['slug'],{}).get('facts',{})
  for key in ['wifi','pool','parking','breakfast']:
   f=fr.get(key,[''])[0].casefold()
   if f and not any(w in f for w in ['pas de','fermé','fermeture','non confirmé','non annoncé','non indiqué','non précisé']):features.append(key)
 cuisines.extend(d.get('discoveryCuisines',[]));features.extend(d.get('discoveryFeatures',[]))
 features.extend(DECISIONS['verifiedFeatures'].get(d['slug'],[]))
 # Existing hotel parking text distinguishes street, nearby and private: only confirmed on-site matches.
 if d['category']=='hotel' and d['slug'] not in {'radisson-blu-marrakech-carre-eden','ayasuites','hotel-et-appart-hotel-les-ambassadeurs-marrakech'}:features=[x for x in features if x!='parking']
 return list(dict.fromkeys('fusion' if x=='international' else x for x in cuisines)),list(dict.fromkeys(features))
def category_data(j,items):
 rows=[]
 for d in items:
  stars=hotelinfo.get(d['slug'],{}).get('stars');cuisines,features=row_facets(d)
  rows.append({'n':d['name'],'slug':d['slug'],'type':d['types'][j],'kind':d['type'],'cuisines':cuisines,'features':features,'address':d['address'],'url':new(j,d),'directions':d['mapurl'],'coord':d['coord'],'stars':stars,'summary':d.get('profileServices',['','','',''])[j],'meals':meal_codes(d['slug']),'phone':d.get('phone','') if d['category']=='health' else ''})
 return rows
def category_filters(j,k,items):
 rows=category_data(j,items);ui=UI[j]
 title=['Trouvez votre adresse','Find your place','اعثر على وجهتك','Encuentra tu lugar'][j]
 def facet(id,label,vals,extra=False):
  if not vals:return ''
  buttons=''.join('<button class="facet-chip" type="button" aria-pressed="false" data-facet="'+id+'" data-value="'+esc(value)+'"><span class="facet-check" aria-hidden="true"></span>'+esc(name)+'</button>' for value,name in vals)
  if k=='health' and id=='kind':
   all_label=['Tous les types','All types','جميع الأنواع','Todos los tipos'][j]
   buttons=f'<button class="facet-chip" id="health-all-types" type="button" aria-pressed="true"><span class="facet-check" aria-hidden="true"></span>{all_label}</button>'+buttons
  body='<div class="facet-options" role="group" aria-label="'+esc(label)+'">'+buttons+'</div>'
  if extra:return '<details class="facet-more"><summary>'+esc(label)+'</summary>'+body+'</details>'
  return '<div class="facet-row"><span class="facet-label">'+esc(label)+'</span>'+body+'</div>'
 search=['Nom, rue ou spécialité','Name, street or speciality','الاسم أو الشارع أو التخصص','Nombre, calle o especialidad'][j]
 fields=f'<label class="discovery-field discovery-search"><div class="discovery-search-input"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></svg><input type="search" id="hub-search" placeholder="{search}" aria-label="{search}"></div></label>'
 if k=='restaurant':
  present={y for x in rows for y in x['cuisines']}
  fields+=facet('cuisine',['Cuisine','Cuisine','نوع المطبخ','Cocina'][j],[(x,CUISINES[x][j]) for x in CUISINES if x in present])
 if k in ('restaurant','cafe'):fields+=meal_filter(j,items)
 if k=='hotel':
  vals=[(str(n),[f'{n} étoiles',f'{n} stars',f'{n} نجوم',f'{n} estrellas'][j]) for n in sorted(set(x['stars'] for x in rows if x['stars']))]
  if any(not x['stars'] for x in rows):vals.append(('unconfirmed',ui[14]))
  fields+=facet('stars',['Classement','Hotel class','تصنيف الفندق','Categoría hotelera'][j],vals)
 present={y for x in rows for y in x['features']}
 if present:fields+=facet('feature',['Services souhaités','Must-have features','الخدمات المطلوبة','Servicios deseados'][j],[(x,FEATURES[x][j]) for x in FEATURES if x in present])
 kinds=dict((x['kind'],x['type']) for x in rows)
 if len(kinds)>1:fields+=facet('kind',['Type d’établissement','Establishment type','نوع المنشأة','Tipo de establecimiento'][j],sorted(((a, f'{v} ({sum(x["kind"]==a for x in rows)})' if k=='health' else v) for a,v in kinds.items()),key=lambda x:x[1].casefold()),extra=k in ('restaurant','hotel'))
 reset=['Réinitialiser','Reset','إعادة ضبط','Restablecer'][j]
 return f'<section class="discovery-filters" aria-label="{title}"><div class="discovery-filter-top"><h2>{title}</h2><button type="button" id="hub-reset-filters">{reset}</button></div><div class="hub-controls">{fields}</div><span aria-live="polite" id="hub-status"></span></section>'
TRIP_UI=[
 ['Point de départ','Cherchez votre riad ou hôtel','Ma position','Choisir sur la carte','Cliquez sur la carte pour placer le départ','Point choisi','Position actuelle','Distance à vol d’oiseau','Itinéraire à pied','Aucun hébergement trouvé. Choisissez un repère ou placez un point.','Votre position n’a pas pu être déterminée.','Point de départ hors de la zone illustrée','Les plus proches','Ordre alphabétique','Repères','Position cartographique indicative','Changer le point de départ','Localisation inconnue','Distance depuis','À vol d’oiseau'],
 ['Starting point','Find your riad or hotel','My location','Choose on map','Click the map to set your starting point','Selected point','Current location','Straight-line distance','Walking directions','No accommodation found. Choose a landmark or place a pin.','Your location could not be determined.','Starting point is outside the illustrated area','Nearest first','Alphabetical','Landmarks','Mapped reference location','Change starting point','Location not mapped','Distance from','Straight line'],
 ['نقطة الانطلاق','ابحث عن الرياض أو الفندق','موقعي','اختر على الخريطة','انقر على الخريطة لتحديد نقطة الانطلاق','النقطة المختارة','الموقع الحالي','المسافة بخط مستقيم','اتجاهات المشي','لم يتم العثور على مكان الإقامة. اختر معلماً أو حدد نقطة.','تعذر تحديد موقعك.','نقطة الانطلاق خارج نطاق الخريطة المرسومة','الأقرب أولاً','ترتيب أبجدي','المعالم','موقع مرجعي على الخريطة','تغيير نقطة الانطلاق','الموقع غير محدد على الخريطة','المسافة من','خط مستقيم'],
 ['Punto de partida','Busca tu riad u hotel','Mi ubicación','Elegir en el mapa','Pulsa el mapa para marcar tu punto de partida','Punto elegido','Ubicación actual','Distancia en línea recta','Cómo llegar a pie','No se encontró el alojamiento. Elige un lugar de referencia o un punto en el mapa.','No pudimos determinar tu ubicación.','El punto de partida queda fuera del área ilustrada','Más cercanos primero','Orden alfabético','Lugares de referencia','Ubicación cartográfica orientativa','Cambiar punto de partida','Ubicación no cartografiada','Distancia desde','Línea recta']
]
def trip_controls(j,ls):
 t=TRIP_UI[j]
 landmark_chips=''.join('<button type="button" class="trip-landmark" data-origin-index="'+str(i)+'" aria-pressed="false">'+esc(ls[i]['n'])+'</button>' for i in [6,5,1,0] if i<len(ls))
 pin='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>'
 mapicon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s7-6.1 7-12a7 7 0 1 0-14 0c0 5.9 7 12 7 12Z"/><circle cx="12" cy="9" r="2.2"/></svg>'
 return f'<section class="trip-origin" aria-label="{esc(t[0])}"><div class="trip-origin-top"><span class="trip-origin-label">{esc(t[0])}</span><strong id="trip-origin-name"></strong></div><div class="trip-search-wrap"><input id="trip-search" type="search" autocomplete="off" placeholder="{esc(t[1])}" aria-label="{esc(t[1])}" role="combobox" aria-expanded="false" aria-controls="trip-suggestions" aria-autocomplete="list"><ul id="trip-suggestions" role="listbox" hidden></ul></div><div class="trip-landmarks" aria-label="{esc(t[14])}">{landmark_chips}</div><div class="trip-actions"><button type="button" id="trip-geolocation">{pin}{esc(t[2])}</button><button type="button" id="trip-pick" aria-pressed="false">{mapicon}{esc(t[3])}</button></div><p id="trip-status" role="status"></p></section>'
def category_map(j,k,items):
 rows=category_data(j,items);ui=UI[j];n=sum(bool(x['coord']) for x in rows)
 # Landmarks are contextual, not listed as businesses in the category.
 ls=[{'n':x['names'][j],'coord':x['coordinates'],'label':x.get('label')} for x in landmarks]
 expand=['Agrandir la carte','Expand map','توسيع الخريطة','Ampliar mapa'][j];collapse=['Réduire la carte','Collapse map','تصغير الخريطة','Reducir mapa'][j]
 icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 4H4v4m12-4h4v4m0 8v4h-4M4 16v4h4"/></svg>'
 hotels=[{'n':d['name'],'coord':d['coord']} for d in data if d['category']=='hotel' and d['coord']]
 street_controls=''
 if k=='health':
  streets=['Carte des rues','Street map','خريطة الشوارع','Mapa de calles'][j]
  note=['Option : carte OpenStreetMap détaillée, chargée à la demande. Les distances indiquées sont à vol d’oiseau.','Optional detailed OpenStreetMap, loaded on request. Distances are straight-line estimates.','خريطة OpenStreetMap التفصيلية اختيارية وتُحمّل عند الطلب. المسافات تقديرية بخط مستقيم.','Mapa detallado OpenStreetMap opcional, cargado a petición. Las distancias son estimaciones en línea recta.'][j]
  street_controls=f'<div class="health-street-control"><button type="button" id="health-street-map" aria-pressed="false">{streets}</button><p id="health-map-note">{note}</p></div>'
 return f'<section class="hub-map-section" aria-labelledby="hub-map-title"><div class="hub-map-title"><h2 id="hub-map-title">{ui[3]}</h2><div class="hub-map-tools"><span id="hub-map-count" class="discovery-sr-only" aria-live="polite">{n} / {len(rows)} · {ui[5]}</span><button type="button" class="hub-map-expand" id="hub-map-expand" aria-expanded="false" aria-controls="hub-map" data-expand="{expand}" data-collapse="{collapse}">{icon}<span>{expand}</span></button></div></div>{trip_controls(j,ls)}{street_controls}<div class="hub-map-legend"><span><i></i>{esc(C[k][2][j])}</span><span><i class="ref-dot"></i>{ui[6]}</span></div><div id="hub-map" role="region" aria-label="{ui[9]}"></div>'+ (f'<p class="hub-map-note">{ui[7]}</p>' if n<len(rows) else '')+f'<script type="application/json" id="hub-map-data">{js({"rows":rows,"landmarks":ls,"hotels":hotels,"tripUi":TRIP_UI[j],"ui":ui,"category":k,"streetTiles":"https://tile.openstreetmap.org/{z}/{x}/{y}.png" if k=="health" else None})}</script></section>'

ACTION_GLYPHS={
'map':'M12 21s7-6.1 7-12a7 7 0 1 0-14 0c0 5.9 7 12 7 12Z M12 7a2 2 0 1 0 0 4 2 2 0 1 0 0-4',
'walk':'M11 3a2 2 0 1 0 4 0 2 2 0 1 0-4 0M12 6l-3 5-3 2m6-7 3 5 4 1m-8 1 4 3 1 5m-5-8-2 5-3 3',
'share':'M18 8a3 3 0 1 0-3-3 3 3 0 0 0 3 3ZM6 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm12 7a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM9 11l6-4m-6 7 6 4'
}
def action_icon(k):
 return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+ACTION_GLYPHS[k]+'"/></svg>'
def category_list(j,k,items):
 ui=UI[j];rows=category_data(j,items)
 cards=[]
 for x in rows:
  star=x['stars'];starstr=([f'Hôtel {star} étoiles',f'{star}-star hotel',f'فندق {star} نجوم',f'Hotel de {star} estrellas'][j] if star else x['type'])
  amenities=''
  if k=='hotel':
   hf=hotelinfo.get(x['slug'],{}).get('facts',{})
   labels={'pool':['Piscine','Pool','المسبح','Piscina'],'wifi':['Wi-Fi','Wi-Fi','واي فاي','Wi-Fi'],'breakfast':['Petit-déjeuner','Breakfast','الفطور','Desayuno'],'parking':['Parking','Parking','موقف السيارات','Aparcamiento']}
   vals=['<li><strong>'+esc(labels[y][j])+' :</strong> '+esc(hf[y][j])+'</li>' for y in labels if y in hf]
   if vals:amenities='<ul class="hub-hotel-facts">'+''.join(vals)+'</ul>'
  elif x['summary']:
   amenities='<p class="hub-details">'+esc(x['summary'].replace(' • ',' · '))+'</p>'
  callbtn='';distbadge=''
  if k=='health':
   distbadge='<p class="hub-distance" data-trip-distance hidden></p>'
   if x.get('phone'):
    call_label=['Appeler','Call','اتصل','Llamar'][j];phone=re.sub(r'[^+0-9]','',x['phone']);callbtn=f'<a class="hub-call" href="tel:{esc(phone)}">{call_label}</a>'
  locbtn=f'<button class="hub-locate" type="button" data-hub-locate="{esc(x["slug"])}">{action_icon("map")}<span>{ui[3]}</span></button>' if x['coord'] else ''
  cards.append(f'<article class="hub-entry" data-hub-slug="{esc(x["slug"])}" data-hub-stars="{star or "unconfirmed"}" data-hub-kind="{esc(x["kind"])}" data-hub-cuisines="{esc(" ".join(x["cuisines"]))}" data-hub-features="{esc(" ".join(x["features"]))}" data-hub-search="{esc(x["n"]+" "+x["address"]+" "+x["type"]+" "+x["summary"])}"><div class="result-head"><div><p class="hub-kind">{esc(starstr)}</p><h3><a href="{x["url"]}">{esc(x["n"])}</a></h3></div></div><div><p class="hub-address">{esc(x["address"])}</p>{distbadge}{amenities}</div><div class="hub-actions"><a class="hub-profile" href="{x["url"]}">{ui[0]}</a>{callbtn}{locbtn}<a href="{esc(x["directions"])}" target="_blank" rel="noopener" data-trip-route="{esc(x["slug"])}">{action_icon("walk")}<span>{ui[1]}</span></a><button type="button" data-hub-share="{x["url"]}">{action_icon("share")}<span>{ui[2]}</span></button></div></article>')
 empty=['Aucun établissement ne correspond à ces critères.','No places match these filters.','لا توجد منشآت تطابق معايير البحث.','Ningún establecimiento coincide con estos filtros.'][j]
 label=C[k][2][j]
 return f'<section class="hub-list"><div class="result-list-head"><h2>{label} <span id="hub-list-count" aria-live="polite">{len(rows)}</span></h2><button type="button" class="trip-sort" id="trip-sort" hidden aria-pressed="false">{TRIP_UI[j][13]}</button></div><p class="hub-empty" id="hub-empty" hidden>{empty}</p><div class="hub-results">{"".join(cards)}</div></section>'

def cat_graph(j,k,items):
 u=hub(j,k)
 return {'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':ORIGIN+'/#website','url':ORIGIN+'/','name':'Guéliz Marrakech','inLanguage':LANG},{'@type':'CollectionPage','@id':ORIGIN+u+'#webpage','url':ORIGIN+u,'name':C[k][1][j],'description':C[k][3][j],'inLanguage':LANG[j],'isPartOf':{'@id':ORIGIN+'/#website'},'breadcrumb':{'@id':ORIGIN+u+'#breadcrumb'},'mainEntity':{'@id':ORIGIN+u+'#list'}},crumbs(j,u,C[k][2][j]),{'@type':'ItemList','@id':ORIGIN+u+'#list','numberOfItems':len(items),'itemListElement':[{'@type':'ListItem','position':i+1,'name':x['name'],'url':ORIGIN+new(j,x)} for i,x in enumerate(items)]}]}
def add_assets(s):
 s=s.replace('</head>','<link rel="stylesheet" href="/assets/leaflet.css"><link rel="stylesheet" href="/assets/category-hubs.css?v=healthgeo1"></head>',1) if '/assets/leaflet.css' not in s else s.replace('</head>','<link rel="stylesheet" href="/assets/category-hubs.css?v=decision2"></head>',1)
 return s.replace('</body>','<script src="/assets/leaflet.js" defer></script><script src="/assets/category-hubs.js?v=healthgeo1" defer></script></body>',1)
# Retain editorial category hero when present; use the current directory wrapper for new categories.
for j in range(4):
 for k in C:
  u=hub(j,k);items=sorted([d for d in active_data if d['category']==k],key=lambda d:d['name'].casefold())
  assert len(items)>=2,(k,len(items))
  s=rewrite(original.get(u,original[path_url(j,DIRECTORY[j])]))
  title=C[k][1][j];desc=C[k][3][j];alts=[hub(i,k) for i in range(4)]
  s=meta(s,title,desc,u,alts);s=lg(s,j,alts);s=setgraph(s,cat_graph(j,k,items))
  # Compact editorial introduction; preserve existing photographs, credits and local guides.
  photo=credit=advice=guides=''
  if u in original:
   m=re.search(r'<section class="section-hero">.*?</section>',s,re.S)
   if m:
    im=re.search(r'<img\b[^>]*>',m[0])
    if im:photo=im[0].replace('fetchpriority="high"','loading="lazy"')
   m=re.search(r'<p class="photo-credit">.*?</p>',s,re.S)
   if m:credit=m[0]
   m=re.search(r'<section class="editorial-advice">.*?</section>',s,re.S)
   if m:advice=m[0]
   guides=''.join(re.findall(r'<section class="nh-entry"[^>]*>.*?</section>',s,re.S))
  if k=="night":advice=nightlife_section(j,active_data,new)
  preserved=hub_intro(j,k,title,items,photo,credit)
  section='<div class="discovery-layout"><div class="discovery-sidebar">'+category_filters(j,k,items)+category_map(j,k,items)+'</div>'+category_list(j,k,items)+'</div>'+guides+advice+category_links(j,[x for x in C if x!=k])
  if k=='walk' and u in original:
   broader=[x for x in data if x['category'] in ('culture','hotel')]
   label=['À découvrir aussi','More to explore','اكتشف أيضاً','Descubre también'][j]
   section+=f'<section class="category-hubs"><h2>{label}</h2><nav aria-label="{label}">'+''.join(f'<a href="{new(j,x)}">{esc(x["name"])}</a>' for x in broader)+'</nav></section>'
  body=f'<main class="wrap category-hub" id="main">{navcrumb(j,u,C[k][2][j])}{preserved}{section}</main>'
  s=re.sub(r'<main\b[^>]*>.*?</main>',lambda m:body,s,count=1,flags=re.S)
  s=add_assets(s);write(u,s)
# Rewrite every non-profile original page, with clear crawlable category hubs on the
# homepages, all-address directory and the combined food landing.
hubset={hub(j,k) for j in range(4) for k in C}
profile_set=set(mapping)
for u,source in original.items():
 if u in profile_set or u in hubset:continue
 s=rewrite(source)
 j=next((i for i in [1,2,3] if u.startswith('/'+PREFIX[i])),0)
 if u=='/'+PREFIX[j]:
  pp=re.search(r'const data=(.*?);\nconst cats=',s,re.S);cc=re.search(r'const coords=([^;]*);',s)
  if pp and cc:
   rr=json.loads(pp[1]);gg=json.loads(cc[1]);pairs=[(r,g) for r,g in zip(rr,gg) if r['n']!='Akira Back The Rooftop M Avenue'];rr=[x[0] for x in pairs];gg=[x[1] for x in pairs]
   for i,x in enumerate(rr):
    if x['n'] in extra['businesses']:gg[i]=extra['businesses'][x['n']]['coordinates']
    if x['n']=='David Bloch Gallery':gg[i]=None
   s=s[:cc.start(1)]+js(gg)+s[cc.end(1):];s=s[:pp.start(1)]+js(rr)+s[pp.end(1):]
 if u=='/'+PREFIX[j] or u==path_url(j,DIRECTORY[j]):
  s=s.replace('</main>',category_links(j)+'</main>',1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/category-hubs.css?v=decision2"></head>',1)
 if u==path_url(j,['restaurants-cafes','food-and-drink','mataem-wa-maqahi','restaurantes-cafes'][j]):
  s=s.replace('</main>',category_links(j,['restaurant','cafe','night'])+'</main>',1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/category-hubs.css?v=decision2"></head>',1)
 write(u,s)
# Replace the old About modal/anchor with a localized crawlable About page.
ABOUT_PATHS=['/a-propos/','/en/about/','/ar/man-nahnou/','/es/quienes-somos/']
ABOUT_LABELS=['À propos','About us','من نحن','Quiénes somos']
ABOUT_OLD_COPY=['Une plateforme indépendante dédiée à Guéliz, à ses habitants, à ses visiteurs et à ses entreprises.','An independent platform dedicated to Guéliz, its residents, visitors and businesses.','منصة مستقلة تهتم بحي جليز، سكانه وزواره ومقاولاته.','Una plataforma independiente dedicada a Guéliz, sus residentes, visitantes y empresas.']
ABOUT_COPY=['Un regard marrakchi sur Guéliz, ses adresses et son actualité.','A Marrakchi perspective on Guéliz, its places and local life.','نظرة مراكشية على جليز وعناوينه ومستجداته.','Una mirada marraquechí a Guéliz, sus lugares y su actualidad.']
def about_footer(s,j,u):
 def patch(m):
  t=m[0].replace(ABOUT_OLD_COPY[j],ABOUT_COPY[j])
  t=re.sub(r'<a href="(?:/|/en/|/ar/|/es/)#about"[^>]*>.*?</a>',lambda _:f'<a href="{ABOUT_PATHS[j]}"'+(' aria-current="page"' if u==ABOUT_PATHS[j] else '')+f'>{ABOUT_LABELS[j]}</a>',t,flags=re.S)
  t=re.sub(r'<button id="about"[^>]*>.*?</button>',lambda _:f'<a id="about" href="{ABOUT_PATHS[j]}">{ABOUT_LABELS[j]}</a>',t,flags=re.S)
  return t
 s=re.sub(r'<footer\b[^>]*>.*?</footer>',patch,s,flags=re.S,count=1)
 # Homepage credits and old #about deep links remain functional. The anchor now navigates.
 s=re.sub(r"\$\('#about'\)\.addEventListener\('click',.*?;(?=\$\('#credits'\))",'',s,count=1,flags=re.S)
 s=s.replace('Un projet éditorial indépendant consacré au quartier. Les informations sont une sélection initiale et peuvent évoluer. Vérifiez les horaires, tarifs et événements auprès des établissements.','Guéliz Marrakech, une initiative indépendante dédiée au quartier.')
 s=s.replace('مشروع تحريري مستقل مخصص للحي. المعلومات مجموعة أولية قد تتغير. تحقق من المواعيد والأسعار والفعاليات مباشرة لدى المؤسسات.','جليز مراكش، مبادرة مستقلة مخصصة للحي.')
 s=s.replace('Un proyecto editorial independiente dedicado al barrio. La información es una selección inicial y puede cambiar. Consulta los horarios, precios y eventos con los establecimientos.','Guéliz Marrakech, una iniciativa independiente dedicada al barrio.')

 return s

# Include Hotels in editorial nav; retain existing navigation and use current mobile collapse.
hotel_nav=['Hôtels','Hotels','فنادق','Hoteles']
indexed=sorted((set(existing)-profile_set)|set(mapping.values())|hubset)
for u in indexed:
 s=read(u);j=next((i for i in [1,2,3] if u.startswith('/'+PREFIX[i])),0)
 # One unobtrusive navigation item, before food/restaurant link.
 h=hub(j,'hotel');link=f'<a href="{h}">{hotel_nav[j]}</a>'
 for pat in [r'(<nav class="nav"[^>]*>)(.*?)(</nav>)',r'(<nav id="menu"[^>]*>)(.*?)(</nav>)']:
  def patchnav(m):
   if f'href="{h}"' in m[2]:return m[0]
   a=re.search(r'</a>',m[2]);pos=a.end() if a else 0
   return m[1]+m[2][:pos]+link+m[2][pos:]+m[3]
  s=re.sub(pat,patchnav,s,count=1,flags=re.S)
 # All internal absolute URLs consistently use temporary host until domain launch.
 s=about_footer(s,j,u)
 if u in mapping.values():
  from public_hygiene import clean_profile
  s=clean_profile(s,u,ORIGIN)
  s=s.replace('href="/assets/catalog.css"','href="/assets/catalog.css?v=street3"')
 s=s.replace('/assets/community.js"','/assets/community.js?v=launch2"')
 if ORIGIN!=OLD_ORIGIN:s=s.replace(OLD_ORIGIN,ORIGIN)
 write(u,s)
from section_routes import prepare as prepare_sections,finish as finish_sections
prepare_sections(indexed,read,write,ORIGIN)
from local_updates import build as build_local_updates, news_sitemap
news_entries=build_local_updates(ROOT,ORIGIN,read,write,meta,lg,setgraph,graph,new,data,indexed,lastmod)
from smart_search import build as build_smart_search
build_smart_search(ROOT,ORIGIN,read,write,meta,lg,setgraph,active_data,new,row_facets,C,CUISINES,FEATURES,hotelinfo,DECISIONS,OFFERINGS,indexed,lastmod)
from live_programmes import build as build_live_programmes
build_live_programmes(ROOT,ORIGIN,read,write,data,new,indexed,graph,setgraph)
from pharmacy_page import build as build_pharmacy_page
build_pharmacy_page(ROOT,ORIGIN,read,write,meta,lg,setgraph,indexed,lastmod)
from hospital_hub import build as build_hospital_hub
build_hospital_hub(ORIGIN,read,write,meta,lg,setgraph,data,new,indexed,lastmod)
from venue_activity import build as build_venue_activity
build_venue_activity(ROOT,ORIGIN,read,write,data,new,graph,setgraph)
finish_sections(ROOT,ORIGIN,read,write,indexed,lastmod,all_redirects,json.loads((ROOT/'catalog/neighbourhood.json').read_text())['events'],json.loads((ROOT/'catalog/local-news.json').read_text()))
from home_illustration import build as build_home_illustration
build_home_illustration(ROOT,read,write)
from home_discovery import build as build_home_discovery
build_home_discovery(ROOT,read,write,active_data,new,hub,indexed)
from site_legal import build as build_site_legal
build_site_legal(ORIGIN,read,write,meta,lg,setgraph,indexed,lastmod)
from home_launch_polish import build as build_home_launch_polish
build_home_launch_polish(ROOT,read,write,indexed,hub)
from home_city_routes import build as build_city_routes
build_city_routes(ROOT,read,write)
from seo_quality import audit_apply
audit_apply(indexed,read,write,graph,setgraph,data)
from property_hub import build as build_property_hub
build_property_hub(ROOT,ORIGIN,read,write,meta,lg,setgraph,crumbs)
from remove_archive_photos import build as remove_archive_photos
remove_archive_photos(ROOT,read,write,indexed,graph,setgraph)
from worship import build as build_worship
build_worship(ROOT,ORIGIN,read,write,meta,lg,setgraph,indexed,lastmod)
build_m_avenue_related(ROOT,ORIGIN,read,write,meta,lg,setgraph,indexed,lastmod)
from modern_experience import build as build_modern_experience
build_modern_experience(ROOT,ORIGIN,read,write,meta,lg,setgraph,crumbs,navcrumb,indexed,lastmod)
# Private Services is retired at the owner's request. Keep archived source/records
# but never publish its four pages, links, or standalone sitemap entries.
RETIRED_PRIVATE_SERVICES={'/services-prives/','/en/private-services/','/ar/khadamat-khassa/','/es/servicios-privados/'}
for retired in RETIRED_PRIVATE_SERVICES:
 if retired in indexed:indexed.remove(retired)
 lastmod.pop(retired,None)
 # Static CDN can retain old objects when a file vanishes. Replace it with a
 # non-indexed, content-free permanent navigation to the matching homepage.
 j=next((i for i in [1,2,3] if retired.startswith('/'+PREFIX[i])),0)
 destination='/' + PREFIX[j]
 msg=['Page retirée.','Page removed.','تمت إزالة الصفحة.','Página retirada.'][j]
 write(retired,f'<!doctype html><html lang="{LANG[j]}" dir="{"rtl" if j==2 else "ltr"}"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta http-equiv="refresh" content="0;url={destination}"><link rel="canonical" href="{ORIGIN+destination}"><title>{msg}</title></head><body><a href="{destination}">{msg}</a></body></html>')
retired_links=re.compile(r'<a\b[^>]*href="(?:https://guelizmarrakech\.com)?(?:'+ '|'.join(re.escape(x) for x in sorted(RETIRED_PRIVATE_SERVICES)) +r')(?:[?#][^"]*)?"[^>]*>.*?</a>',re.S)
for route in indexed:
 page=read(route)
 page=retired_links.sub('',page)
 # The earlier desktop menu repair remains independent of the retired page.
 page=page.replace(' data-private-services-nav','')
 page=re.sub(r'(<nav\\b[^>]*class="nav")',r'\\1 data-compact-nav',page,count=1)
 page=page.replace('</head>','<link rel="stylesheet" href="/assets/navigation-responsive.css?v=1"></head>',1)
 write(route,page)

# Keep account and all public community form routes on the canonical origin.
ACCOUNT_ROUTES={slug(d['name']):{LANG[j]:new(j,d) for j in range(4)} for d in data}
(OUT/'assets/account-place-routes.json').write_text(json.dumps(ACCOUNT_ROUTES,ensure_ascii=False,separators=(',',':')))
REVIEW_TAX=json.loads((ROOT/'catalog/review-taxonomy.json').read_text())
REVIEW_TYPES={v:k for k,g in REVIEW_TAX['groups'].items() for v in g['types']}
import sys
sys.path.insert(0,str(ROOT/'community'))
from review_details import rating_layout
REVIEW_TAX['places']={d['slug']:{'name':d['name'],'group':REVIEW_TYPES.get(d['type'],'general'),'type':d['type'],'categoryLabel':d['types'],'urls':[new(j,d) for j in range(4)],'ratingLayout':rating_layout(d['slug'])} for d in data}
(OUT/'assets/review-schema.json').write_text(json.dumps(REVIEW_TAX,ensure_ascii=False,separators=(',',':')))
# Listing reviews only need translated display labels, not every establishment's form.
(OUT/'assets/review-display.json').write_text(json.dumps({k:REVIEW_TAX[k] for k in ('labels','questions','answer_choices','answer_scales','rating_labels') if k in REVIEW_TAX},ensure_ascii=False,separators=(',',':')))

ACCOUNT_COPY={}
for j,home in enumerate(['/','/en/','/ar/','/es/']):
 m=re.search(r'<script type="application/json" id="community-copy">.*?</script>',read(home),re.S)
 assert m,('missing community translations',home)
 ACCOUNT_COPY[LANG[j]]=m[0]
HOST_ALIASES=('https://gueliz-community.onrender.com',OLD_ORIGIN)
def canonical_hosts(s):
 for host in HOST_ALIASES:
  s=s.replace(host,ORIGIN).replace(urllib.parse.quote(host,safe=''),urllib.parse.quote(ORIGIN,safe=''))
 return s
# Final shared rhythm and account styles, after all individual component styles.
for u in indexed:
 s=read(u);s=re.sub(r'/assets/home-autocomplete\.js\?v=[^"\']+', '/assets/home-autocomplete.js?v=5', s);s=re.sub(r'/assets/smart-search\.js\?v=[^"\']+', '/assets/smart-search.js?v=health18', s)
 if '/assets/home-autocomplete.js?v=5' in s or '/assets/smart-search.js?v=health18' in s:
  s=re.sub(r'(<script[^>]+src="/assets/(?:home-autocomplete|smart-search)\.js[^>]+></script>)',r'<script src="/assets/health-search-intents.js?v=1" defer></script>\1',s,count=1)
 if '/assets/smart-search.js?v=health18' in s:s=s.replace('</head>','<link rel="stylesheet" href="/assets/hospital-hub.css?v=2"></head>',1)
 lang=next((LANG[i] for i in [1,2,3] if u.startswith('/'+PREFIX[i])),LANG[0])
 s=s.replace("</head>",'<link rel="stylesheet" href="/assets/site-rhythm.css?v=4"><link rel="stylesheet" href="/assets/account-menu.css?v=6"></head>',1)
 if 'id="community-copy"' not in s:s=s.replace('</body>',ACCOUNT_COPY[lang]+'</body>',1)
 if not re.search(r'<script[^>]+src="/assets/community\.js(?:\?[^"]*)?"',s):
  s=s.replace('</body>','<script defer src="/assets/community.js?v=fast1"></script></body>',1)
 else:s=re.sub(r'/assets/community\.js(?:\?[^"]*)?"','/assets/community.js?v=fast1"',s)
 if u in mapping.values() and u.startswith(MAV_PARENT[LANG.index(lang)]) and u!=MAV_PARENT[LANG.index(lang)]:s=s.replace('/assets/community.js?v=fast1','/assets/community.js?v=mav-location-1')
 if u in mapping.values() and 'data-action="save"' not in s:
  save_label={'fr':'Enregistrer','en':'Save','ar':'حفظ','es':'Guardar'}[lang]
  save_button='<button type="button" class="community-action account-save-place" data-action="save" aria-pressed="false" aria-label="'+save_label+'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M6 4h12v17l-6-4-6 4z"/></svg><span>'+save_label+'</span></button>'
  s=re.sub(r'(<button\b[^>]*data-action="like"[^>]*>.*?</button>)',lambda m:m[1]+save_button,s,count=1,flags=re.S)
 if u in mapping.values():
  # Start the live, per-visitor request while the HTML is still parsing.
  # Never persist personalized or moderated content in shared caches.
  place_id=re.search(r'data-place="([a-z0-9-]+)"',s).group(1)
  early='<script>(function(){const get=(url,cache)=>fetch(url,{credentials:"same-origin",cache,headers:{Accept:"application/json"}}).then(r=>{if(!r.ok||!r.headers.get("content-type")?.includes("application/json"))throw Error("offline");return r.json()}).catch(()=>null);window.GuelizInitialPlace={slug:'+js(place_id)+',data:get("/api/places/'+place_id+'","no-store"),labels:get("/assets/review-display.json?v=1","no-cache")};})();</script>'
  s=s.replace('<head>','<head>'+early,1)
  loading={'fr':'Chargement…','en':'Loading…','ar':'جارٍ التحميل…','es':'Cargando…'}[lang]
  s=re.sub(r'(<div id="review-list">).*?(</div>)',r'\1<p class="quiet" role="status">'+loading+r'</p>\2',s,count=1,flags=re.S)
  s=re.sub(r'(<p id="photo-status"[^>]*>).*?(</p>)',r'\1'+loading+r'\2',s,count=1,flags=re.S)
  s=re.sub(r'<button\b[^>]*data-action="follow"[^>]*>.*?</button>', '',s,flags=re.S)
  s=re.sub(r'(<div class="community-bar">.*?)(<button\b[^>]*data-action="photo"[^>]*>.*?</button>)(.*?</div>)',r'\1\3',s,count=1,flags=re.S)
  question_title={'fr':'Questions et réponses','en':'Questions and answers','ar':'الأسئلة والأجوبة','es':'Preguntas y respuestas'}[lang]
  qhtml='<section id="business-questions" class="information-section"><div class="section-head"><h2>'+question_title+'</h2></div><div id="business-qa-content" aria-live="polite"></div></section>'
  pubhtml='<section class="business-publications information-section" data-owner-publications="'+place_id+'" hidden></section>'
  s=s.replace('<section id="reviews"',pubhtml+qhtml+'<section id="reviews"',1)
  s=s.replace('<a href="#reviews">','<a href="#business-questions">'+question_title+'</a><a href="#reviews">',1)
  from profile_contribution_order import reorder_profile_contributions
  s=reorder_profile_contributions(s)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/account-portal.css?v=2"></head>',1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/community-impact.css?v=1"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/community-impact.js?v=1"></script><script defer src="/assets/business-qa.js?v=2"></script></body>',1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/review-experience.css?v=9"><link rel="stylesheet" href="/assets/photo-gallery.css?v=4"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/photo-gallery.js?v=impact1"></script><script defer src="/assets/review-experience.js?v=impact1"></script></body>',1)
 if 'class="today-panel"' in s:
  s=s.replace('<div class="today-confirmed">','<section class="business-publications" data-owner-publications="today" hidden></section><div class="today-confirmed">',1)
 if 'data-owner-publications=' in s:
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/business-publications.css?v=1"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/business-publications.js?v=1"></script></body>',1)
 if 'data-action="account"' not in s and '<div class="tools">' in s:
  label={'fr':'Compte','en':'Account','ar':'حسابي','es':'Cuenta'}[lang]
  b='<button type="button" class="accountbtn" data-action="account" aria-label="'+label+'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></svg><span>'+label+'</span></button>'
  s=s.replace('<div class="tools">','<div class="tools">'+b,1)
 write(u,canonical_hosts(s))
from account_pages import build as build_account_pages
build_account_pages(OUT,ORIGIN,read,write,indexed)
# Full-page contribution composer; it is not a public review or indexed duplicate.
review_routes={'fr':('/contribuer/avis/','Contribuer à Guéliz'),'en':('/en/contribute/review/','Contribute to Guéliz'),'ar':('/ar/mosahama/taqyim/','ساهم في جليز'),'es':('/es/contribuir/resena/','Contribuye a Guéliz')}
for lng,(route,title) in review_routes.items():
 shell=f'''<!doctype html><html lang="{lng}" dir="{'rtl' if lng=='ar' else 'ltr'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>{title} | Guéliz Marrakech</title><link rel="icon" href="/assets/gueliz-icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/editorial.css"><link rel="stylesheet" href="/assets/catalog.css?v=street3"><link rel="stylesheet" href="/assets/account-menu.css?v=6"><link rel="stylesheet" href="/assets/review-experience.css?v=9"></head><body class="review-contribution-page"><main id="review-page" data-review-page aria-live="polite"></main>{ACCOUNT_COPY[lng]}<script defer src="/assets/community.js?v=fast1"></script><script defer src="/assets/review-experience.js?v=fast1"></script></body></html>'''
 write(route,shell)

# Seasonal decoration is a passive, self-expiring browser layer, not a content or layout change.
holiday_count=0
for holiday_path in OUT.rglob('*.html'):
 holiday_html=holiday_path.read_text(encoding='utf-8')
 if '</head>' not in holiday_html or '</body>' not in holiday_html or re.search(r'<meta[^>]+http-equiv=["\']?refresh',holiday_html,re.I):continue
 if '/assets/holiday-2026.js' in holiday_html:continue
 holiday_html=holiday_html.replace('</head>','<link rel="stylesheet" href="/assets/holiday-2026.css?v=2"></head>',1)
 holiday_html=holiday_html.replace('</body>','<script defer src="/assets/holiday-2026.js?v=2"></script></body>',1)
 holiday_path.write_text(holiday_html,encoding='utf-8');holiday_count+=1
print(f'Holiday decoration attached to {holiday_count} viewable pages.')
# Legacy HTML and generated assets cannot expose infrastructure host names either.
for path in OUT.rglob('*'):
 if path.is_file() and path.suffix in {'.html','.js','.json','.xml','.txt'}:
  value=path.read_text(encoding='utf-8')
  cleaned=canonical_hosts(value)
  if cleaned!=value:path.write_text(cleaned,encoding='utf-8')

# Rebuild sitemap from canonical HTML and reciprocal localized alternate links only.
S='http://www.sitemaps.org/schemas/sitemap/0.9';X='http://www.w3.org/1999/xhtml';ET.register_namespace('',S);ET.register_namespace('xhtml',X)
root=ET.Element('{'+S+'}urlset')
for u in indexed:
 s=read(u);m=re.search(r'<link rel="canonical" href="([^"]+)">',s);assert m and m[1]==ORIGIN+u,(u,m[1] if m else None)
 elem=ET.SubElement(root,'{'+S+'}url');ET.SubElement(elem,'{'+S+'}loc').text=ORIGIN+u
 lm=lastmod.get(u) or ('2026-12-24' if u in hubset else '')
 if lm:ET.SubElement(elem,'{'+S+'}lastmod').text=lm
 for l,url in re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">',s):
  ET.SubElement(elem,'{'+X+'}link',{'rel':'alternate','hreflang':l,'href':url})
ET.ElementTree(root).write(OUT/'sitemap.xml',encoding='utf-8',xml_declaration=True)
(OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n')
news_sitemap(ROOT,ORIGIN,news_entries)
m_avenue_location.apply_public(OUT,{file(new(j,d)) for j in range(4) for d in data if is_m_avenue(d)})
# The user-approved masthead is shared across ordinary listings, while nested
# M Avenue profiles and the destination finder retain their dedicated experience.
from profile_masthead import apply as apply_profile_mastheads
from worship import PLACES as WORSHIP_PLACES, url as worship_url, SCHEMA as WORSHIP_SCHEMA
from m_avenue_profiles import MUSEUM_PATHS
apply_profile_mastheads(ROOT,indexed,read,write,
 {new(j,d):d['slug'] for j in range(4) for d in data},
 set(MAV_PARENT),
 {worship_url(j,d):(j,WORSHIP_SCHEMA[d['type']]) for d in WORSHIP_PLACES for j in range(4)},
 {u:j for j,u in enumerate(MUSEUM_PATHS)})
for d in data:
 if d.get('formerVenue'):
  for j in range(4):
   u=new(j,d);write(u,former_page(read(u),j))
from arabic_spelling import normalize_public
normalize_public(OUT)
from analytics_consent import build as build_analytics_consent
build_analytics_consent(indexed,read,write)
from editorial_voice import build as build_editorial_voice
build_editorial_voice(ROOT,indexed)
# Private build artifacts (not published) for later HTTP redirect rule configuration.
(ROOT/'catalog/architecture-redirects.json').write_text(json.dumps([{'source':old,'destination':new,'type':'redirect'} for old,new in sorted(all_redirects.items())],ensure_ascii=False,indent=2))
print(f'Validated canonical routes for {len(data)} establishments in four languages, {len(hubset)} category pages, {len(indexed)} sitemap URLs, {len(all_redirects)} legacy redirect pages.')

# Treat a build with invalid indexable pages or stale profile links as a failed release.
from html.parser import HTMLParser
class Audit(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.canonical=[];self.alts={};self.title='';self.in_title=False;self.desc=[];self.h1=0;self.anchors=[];self.ld=[];self.ldbuf=None;self.robots=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
  elif tag=='link' and a.get('rel')=='alternate' and a.get('hreflang'):self.alts[a['hreflang']]=a.get('href')
  elif tag=='meta' and a.get('name')=='description':self.desc.append(a.get('content',''))
  elif tag=='meta' and a.get('name')=='robots':self.robots.append(a.get('content',''))
  elif tag=='h1':self.h1+=1
  elif tag=='title':self.in_title=True
  elif tag=='a' and a.get('href'):self.anchors.append(a['href'])
  elif tag=='script' and a.get('type')=='application/ld+json':self.ldbuf=''
 def handle_data(self,d):
  if self.in_title:self.title+=d
  if self.ldbuf is not None:self.ldbuf+=d
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
  if tag=='script' and self.ldbuf is not None:self.ld.append(json.loads(self.ldbuf));self.ldbuf=None
audit={};seen_titles=set();seen_descriptions=set()
for u in indexed:
 a=Audit();html_page=read(u);a.feed(html_page);audit[u]=a
 assert not retired_links.search(html_page),('Retired private-services link',u)
 if u in mapping.values():
  assert not any(esc(x) in html_page for v in ADVICE.values() for x in v),('Generic category advice in profile',u)
  if u in {new(j,d) for d in data if d.get('formerVenue') for j in range(4)}:
   assert 'mav-profile-header' in html_page and 'data-action="review"' not in html_page and 'data-action="save"' not in html_page and '/nama-rooftop/' in html_page,('Historical profile must not advertise current contribution or booking',u)
  else:
    assert 'class="side-info"' in html_page and 'data-action="review"' in html_page and 'data-action="save"' in html_page and '/assets/review-experience.js' in html_page,('Profile is missing the current contribution layout',u)
  if 'class="profile-correction"' in html_page:
   action_order=[html_page.index(x) for x in ('id="reviews"','id="business-questions"','class="profile-correction"')]
   assert action_order==sorted(action_order),('Contribution order',u)
   for recommendation in ('id="local-connections"','class="information-section related"'):
    if recommendation in html_page:assert html_page.index(recommendation)>action_order[-1],('Recommendations before member actions',u,recommendation)
 assert a.canonical==[ORIGIN+u] and a.h1==1 and a.title.strip() and len(a.desc)==1 and a.desc[0].strip(),('SEO metadata',u)
 assert set(a.alts)==set(LANG+['x-default']),('Invalid hreflang',u)
 assert 'noindex' not in ' '.join(a.robots).lower(),('Noindex canonical page',u)
 # The three Latin-script homepage translations deliberately share the exact brand name.
 brand_home=u in ('/','/en/','/es/') and a.title=='Guéliz Marrakech'
 assert (a.title not in seen_titles or brand_home) and a.desc[0] not in seen_descriptions,('Duplicate SEO metadata',u)
 assert a.title!='Guéliz Marrakech' or brand_home,('Brand title reserved to homepages',u)
 seen_titles.add(a.title);seen_descriptions.add(a.desc[0])
 assert a.ld and all(isinstance(g,dict) and g.get('@graph') for g in a.ld),('JSON-LD missing or invalid',u)
 for x in a.anchors:
  if x.startswith(ORIGIN+'/'):x=x[len(ORIGIN):]
  if x.startswith('/') and not x.startswith('//'):
   url=urllib.parse.urlparse(x).path
   assert url not in all_redirects,('Legacy internal link',u,url)
   assert url in indexed or (OUT/url.lstrip('/')).is_file() or url=='/site-contact' or re.fullmatch(r'/(?:correction|owner)/[a-z0-9-]+',url) or re.fullmatch(r'/real-estate/(?:offer|search|listings|photo/[a-f0-9]{32})',url),('Broken internal link',u,url)
for u,a in audit.items():
 for v in a.alts.values():
  x=urllib.parse.urlparse(v).path
  assert x in audit and ORIGIN+u in audit[x].alts.values(),('Hreflang reciprocity',u,v)
print('SEO build audit passed: all canonicals, titles, descriptions, headings, language alternates, JSON-LD and internal links.')


# Explicitly overwrite old retained CDN objects without putting them in discovery.
from retired_editorial import build as retire_editorial
retire_editorial(ROOT,indexed)
