"""Original pictogram system and data-driven local experience samples."""
import re,html,json
from urllib.parse import urlencode
HOME=['/','/en/','/ar/','/es/']
SEARCH=['/recherche/','/en/search/','/ar/bahth/','/es/buscar/']
COPY=[
 ['Explorer Guéliz','Toutes les catégories','Manger','Séjourner','Sortir','Culture','Tout','Terrasse','Végétarien','Piscine','Réunions','3 étoiles','4 étoiles','5 étoiles','Ce soir','Discothèques','Dîners-spectacles','Musique live','Rooftops','Cocktails','Voir plus','adresses','Au programme','Aucun événement annoncé ce soir','Exemples d’adresses','Exemples de lieux','Exemples de sorties','Exemples de visites','Choisir un type'],
 ['Explore Guéliz','All categories','Eat','Stay','Nightlife','Culture','All','Terraces','Vegetarian','Pool','Meetings','3-star','4-star','5-star','Tonight','Nightclubs','Dinner shows','Live music','Rooftops','Cocktails','See more','places','On the calendar','No events currently listed tonight','A taste of Guéliz','Places to stay','Places to go','Places to discover','Choose a type'],
 ['اكتشف جليز','جميع الفئات','الأكل','الإقامة','السهر','الثقافة','الكل','تراس','نباتي','مسبح','اجتماعات','3 نجوم','4 نجوم','5 نجوم','هذه الليلة','نوادٍ ليلية','عشاء مع عرض','موسيقى حية','تراسات على السطح','كوكتيلات','عرض المزيد','أماكن','البرنامج','لا توجد فعاليات معلنة لهذه الليلة','اقتراحات للأكل','اقتراحات للإقامة','اقتراحات للسهر','اقتراحات للزيارة','اختر النوع'],
 ['Explora Guéliz','Todas las categorías','Comer','Dormir','Noche','Cultura','Todo','Terrazas','Vegetariano','Piscina','Reuniones','3 estrellas','4 estrellas','5 estrellas','Esta noche','Discotecas','Cenas con espectáculo','Música en directo','Azoteas','Cócteles','Ver más','lugares','En la agenda','No hay eventos anunciados esta noche','Sabores de Guéliz','Dónde alojarse','Dónde salir','Lugares para descubrir','Elige un tipo']
]
# Drawn in-house as four distinct, filled, editorial pictograms. Not icon-font glyphs or copied artwork.
ICONS=[
 '''<circle cx="48" cy="50" r="32" fill="#f3b844"/><circle cx="48" cy="50" r="25" fill="#fff"/><path d="M37 33a20 20 0 0 1 24 3M41 69a20 20 0 0 1-13-15" stroke="#1b2220" fill="none" stroke-width="2.5"/><path d="M43 47c2-9 10-10 15-6 7 6 3 17-5 19-9 2-17-5-10-13Z" fill="#e84b37"/><path d="M48 44c-3-7 0-13 6-14 3 6 0 13-6 14Z" fill="#1b2220"/><path d="M9 19v27q0 7 7 7t7-7V19M16 19v62M85 81V19q-12 12-12 31h12" stroke="#1b2220" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><g class="gx-motion gx-steam" stroke="#e84b37" stroke-width="2" fill="none" opacity="0"><path d="M38 20q-4-5 0-10M48 18q-4-5 0-12M58 20q-4-5 0-10"/></g>''',
 '''<path d="M18 45V31q0-24 30-26t30 26v14" fill="#b9dbe3" stroke="#1b2220" stroke-width="3"/><path d="M32 36V28a16 16 0 0 1 32 0v8" stroke="#1b2220" stroke-width="3" fill="none"/><circle cx="48" cy="28" r="5" fill="#f0ac36"/><path d="M10 44v34M86 44v34M11 70h74M19 48H77a9 9 0 0 1 9 9v13H10V57a9 9 0 0 1 9-9Z" fill="#1b2220" stroke="#1b2220" stroke-width="3" stroke-linecap="round"/><path d="M19 42h24q4 0 4 5H15q0-5 4-5Zm34 0h24q4 0 4 5H49q0-5 4-5Z" fill="#fff" stroke="#1b2220" stroke-width="2"/><path d="M14 56h68v10H14z" fill="#e84b37"/><g class="gx-motion gx-key" transform="translate(67 12)"><circle cx="0" cy="0" r="5" stroke="#1b2220" stroke-width="2" fill="#f0ac36"/><path d="M0 5v11h5m-5-4h3" stroke="#1b2220" stroke-width="2" fill="none" stroke-linecap="round"/></g>''',
 '''<g class="gx-motion gx-record"><circle cx="65" cy="31" r="26" fill="#1b2220"/><circle cx="65" cy="31" r="8" fill="#f5e1a3"/><circle cx="65" cy="31" r="2.5" fill="#1b2220"/><path d="M45 31a20 20 0 0 1 20-20m-16 20a16 16 0 0 1 16-16m20 16a20 20 0 0 1-20 20m16-20a16 16 0 0 1-16 16" stroke="#fff" stroke-width="1.7" fill="none"/></g><path d="M9 34h54L39 61q-3 3-6 0Z" fill="#fff" stroke="#1b2220" stroke-width="3.5" stroke-linejoin="round"/><path d="M17 41h38L37 60q-1 1-2 0Z" fill="#ef6256"/><path d="M36 63v18M21 81h30" fill="none" stroke="#1b2220" stroke-width="4" stroke-linecap="round"/><circle cx="49" cy="38" r="7" fill="#f5bf42" stroke="#1b2220" stroke-width="2"/><path d="M49 32v12m-5-6h10" stroke="#fff" stroke-width="1.3"/><path d="M9 19l10 4m-4-13 3 8" stroke="#e84b37" stroke-width="2.5" stroke-linecap="round"/>''',
 '''<path d="M14 80V43Q14 8 48 8t34 35v37Z" fill="#1b2220"/><path d="M23 77V43q0-26 25-26t25 26v34" fill="#e9b64d"/><path d="M30 77V43q0-19 18-19t18 19v34" fill="#fff"/><path d="M38 55l11-12 10 12v15H38Z" fill="#e84b37"/><circle cx="54" cy="36" r="5" fill="#75a8bd"/><path d="M9 80h78M19 86h58" stroke="#1b2220" stroke-width="3" stroke-linecap="round"/><g class="gx-motion gx-culture"><path d="M30 77V43q0-19 18-19t18 19v34" stroke="#75a8bd" stroke-width="2" fill="none" stroke-dasharray="1" pathLength="1"/></g>'''
]
def e(v):return html.escape(html.unescape(str(v)),quote=True)
def pick(rows,keyfunc):
    # First show eight genuinely different types when available, then remaining matching places.
    rows=sorted(rows,key=lambda r:(not bool(r['summary'][1]),r['name'].casefold()))
    used=set();sample=[]
    for r in rows:
        k=keyfunc(r)
        if k not in used:sample.append(r);used.add(k)
        if len(sample)==8:break
    for r in rows:
        if len(sample)==8:break
        if r not in sample:sample.append(r)
    return sample
