"""One authoritative local update/event dataset for discovery, pages and feeds."""
from pathlib import Path
from seo_quality import event_metadata
import json,re,html,datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

LANGS=['fr','en','ar','es']
from section_routes import SOURCE_HUBS,AGENDA as HUBS,NEWS as NEWS_HUBS,NEWS_TITLE,NEWS_DESC,NEWS_H1,NEWS_LEAD,NEWS_LABEL,AGENDA_LABEL,section_links,eventpaths,storypaths
HOME=['/','/en/','/ar/','/es/']
TITLES=['Agenda de Guéliz','What’s On in Guéliz','فعاليات جليز','Agenda de Guéliz']
NEWS=['Actualités de Guéliz','Guéliz News','أخبار جليز','Noticias de Guéliz']
DETAIL=['Détails de l’événement','Event details','تفاصيل الفعالية','Detalles del evento']
VISIT=['Voir le lieu','Venue profile','صفحة المكان','Ficha del lugar']
ALL=['Tout l’agenda','All events','جميع الفعاليات','Toda la agenda']
WHEN=['Dates et horaires','Date and time','التاريخ والتوقيت','Fecha y horario']
BY=['Guéliz Marrakech','Guéliz Marrakech','جليز مراكش','Guéliz Marrakech']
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
  s=meta(template,title,desc,u,paths)
  s=lg(s,j,paths)
  for key,val in [('twitter:title',title),('twitter:description',desc)]:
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
  is_news=entity.get('@type')=='NewsArticle'
  parent=NEWS_HUBS[j] if is_news else HUBS[j]
  parent_label=NEWS_LABEL[j] if is_news else AGENDA_LABEL[j]
  bc={'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':origin+p} for i,(n,p) in enumerate([( ['Accueil','Home','الرئيسية','Inicio'][j],HOME[j]),(parent_label,parent),(title,u)])]}
  g={'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANGS},{'@type':'Organization','@id':origin+'/#organization','name':'Guéliz Marrakech','url':origin+'/'},{'@type':'WebPage','@id':url+'#webpage','url':url,'name':title,'description':desc,'inLanguage':LANGS[j],'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':url+'#breadcrumb'},'mainEntity':{'@id':entity['@id']}},bc,entity]}
  return setgraph(s,g)
 def header(j,title,desc,news=False):
  return f'<nav class="breadcrumb"><a href="{NEWS_HUBS[j] if news else HUBS[j]}">{esc(NEWS_LABEL[j] if news else AGENDA_LABEL[j])}</a><span aria-hidden="true">/</span><span aria-current="page">{esc(title)}</span></nav><header class="nh-head"><h1>{esc(title)}</h1><p>{esc(desc)}</p></header>'
 for j,h in enumerate(HUBS):
  template=read(SOURCE_HUBS[j]);hub=template;hubgraph=graph(hub)
  collection=next(n for n in hubgraph['@graph'] if n['@type']=='CollectionPage')
  entities=[]
  for x in data['events']:
   v=data['venues'][x['venue']]; paths=eventpaths(x); u=paths[j];venue_name=pick(x.get('venueLabel',v['name']),j);title=pick(x['title'],j)+' · '+venue_name; desc=x['description'][j]
   match=re.search(r'<article class="nh-event" id="'+re.escape(x['id'])+r'"[^>]*>.*?</article>',template,re.S)
   # Current cards are generated directly from verified event data in whats_on.py.
   card=match[0] if match else ''
   entity={'@type':x.get('type','ExhibitionEvent'),'@id':origin+paths[0]+'#event','url':origin+u,'name':title,'description':desc,'startDate':iso(x['start'],x.get('startTime')),'eventStatus':'https://schema.org/'+x.get('eventStatus','EventScheduled'),'eventAttendanceMode':'https://schema.org/OfflineEventAttendanceMode','location':{'@type':'Place','@id':origin+venue_url(0,v)+'#place','name':v['name'],'url':origin+venue_url(j,v),'address':{'@type':'PostalAddress','streetAddress':v['address'].split(', Guéliz')[0],'addressLocality':'Marrakech','addressCountry':'MA'}}}
   if x.get('venueUnconfirmed'):entity['location']={'@type':'Place','name':'Marrakech','address':{'@type':'PostalAddress','addressLocality':'Marrakech','addressCountry':'MA'}}
   if x['start']!=x['end'] or x.get('endTime') or not x.get('startTime'):entity['endDate']=iso(x['end'],x.get('endTime'))
   if x.get('type')=='ScreeningEvent' and x.get('film'):
    film=x['film'];work={'@type':'Movie','name':film['title'],'url':x['url'],'duration':'PT'+str(film['durationMinutes'])+'M'}
    if film.get('director'):work['director']={'@type':'Person','name':film['director']}
    entity['workPresented']=work

   if x.get('image') and not x.get('imageIllustrative'):entity['image']=x['image']
   if x.get('organizerName'):entity['organizer']={'@type':'Organization','name':x['organizerName']}
   if x.get('performerName'):entity['performer']={'@type':'Person','name':x['performerName']}
   if x.get('lowPrice') is not None:entity['offers']={'@type':'AggregateOffer','lowPrice':x['lowPrice'],'priceCurrency':x['currency'],'url':x['url']}
   info=x.get('detail',{}).get('paragraphs',[])
   if info:
    explanation=''.join('<p>'+esc(q)+'</p>' for q in info[j])
   else:explanation=''
   types={'ScreeningEvent':['Projection de cinéma','Film screening','عرض فيلم','Proyección de cine'],'ExhibitionEvent':['Exposition','Art exhibition','معرض فني','Exposición de arte'],'TheaterEvent':['Pièce de théâtre','Theater performance','مسرحية','Obra de teatro'],'ComedyEvent':['Spectacle d’humour','Comedy show','عرض كوميدي','Espectáculo de comedia'],'FoodEvent':['Soirée et restauration','Dining and special evening','سهرة ومطعم','Cena y noche especial'],'MusicEvent':['Musique','Music','موسيقى','Música'],'EducationEvent':['Atelier','Workshop','ورشة','Taller'],'Event':['Rencontre ou activité','Talk or activity','لقاء أو نشاط','Encuentro o actividad']}
   kind=x.get('typeLabel',types.get(x.get('type','ExhibitionEvent'),types['Event']))[j]
   if x.get('discoveryCategory')=='nightlife':kind=['Soirée en discothèque','Nightclub event','سهرة في نادٍ ليلي','Noche de discoteca'][j]
   if 'booklore' in x['id']:kind=['Rencontre littéraire','Literary event','لقاء أدبي','Encuentro literario'][j]
   venue_title=['Lieu','Venue','المكان','Lugar'][j];type_title=['Type','Type','النوع','Tipo'][j]
   practical=[(type_title,kind),(venue_title,venue_name)]
   if not x.get('venueUnconfirmed'):practical.append((['Adresse','Address','العنوان','Dirección'][j],v['address']))
   date_text=x['start']+(' – '+x['end'] if x['start']!=x['end'] else '')+(' · '+x['startTime'] if x.get('startTime') else '')+('–'+x['endTime'] if x.get('endTime') else '')
   if x.get('eventStatus')=='EventPostponed':
    practical.insert(1,(['Statut','Status','الحالة','Estado'][j],['Reporté — nouvelle date à confirmer','Postponed — new date unconfirmed','مؤجل — الموعد الجديد غير مؤكد','Aplazado — nueva fecha por confirmar'][j]))
    practical.insert(2,(['Date initialement prévue','Originally scheduled date','الموعد الأصلي','Fecha prevista inicialmente'][j],date_text))
   else:practical.insert(1,(WHEN[j],date_text))
   if x.get('lowPrice') is not None:practical.append((['À partir de','From','ابتداء من','Desde'][j],str(x['lowPrice'])+' '+x['currency']))
   facts=''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(val)}</dd></div>' for k,val in practical)
   title2=['Ce qui vous attend','What to expect','ماذا ينتظرك؟','Qué puedes esperar'][j]
   booking=esc(x.get('sourceLabel',[['Informations pratiques','Practical information','معلومات عملية','Información práctica'][j]]*4)[j])
   detail_links=[]
   for link in x.get('detailLinks',[]):
    if not link['url'].startswith('https://') or len(link['label'])!=4:raise ValueError('Invalid event detail link')
    detail_links.append(f'<a href="{esc(link["url"])}" target="_blank" rel="noopener noreferrer">{esc(link["label"][j])}</a>')
   if detail_links:explanation+='<nav class="nh-links">'+''.join(detail_links)+'</nav>'
   additional=f'<section class="event-expect"><h2>{esc(title2)}</h2>{explanation}</section>' if explanation else ''
   poster=''
   if x.get('officialArtworkUrl') and not x.get('image'):
    label=artwork_link_label(x,j,True)
    poster='<nav class="nh-links event-official-poster"><a href="'+esc(x['officialArtworkUrl'])+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a></nav>'
   venue_nav='' if x.get('venueUnconfirmed') else f'<a href="{venue_url(j,v)}">{esc(VISIT[j])}</a>'
   body=header(j,title,desc)+poster+artwork(x.get("image"),pick(x.get("imageAlt",title),j),feature=True)+(f'<p class="nh-note">{esc(pick(x["imageAlt"],j))}</p>' if x.get("imageIllustrative") else "")+additional+f'<section class="nh-story event-plan"><h2>{esc(["Préparer votre visite","Plan your visit","خطط لزيارتك","Planifica tu visita"][j])}</h2><dl class="event-facts">{facts}</dl><p>{esc(x.get("practical",v["practical"])[j])}</p><nav class="nh-links">{venue_nav}<a href="{esc(x["url"])}" rel="noopener noreferrer">{booking}</a></nav></section><nav class="nh-bottom"><a href="{h}">{esc(ALL[j])}</a></nav>' 
   related_news=next((a0 for a0 in articles if a0.get('event')==x['id']),None)
   if related_news:
    a=related_news;body=body.replace('<nav class="nh-bottom">',f'<section class="nh-story"><h2>{esc(NEWS[j])}</h2><a href="{storypaths(a)[j]}">{esc(a["title"][j])}</a></section><nav class="nh-bottom">')
   meta_title,descmeta=event_metadata(x,j,v,desc)
   write(u,page(template,j,paths,meta_title,descmeta,body,entity));added.append(u)
   lastmod[u]=x.get('reviewed',data['reviewed'])
   # Listing page routes to our standalone canonical event, while keeping venue/ticket actions.
   if card:
    newcard=card.replace('<h3>'+esc(pick(x['title'],j))+'</h3>',f'<h3><a href="{u}">{esc(pick(x["title"],j))}</a></h3>')
    if x.get('image'):newcard=newcard.replace('<div><h3>', '<div>'+artwork(x['image'],title,u)+'<h3>',1)
    hub=hub.replace(card,newcard,1)
   entities.append({'@type':'ListItem','position':len(entities)+1,'item':{'@id':entity['@id'],'url':origin+u,'name':title}})
  story_cards=[];story_entities=[]
  for a in sorted(articles,key=lambda x:x['published'],reverse=True):
   paths=storypaths(a);u=paths[j];title=a['title'][j];desc=a['lead'][j];url=origin+u
   entity={'@type':'NewsArticle','@id':url+'#article','url':url,'headline':title,'description':desc,'datePublished':a['published'],'dateModified':a.get('modified',a['published']),'inLanguage':LANGS[j],'author':{'@id':origin+'/#organization'},'publisher':{'@id':origin+'/#organization'},'mainEntityOfPage':{'@id':url+'#webpage'}}
   paragraphs=''.join('<p>'+esc(q)+'</p>' for q in a['paragraphs'][j])
   ev=next((x for x in data['events'] if x['id']==a.get('event')),None);v=data['venues'][ev['venue']] if ev else None
   image=a.get('image') or (ev.get('image') if ev else None)
   alt=pick(a.get('imageAlt',title),j);caption=pick(a['imageCaption'],j) if a.get('imageCaption') else ''
   if image and not a.get('imageIllustrative'):entity['image']=image
   about=[];actions=[]
   if ev:
    about.append({'@id':origin+eventpaths(ev)[0]+'#event'})
    actions.append((eventpaths(ev)[j],DETAIL[j]))
   place=v['slug'] if v else a.get('venueSlug')
   if place and place in place_map:
    pu=new(j,place_map[place]);about.append({'@id':origin+new(0,place_map[place])+'#place'});actions.append((pu,VISIT[j]))
   if about:entity['about']=about
   if a.get('officialUrl'):actions.append((a['officialUrl'],pick(a.get('officialLabel',['Informations pratiques','Official information','معلومات عملية','Información oficial']),j)))
   cross=''.join(f'<a href="{esc(href)}">{esc(label)}</a>' for href,label in actions)
   source_links=a.get('sourceLinks',[])
   if source_links:
    entity['citation']=[x['url'] for x in source_links]
    cross+=''.join(f'<a href="{esc(x["url"])}">{esc(x["name"])}</a>' for x in source_links)
   picture=artwork(image,alt,feature=True)+(f'<p class="nh-note">{esc(caption)}</p>' if caption else '')
   body=header(j,title,desc,True)+picture+f'<p class="nh-note">{esc(PUBLISHED[j])} <time datetime="{esc(a["published"])}">{esc(a["published"][:10])}</time> · {esc(BY[j])}</p><article class="nh-story nh-news-article">{paragraphs}<nav class="nh-links">{cross}</nav></article><nav class="nh-bottom"><a href="{NEWS_HUBS[j]}">{esc(NEWS_LABEL[j])}</a><a href="{h}">{esc(AGENDA_LABEL[j])}</a></nav>'
   write(u,page(template,j,paths,pick(a.get("metaTitle",title),j),desc,body,entity));added.append(u);lastmod[u]=a.get('modified',a['published'])[:10]
   cardpic=artwork(image,alt,u,True)+(f'<p class="nh-note">{esc(caption)}</p>' if caption else "")
   story_cards.append(f'<article class="news-card"><div class="news-visual">{cardpic}</div><div><p class="news-date">{esc(pick(a.get("newsCategory",NEWS_LABEL),j))} · <time datetime="{esc(a["published"])}">{esc(a["published"][:10])}</time></p><h2><a href="{u}">{esc(title)}</a></h2><p>{esc(desc)}</p><a class="news-more" href="{u}">{esc(["Lire l’article","Read the article","اقرأ الخبر","Leer la noticia"][j])}</a></div></article>')
   story_entities.append({'@type':'ListItem','position':len(story_entities)+1,'item':{'@id':entity['@id'],'url':url,'name':title}})
   if datetime.datetime.fromisoformat(a['published'])>=datetime.datetime.now(ZoneInfo('Africa/Casablanca'))-datetime.timedelta(days=2):news_entries.append((url,LANGS[j],title,a['published']))
  # Separate indexable news collection. Dated activities never populate this collection.
  nu=NEWS_HUBS[j];ns=meta(template,NEWS_TITLE[j],NEWS_DESC[j],nu,NEWS_HUBS);ns=lg(ns,j,NEWS_HUBS)
  ns=re.sub(r'<main id="main" class="wrap neighbourhood">.*?</main>',lambda m:f'<main id="main" class="wrap neighbourhood news-page"><header class="wo-head"><h1>{esc(NEWS_H1[j])}</h1><p>{esc(NEWS_LEAD[j])}</p></header>{section_links(j)}<section class="news-feed" aria-label="{esc(NEWS_H1[j])}">{"".join(story_cards)}</section></main>',ns,count=1,flags=re.S)
  for k,v0 in [('twitter:title',NEWS_TITLE[j]),('twitter:description',NEWS_DESC[j])]:
   ns=re.sub(r'(<meta name="'+k+r'" content=")[^"]*(")',lambda m:m[1]+esc(v0)+m[2],ns)
  ns=ns.replace('<script src="/assets/neighbourhood-events.js" defer></script>','').replace('</head>','<link rel="stylesheet" href="/assets/whats-on.css?v=2"><link rel="stylesheet" href="/assets/news-architecture.css?v=1"></head>',1)
  bc={'@type':'BreadcrumbList','@id':origin+nu+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':1,'name':['Accueil','Home','الرئيسية','Inicio'][j],'item':origin+HOME[j]},{'@type':'ListItem','position':2,'name':NEWS_LABEL[j],'item':origin+nu}]}
  ng={'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANGS},{'@type':'Organization','@id':origin+'/#organization','name':'Guéliz Marrakech','url':origin+'/'},{'@type':'CollectionPage','@id':origin+nu+'#webpage','url':origin+nu,'name':NEWS_TITLE[j],'description':NEWS_DESC[j],'inLanguage':LANGS[j],'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']},'mainEntity':{'@type':'ItemList','itemListElement':story_entities}},bc]}
  write(nu,setgraph(ns,ng));added.append(nu);lastmod[nu]=max((a.get('modified',a['published'])[:10] for a in articles),default=data['reviewed'])
  for i,node in enumerate(entities,1):node['position']=i
  collection['mainEntity']['itemListElement']=entities

  hub=hub.replace('</head>','<link rel="stylesheet" href="/assets/local-updates.css?v=3"></head>',1)
  from seo_quality import WHAT_TITLE,WHAT_DESC
  hub=meta(hub,WHAT_TITLE[j],WHAT_DESC[j],h,HUBS);hub=lg(hub,j,HUBS)
  collection.update({'@id':origin+h+'#webpage','url':origin+h,'name':WHAT_TITLE[j],'description':WHAT_DESC[j]})
  for n in hubgraph['@graph']:
   if n.get('@type')=='BreadcrumbList':
    n['@id']=origin+h+'#breadcrumb'
    for k in n.get('itemListElement',[]):
     if k.get('item')==origin+SOURCE_HUBS[j]:k.update(item=origin+h,name=AGENDA_LABEL[j])
  collection['breadcrumb']={'@id':origin+h+'#breadcrumb'}
  write(h,setgraph(hub,hubgraph));added.append(h);lastmod[h]=max([data['reviewed']]+[x.get('reviewed',data['reviewed']) for x in data['events']])
  # Link the existing homepage agenda rather than replace any established section.
  hp=read(HOME[j]);match=re.search(r'<section class="section agenda" id="agenda">.*?</section>',hp,re.S)
  if match:
   a=max(articles,key=lambda x:x['published']) if articles else None
   links=f'<div class="wrap local-update-home"><h3>{esc(NEWS[j])}</h3>'+ (f'<p><a href="{storypaths(a)[j]}">{esc(a["title"][j])}</a></p>' if a else '')+section_links(j)+'</div>'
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

def artwork_link_label(x,j,detail=False):
    labels={
        'illustration':['Visuel d’illustration','Illustrative visual','صورة توضيحية','Imagen ilustrativa'],
        'still':['Image du film','Film still','لقطة من الفيلم','Fotograma'],
        'floor_plan':['Plan de salle','Seating plan','مخطط القاعة','Plano de sala'],
        'menu':['Menu publié','Published menu','القائمة المنشورة','Menú publicado'],
        'poster':['Visuel officiel','Official artwork','الصورة الرسمية','Imagen oficial']
    }
    kind=x.get('artworkKind','poster')
    if kind not in labels:raise ValueError(f'Invalid artwork kind: {kind}')
    if detail and kind=='poster':return ['Voir le visuel officiel','View the official artwork','عرض الصورة الرسمية','Ver la imagen oficial'][j]
    return labels[kind][j]
