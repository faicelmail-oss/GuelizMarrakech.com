"""Stable locale routes, one canonical URL for each story or calendar activity."""
import re,html
SOURCE_HUBS=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
AGENDA=['/agenda/','/en/whats-on/','/ar/faaliyat/','/es/agenda/']
NEWS=['/actualites/','/en/news/','/ar/akhbar/','/es/actualidad/']
LANG=['fr','en','ar','es']
EVENT_LEAF=['evenement/','event/','hadath/','evento/']
LEGACY_EVENT_IDS={'faiza-guene-booklore', 'azar-nye-2027', 'matisse-signatures-2026', 'tindouf-berhiss-seeds-stars-2026', 'rotisserie-nye-2027', 'ihen', 'booklore-petit-prince-2026', 'les-sentiers-de-lintranquillite', 'mb-nye-2027', 'silent-layers', 'elisa-tovati-booklore', 'auberge-nye-2027', 'loeil-le-bulldozer', 'djamil-le-shlag-salaam-2026', 'a-moroccan-passion', 'lao-nye-2027', 'tapero-nye-2027'}
LEGACY_STORY_IDS={'salaam-gueliz-comedy-club-ouverture'}
AGENDA_LABEL=['Agenda','What’s On','الفعاليات','Agenda']
NEWS_LABEL=['Actualités','News','الأخبار','Noticias']
NEWS_H1=['L’actualité de Guéliz','Guéliz News','أخبار جليز','Noticias de Guéliz']
NEWS_TITLE=['Actualités de Guéliz, Marrakech : ouvertures et vie locale','Guéliz Marrakech News | Local Updates & Openings','أخبار جليز مراكش | افتتاحات ومستجدات الحي','Noticias de Guéliz, Marrakech: aperturas y actualidad']
NEWS_DESC=['Actualités de Guéliz à Marrakech : ouvertures, commerces, hôtels, projets urbains, culture et changements qui concernent les habitants et les visiteurs.','Guéliz, Marrakech news: business and hotel openings, neighborhood developments, cultural news, and changes that matter to residents and visitors.','أخبار حي جليز في مراكش: افتتاحات المحلات والفنادق والمشاريع العمرانية والمستجدات الثقافية والخدمات المحلية التي تهم السكان والزوار.','Noticias de Guéliz, Marrakech: aperturas de negocios y hoteles, proyectos urbanos, cultura y novedades para vecinos y visitantes.']
NEWS_LEAD=['Ouvertures, nouveaux projets, commerces, culture et évolution du quartier : les informations qui comptent pour les Marrakchis et ceux qui découvrent Guéliz.','New openings, local businesses, development projects, and cultural changes in Guéliz. Follow the updates that matter to people who live in or visit Marrakech.','افتتاحات جديدة وأخبار المقاولات والمشاريع والمستجدات الثقافية في جليز. تابع ما يتغير في الحي وما يهم سكان مراكش وزوارها.','Aperturas, comercios, proyectos urbanos y novedades culturales en Guéliz. Sigue los cambios que interesan a quienes viven en Marrakech o la visitan.']
def e(s):return html.escape(str(s),quote=True)
def eventpaths(x):return [h+l+x['id']+'/' for h,l in zip(AGENDA,EVENT_LEAF)]
def storypaths(x):return [h+x['id']+'/' for h in NEWS]
def legacy_eventpaths(x):return [h+l+x['id']+'/' for h,l in zip(SOURCE_HUBS,EVENT_LEAF)]
def legacy_storypaths(x):return [h+x['id']+'/' for h in SOURCE_HUBS]
def lang_index(u):return next((i for i in [1,2,3] if u.startswith('/'+LANG[i]+'/')),0)
LIVE_LABEL=["Aujourd’hui à Guéliz","Today in Guéliz","اليوم في جليز","Hoy en Guéliz"]
def section_links(j):return f'<nav class="section-destinations" aria-label="{e(["Explorer Guéliz","Explore Guéliz","استكشف جليز","Descubrir Guéliz"][j])}"><a href="{AGENDA[j]}">{e(LIVE_LABEL[j])}</a><a href="{NEWS[j]}">{e(NEWS_LABEL[j])}</a></nav>'
def prepare(indexed,read,write,origin):
 # Incoming links were to the old mixed hub. Direct them to the genuine calendar
 # before new news pages are generated. Do not rewrite canonical or alternate tags.
 for u in list(indexed):
  s=read(u)
  for old,new in zip(SOURCE_HUBS,AGENDA):
   s=re.sub(r'(<a\b[^>]*?\bhref=")'+re.escape(old)+r'("[^>]*>)',lambda m:m[1]+new+m[2],s)
   s=re.sub(r'(<a\b[^>]*?\bhref=")'+re.escape(origin+old)+r'("[^>]*>)',lambda m:m[1]+new+m[2],s)
  write(u,s)
