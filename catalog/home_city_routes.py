"""Homepage experience finder with canonical links and data from the published search index."""
import re, html, json
from urllib.parse import urlencode
HOME=['/','/en/','/ar/','/es/']
SEARCH=['/recherche/','/en/search/','/ar/bahth/','/es/buscar/']
COPY=[
 ['Explorer Guéliz','Toutes les catégories','À table','Séjourner','Sortir','Cuisine marocaine','Cafés','Terrasses','Hôtels','Piscine','Hôtels 5 étoiles','Ce soir','Discothèques','Dîners-spectacles','Musique live','Rooftops','Voir les résultats','Adresses','Au programme','Aucun événement annoncé pour ce soir','Voir les adresses pour sortir','Découvrir les adresses'],
 ['Explore Guéliz','All categories','Eat & drink','Stay','Nightlife','Moroccan food','Coffee & cafés','Terraces','Hotels','Pool','5-star hotels','Tonight','Nightclubs','Dinner shows','Live music','Rooftop bars','See results','Places','On the calendar','No events currently listed for tonight','Explore nightlife venues','Explore places'],
 ['اكتشف جليز','جميع الفئات','الأكل والشرب','الإقامة','السهر','المطبخ المغربي','المقاهي','التراسات','الفنادق','مسبح','فنادق 5 نجوم','هذه الليلة','نوادٍ ليلية','عشاء مع عرض','موسيقى حية','تراسات على السطح','عرض النتائج','أماكن','البرنامج','لا توجد فعاليات معلنة لهذه الليلة','اكتشف أماكن السهر','تصفح الأماكن'],
 ['Explora Guéliz','Todas las categorías','Comer y beber','Alojarse','Vida nocturna','Cocina marroquí','Cafés','Terrazas','Hoteles','Piscina','Hoteles de 5 estrellas','Esta noche','Discotecas','Cenas con espectáculo','Música en directo','Bares en azoteas','Ver resultados','Lugares','En la agenda','No hay eventos anunciados para esta noche','Explora los locales nocturnos','Explora los lugares']
]
QUERIES=[
 ['restaurant marocain','café','restaurant terrasse','hôtels','hôtel piscine','hôtel 5 étoiles','sorties ce soir','discothèques','dîner spectacle','musique live','rooftop'],
 ['Moroccan restaurant','cafés','restaurant terrace','hotels','hotel pool','5 star hotel','nightlife tonight','nightclubs','dinner shows','live music','rooftop bars'],
 ['مطعم مغربي','مقاهي','مطعم تراس','فنادق','فندق مسبح','فندق 5 نجوم','سهر هذه الليلة','نوادي ليلية','عشاء مع عرض','موسيقى حية','تراس على السطح'],
 ['restaurante marroquí','cafés','restaurante terraza','hoteles','hotel piscina','hotel 5 estrellas','vida nocturna esta noche','discotecas','cena con espectáculo','música en directo','bares en azoteas']
]
# Original hand-authored vector icon geometry; stroke animation is limited to selection.
ICONS=[
 '<circle cx="24" cy="24" r="13"/><circle class="gx-draw" pathLength="1" cx="24" cy="24" r="8"/><path d="M5 8v12c0 3 2 5 4 5s4-2 4-5V8M9 8v14m0 3v15M42 40V8c-5 4-7 11-7 17h7"/>',
 '<path d="M8 41V19C8 10 15 4 24 4s16 6 16 15v22H8Z"/><path class="gx-draw" pathLength="1" d="M14 41V21a10 10 0 0 1 20 0v20M3 41h42M19 11h10"/><path d="M24 23a3 3 0 1 0 2 5v8h-4v-8a3 3 0 0 0 2-5Z"/>',
 '<path d="M29 5A19 19 0 1 0 43 33 18.5 18.5 0 0 1 29 5Z"/><path class="gx-draw" pathLength="1" d="M25 14c-6 2-11 8-11 15 0 5 3 9 7 11"/><path d="M37 9v10m-5-5h10M43 23v4m-2-2h4"/>'
]
def e(v):return html.escape(html.unescape(str(v)),quote=True)
def matches(r,k):
 c=r['category']; f=r['features']
 return [c=='restaurant' and 'moroccan' in r['cuisines'],c=='cafe',c=='restaurant' and 'terrace' in f,c=='hotel',c=='hotel' and 'pool' in f,c=='hotel' and r.get('stars')==5,c=='night','nightclub_access' in f,'dinner_show' in f,'live_music' in f,'rooftop' in f][k]
