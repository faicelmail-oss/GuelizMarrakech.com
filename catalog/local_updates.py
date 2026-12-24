"""One authoritative local update/event dataset for discovery, pages and feeds."""
from pathlib import Path
import json,re,html,datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

LANGS=['fr','en','ar','es']
HUBS=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
HOME=['/','/en/','/ar/','/es/']
TITLES=['Actualités de Guéliz','What’s new in Guéliz','مستجدات كيليز','Actualidad de Guéliz']
NEWS=['Nouveautés du quartier','Neighbourhood updates','أخبار الحي','Novedades del barrio']
DETAIL=['Détails de l’événement','Event details','تفاصيل الفعالية','Detalles del evento']
VISIT=['Voir le lieu','Venue profile','صفحة المكان','Ficha del lugar']
ALL=['Toutes les actualités et les événements','All local updates and events','جميع الأخبار والفعاليات','Todas las novedades y eventos']
WHEN=['Dates et horaires','Date and time','التاريخ والتوقيت','Fecha y horario']
BY=['Guéliz Marrakech','Guéliz Marrakech','كيليز مراكش','Guéliz Marrakech']
PUBLISHED=['Publié le','Published','نشر في','Publicado el']
E='http://www.sitemaps.org/schemas/sitemap/0.9'
N='http://www.google.com/schemas/sitemap-news/0.9'
def esc(v):return html.escape(str(v),quote=True)
def pick(v,j):return v[j] if isinstance(v,list) else v
def artwork(url,alt,href=None,feature=False):
 if not url:return ''
 img=f'<img src="{esc(url)}" alt="{esc(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
 if href:img=f'<a href="{esc(href)}">{img}</a>'
 return f'<figure class="nh-event-art{" nh-feature-art" if feature else ""}">{img}</figure>'
def iso(day,time=None):
 if not time:return day
 return datetime.datetime.fromisoformat(day+'T'+time).replace(tzinfo=ZoneInfo('Africa/Casablanca')).isoformat()
