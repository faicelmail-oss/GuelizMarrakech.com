"""Image-first local discovery. Existing event URLs, content, and schema remain valid."""
from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
import html,json,re
from live_programmes import LABELS,active,HEAD,STALE
HUBS=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
LEAF=['evenement/','event/','hadath/','evento/']
TITLE=['Que se passe-t-il à Guéliz ?','What’s on in Guéliz','ماذا يجري في كيليز؟','Qué pasa en Guéliz']
LEAD=['Sorties, cinéma, expositions, rencontres, ouvertures et soirées à Marrakech. Retrouvez ce qui se passe à Guéliz et préparez votre prochaine sortie.','Find films, exhibitions, talks, new openings and special evenings across Guéliz, Marrakech. See what’s happening and plan your next outing.','السينما والمعارض واللقاءات والافتتاحات والسهرات في كيليز بمراكش. اكتشف ما يجري في الحي وخطط لخرجتك المقبلة.','Cine, exposiciones, encuentros, aperturas y noches especiales en Guéliz, Marrakech. Descubre qué está pasando y planifica tu próxima salida.']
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
 if 'booklore' in x['id']:return 'other'
 return {'ExhibitionEvent':'exhibition','FoodEvent':'food','MusicEvent':'music','ComedyEvent':'comedy','DanceEvent':'music'}.get(x.get('type','ExhibitionEvent'),'other')
def labeldate(s,j): 
 t=date.fromisoformat(s);return f'{t.day} {MONTHS[j][t.month-1]}'
def times(x,j):
 start=x['start'];end=x['end'];out=f'<time datetime="{e(start)}">{e(labeldate(start,j))}</time>'
 if end!=start:out+=' – '+f'<time datetime="{e(end)}">{e(labeldate(end,j))}</time>'
 if x.get('startTime'):out+=' · '+e(x['startTime'])
 return out
def event_card(x,v,j,h):
 url=h+LEAF[j]+x['id']+'/';title=pick(x['title'],j);c=cat(x)
 pic=(f'<a class="wo-art" href="{e(url)}" aria-label="{e(title)}"><img src="{e(x["image"])}" alt="{e(pick(x.get("imageAlt",title),j))}" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>' if x.get('image') else '')
 if x.get('imageIllustrative'):
  pic+='<p class="wo-image-context">'+e(pick(x['imageAlt'],j))+'</p>'
 attrs=''.join(' data-'+k.replace('Time','-time')+'="'+e(x[k])+'"' for k in ['startTime','endTime'] if x.get(k))
 return f'<article class="wo-card{" wo-no-art" if not pic else ""}" id="{e(x["id"])}" data-wo-item data-cat="{c}" data-start="{e(x["start"])}" data-end="{e(x["end"])}"{attrs}>{pic}<div class="wo-card-info"><p class="wo-meta"><span>{e(LABELS[c][j])}</span><span>{times(x,j)}</span></p><h3><a href="{e(url)}">{e(title)}</a></h3><p class="wo-venue">{e(v["name"])}</p><p class="wo-excerpt">{e(x["description"][j])}</p></div></article>'
