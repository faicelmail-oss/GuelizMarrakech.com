"""Current programme shared by the venue page and the existing What's New hub."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import html,json,re
from collections import defaultdict
HEAD=['Séances à venir','Upcoming screenings','العروض المقبلة','Próximas proyecciones']
ON=['Au programme','What’s on','البرنامج الحالي','Qué hay']
OFFICIAL=['Programme officiel','Official programme','البرنامج الرسمي','Programa oficial']
CHECK=['Horaires annoncés par le cinéma ; vérifiez la séance avant de vous déplacer.','Showtimes announced by the cinema; confirm your screening before visiting.','المواعيد وفق برنامج السينما؛ تحقق من العرض قبل الذهاب.','Horarios anunciados por el cine; confirma la sesión antes de ir.']
STALE=['Consultez le programme officiel pour les dernières séances.','See the official programme for the latest screenings.','راجع البرنامج الرسمي لمعرفة آخر العروض.','Consulta el programa oficial para las últimas proyecciones.']
BOOK=['Réserver','Book','احجز','Reservar']
FILM=['Film et affiche officielle','Film and official poster','الفيلم والملصق الرسمي','Película y cartel oficial']
CAT=['Filtrer les événements','Filter events','تصفية الفعاليات','Filtrar eventos']
ALL=['Tous','All','الكل','Todos']
LABELS={'nightlife':['Vie nocturne','Nightlife','السهر','Vida nocturna'],'cinema':['Cinéma','Cinema','سينما','Cine'],'exhibition':['Expositions','Exhibitions','معارض','Exposiciones'],'food':['Restaurants et soirées','Dining and special evenings','مطاعم وسهرات','Restaurantes y cenas'],'music':['Musique et concerts','Music and concerts','موسيقى وحفلات','Música y conciertos'],'comedy':['Humour et spectacles','Comedy and shows','كوميديا وعروض','Comedia y espectáculos'],'sports':['Sport','Sports','رياضة','Deportes'],'other':['Rencontres et événements','Talks and events','لقاءات وفعاليات','Encuentros y eventos']}
from section_routes import AGENDA as HUBS,NEWS as NEWS_HUBS,NEWS_LABEL,AGENDA_LABEL,section_links
def e(s):return html.escape(str(s),quote=True)
def language_label(x,j):
 return {'Arabe sous-titré FR':['Arabe, sous-titres français','Arabic, French subtitles','العربية، ترجمة فرنسية','Árabe con subtítulos en francés']}.get(x,[x]*4)[j]
def active(d):
 now=datetime.now(ZoneInfo('Africa/Casablanca'));expiry=datetime.fromisoformat(d['expires'])
 return [x for x in d['screenings'] if datetime.fromisoformat(x['starts'])>now] if expiry>now else []
def posters(rows,j,hub_url=None):
 films={}
 for x in rows:
  if x.get('poster_url'):films.setdefault(x['film_url'],[]).append(x)
 if not films:return ''
 tiles=[]
 for url,items in films.items():
  x=items[0];end=max(z['starts'] for z in items)
  dest=hub_url+'#cinema-programme' if hub_url else url
  tiles.append(f'<a href="{e(dest)}" data-poster-until="{e(end)}" class="programme-poster"><img src="{e(x["poster_url"])}" alt="{e(x["title"])}" width="160" height="240" loading="lazy" decoding="async" referrerpolicy="no-referrer"><span>{e(x["title"])}</span></a>')
 return '<div class="programme-posters">'+''.join(tiles)+'</div>'
def cinema_block(d,j,hub=False):
 rows=active(d);dates=defaultdict(list)
 for x in rows:dates[x['starts'][:10]].append(x)
 body=[]
 for k,v in sorted(dates.items()):
  out=[]
  for x in v:
   time=x['starts'][11:16];lang=language_label(x['language'],j)
   if x.get('duration'):lang+=' · '+x['duration']
   out.append(f'<li data-screening-start="{e(x["starts"])}"><time datetime="{e(x["starts"])}">{e(time)}</time><div><a class="programme-film" href="{e(x["film_url"])}" title="{e(FILM[j])}">{e(x["title"])}</a><small>{e(lang)}</small></div><a href="{e(x["booking_url"])}" class="programme-book">{e(BOOK[j])}</a></li>')
  body.append(f'<details class="programme-day"{" open" if not body else ""}><summary><time datetime="{e(k)}" data-local-date>{e(k)}</time> <span>({len(v)})</span></summary><ul>{"".join(out)}</ul></details>')
 stale=f'<p class="programme-stale"{" hidden" if body else ""}>{e(STALE[j])}</p>'
 return f'<section class="information-section cinema-programme" id="cinema-programme" data-programme-category="cinema" data-expiry="{e(d["expires"])}"><div class="programme-head"><h2>{e(HEAD[j])}</h2><a href="{e(d["source"])}">{e(OFFICIAL[j])}</a></div><p class="quiet">{e(CHECK[j])}</p>{posters(rows,j)}<div class="programme-days">{"".join(body)}</div>{stale}</section>'
def build(root,origin,read,write,data,new,indexed,graph,setgraph):
 d=json.loads((root/'catalog/cinema-programme.json').read_text());place=next(x for x in data if x['slug']==d['slug'])
 events=json.loads((root/'catalog/neighbourhood.json').read_text())['events']
 def category(x):
  if x.get('discoveryCategory'):return x['discoveryCategory']
  return {'ExhibitionEvent':'exhibition','FoodEvent':'food','MusicEvent':'music','ComedyEvent':'comedy','DanceEvent':'music'}.get(x.get('type','ExhibitionEvent'),'other')
 for j,h in enumerate(HUBS):
  url=new(j,place);s=read(url);m=re.search(r'<section\b[^>]*id="about"[^>]*>.*?</section>',s,re.S);assert m
  block=cinema_block(d,j)
  s=s[:m.end()]+block+s[m.end():]
  s=re.sub(r'(<nav class="section-nav"[^>]*>.*?<a href="#about">.*?</a>)',lambda m:m[1]+f'<a href="#cinema-programme">{e(HEAD[j])}</a>',s,count=1,flags=re.S)
  # Semantic screening information tied to the verified cinema entity. Official promotional poster references, no fabricated prices or availability.
  g=graph(s);location=origin+new(0,place)+'#place'
  business=next((x for x in g['@graph'] if x.get('@id')==location),None)
  nodes=[]
  for x in active(d):
   sid=origin+url+'#screening-'+x['starts'].replace(':','').replace('+','-')
   n={'@type':'MovieScreening','@id':sid,'name':x['title'],'startDate':x['starts'],'location':{'@id':location},'workPresented':{'@type':'Movie','name':x['title'],'url':x['film_url']},'url':x['booking_url']}
   if x.get('poster_url'):n['workPresented']['image']=x['poster_url']
   if x['language']=='VF':n['inLanguage']='fr'
   if x['language']=='VOSTFR':n['subtitleLanguage']='fr'
   if x['language']=='Arabe sous-titré FR':n['inLanguage']='ar';n['subtitleLanguage']='fr'
   nodes.append(n)
  if business and nodes:business['subjectOf']=[{'@id':x['@id']} for x in nodes]
  g['@graph'].extend(nodes);s=setgraph(s,g)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/live-programmes.css?v=2"></head>',1).replace('</body>','<script src="/assets/live-programmes.js?v=2" defer></script></body>',1);write(url,s)
  s=read(h);cats=set(category(x) for x in events)|{'cinema'};options='<option value="all">'+e(ALL[j])+'</option>'+''.join(f'<option value="{k}">{e(LABELS[k][j])}</option>' for k in LABELS if k in cats)
  filter_ui=f'<div class="programme-filter"><label for="programme-category">{e(CAT[j])}</label><select id="programme-category">{options}</select></div>'
  # Shared cinema data rendered once as a concise upcoming preview plus exact venue link.
  rows=active(d);nexts=rows[:3];next_items=''.join(f'<li data-screening-start="{e(x["starts"])}"><time datetime="{e(x["starts"])}" data-local-datetime>{e(x["starts"][:16].replace("T"," "))}</time> · {e(x["title"])} <span>({e(language_label(x["language"],j))})</span></li>' for x in nexts)
  cinema=f'<section class="nh-live-cinema" data-programme-category="cinema" data-expiry="{e(d["expires"])}"><h2>{e(LABELS["cinema"][j])} · <a href="{e(url)}#cinema-programme">Cinéma Le Colisée</a></h2>{posters(rows,j,url)}<ul class="programme-days">{next_items}</ul><p class="programme-stale"{" hidden" if next_items else ""}>{e(STALE[j])}</p><a href="{e(url)}#cinema-programme">{e(HEAD[j])}</a></section>'
  marker='<section class="nh-events"';s=s.replace(marker,filter_ui+cinema+marker,1)
  for x in events:
   s=s.replace(f'<article class="nh-event" id="{x["id"]}"',f'<article class="nh-event" data-programme-category="{category(x)}" id="{x["id"]}"')
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/live-programmes.css?v=2"></head>',1).replace('</body>','<script src="/assets/live-programmes.js?v=2" defer></script></body>',1);
  from whats_on import redesign,WHAT_TITLE,WHAT_DESC
  s=redesign(root,s,j,d,url);g=graph(s)
  for n in g["@graph"]:
   if n.get("@type")=="CollectionPage":n["name"]=WHAT_TITLE[j];n["description"]=WHAT_DESC[j]
  write(h,setgraph(s,g))
