from pathlib import Path
import json,re,html,datetime,shutil,hashlib
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parent
if root.name=='catalog':
 base=ready=root.parent; data_path=root/'neighbourhood.json'
else:
 base=root/'base';ready=root/'ready';data_path=root/'neighbourhood-data.json'
data=json.loads(data_path.read_text())
guide_path=root/'coworking-guide.json';guide=json.loads(guide_path.read_text()) if guide_path.exists() else None
HOST='https://gueliz-marrakech.onrender.com'
langs=['fr','en','ar','es']
explores=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
street=['/rues/avenue-mohammed-v/','/en/streets/avenue-mohammed-v/','/ar/chawari/mohammed-v/','/es/calles/avenida-mohammed-v/']
news=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
work=['/coworking/','/en/coworking/','/ar/amal-moshtarak/','/es/coworking/']
profile=['/etablissement/','/en/place/','/ar/makan/','/es/establecimiento/']
home=['/','/en/','/ar/','/es/']
labels=[
["Découvrir","Les rues de Guéliz","Actualités de Guéliz","Les adresses de l’avenue","Expositions et rendez-vous","En cours","À venir","Archives","Voir le lieu","Programme officiel","Les dates sont celles annoncées par les organisateurs.","Les quartiers et leurs rues","Parcourir les adresses de Mohammed V et les rendez-vous culturels du quartier.","Aucun rendez-vous dans cette période."],
["Explore","The streets of Guéliz","What’s new in Guéliz","Places on the avenue","Exhibitions and events","On now","Coming up","Archive","Venue profile","Official programme","Dates are as announced by the organisers.","Explore the neighbourhood","Discover Avenue Mohammed V and current local cultural events.","No events in this period."],
["اكتشف","شوارع كيليز","مستجدات كيليز","عناوين على الشارع","المعارض والفعاليات","حالياً","قريباً","الأرشيف","صفحة الرواق","البرنامج الرسمي","المواعيد وفق ما أعلنه المنظمون.","اكتشف الحي","تعرف على عناوين شارع محمد الخامس والفعاليات الثقافية في الحي.","لا توجد فعاليات في هذه الفترة."],
["Descubrir","Las calles de Guéliz","Actualidad de Guéliz","Direcciones de la avenida","Exposiciones y eventos","En curso","Próximamente","Archivo","Ficha del lugar","Programa oficial","Fechas anunciadas por los organizadores.","Descubrir el barrio","Descubre la avenida Mohammed V y las citas culturales del barrio.","No hay eventos en este periodo."]]
news_desc=["Les expositions et événements culturels à Guéliz, avec leurs dates et adresses, en cours et à venir.","Exhibitions and cultural events in Guéliz, with dates and venues, current and upcoming.","المعارض والفعاليات الثقافية الحالية والمقبلة في كيليز مع مواعيدها وعناوينها.","Exposiciones y eventos culturales de Guéliz, con fechas y direcciones, actuales y próximos."]
def e(t):return html.escape(str(t),quote=True)
def file(path,folder=ready):return folder/'public'/path.strip('/')/'index.html'
def write(path,s):p=file(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def purl(j,slug):return profile[j]+slug+'/'
def jsonscript(graph):return '<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@graph":graph},ensure_ascii=False).replace('</','<\\/')+'</script>'
def shell(j,s,paths,title,desc,body,entities):
 canonical=HOST+paths[j];full=title+' | Guéliz Marrakech'
 s=re.sub(r'<title>.*?</title>',f'<title>{e(full)}</title>',s,count=1,flags=re.S)
 def meta(m):
  name=m[1];val=full if name in ['og:title','twitter:title'] else canonical if name=='og:url' else desc
  return f'<meta {m[2]}="{name}" content="{e(val)}">' # replaced below by simpler explicit regex
 for name,val in [('description',desc),('og:title',full),('og:description',desc),('og:url',canonical),('twitter:title',full),('twitter:description',desc)]:
  s=re.sub(r'(<meta (?:name|property)="'+re.escape(name)+r'" content=")[^"]*(">)',lambda m:m[1]+e(val)+m[2],s)
 s=re.sub(r'(<link rel="canonical" href=")[^"]*(">)',lambda m:m[1]+canonical+m[2],s)
 s=re.sub(r'(<link rel="alternate" hreflang=")([^"]+)(" href=")[^"]+(">)',lambda m:m[1]+m[2]+m[3]+HOST+paths[langs.index(m[2]) if m[2] in langs else 0]+m[4],s)
 s=re.sub(r'<meta (?:property="og:image"|name="twitter:image")[^>]*>','',s).replace('summary_large_image','summary')
 # Header language switcher uses href, preserve all other navigation.
 def langnav(m):
  x=m[0]
  for k,p in enumerate(explores):x=x.replace('href="'+p+'"','href="'+paths[k]+'"')
  return x
 s=re.sub(r'<nav class="lang-options"[^>]*>.*?</nav>',langnav,s,flags=re.S)
 graph=[{'@type':'WebSite','@id':HOST+'/#website','url':HOST+'/','name':'Guéliz Marrakech','inLanguage':langs},
 {'@type':'CollectionPage','@id':canonical+'#webpage','url':canonical,'name':full,'description':desc,'inLanguage':langs[j],'isPartOf':{'@id':HOST+'/#website'},'breadcrumb':{'@id':canonical+'#breadcrumb'},'mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i+1,'item':x} for i,x in enumerate(entities)]}},
 {'@type':'BreadcrumbList','@id':canonical+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':HOST+p} for i,(n,p) in enumerate([(['Accueil','Home','الرئيسية','Inicio'][j],home[j]),(labels[j][0],explores[j]),(title,paths[j])])]}]
 s=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda m:jsonscript(graph),s,flags=re.S,count=1)
 s=re.sub(r'<main id="main" class="wrap">.*?</main>',lambda m:'<main id="main" class="wrap neighbourhood">'+body+'</main>',s,flags=re.S,count=1)
 s=s.replace('</head>','<link rel="stylesheet" href="/assets/neighbourhood.css"></head>')
 return s
def intro(j,kind,title,lead):
 return f'<nav class="breadcrumb"><a href="{explores[j]}">{e(labels[j][0])}</a><span aria-hidden="true">/</span><span aria-current="page">{e(title)}</span></nav><header class="nh-head"><p class="nh-kicker">{e(kind)}</p><h1>{e(title)}</h1><p>{e(lead)}</p></header>'
def local_value(value,j):return value[j] if isinstance(value,list) else value
def event_group(x,today):
 nowtime=local_now.strftime('%H:%M') if local_now.date().isoformat()==today else '00:00'
 cutoff=x.get('endTime') or x.get('discoveryEndTime')
 if x.get('discoveryHold') or x['end']<today or (x['end']==today and cutoff and nowtime>=cutoff):return 'archive'
 if x['start']>today or (x['start']==today and x.get('startTime') and nowtime<x['startTime']):return 'upcoming'
 return 'current'
local_now=datetime.datetime.now(ZoneInfo('Africa/Casablanca'));today=local_now.date().isoformat()
# Never allow an environment with a simulated earlier date to show pre-release content as future.
today=max(today,data['reviewed'])
def event_card(j,x):
 v=data['venues'][x['venue']]
 months=[['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'],['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],['يناير','فبراير','مارس','أبريل','ماي','يونيو','يوليوز','غشت','شتنبر','أكتوبر','نونبر','دجنبر'],['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']][j]
 def fmt(s):
  d=datetime.date.fromisoformat(s)
  return f'{d.day} {months[d.month-1]} {d.year}'
 dates=f'<time datetime="{x["start"]}">{fmt(x["start"])}</time>' + (f' – <time datetime="{x["end"]}">{fmt(x["end"])}</time>' if x['start']!=x['end'] else '')
 timed=''.join(f' data-{attr}="{e(x[key])}"' for key,attr in [('startTime','start-time'),('endTime','end-time'),('discoveryEndTime','discovery-end-time')] if x.get(key))
 return f'<article class="nh-event" id="{e(x["id"])}" data-start="{x["start"]}" data-end="{x["end"]}"{timed}><p class="nh-date">{dates}</p><div><h3>{e(local_value(x["title"],j))}</h3><p class="nh-artist">{e(local_value(x["artist"],j))} · {e(v["name"])}</p><p>{e(x["description"][j])}</p><p class="nh-address">{e(v["address"])}</p><p class="nh-visit">{e(v["practical"][j])}</p><div class="nh-links"><a href="{purl(j,v["slug"])}">{e(labels[j][8])}</a><a href="{e(x["url"])}" rel="noopener noreferrer" target="_blank">{e(x.get("sourceLabel",[labels[j][9]]*4)[j])}</a></div></div></article>'
for j in range(4):
 t=file(explores[j],base).read_text();d=data['street'];l=labels[j]
 t=re.sub(r'<section class="nh-entry"[^>]*>.*?</section>','',t,flags=re.S)
 t=t.replace('<link rel="stylesheet" href="/assets/neighbourhood.css">','')
 rows=''.join(f'<li><div class="nh-place-address">{e(x["address"][j])}</div><div><h3><a href="{purl(j,x["slug"])}">{e(x["name"])}</a></h3><p>{e(x["detail"][j])}</p></div></li>' for x in d['places'])
 body=intro(j,l[1],d['title'][j],d['lead'][j])+f'<section class="nh-story"><h2>{e(d["history_title"][j])}</h2><p>{e(d["history"][j])}</p></section><section class="nh-story nh-plan"><h2>{e(d["planning_title"][j])}</h2><p>{e(d["planning"][j])}</p></section><section class="nh-list"><h2>{e(l[3])}</h2><ul>{rows}</ul></section><nav class="nh-bottom"><a href="{news[j]}">{e(l[2])}</a><a href="{home[j]}#adresses">{["Carte du quartier","Neighbourhood map","خريطة الحي","Mapa del barrio"][j]}</a></nav>'
 entities=[{'@type':'Place','name':x['name'],'url':HOST+purl(j,x['slug'])} for x in d['places']]
 write(street[j],shell(j,t,street,d['title'][j],d['lead'][j],body,entities))
 body=intro(j,l[4],l[2],news_desc[j])+f'<p class="nh-note">{e(l[10])}</p>'
 for g,label in zip(['current','upcoming','archive'],l[5:8]):
  events=[x for x in data['events'] if event_group(x,today)==g]
  events.sort(key=lambda x:x['end'] if g=='current' else x['start'],reverse=g=='archive')
  body+=f'<section class="nh-events" data-event-group="{g}"><h2>{e(label)}</h2><div class="nh-event-list">{"".join(event_card(j,x) for x in events)}</div><p class="nh-empty"{" hidden" if events else ""}>{e(l[13])}</p></section>'
 body+=f'<nav class="nh-bottom"><a href="{street[j]}">{e(d["title"][j])}</a></nav>'
 eventschema=[{'@type':x.get('type','ExhibitionEvent'),'name':local_value(x['title'],j)+' – '+local_value(x['artist'],j),'startDate':x['start']+('T'+x['startTime']+':00+00:00' if x.get('startTime') else ''),'endDate':x['end']+('T'+x['endTime']+':00+00:00' if x.get('endTime') else ''),'eventAttendanceMode':'https://schema.org/OfflineEventAttendanceMode','eventStatus':'https://schema.org/'+x.get('eventStatus','EventScheduled'),'description':x['description'][j],'url':x['url'],'location':{'@type':'Place','name':data['venues'][x['venue']]['name'],'address':{'@type':'PostalAddress','streetAddress':data['venues'][x['venue']]['address'].split(', Guéliz')[0],'addressLocality':'Marrakech','addressCountry':'MA'}},'organizer':{'@type':'Organization','name':data['venues'][x['venue']]['name'],'url':HOST+purl(j,data['venues'][x['venue']]['slug'])}} for x in data['events']]
 # For single-day timed events, do not imply midnight end when the end time is not published.
 for ev,source in zip(eventschema,data['events']):
  if source.get('venueUnconfirmed'):ev['location']={'@type':'Place','name':'Marrakech','address':{'@type':'PostalAddress','addressLocality':'Marrakech','addressCountry':'MA'}}
  if source.get('startTime') and source['start']==source['end'] and not source.get('endTime'):ev.pop('endDate',None)
  if source.get('organizerName'):ev['organizer']={'@type':'Organization','name':source['organizerName']}
  if source.get('performerName'):ev['performer']={'@type':'Person','name':source['performerName']}
  if source.get('lowPrice') is not None:ev['offers']={'@type':'AggregateOffer','lowPrice':source['lowPrice'],'priceCurrency':source['currency'],'url':source['url']}
 s=shell(j,t,news,l[2],news_desc[j],body,eventschema).replace('</body>','<script src="/assets/neighbourhood-events.js" defer></script></body>')
 write(news[j],s)
 if guide:
  names={'lblassa-coworking':'L’BLASSA Coworking','goworking-marrakech':'Goworking Marrakech','tz-colab':'TZ CO-LAB','cwc-hub-coworking-consulting':'CWC Hub','bloom-house':'Bloom House','coworkskech':'Cowork’Skech'}
  guidebody=intro(j,l[0],guide['title'][j],guide['lead'][j])
  for sec in guide['sections']:
   guidebody+=f'<section class="nh-story"><h2>{e(sec["heading"][j])}</h2><p>{e(sec["body"][j])}</p><nav class="nh-links">'+''.join(f'<a href="{purl(j,slug)}">{e(names[slug])}</a>' for slug in sec['links'])+'</nav></section>'
  guidebody+=f'<p class="nh-note">{e(guide["note"][j])}</p><nav class="nh-bottom"><a href="{street[j]}">{e(d["title"][j])}</a><a href="{news[j]}">{e(l[2])}</a></nav>'
  entities=[{'@type':'Place','name':name,'url':HOST+purl(j,slug)} for slug,name in names.items()]
  write(work[j],shell(j,t,work,guide['title'][j],guide['lead'][j],guidebody,entities))
 # Existing Explore page unchanged except a compact, relevant navigation section, placed before existing cards.
 worklink=f'<a href="{work[j]}">{e(guide["title"][j])}</a>' if guide else ''
 nav=f'<section class="nh-entry" aria-label="{e(l[11])}"><h2>{e(l[11])}</h2><p>{e(l[12])}</p><nav><a href="{street[j]}">{e(d["title"][j])}</a><a href="{news[j]}">{e(l[2])}</a>{worklink}</nav></section>'
 t=t.replace('<section class="section"><div class="section-title">',nav+'<section class="section"><div class="section-title">',1).replace('</head>','<link rel="stylesheet" href="/assets/neighbourhood.css"></head>')
 write(explores[j],t)
# Reuse existing sitemap without disturbing existing entries; add language alternatives.
sm=base/'public/sitemap.xml';s=sm.read_text()
for p in street+news+work:
 s=re.sub(r'<url><loc>'+re.escape(HOST+p)+r'</loc>.*?</url>','',s,flags=re.S)
new=[]
for paths in [street,news]+([work] if guide else []):
 for j,p in enumerate(paths):new.append('<url><loc>'+HOST+p+'</loc><lastmod>'+data['reviewed']+'</lastmod>'+''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{HOST+paths[k]}"/>' for k,l in enumerate(langs))+f'<xhtml:link rel="alternate" hreflang="x-default" href="{HOST+paths[0]}"/></url>')
s=s.replace('</urlset>','\n'+'\n'.join(new)+'\n</urlset>')
ET.fromstring(s);(ready/'public/sitemap.xml').write_text(s)
if root.name!='catalog':
 (ready/'public/assets').mkdir(parents=True,exist_ok=True)
 for asset in ['neighbourhood.css','neighbourhood-events.js']:shutil.copyfile(root/asset,ready/'public/assets'/asset)
 shutil.copyfile(data_path,ready/'catalog/neighbourhood.json')
 if guide:shutil.copyfile(guide_path,ready/'catalog/coworking-guide.json')
 shutil.copyfile(root/'build_neighbourhood.py',ready/'catalog/build_neighbourhood.py')
print('Prepared',12 if guide else 8,'editorial pages and four Explore navigation updates')