def build(root,origin,read,write,meta,lg,setgraph,graph,new,places,indexed,lastmod):
 data=json.loads((root/'catalog/neighbourhood.json').read_text())
 articles=json.loads((root/'catalog/local-news.json').read_text())
 place_map={x['slug']:x for x in places}
 added=[]; news_entries=[]
 def venue_url(j,venue):return new(j,place_map[venue['slug']])
 def page(template,j,paths,title,desc,body,entity):
  u=paths[j];url=origin+u
  s=meta(template,title+' | Guéliz Marrakech',desc,u,paths)
  s=lg(s,j,paths)
  for key,val in [('twitter:title',title+' | Guéliz Marrakech'),('twitter:description',desc)]:
   s=re.sub(r'(<meta name="'+key+r'" content=")[^"]*(">)',lambda m:m[1]+esc(val)+m[2],s)
  s=s.replace('<meta property="og:type" content="website">','<meta property="og:type" content="article">')
  if entity.get('image'):
   for name,attribute in [('og:image','property'),('twitter:image','name')]:
    pattern=rf'<meta {attribute}="{name}" content="[^"]*">'
    tag=f'<meta {attribute}="{name}" content="{esc(entity["image"])}">'
    s=re.sub(pattern,lambda m:tag,s,count=1) if re.search(pattern,s) else s.replace('</head>',tag+'</head>',1)
  s=re.sub(r'<main id="main" class="wrap neighbourhood">.*?</main>',lambda m:'<main id="main" class="wrap neighbourhood nh-detail">'+body+'</main>',s,count=1,flags=re.S)
  s=re.sub(r'<script src="/assets/neighbourhood-events.js" defer></script>','',s)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/local-updates.css?v=3"></head>',1)
  bc={'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':origin+p} for i,(n,p) in enumerate([( ['Accueil','Home','الرئيسية','Inicio'][j],HOME[j]),(TITLES[j],HUBS[j]),(title,u)])]}
  g={'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANGS},{'@type':'Organization','@id':origin+'/#organization','name':'Guéliz Marrakech','url':origin+'/'},{'@type':'WebPage','@id':url+'#webpage','url':url,'name':title,'description':desc,'inLanguage':LANGS[j],'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':url+'#breadcrumb'},'mainEntity':{'@id':entity['@id']}},bc,entity]}
  return setgraph(s,g)
 def header(j,title,desc):
  return f'<nav class="breadcrumb"><a href="{HUBS[j]}">{esc(TITLES[j])}</a><span aria-hidden="true">/</span><span aria-current="page">{esc(title)}</span></nav><header class="nh-head"><h1>{esc(title)}</h1><p>{esc(desc)}</p></header>'
 def eventpaths(event):return [h+'evenement/'+event['id']+'/' if i==0 else h+['','event/','hadath/','evento/'][i]+event['id']+'/' for i,h in enumerate(HUBS)]
 def storypaths(article):return [h+article['id']+'/' for h in HUBS]
 for j,h in enumerate(HUBS):
  template=read(h); hub=template; hubgraph=graph(hub)
  collection=next(n for n in hubgraph['@graph'] if n['@type']=='CollectionPage')
  entities=[]
  for x in data['events']:
   v=data['venues'][x['venue']]; paths=eventpaths(x); u=paths[j];title=pick(x['title'],j)+' · '+v['name']; desc=x['description'][j]
   match=re.search(r'<article class="nh-event" id="'+re.escape(x['id'])+r'"[^>]*>.*?</article>',template,re.S)
   if not match:raise ValueError(x['id'])
   card=match[0]
   # Existing card uses audited text and exact organizer/booking link; no duplicated headline.
   detail=re.sub(r'<h3>.*?</h3>','',card,count=1,flags=re.S)
   detail=re.sub(r'<p>'+re.escape(esc(desc))+r'</p>','',detail,count=1)
   entity={'@type':x.get('type','ExhibitionEvent'),'@id':origin+paths[0]+'#event','url':origin+u,'name':title,'description':desc,'startDate':iso(x['start'],x.get('startTime')),'eventStatus':'https://schema.org/EventScheduled','eventAttendanceMode':'https://schema.org/OfflineEventAttendanceMode','location':{'@type':'Place','@id':origin+venue_url(0,v)+'#place','name':v['name'],'url':origin+venue_url(j,v),'address':{'@type':'PostalAddress','streetAddress':v['address'].split(', Guéliz')[0],'addressLocality':'Marrakech','addressCountry':'MA'}}}
   if x['start']!=x['end'] or x.get('endTime') or not x.get('startTime'):entity['endDate']=iso(x['end'],x.get('endTime'))
   if x.get('image') and not x.get('imageIllustrative'):entity['image']=x['image']
   if x.get('organizerName'):entity['organizer']={'@type':'Organization','name':x['organizerName']}
   if x.get('performerName'):entity['performer']={'@type':'Person','name':x['performerName']}
   if x.get('lowPrice') is not None:entity['offers']={'@type':'AggregateOffer','lowPrice':x['lowPrice'],'priceCurrency':x['currency'],'url':x['url']}
   info=x.get('detail',{}).get('paragraphs',[])
   if info:
    explanation=''.join('<p>'+esc(q)+'</p>' for q in info[j])
   else:explanation=''
   types={'ExhibitionEvent':['Exposition','Art exhibition','معرض فني','Exposición de arte'],'ComedyEvent':['Spectacle d’humour','Comedy show','عرض كوميدي','Espectáculo de comedia'],'FoodEvent':['Soirée et restauration','Dining and special evening','سهرة ومطعم','Cena y noche especial'],'MusicEvent':['Musique','Music','موسيقى','Música'],'Event':['Rencontre ou activité','Talk or activity','لقاء أو نشاط','Encuentro o actividad']}
   kind=types.get(x.get('type','ExhibitionEvent'),types['Event'])[j]
   if 'booklore' in x['id']:kind=['Rencontre littéraire','Literary event','لقاء أدبي','Encuentro literario'][j]
   venue_title=['Lieu','Venue','المكان','Lugar'][j];type_title=['Type','Type','النوع','Tipo'][j]
   practical=[(type_title,kind),(venue_title,v['name']),(['Adresse','Address','العنوان','Dirección'][j],v['address'])]
   date_text=x['start']+(' – '+x['end'] if x['start']!=x['end'] else '')+(' · '+x['startTime'] if x.get('startTime') else '')+('–'+x['endTime'] if x.get('endTime') else '')
   practical.insert(1,(WHEN[j],date_text))
   if x.get('lowPrice') is not None:practical.append((['À partir de','From','ابتداء من','Desde'][j],str(x['lowPrice'])+' '+x['currency']))
   facts=''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(val)}</dd></div>' for k,val in practical)
   title2=['Ce qui vous attend','What to expect','ماذا ينتظرك؟','Qué puedes esperar'][j]
   booking=esc(x.get('sourceLabel',[['Informations pratiques','Practical information','معلومات عملية','Información práctica'][j]]*4)[j])
   additional=f'<section class="event-expect"><h2>{esc(title2)}</h2>{explanation}</section>' if explanation else ''
   body=header(j,title,desc)+artwork(x.get("image"),pick(x.get("imageAlt",title),j),feature=True)+(f'<p class="nh-note">{esc(pick(x["imageAlt"],j))}</p>' if x.get("imageIllustrative") else "")+additional+f'<section class="nh-story event-plan"><h2>{esc(["Préparer votre visite","Plan your visit","خطط لزيارتك","Planifica tu visita"][j])}</h2><dl class="event-facts">{facts}</dl><p>{esc(v["practical"][j])}</p><nav class="nh-links"><a href="{venue_url(j,v)}">{esc(VISIT[j])}</a><a href="{esc(x["url"])}" rel="noopener noreferrer">{booking}</a></nav></section><nav class="nh-bottom"><a href="{h}">{esc(ALL[j])}</a></nav>' 
   if x['id']=='djamil-le-shlag-salaam-2026' and articles:
    a=articles[0];body=body.replace('<nav class="nh-bottom">',f'<section class="nh-story"><h2>{esc(NEWS[j])}</h2><a href="{storypaths(a)[j]}">{esc(a["title"][j])}</a></section><nav class="nh-bottom">')
   descmeta=title+' — '+x['start']+'. '+desc
   meta_title=title+' — '+['Événement à Marrakech','Event in Marrakech','فعالية في مراكش','Evento en Marrakech'][j]
   write(u,page(template,j,paths,meta_title,descmeta,body,entity));added.append(u)
   lastmod[u]=x.get('reviewed',data['reviewed'])
   # Listing page routes to our standalone canonical event, while keeping venue/ticket actions.
   newcard=card.replace('<h3>'+esc(pick(x['title'],j))+'</h3>',f'<h3><a href="{u}">{esc(pick(x["title"],j))}</a></h3>')
   if x.get('image'):newcard=newcard.replace('<div><h3>', '<div>'+artwork(x['image'],title,u)+'<h3>',1)
   hub=hub.replace(card,newcard,1)
   entities.append({'@type':'ListItem','position':len(entities)+1,'item':{'@id':entity['@id'],'url':origin+u,'name':title}})
  story_cards=[]
  for a in articles:
   paths=storypaths(a);u=paths[j];title=a['title'][j];desc=a['lead'][j]; url=origin+u
   entity={'@type':'NewsArticle','@id':url+'#article','url':url,'headline':title,'description':desc,'datePublished':a['published'],'dateModified':a.get('modified',a['published']),'inLanguage':LANGS[j],'author':{'@id':origin+'/#organization'},'publisher':{'@id':origin+'/#organization'},'mainEntityOfPage':{'@id':url+'#webpage'}}
   paragraphs=''.join('<p>'+esc(p)+'</p>' for p in a['paragraphs'][j])
   ev=next(x for x in data['events'] if x['id']==a['event']);v=data['venues'][ev['venue']]
   if ev.get('image'):entity['image']=ev['image']
   entity['about']=[{'@id':origin+eventpaths(ev)[0]+'#event'},{'@id':origin+venue_url(0,v)+'#place'}]
   body=header(j,title,desc)+artwork(ev.get("image"),title,feature=True)+f'<p class="nh-note">{esc(PUBLISHED[j])} <time datetime="{esc(a["published"])}">{esc(a["published"][:10])}</time> · {esc(BY[j])}</p><article class="nh-story nh-news-article">{paragraphs}<nav class="nh-links"><a href="{eventpaths(ev)[j]}">{esc(DETAIL[j])}</a><a href="{venue_url(j,v)}">{esc(VISIT[j])}</a></nav></article><nav class="nh-bottom"><a href="{h}">{esc(ALL[j])}</a></nav>'
   write(u,page(template,j,paths,title,desc,body,entity));added.append(u);lastmod[u]=a.get('modified',a['published'])[:10]
   story_cards.append(f'<article class="nh-story">{artwork(ev.get("image"),title,u)}<p class="nh-note"><time datetime="{esc(a["published"])}">{esc(a["published"][:10])}</time></p><h3><a href="{u}">{esc(title)}</a></h3><p>{esc(desc)}</p></article>')
   entities.insert(0,{'@type':'ListItem','position':0,'item':{'@id':entity['@id'],'url':url,'name':title}})
   if datetime.datetime.fromisoformat(a['published'])>=datetime.datetime.now(ZoneInfo('Africa/Casablanca'))-datetime.timedelta(days=2):news_entries.append((url,LANGS[j],title,a['published']))
  for i,node in enumerate(entities,1):node['position']=i
  collection['mainEntity']['itemListElement']=entities
  if story_cards:hub=hub.replace('<section class="nh-events"',f'<section class="nh-updates"><h2>{esc(NEWS[j])}</h2>{"".join(story_cards)}</section><section class="nh-events"',1)
  hub=hub.replace('</head>','<link rel="stylesheet" href="/assets/local-updates.css?v=3"></head>',1)
  write(h,setgraph(hub,hubgraph))
  # Link the existing homepage agenda rather than replace any established section.
  hp=read(HOME[j]);match=re.search(r'<section class="section agenda" id="agenda">.*?</section>',hp,re.S)
  if match:
   a=articles[0] if articles else None
   links=f'<div class="wrap local-update-home"><h3>{esc(NEWS[j])}</h3>'+ (f'<p><a href="{storypaths(a)[j]}">{esc(a["title"][j])}</a></p>' if a else '')+f'<a href="{h}">{esc(ALL[j])}</a></div>'
   patched=match[0].replace('</section>',links+'</section>')
   hp=hp.replace(match[0],patched,1).replace('</head>','<link rel="stylesheet" href="/assets/local-updates.css?v=3"></head>',1);write(HOME[j],hp)
 indexed.extend(added); indexed.sort()
 return news_entries
def news_sitemap(root,origin,entries):
 ET.register_namespace('',E);ET.register_namespace('news',N)
 node=ET.Element('{'+E+'}urlset')
 for url,lang,title,pub in entries:
  el=ET.SubElement(node,'{'+E+'}url');ET.SubElement(el,'{'+E+'}loc').text=url
  n=ET.SubElement(el,'{'+N+'}news');p=ET.SubElement(n,'{'+N+'}publication')
  ET.SubElement(p,'{'+N+'}name').text='Guéliz Marrakech';ET.SubElement(p,'{'+N+'}language').text=lang
  ET.SubElement(n,'{'+N+'}publication_date').text=pub;ET.SubElement(n,'{'+N+'}title').text=title
 ET.ElementTree(node).write(root/'public/news-sitemap.xml',encoding='utf-8',xml_declaration=True)
 # Empty news feeds are valid once the recent publication window has passed; regular sitemap retains articles.
 with (root/'public/robots.txt').open('a') as f:f.write('Sitemap: '+origin+'/news-sitemap.xml\n')
