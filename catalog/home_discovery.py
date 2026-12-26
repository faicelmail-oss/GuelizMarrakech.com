"""One homepage assembled from the current real directory, program and news data."""
import re,json,html
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import defaultdict
from urllib.parse import urlencode
from decision_data import STREETS
from section_routes import AGENDA,NEWS,eventpaths,storypaths
from smart_search import PATHS
from venue_activity import end_at
from live_programmes import active
from whats_on import cat,labeldate,LABELS
HOME=['/','/en/','/ar/','/es/']
EXPLORE=['/decouvrir/','/en/explore/','/ar/iktachif/','/es/descubrir/']
ABOUT=['/a-propos/','/en/about/','/ar/man-nahnou/','/es/quienes-somos/']
TEXT=[
 {'search':'Que cherchez-vous à Guéliz ?','searchDesc':'Un restaurant, un hôtel, une boutique ou un service : décrivez votre besoin, même sans connaître le nom de l’établissement.','examples':['Restaurant marocain avec options végétariennes','Hôtel avec piscine','Espace de coworking'],'near':'Recherche par lieu ou à proximité','agenda':'Sorties et événements','agendaDesc':'Concerts, expositions, rencontres, soirées et séances à venir.','allEvents':'Tout l’agenda','cinema':'À l’affiche au Colisée','allCinema':'Toutes les séances','news':'Actualités de Guéliz','newsDesc':'Ouvertures, projets et changements dans le quartier.','allNews':'Toutes les actualités','streets':'Guéliz, rue par rue','streetDesc':'Découvrez les commerces, restaurants, services et repères de chaque rue.','allStreets':'Découvrir le quartier','directory':'Toutes les adresses de Guéliz','directoryDesc':'Retrouvez les établissements par nom ou par activité, avec leurs fiches détaillées.','about':'Guéliz Marrakech','aboutDesc':'Le site indépendant consacré aux commerces, lieux, événements et services de Guéliz et de ses environs dans l’arrondissement.','aboutLink':'À propos de nous','further':'Profitez aussi des atouts du quartier','feature':['Guide des restaurants','Préparer votre séjour','Entreprises et services'],'noevents':'Consultez l’agenda pour les dernières annonces.','noCinema':'Consultez le cinéma pour les prochaines séances.','photo':'Illustration du projet'},
 {'search':'What are you looking for in Guéliz?','searchDesc':'A restaurant, hotel, store, or service: describe what you need, even if you don’t know its name.','examples':['Moroccan restaurant with vegetarian options','Hotel with a pool','Coworking space'],'near':'Search by place or near you','agenda':'What’s on in Guéliz','agendaDesc':'Live music, nightlife, exhibitions, book talks, and upcoming screenings.','allEvents':'See the full calendar','cinema':'Now showing at Le Colisée','allCinema':'See all showtimes','news':'Guéliz News','newsDesc':'Openings, projects, and changes around the neighborhood.','allNews':'All local news','streets':'Guéliz, street by street','streetDesc':'Explore stores, restaurants, services, and landmarks along individual streets.','allStreets':'Explore the neighborhood','directory':'Find a local business or place','directoryDesc':'Browse local places by name or activity and open their detailed profiles.','about':'Guéliz Marrakech','aboutDesc':'An independent local resource covering businesses, places, events, and services across Guéliz and the surrounding arrondissement.','aboutLink':'About us','further':'More ways to explore','feature':['Restaurants','Plan a stay','Businesses and services'],'noevents':'See the calendar for the latest announcements.','noCinema':'Visit the cinema profile for the latest screenings.','photo':'Project illustration'},
 {'search':'عمّ تبحث في جليز؟','searchDesc':'مطعم أو فندق أو متجر أو خدمة: صف ما تحتاج إليه حتى لو لم تعرف اسم المكان.','examples':['مطعم مغربي يقدم أطباقاً نباتية','فندق بمسبح','فضاء عمل مشترك'],'near':'البحث حسب الموقع أو بالقرب منك','agenda':'فعاليات جليز','agendaDesc':'حفلات موسيقية وسهرات ومعارض ولقاءات ثقافية وعروض سينمائية مقبلة.','allEvents':'جميع الفعاليات','cinema':'يعرض حالياً في سينما الكوليزي','allCinema':'جميع مواعيد العروض','news':'أخبار جليز','newsDesc':'افتتاحات ومشاريع ومستجدات تهم الحي.','allNews':'جميع الأخبار','streets':'اكتشف شوارع جليز','streetDesc':'تعرف على المحلات والمطاعم والخدمات والمعالم في كل شارع.','allStreets':'اكتشف الحي','directory':'عناوين ومؤسسات جليز','directoryDesc':'تصفح العناوين بالاسم أو النشاط واطلع على تفاصيل كل مكان.','about':'جليز مراكش','aboutDesc':'مبادرة مستقلة للتعريف بمحلات ومؤسسات وأماكن وخدمات وفعاليات جليز والمناطق المجاورة ضمن المقاطعة.','aboutLink':'من نحن','further':'اكتشف المزيد','feature':['المطاعم','خطط لإقامتك','المؤسسات والخدمات'],'noevents':'راجع برنامج الفعاليات للاطلاع على آخر المستجدات.','noCinema':'راجع صفحة السينما لمعرفة العروض المقبلة.','photo':'صورة توضيحية للمشروع'},
 {'search':'¿Qué buscas en Guéliz?','searchDesc':'Un restaurante, hotel, tienda o servicio: describe lo que necesitas aunque no conozcas su nombre.','examples':['Restaurante marroquí con opciones vegetarianas','Hotel con piscina','Espacio de coworking'],'near':'Buscar por ubicación o cerca de ti','agenda':'Agenda de Guéliz','agendaDesc':'Conciertos, vida nocturna, exposiciones, encuentros culturales y proyecciones.','allEvents':'Ver toda la agenda','cinema':'En cartelera en Le Colisée','allCinema':'Ver todas las sesiones','news':'Noticias de Guéliz','newsDesc':'Aperturas, proyectos y cambios en el barrio.','allNews':'Todas las noticias','streets':'Guéliz, calle por calle','streetDesc':'Explora las tiendas, restaurantes, servicios y lugares de referencia de cada calle.','allStreets':'Descubrir el barrio','directory':'Encuentra comercios y lugares','directoryDesc':'Busca establecimientos por nombre o actividad y consulta sus fichas detalladas.','about':'Guéliz Marrakech','aboutDesc':'Un recurso local independiente dedicado a los negocios, lugares, eventos y servicios de Guéliz y su entorno dentro del distrito.','aboutLink':'Quiénes somos','further':'Más formas de explorar','feature':['Restaurantes','Planifica tu estancia','Negocios y servicios'],'noevents':'Consulta la agenda para ver los últimos anuncios.','noCinema':'Consulta la ficha del cine para conocer las próximas sesiones.','photo':'Ilustración del proyecto'}
]
def e(v):return html.escape(str(v),quote=True)
def pick(v,j):return v[j] if isinstance(v,list) else v
def match(main,pattern):
 m=re.search(pattern,main,re.S)
 if not m:raise ValueError(pattern)
 return m[0]