def build(root,read,write):
 idx=json.loads((root/'public/assets/gueliz-search-index.json').read_text())
 for j,u in enumerate(HOME):
  s=read(u); t=COPY[j]; query=QUERIES[j]
  m=re.search(r'<nav class="quicknav city-signs".*?</nav>',s,re.S);assert m,u
  s=s.replace(m[0],'',1)
  m=re.search(r'<section class="category-hubs city-index">.*?</section>',s,re.S);assert m,u
  cats=re.findall(r'<a href="([^"]+)" class="home-category-link"><span>(.*?)</span><svg.*?</svg></a>',m[0],re.S);assert len(cats)==12,(u,len(cats))
  tabs=''.join(f'<button type="button" class="gx-mode" aria-pressed="{str(i==0).lower()}" data-mode="{i}"><svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{icon}</svg><span>{e(t[2+i])}</span></button>' for i,icon in enumerate(ICONS))
  index=''.join(f'<a href="{e(uri)}">{e(lab)}</a>' for uri,lab in cats)
  data=[]
  for k in range(11):
   rs=[r for r in idx['rows'] if matches(r,k)]
   # Use published, specific facts, with stable alphabetic order and a diverse set of results.
   rs.sort(key=lambda r:(not bool(r['summary'][j]),r['name'].casefold()))
   items=[{'name':r['name'],'detail':r['labels'][j],'url':r['urls'][j]} for r in rs]
   data.append({'label':t[5+k],'url':SEARCH[j]+'?'+urlencode({'q':query[k]}),'items':items})
  events=[{'name':ev['title'][j],'detail':ev['venue'],'url':ev['urls'][j],'date':ev['start'],'end':ev['end'],'time':ev['startTime']} for ev in idx['events'] if ev['nightlife']]
  payload=json.dumps({'data':data,'events':events,'text':t[16:],'lang':['fr','en','ar','es'][j]},ensure_ascii=False).replace('</','<\\/')
  def link(r):return f'<a class="gx-result" href="{e(r["url"])}"><strong>{e(r["name"])}</strong><small>{e(r["detail"])}</small></a>'
  first=data[0];initial=''.join(link(r) for r in first['items'][:3])
  section=f'''<section class="gx-explorer" aria-labelledby="gx-title"><div class="gx-head"><h2 id="gx-title">{e(t[0])}<span aria-hidden="true">.</span></h2><button class="gx-all" type="button" aria-expanded="false" aria-controls="gx-index">{e(t[1])}</button></div><div class="gx-modes" role="group" aria-label="{e(t[0])}">{tabs}<span class="gx-indicator" aria-hidden="true"></span></div><div class="gx-index" id="gx-index" hidden>{index}</div><div class="gx-intents" role="group">{''.join(f'<button type="button" aria-pressed="{str(k==0).lower()}" data-intent="{k}">{e(data[k]["label"])}</button>' for k in range(3))}</div><div class="gx-results" id="gx-results" aria-live="polite"><div class="gx-results-head"><span class="gx-count">{len(first['items'])} {e(t[17])}</span><a class="gx-see" href="{e(first['url'])}">{e(t[16])}</a></div><div class="gx-results-list">{initial}</div></div><noscript><nav class="gx-index">{index}</nav></noscript><script type="application/json" id="gx-data">{payload}</script></section>'''
  s=s.replace(m[0],section,1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-city-routes.css?v=4"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/home-city-routes.js?v=4"></script></body>',1)
  s=s.replace('/assets/district-map.js?v=herozoom9','/assets/district-map.js?v=cityroutes1')
  write(u,s)