def finish(root,origin,read,write,indexed,lastmod,all_redirects,events,articles):
 for x in events:
  if x["id"] in LEGACY_EVENT_IDS:all_redirects.update(zip(legacy_eventpaths(x),eventpaths(x)))
 for x in articles:
  if x["id"] not in LEGACY_STORY_IDS:continue
  for a,b in zip(legacy_storypaths(x),storypaths(x)):
   if a!=b:all_redirects[a]=b
 all_redirects[SOURCE_HUBS[1]]=AGENDA[1]
 # Keep the established root in FR/AR/ES as the separately indexed news hub.
 indexed[:]=sorted((set(indexed)-set(SOURCE_HUBS))|set(AGENDA)|set(NEWS))
 # Old event/news links in generated pages may originate in the prior source
 # data; rewrite exact complete paths only, once, without affecting new paths.
 moved={a:b for a,b in all_redirects.items() if a.startswith(tuple(SOURCE_HUBS)) and a!=b}
 rx=re.compile('(?:'+'|'.join(re.escape(a) for a in sorted(moved,key=len,reverse=True))+r')(?=["\'?#\s<]|$)') if moved else None
 for u in indexed:
  s=read(u);j=lang_index(u)
  if rx:s=rx.sub(lambda m:moved[m.group(0)],s)
  # Fix the existing misdirected "What's on" footer link and expose both destinations
  # globally without overcrowding the desktop navigation.
  def footer(m):
   t=m[0]
   labelpattern=r'<a href="[^"]+"[^>]*>(?:Sorties|Sortir|What[’\']s on|السهر والخروج|الفعاليات|Qué hacer|Ocio)</a>'
   if re.search(labelpattern,t,re.I):
    t=re.sub(labelpattern,lambda _:f'<a href="{AGENDA[j]}">{e(AGENDA_LABEL[j])}</a><a href="{NEWS[j]}">{e(NEWS_LABEL[j])}</a>',t,count=1,flags=re.I)
   elif f'href="{NEWS[j]}"' not in t:
    t=t.replace('<div class="footer-bottom">',section_links(j)+'<div class="footer-bottom">',1)
   return t
  s=re.sub(r'<footer\b[^>]*>.*?</footer>',footer,s,count=1,flags=re.S)
  # Expose both distinct destinations in desktop and mobile navigation, retaining
  # all previous links and a compact masthead.
  def nav(m):
   content=m[2]
   # Keep the existing agenda destination and position; use the compact live label.
   nav_label=['Aujourd’hui','Today','اليوم','Hoy'][j]
   content=re.sub(r'(<a href="'+re.escape(AGENDA[j])+r'"[^>]*>).*?(</a>)',lambda a:a[1]+e(nav_label)+a[2],content,flags=re.S)
   route_links=''.join(f'<a href="{dest}"'+(' aria-current="page"' if u==dest else '')+f'>{e(label)}</a>' for dest,label in [(AGENDA[j],nav_label),(NEWS[j],NEWS_LABEL[j])] if f'href="{dest}"' not in content)
   return m[1]+content+route_links+m[3]
  for pattern in [r'(<nav class="nav"[^>]*>)(.*?)(</nav>)',r'(<nav id="menu"[^>]*>)(.*?)(</nav>)']:
   s=re.sub(pattern,nav,s,count=1,flags=re.S)
  if '/assets/news-architecture.css' not in s:s=s.replace('</head>','<link rel="stylesheet" href="/assets/news-architecture.css?v=1"></head>',1)
  write(u,s)
 for old,new in moved.items():
  j=lang_index(old);msg=['Cette page a déménagé.','This page has moved.','انتقلت هذه الصفحة.','Esta página se ha trasladado.'][j]
  write(old,f'<!doctype html><html lang="{LANG[j]}" dir="{"rtl" if j==2 else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(msg)}</title><link rel="canonical" href="{origin+new}"><meta http-equiv="refresh" content="0;url={new}"></head><body><p>{e(msg)} <a href="{new}">{e(new)}</a></p></body></html>')