def redesign(root,s,j,d,url):
 data=json.loads((root/'catalog/neighbourhood.json').read_text());articles=json.loads((root/'catalog/local-news.json').read_text());h=HUBS[j]
 now=datetime.now(ZoneInfo('Africa/Casablanca'));today=now.date().isoformat()
 def group(x):return 'archive' if x['end']<today or (x['end']==today and x.get('endTime') and now.strftime('%H:%M')>=x['endTime']) else 'current' if x['start']<=today else 'upcoming'
 current=[x for x in data['events'] if group(x)!='archive'];arch=[x for x in data['events'] if group(x)=='archive']
 current.sort(key=lambda x:(group(x)!='current',x['end'] if group(x)=='current' else x['start']))
 arch.sort(key=lambda x:x['end'],reverse=True)
 a=articles[0] if articles else None
 lead=''
 if a:
  ev=next((x for x in data['events'] if x['id']==a['event']),None)
  art=ev.get('image') if ev else None;u=h+a['id']+'/'
  picture=f'<a href="{e(u)}" class="wo-feature-art"><img src="{e(art)}" alt="{e(a["title"][j])}" fetchpriority="high" decoding="async" referrerpolicy="no-referrer"></a>' if art else ''
  lead=f'<article class="wo-feature" data-wo-feature data-cat="news" data-published="{e(a["published"][:10])}">{picture}<div class="wo-feature-copy"><p class="wo-eyebrow">{e(FEATURE[j])} · {e(labeldate(a["published"][:10],j))}</p><h2><a href="{e(u)}">{e(a["title"][j])}</a></h2><p>{e(a["lead"][j])}</p><a class="wo-feature-link" href="{e(u)}">{e(DETAIL[j])}</a></div></article>'
 cats={cat(x) for x in data['events']}|{'cinema'}|({'news'} if articles else set())
 catnames={'all':ALL[j],**{k:LABELS[k][j] for k in LABELS},'news':NEWS[j]}
 catbuttons=''.join(f'<button type="button" data-wo-cat="{k}" aria-pressed="{"true" if k=="all" else "false"}">{e(catnames[k])}</button>' for k in ['all','cinema','exhibition','food','music','comedy','other','news'] if k=='all' or k in cats)
 opts=''.join(f'<option value="{k}">{e(v)}</option>' for k,v in zip(['all','today','week','archive'],PERIOD[j]))
 controls=f'<div class="wo-controls"><div class="wo-categories" aria-label="{e(CAT[j])}">{catbuttons}</div><div class="wo-tools"><label><span>{e(DATE[j])}</span><select id="wo-period">{opts}</select></label><label class="wo-search"><span class="wo-sr">{e(SEARCH[j])}</span><input type="search" id="wo-search" placeholder="{e(SEARCH[j])}"></label></div></div>'
 films=defaultdict(list)
 for x in active(d):films[x['film_url']].append(x)
 cards=[]
 for url0,items in films.items():
  x=items[0];pic=f'<img src="{e(x["poster_url"])}" alt="{e(x["title"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer">' if x.get('poster_url') else ''
  dates=''.join(f'<time datetime="{e(z["starts"])}" data-wo-screening="{e(z["starts"])}">{e(z["starts"][:16].replace("T"," "))}</time>' for z in items)
  cards.append(f'<article class="wo-film" data-wo-film data-last="{e(max(z["starts"] for z in items))}"><a href="{e(url)}#cinema-programme">{pic}<h3>{e(x["title"])}</h3></a><p>{e(x["language"])}{" · "+e(x["duration"]) if x.get("duration") else ""}</p><div class="wo-film-times">{dates}</div></article>')
 cinema=f'<section class="wo-cinema" data-wo-cinema data-expiry="{e(d["expires"])}"><div class="wo-section-head"><div><p class="wo-eyebrow">Cinéma Le Colisée</p><h2>{e(CINEMA[j])}</h2></div><a href="{e(url)}#cinema-programme">{e(MOVIE[j])}</a></div><div class="wo-film-grid">{"".join(cards)}</div><p class="wo-cinema-stale" {"hidden" if cards else ""}>{e(STALE[j])}</p></section>'
 def grid(xs):return ''.join(event_card(x,data['venues'][x['venue']],j,h) for x in xs)
 discovery=f'<section class="wo-discovery"><div class="wo-section-head"><h2 id="wo-list-title">{e(NOW[j])}</h2></div><div class="wo-grid" id="wo-grid">{grid(current)}</div><p id="wo-empty" role="status" hidden>{e(EMPTY[j])}</p></section>'
 archives=f'<details class="wo-archive" id="wo-archive"><summary>{e(ARCH[j])}</summary><div class="wo-grid">{grid(arch)}</div></details>'
 crumbs=re.search(r'<nav class="breadcrumb">.*?</nav>',s,re.S);assert crumbs
 body=crumbs[0]+f'<header class="wo-head"><h1>{e(TITLE[j])}</h1><p>{e(LEAD[j])}</p></header>'+lead+controls+discovery+cinema+archives
 m=re.search(r'<main id="main" class="wrap neighbourhood">.*?</main>',s,re.S);assert m
 s=s[:m.start()]+'<main id="main" class="wrap neighbourhood wo-page">'+body+'</main>'+s[m.end():]
 s=s.replace('<script src="/assets/neighbourhood-events.js" defer></script>','').replace('<script src="/assets/live-programmes.js?v=2" defer></script>','')
 s=s.replace('</head>','<link rel="stylesheet" href="/assets/whats-on.css?v=2"></head>',1).replace('</body>','<script src="/assets/whats-on.js?v=1" defer></script></body>',1)
 # Match the title and description to genuinely broader coverage, not only exhibitions.
 s=re.sub(r'<title>.*?</title>',lambda m:'<title>'+e(TITLE[j])+' | Guéliz Marrakech</title>',s,count=1)
 for attr,key,val in [('name','description',LEAD[j]),('property','og:title',TITLE[j]+' | Guéliz Marrakech'),('property','og:description',LEAD[j]),('name','twitter:title',TITLE[j]+' | Guéliz Marrakech'),('name','twitter:description',LEAD[j])]:
  s=re.sub(r'<meta '+attr+'="'+key+'" content="[^"]*">',lambda m:f'<meta {attr}="{key}" content="{e(val)}">',s,count=1)
 return s
