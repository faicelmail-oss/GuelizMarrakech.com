"""Rebuild the four homepage hero sections and map inputs without rewriting catalogue profiles."""
from pathlib import Path
import re,json,html
ROOT=Path(__file__).resolve().parents[1]; pub=ROOT/'public'
languages=['fr','en','ar','es'];dirs=['adresses','places','dalil','lugares']
copies=[
('Marrakech · Maroc','Guéliz','Restaurants, boutiques, galeries, hôtels, sorties et services : retrouvez les adresses du quartier sur la carte.','Voir les établissements','Dans les rues de Guéliz','Avenue du quartier','Carte de Guéliz','établissements localisés','Carte indisponible. Retrouvez les itinéraires dans les fiches.','Carte réelle · relief stylisé','Toutes les adresses'),
('Marrakech · Morocco','Guéliz','Find restaurants, shops, galleries, hotels, nightlife and everyday services across Marrakech’s modern quarter.','Browse places','On the streets of Guéliz','A neighbourhood avenue','Map of Guéliz','places mapped','Map unavailable. Directions remain available on each profile.','Real map · stylised buildings','All places'),
('مراكش · المغرب','كيليز','من المطاعم والمقاهي إلى المتاجر والفنادق والمعارض والخدمات؛ اكتشف عناوين الحي على الخريطة.','جميع العناوين','من شوارع كيليز','أحد شوارع الحي','خريطة كيليز','عنوان على الخريطة','الخريطة غير متاحة. تجد رابط الاتجاهات في بطاقة كل مكان.','خريطة حقيقية · مبانٍ بتصميم ثلاثي الأبعاد','جميع العناوين'),
('Marrakech · Marruecos','Guéliz','Restaurantes, tiendas, galerías, hoteles, ocio y servicios: localiza los establecimientos del barrio en el mapa.','Ver establecimientos','Por las calles de Guéliz','Una avenida del barrio','Mapa de Guéliz','lugares localizados','Mapa no disponible. Cada ficha incluye indicaciones.','Mapa real · edificios estilizados','Todos los lugares')]
replacements=[
{'Restaurants, culture, sorties &amp; vie locale':'Restaurants, commerces, culture et sorties','Restaurants, culture, sorties & vie locale':'Restaurants, commerces, culture et sorties','À vivre à Guéliz.':'Le quartier, côté adresses.','Un quartier qui se découvre à table, à pied, dans ses lieux d\'art et au fil des rencontres.':'Restaurants, galeries et jardins à découvrir.','Marrakech se vit aussi ici.':'Le visage moderne de Marrakech.','Les soirées, les rendez-vous culturels et les sorties qui font vivre Marrakech.':'Les soirées, les rendez-vous culturels et les sorties à Marrakech.','Guéliz après le soleil.':'Guéliz après la tombée de la nuit.','Immobilier &amp; vie quotidienne':'Logement & immobilier','Vivre à Guéliz.':'Acheter, louer, s’installer.','Vous faites vivre Guéliz ?':'Votre établissement à Guéliz ?','présentez votre activité et contribuez à la vie du quartier.':'présentez votre activité aux habitants et aux visiteurs.','Vivre ici':'Immobilier'},
{'Life in Guéliz.':'Out and about in Guéliz.','The places, people and ideas shaping Marrakech’s new town.':'Restaurants, galleries and green spaces worth exploring.','Property &amp; everyday life':'Homes & property','Live in Guéliz.':'Find your next address.','Living here':'Property'},
{'عيش أجواء كيليز':'أماكن تستحق الزيارة','شوارع تجارية نابضة بالحياة':'شوارع تجارية','العقار والحياة اليومية':'السكن والعقار','أجواء مراكش كما يعيشها أهلها اليوم':'معالم مراكش الحديثة'},
{'La vida en Guéliz.':'Planes y rincones de Guéliz.','Inmobiliaria y vida cotidiana':'Vivienda e inmobiliaria','Vivir en Guéliz.':'Comprar, alquilar e instalarse.','disfrutar de la vida cultural de Marrakech':'descubrir la programación cultural de Marrakech','Vivir aquí':'Inmobiliaria'}]
coords=json.loads((ROOT/'catalog/map_coordinates.json').read_text())
for j,l in enumerate(languages):
 p=pub/('' if l=='fr' else l)/'index.html';s=p.read_text();c=copies[j];e=html.escape
 # Preserve JSON-LD, canonical, hreflang, all crawlable links and content outside hero.
 for a,b in replacements[j].items():s=s.replace(a,b)
 link=('/' if l=='fr' else '/'+l+'/')+dirs[j]+'/'
 hero=f'''<section class="hero district-hero"><div class="hero-copy"><div><div class="eyebrow">{c[0]}</div><h1>{c[1]}<span style="color:#ffdc5d">.</span></h1><p>{c[2]}</p><a class="primary" href="{link}">{c[3]} <span aria-hidden="true">↗</span></a></div><div class="hero-scenes"><figure><img src="/assets/street.webp" alt="{c[4]}" fetchpriority="high"><figcaption>{c[4]}</figcaption></figure><figure><img src="/assets/avenue.webp" alt="{c[5]}" loading="eager"><figcaption>{c[5]}</figcaption></figure></div></div><div class="district-panel"><div class="district-head"><div><h2>{c[6]}</h2><small id="district-count" data-label="{c[7]}">{c[9]}</small></div><button id="district-mode" class="district-mode" type="button" aria-label="2D / 3D">3D</button></div><div id="district-filters"></div><div id="map" role="region" aria-label="{c[6]}" data-unavailable="{c[8]}"></div><div class="district-foot"><span>{c[9]}</span><a href="{link}">{c[10]} →</a></div></div></section>'''
 s=re.sub(r'<section class="hero(?: district-hero)?">.*?</section>',lambda m:hero,s,count=1,flags=re.S)
 s=re.sub(r'<div class="map-wrap"><div id="map".*?</div></div>', '',s,count=1,flags=re.S)
 s=s.replace('<div class="finder">','<div class="finder district-finder">')
 s=s.replace('<link rel="stylesheet" href="/assets/catalog.css">','<link rel="stylesheet" href="/assets/catalog.css"><link rel="stylesheet" href="/assets/district.css">') if '/assets/district.css' not in s else s
 s=s.replace('<script src="/assets/leaflet.js"></script>','<script src="/assets/leaflet.js"></script><script src="/assets/district-map.js"></script>') if '/assets/district-map.js' not in s else s
 if '/assets/district-map.js' not in s:raise Exception('map script not inserted')
 data=json.loads(re.search(r'const data=(.*?);\nconst cats=',s,re.S)[1]);old=json.loads(re.search(r'const coords=(.*?);',s)[1])
 for k,d in enumerate(data):
  if d['n'] in coords and old[k] is None:old[k]=coords[d['n']]['coordinates']
 s=re.sub(r'const coords=.*?;',lambda m:'const coords='+json.dumps(old)+';',s,count=1)
 s=re.sub(r'function setupMap\(\).*?\nfunction updateMap\(list\).*?\n', 'function setupMap(){GuelizDistrict.setup(coords);GuelizDistrict.filters(cats,languageIndex,key=>filter(key,false))}\nfunction updateMap(list){GuelizDistrict.update(list,data);document.querySelectorAll("[data-map-filter]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mapFilter===active)))}\n',s,count=1,flags=re.S)
 assert s.count('id="map"')==1 and 'GuelizDistrict.setup' in s
 p.write_text(s)
 print(l,len(data),sum(x is not None for x in old))
