"""Image-first local discovery. Existing event URLs, content, and schema remain valid."""
from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
import html,json,re
from live_programmes import LABELS,active,HEAD,STALE,language_label
from section_routes import AGENDA as HUBS,NEWS as NEWS_HUBS,NEWS_LABEL,AGENDA_LABEL,section_links
LEAF=['evenement/','event/','hadath/','evento/']
from seo_quality import WHAT_H1 as TITLE,WHAT_LEAD as LEAD,WHAT_TITLE,WHAT_DESC
from gueliz_today import panel, COPY as TODAY_COPY
FEATURE=['À découvrir','In the spotlight','في الواجهة','Destacado']
NOW=['En ce moment et bientôt','Happening now and coming up','الآن وقريباً','Ahora y próximamente']
NEWS=['Nouveautés','Local updates','مستجدات','Novedades']
PERIOD=[['Tout','Aujourd’hui','7 prochains jours','Archives'],['All upcoming','Today','Next 7 days','Archive'],['كل ما هو قادم','اليوم','الأيام السبعة المقبلة','الأرشيف'],['Próximamente','Hoy','Próximos 7 días','Archivo']]
CAT=['Catégorie','Category','الفئة','Categoría']
ALL=['Tout','All','الكل','Todo']
DATE=['Quand ?','When?','متى؟','¿Cuándo?']
SEARCH=['Rechercher une sortie','Find something to do','ابحث عن نشاط','Buscar un plan']
EMPTY=['Aucun résultat pour cette sélection.','No matches for this selection.','لا توجد نتائج لهذا الاختيار.','No hay resultados para esta selección.']
DETAIL=['En savoir plus','See details','التفاصيل','Ver detalles']
ARCH=['Archives','Archive','الأرشيف','Archivo']
CINEMA=['À l’affiche','Now showing','في السينما','En cartelera']
MOVIE=['Voir toutes les séances','See all showtimes','عرض جميع المواعيد','Ver todas las sesiones']
MONTHS=[['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'],['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],['يناير','فبراير','مارس','أبريل','ماي','يونيو','يوليوز','غشت','شتنبر','أكتوبر','نونبر','دجنبر'],['ene','feb','mar','abr','may','jun','jul','ago','sept','oct','nov','dic']]
def e(v):return html.escape(str(v),quote=True)
def pick(v,j):return v[j] if isinstance(v,list) else v
def cat(x):
 if x.get('discoveryCategory'):return x['discoveryCategory']
 if 'booklore' in x['id']:return 'other'
 return {'ExhibitionEvent':'exhibition','FoodEvent':'food','MusicEvent':'music','ComedyEvent':'comedy','DanceEvent':'music'}.get(x.get('type','ExhibitionEvent'),'other')
def cats_for(x):
 primary=cat(x)
 return [primary,'music'] if primary=='nightlife' and x.get('type')=='MusicEvent' else [primary]
def labeldate(s,j): 
 t=date.fromisoformat(s);return f'{t.day} {MONTHS[j][t.month-1]}'
def times(x,j):
 start=x['start'];end=x['end'];out=f'<time datetime="{e(start)}">{e(labeldate(start,j))}</time>'
 if end!=start:out+=' – '+f'<time datetime="{e(end)}">{e(labeldate(end,j))}</time>'
 if x.get('startTime'):out+=' · '+e(x['startTime'])
 return out
def event_card(x,v,j,h):
 url=h+LEAF[j]+x['id']+'/';title=pick(x['title'],j);c=cat(x)
 category_values=' '.join(cats_for(x))
 pic=(f'<a class="wo-art" href="{e(url)}" aria-label="{e(title)}"><img src="{e(x["image"])}" alt="{e(pick(x.get("imageAlt",title),j))}" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>' if x.get('image') else '')
 if x.get('imageIllustrative'):
  pic+='<p class="wo-image-context">'+e(pick(x['imageAlt'],j))+'</p>'
 attrs=(' data-wo-hold="true"' if x.get('discoveryHold') else '')+timed_attributes(x)
 return f'<article class="wo-card{" wo-no-art" if not pic else ""}" id="{e(x["id"])}" data-wo-item data-cat="{c}" data-cats="{e(category_values)}" data-start="{e(x["start"])}" data-end="{e(x["end"])}"{attrs}>{pic}<div class="wo-card-info"><p class="wo-meta"><span>{e(LABELS[c][j])}</span><span>{times(x,j)}</span></p><h3><a href="{e(url)}">{e(title)}</a></h3><p class="wo-venue">{e(pick(x.get("venueLabel",v["name"]),j))}</p><p class="wo-excerpt">{e(x["description"][j])}</p></div></article>'
def timed_attributes(x):
 return ''.join(f' data-{attr}="{e(x[key])}"' for key,attr in [('startTime','start-time'),('endTime','end-time'),('discoveryEndTime','discovery-end-time')] if x.get(key))
def discovery_past(x,now):
 # The editorial discovery cutoff is not a public event closing time.
 today=now.date().isoformat()
 cutoff=x.get('endTime') or x.get('discoveryEndTime')
 return bool(x.get('discoveryHold') or x['end']<today or (x['end']==today and cutoff and now.strftime('%H:%M')>=cutoff))
def redesign(root,s,j,d,url):
 data=json.loads((root/'catalog/neighbourhood.json').read_text());articles=json.loads((root/'catalog/local-news.json').read_text());h=HUBS[j]
 now=datetime.now(ZoneInfo('Africa/Casablanca'));today=now.date().isoformat()
 def group(x):return 'archive' if discovery_past(x,now) else 'current' if x['start']<=today else 'upcoming'
 current=[x for x in data['events'] if group(x)!='archive'];arch=[x for x in data['events'] if group(x)=='archive']
 current.sort(key=lambda x:(group(x)!='current',x['end'] if group(x)=='current' else x['start']))
 arch.sort(key=lambda x:x['end'],reverse=True)
 lead=''
 featured=next((x for x in sorted(current,key=lambda x:(x['start']<today,x['start'])) if x.get('image') and not x.get('imageIllustrative')),None)
 if featured:
  u=h+LEAF[j]+featured['id']+'/';title=pick(featured['title'],j);art=featured['image']
  picture=f'<a href="{e(u)}" class="wo-feature-art"><img src="{e(art)}" alt="{e(pick(featured.get("imageAlt",title),j))}" fetchpriority="high" decoding="async" referrerpolicy="no-referrer"></a>'
  lead=f'<article class="wo-feature" data-wo-feature data-cat="{cat(featured)}" data-start="{e(featured["start"])}" data-end="{e(featured["end"])}"{timed_attributes(featured)}>{picture}<div class="wo-feature-copy"><p class="wo-eyebrow">{e(FEATURE[j])} · {times(featured,j)}</p><h2><a href="{e(u)}">{e(title)}</a></h2><p>{e(featured["description"][j])}</p><a class="wo-feature-link" href="{e(u)}">{e(DETAIL[j])}</a></div></article>'
 cats={c for x in data['events'] for c in cats_for(x)}|{'cinema'}
 catnames={'all':ALL[j],**{k:LABELS[k][j] for k in LABELS}}
 catbuttons=''.join(f'<button type="button" data-wo-cat="{k}" aria-pressed="{"true" if k=="all" else "false"}">{e(catnames[k])}</button>' for k in ['all','cinema','exhibition','food','music','nightlife','comedy','sports','other'] if k=='all' or k in cats)
 opts=''.join(f'<option value="{k}"{" selected" if k=="today" else ""}>{e(v)}</option>' for k,v in zip(['all','today','week','archive'],PERIOD[j]))
 controls=f'<div class="wo-controls"><div class="wo-categories" aria-label="{e(CAT[j])}">{catbuttons}</div><div class="wo-tools"><label><span>{e(DATE[j])}</span><select id="wo-period">{opts}</select></label><label class="wo-search"><span class="wo-sr">{e(SEARCH[j])}</span><input type="search" id="wo-search" placeholder="{e(SEARCH[j])}"></label></div></div>'
 films=defaultdict(list)
 for x in active(d):films[x['film_url']].append(x)
 cards=[]
 for url0,items in films.items():
  x=items[0];pic=f'<img src="{e(x["poster_url"])}" alt="{e(x["title"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer">' if x.get('poster_url') else ''
  dates=''.join(f'<time datetime="{e(z["starts"])}" data-wo-screening="{e(z["starts"])}">{e(z["starts"][:16].replace("T"," "))}</time>' for z in items)
  cards.append(f'<article class="wo-film" data-wo-film data-last="{e(max(z["starts"] for z in items))}"><a href="{e(url)}#cinema-programme">{pic}<h3>{e(x["title"])}</h3></a><p>{e(language_label(x["language"],j))}{" · "+e(x["duration"]) if x.get("duration") else ""}</p><div class="wo-film-times">{dates}</div></article>')
 cinema=f'<section class="wo-cinema" data-wo-cinema data-expiry="{e(d["expires"])}"><div class="wo-section-head"><div><p class="wo-eyebrow">Cinéma Le Colisée</p><h2>{e(CINEMA[j])}</h2></div><a href="{e(url)}#cinema-programme">{e(MOVIE[j])}</a></div><div class="wo-film-grid">{"".join(cards)}</div><p class="wo-cinema-stale" {"hidden" if cards else ""}>{e(STALE[j])}</p></section>'
 def grid(xs):return ''.join(event_card(x,data['venues'][x['venue']],j,h).replace('<article class=', '<article hidden class=',1) if x['start']>today else event_card(x,data['venues'][x['venue']],j,h) for x in xs)
 discovery=f'<section class="wo-discovery"><div class="wo-section-head"><h2 id="wo-list-title">{e(NOW[j])}</h2></div><div class="wo-grid" id="wo-grid">{grid(current)}</div><p id="wo-empty" role="status" hidden>{e(EMPTY[j])}</p></section>'
 archives=f'<details class="wo-archive" id="wo-archive"><summary>{e(ARCH[j])}</summary><div class="wo-grid">{grid(arch)}</div></details>'
 crumbs=re.search(r'<nav class="breadcrumb">.*?</nav>',s,re.S);assert crumbs
 body=crumbs[0]+f'<header class="wo-head"><h1>{e(TODAY_COPY[j][0])}</h1><p>{e(TODAY_COPY[j][1])}</p></header>'+panel(j,url)+lead+controls+discovery+cinema+archives
 m=re.search(r'<main id="main" class="wrap neighbourhood">.*?</main>',s,re.S);assert m
 s=s[:m.start()]+'<main id="main" class="wrap neighbourhood wo-page">'+body+'</main>'+s[m.end():]
 s=s.replace('<script src="/assets/neighbourhood-events.js" defer></script>','').replace('<script src="/assets/live-programmes.js?v=2" defer></script>','')
 s=s.replace('</head>','<link rel="stylesheet" href="/assets/whats-on.css?v=2"><link rel="stylesheet" href="/assets/gueliz-today.css?v=1"></head>',1).replace('</body>','<script src="/assets/whats-on.js?v=7" defer></script></body>',1)
 # Match the title and description to genuinely broader coverage, not only exhibitions.
 s=re.sub(r'<title>.*?</title>',lambda m:'<title>'+e(WHAT_TITLE[j])+'</title>',s,count=1)
 for attr,key,val in [('name','description',WHAT_DESC[j]),('property','og:title',WHAT_TITLE[j]),('property','og:description',WHAT_DESC[j]),('name','twitter:title',WHAT_TITLE[j]),('name','twitter:description',WHAT_DESC[j])]:
  s=re.sub(r'<meta '+attr+'="'+key+'" content="[^"]*">',lambda m:f'<meta {attr}="{key}" content="{e(val)}">',s,count=1)
 return s