def head(title,desc,link,label):
 return f'<div class="hd-section-head"><div><h2>{e(title)}</h2><p>{e(desc)}</p></div><a class="hd-more" href="{e(link)}">{e(label)}</a></div>'
def date_text(x,j):
 a=labeldate(x['start'],j);b=labeldate(x['end'],j)
 return a+(f' – {b}' if x['end']!=x['start'] else '')+(f' · {x["startTime"]}' if x.get('startTime') else '')
def build(root,read,write,data,new,hub,indexed):
 nh=json.loads((root/'catalog/neighbourhood.json').read_text());news=json.loads((root/'catalog/local-news.json').read_text());film=json.loads((root/'catalog/cinema-programme.json').read_text());places={d['slug']:d for d in data}
 now=datetime.now(ZoneInfo('Africa/Casablanca'))
 current=sorted([x for x in nh['events'] if not x.get('discoveryHold') and x.get('image') and end_at(x)>now],key=lambda x:(x['start']<now.date().isoformat(),x['start'],x.get('startTime','')))
 # Diversify by activity instead of publishing a grid dominated by a single venue.
 featured=[]
 for group in ('other','nightlife','exhibition','food','comedy','music'):
  x=next((x for x in current if cat(x)==group and x not in featured),None)
  if x:featured.append(x)
 for x in current:
  if len(featured)>=6:break
  if x not in featured:featured.append(x)
 # Up to six in markup, display only four nonexpired at a time; refresh on client.
 for j,u in enumerate(HOME):
  t=TEXT[j];s=read(u);main=match(s,r'<main id="main">.*?</main>')
  hero=match(main,r'<section class="hero district-hero illustrated-hero">.*?</section>')
  quick=match(main,r'<div class="quicknav">.*?</div>')
  categories=match(main,r'<section class="category-hubs">.*?</section>')
  search=match(main,r'<section class="wrap smart-home">.*?</section>')
  search=search.replace('class="wrap smart-home"','class="smart-home hd-search"')
  search=re.sub(r'<h2>.*?</h2>',f'<h2>{e(t["search"])}</h2>',search,count=1)
  search=re.sub(r'<p>.*?</p>',f'<p>{e(t["searchDesc"])}</p>',search,count=1)
  examples=''.join(f'<a href="{e(PATHS[j]+"?"+urlencode({"q":q}))}">{e(q)}</a>' for q in t['examples'])
  search=search.replace('</section>',f'<div class="hd-queries">{examples}<a class="hd-near" href="{PATHS[j]}">{e(t["near"])}</a></div></section>')
  directory=match(main,r'<section class="directory" id="adresses">.*?</section>')
  directory=re.sub(r'(<div class="section-title">)<h2[^>]*>.*?</h2><p[^>]*>.*?</p>',lambda m:m[1]+f'<h2>{e(t["directory"])}</h2><p>{e(t["directoryDesc"])}</p>',directory,count=1,flags=re.S)
  living=match(main,r'<section class="section wrap" id="vivre">.*?</section>')
  business=match(main,r'<section class="business" id="business">.*?</section>')
  cards=[]
  for i,x in enumerate(featured):
   title=pick(x['title'],j);v=nh['venues'][x['venue']];path=eventpaths(x)[j];alt=pick(x.get('imageAlt',title),j)
   art=f'<img src="{e(x["image"])}" alt="{e(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
   if x.get('imageIllustrative'):art+=f'<small class="hd-caption">{e(alt)}</small>'
   cards.append(f'<article class="hd-event" data-home-event data-home-until="{end_at(x).isoformat()}"{" hidden" if i>=4 else ""}><a class="hd-media" href="{e(path)}">{art}</a><p class="hd-meta">{e(LABELS[cat(x)][j])} · {e(date_text(x,j))}</p><h3><a href="{e(path)}">{e(title)}</a></h3><p class="hd-venue">{e(v["name"])}</p></article>')
  event_section=f'<section class="wrap hd-section" id="agenda">{head(t["agenda"],t["agendaDesc"],AGENDA[j],t["allEvents"])}<div class="hd-event-grid">{"".join(cards)}</div><p data-home-events-empty{" hidden" if cards else ""}>{e(t["noevents"])}</p></section>'
  # Current cinema films are the same verified snapshot as the venue and calendar.
  films=defaultdict(list)
  for x in active(film):films[x['film_url']].append(x)
  cinema=new(j,places[film['slug']])+'#cinema-programme'
  filmcards=[]
  for _,rows in films.items():
   x=rows[0];end=max(z['starts'] for z in rows)
   if not x.get('poster_url'):continue
   filmcards.append(f'<article data-home-film data-home-until="{e(end)}"><a class="hd-film-poster" href="{e(cinema)}"><img src="{e(x["poster_url"])}" alt="{e(x["title"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a><h3><a href="{e(cinema)}">{e(x["title"])}</a></h3><p>{e(x["language"])}</p><div>'+''.join(f'<time datetime="{e(z["starts"])}" data-home-screening="{e(z["starts"])}">{e(z["starts"][:16].replace("T"," "))}</time>' for z in rows)+'</div></article>')
  cin=f'<section class="wrap hd-section hd-cinema" data-home-cinema data-home-expiry="{e(film["expires"])}">{head(t["cinema"],"",cinema,t["allCinema"])}<div class="hd-film-grid">{"".join(filmcards)}</div><p data-home-cinema-empty{" hidden" if filmcards else ""}>{e(t["noCinema"])}</p></section>'
  nrows=[]
  for a in sorted(news,key=lambda x:x['published'],reverse=True)[:3]:
   title=a['title'][j];path=storypaths(a)[j];ev=next((x for x in nh['events'] if x['id']==a.get('event')),None);img=a.get('image') or (ev.get('image') if ev else None)
   alt=pick(a.get('imageAlt',title),j);art=f'<a class="hd-news-media" href="{e(path)}"><img src="{e(img)}" alt="{e(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>' if img else ''
   if a.get('imageIllustrative'):art+=f'<small class="hd-caption">{e(pick(a.get("imageCaption",t["photo"]),j))}</small>'
   nrows.append(f'<article>{art}<div><p class="hd-meta">{e(pick(a.get("newsCategory",t["news"]),j))} · {e(labeldate(a["published"][:10],j))}</p><h3><a href="{e(path)}">{e(title)}</a></h3><p>{e(a["lead"][j])}</p></div></article>')
  newssection=f'<section class="wrap hd-section hd-news">{head(t["news"],t["newsDesc"],NEWS[j],t["allNews"])}<div class="hd-news-grid">{"".join(nrows)}</div></section>'
  explore=hub(j,'walk')
  streetlinks=''.join(f'<a href="{e(paths[j])}">{e(labels[j])}</a>' for _,__,paths,labels in STREETS if paths[j] in indexed)
  street=f'<section class="wrap hd-section hd-streets" id="decouvrir">{head(t["streets"],t["streetDesc"],explore,t["allStreets"])}<nav aria-label="{e(t["streets"])}">{streetlinks}</nav></section>'
  about=f'<section class="wrap hd-about"><div><h2>{e(t["about"])}</h2><p>{e(t["aboutDesc"])}</p></div><a class="hd-more" href="{ABOUT[j]}">{e(t["aboutLink"])}</a></section>'
  result='<main id="main" class="hd-home"><div class="wrap">'+hero+quick+search+categories+'</div>'+event_section+cin+newssection+street+directory+living+business+about+'</main>'
  s=s.replace(main,result,1).replace('</head>','<link rel="stylesheet" href="/assets/home-discovery.css?v=1"></head>',1).replace('</body>','<script defer src="/assets/home-discovery.js?v=1"></script></body>',1)
  write(u,s)