def build(root,read,write):
 idx=json.loads((root/'public/assets/gueliz-search-index.json').read_text())
 presets={}
 for j,u in enumerate(HOME):
  s=read(u);t=COPY[j]
  m=re.search(r'<nav class="quicknav city-signs".*?</nav>',s,re.S);assert m,u;s=s.replace(m[0],'',1)
  m=re.search(r'<section class="category-hubs city-index">.*?</section>',s,re.S);assert m,u
  cats=re.findall(r'<a href="([^"]+)" class="home-category-link"><span>(.*?)</span><svg.*?</svg></a>',m[0],re.S);assert len(cats)==12,(u,len(cats))
  tabs=''.join(f'<button type="button" class="gx-mode" aria-pressed="{str(i==0).lower()}" data-mode="{i}"><svg viewBox="0 0 96 96" aria-hidden="true">{icon}</svg><strong>{e(t[2+i])}</strong></button>' for i,icon in enumerate(ICONS))
  index=''.join(f'<a href="{e(uri)}">{e(lab)}</a>' for uri,lab in cats)
  data=[[],[],[],[]]
  rows=idx['rows'];foods=[r for r in rows if r['category']=='restaurant'];hotels=[r for r in rows if r['category']=='hotel'];night=[r for r in rows if r['category']=='night'];culture=[r for r in rows if r['category']=='culture'];cafes=[r for r in rows if r['category']=='cafe']
  restaurant=['restaurant','restaurant','مطعم','restaurante'][j]; hotel=['hôtel','hotel','فندق','hotel'][j]
  catlabel=lambda k:idx['categories'][k][j]
  def item(r,mode):
   if mode==0 and r['cuisines']:tag=idx['cuisines'][r['cuisines'][0]][j]
   elif mode==1 and r.get('stars'):tag=str(r['stars'])+' '+['étoiles','stars','نجوم','estrellas'][j]+' · '+r['labels'][j]
   elif mode==2:tag=r['labels'][j]
   else:tag=r['labels'][j]
   featurekeys={'0':['terrace','vegetarian','lunch','dinner'],'1':['pool','meeting_room','breakfast','parking'],'2':['nightclub_access','dinner_show','live_music','cocktail_bar','dj'],'3':[]}[str(mode)]
   feats=[idx['features'][k][j] for k in featurekeys if k in r['features']][:2]
   return {'name':r['name'],'detail':tag,'note':' · '.join(feats),'url':r['urls'][j]}
  def add(mode,label,query,rs,key=None,kind=''):
   if not rs and kind!='tonight':return
   if key is None:key=(lambda r: (r['cuisines'][0] if r['cuisines'] else r['type'])) if mode==0 else (lambda r:r['type'])
   sample=pick(rs,key)
   code='f'+str(mode)+'-'+str(len(data[mode]))
   presets[code]={'slugs':[r['slug'] for r in rs],'kind':kind}
   data[mode].append({'label':label,'url':SEARCH[j]+'?'+urlencode({'q':query,'experience':code}),'count':len(rs),'items':[item(r,mode) for r in sample],'kind':kind})
  add(0,t[6],restaurant,foods)
  for k in ['moroccan','french','italian','spanish','portuguese','lebanese','japanese','mediterranean','fusion','turkish','vietnamese','australian']:
   lab=idx['cuisines'][k][j]
   add(0,lab,restaurant+' '+(['international','international','عالمي','internacional'][j] if k=='fusion' else lab),[r for r in foods if k in r['cuisines']])
  add(0,catlabel('cafe'),['café','cafés','مقاهي','cafés'][j],cafes)
  add(0,t[7],restaurant+' '+idx['features']['terrace'][j],[r for r in foods if 'terrace' in r['features']])
  add(0,t[8],restaurant+' '+['végétarien','vegetarian','نباتي','vegetariano'][j],[r for r in foods if 'vegetarian' in r['features']])
  add(1,t[6],hotel,hotels)
  for k in ['boutiquehotel','aparthotel','hotelspa']:
   lab=idx['kindLabels'][k][j];add(1,lab,lab,[r for r in hotels if r['type']==k])
  for n in [3,4,5]:add(1,t[8+n],hotel+' '+str(n)+' '+['étoiles','stars','نجوم','estrellas'][j],[r for r in hotels if r.get('stars')==n])
  add(1,t[9],hotel+' '+['piscine','pool','مسبح','piscina'][j],[r for r in hotels if 'pool' in r['features']])
  add(1,t[10],hotel+' '+idx['features']['meeting_room'][j],[r for r in hotels if 'meeting_room' in r['features']])
  add(2,t[6],['sortir','nightlife','السهر','ocio nocturno'][j],night)
  add(2,t[14],['sorties ce soir','nightlife tonight','السهر هذه الليلة','ocio nocturno esta noche'][j],night,kind='tonight')
  for k,lab,q in [('nightclub_access',t[15],['discothèques','nightclubs','نوادي ليلية','discotecas'][j]),('dinner_show',t[16],['dîner spectacle','dinner shows','عشاء مع عرض','cenas con espectáculo'][j]),('live_music',t[17],['musique live','live music','موسيقى حية','música en directo'][j]),('rooftop',t[18],['rooftop','rooftop bars','تراس على السطح','bares en azoteas'][j]),('cocktail_bar',t[19],['bar à cocktails','cocktail bars','بار كوكتيل','coctelerías'][j])]:
   add(2,lab,q,[r for r in rows if k in r['features']])
  add(3,t[6],['art & culture','art culture','الفن والثقافة','arte y cultura'][j],culture)
  for k in ['gallery','museum','cinema','theatre','bookshop','culturalinstitute','culturalcenter','conferencecenter','familyentertainment']:
   lab=idx['kindLabels'][k][j];add(3,lab,lab,[r for r in culture if r['type']==k])
  events=[{'name':ev['title'][j],'detail':ev['venue'],'note':ev['startTime'] or '', 'url':ev['urls'][j],'date':ev['start'],'end':ev['end']} for ev in idx['events'] if ev['nightlife']]
  payload=json.dumps({'data':data,'events':events,'text':t[20:],'lang':['fr','en','ar','es'][j]},ensure_ascii=False).replace('</','<\\/')
  def link(r):return f'<a class="gx-result" href="{e(r["url"])}"><span class="gx-result-type">{e(r["detail"])}</span><strong>{e(r["name"])}</strong><small>{e(r["note"])}</small></a>'
  first=data[0][0];initial=''.join(link(r) for r in first['items'])
  section=f'''<section class="gx-explorer" aria-labelledby="gx-title"><div class="gx-head"><h2 id="gx-title">{e(t[0])}<span aria-hidden="true">.</span></h2><button class="gx-all" type="button" aria-expanded="false" aria-controls="gx-index">{e(t[1])}</button></div><div class="gx-modes" role="group" aria-label="{e(t[0])}">{tabs}<span class="gx-indicator" aria-hidden="true"></span></div><div class="gx-index" id="gx-index" hidden>{index}</div><div class="gx-filterbar"><span class="gx-filter-label">{e(t[28])}</span><div class="gx-intents" role="group">{''.join(f'<button type="button" aria-pressed="{str(k==0).lower()}" data-intent="{k}">{e(d["label"])}</button>' for k,d in enumerate(data[0]))}</div></div><div class="gx-results" id="gx-results" aria-live="polite"><div class="gx-results-head"><div><h3 class="gx-sample-title">{e(t[24])}</h3><span class="gx-count">{first['count']} {e(t[21])}</span></div></div><div class="gx-results-list">{initial}</div><div class="gx-more"><a class="gx-see" href="{e(first['url'])}">{e(t[20])}</a></div></div><noscript><nav class="gx-index">{index}</nav></noscript><script type="application/json" id="gx-data">{payload}</script></section>'''
  s=s.replace(m[0],section,1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-city-routes.css?v=7"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/home-city-routes.js?v=7"></script></body>',1)
  s=s.replace('/assets/district-map.js?v=herozoom10','/assets/district-map.js?v=cityroutes2')
  write(u,s)

 (root/'public/assets/gueliz-experience-index.json').write_text(json.dumps(presets,ensure_ascii=False,separators=(',',':')))
