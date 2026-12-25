"""Accessible interactive wayfinding built from the existing localized links."""
import re,html
HOME=['/','/en/','/ar/','/es/']
COLOR=['#b73228','#704290','#245b9a','#a55112','#226357','#485a72']
TINT=['#fae3dc','#eee3fa','#e3edf8','#faead7','#e3f0e9','#e8edf2']
GROUPCOLOR=['#b84d38','#5f3c9c','#226357']
GROUPTINT=['#fdf1ec','#f2eefb','#ebf4ee']
# The map and navigation use real vector icons, without Unicode emoji fallback.
QUICK_GLYPHS=[
'M7 3v7M4 3v5a3 3 0 0 0 6 0V3M7 11v10M17 3v18M17 3c-3 3-4 6-4 10h4',
'M4 4h16l-8 9L4 4Zm8 9v8m-4 0h8M17 4l3-3',
'M3 20h18M5 17V9m5 8V9m4 8V9m5 8V9M2 7l10-5 10 5Z',
'M4 8h16l-1 13H5L4 8Zm4 1V6a4 4 0 0 1 8 0v3',
'M3 11l9-8 9 8v10H3V11Zm6 10v-7h6v7',
'M4 7h16v13H4V7Zm5 0V4h6v3M4 12h16m-11 0v2h4v-2'
]
# Concise action-oriented navigation labels, maintained separately in each language.
COPY=[
("Les essentiels de Guéliz",["À table & séjour","Culture & loisirs","Vie pratique"],["Réserver une table","Se retrouver","Préparer son séjour","Vibrer le soir","Musées & galeries","Trouver une boutique","Parcourir les rues","Bouger & se détendre","Soins & pharmacies","Espaces de travail","Acheter ou louer","Services de proximité"]),
("The best of Guéliz",["Dining & stays","Culture & leisure","Everyday needs"],["Find a table","Meet for coffee","Plan your stay","Go out tonight","Museums & galleries","Find a shop","Explore the streets","Move & unwind","Clinics & pharmacies","Find a workspace","Buy or rent","Local services"]),
("وجهات جليز",["الأكل والإقامة","الثقافة والترفيه","الحياة اليومية"],["اختر مطعماً","استراحة قهوة","خطط لإقامتك","السهر والموسيقى","متاحف وأروقة","تسوق في الحي","اكتشف الشوارع","رياضة واسترخاء","عيادات وصيدليات","فضاءات العمل","شراء أو كراء","خدمات محلية"]),
("Lo esencial de Guéliz",["Comer y alojarse","Cultura y ocio","Vida cotidiana"],["Encuentra mesa","Una pausa para café","Prepara tu estancia","Sal de noche","Museos y galerías","De compras","Recorre las calles","Deporte y bienestar","Clínicas y farmacias","Espacios de trabajo","Compra o alquila","Servicios locales"])
]
def e(s):return html.escape(html.unescape(s),quote=True)
def svg(path):return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>'
def build(root,read,write):
 for j,u in enumerate(HOME):
  s=read(u);kicker,tabs,subs=COPY[j]
  m=re.search(r'<nav class="quicknav city-signs".*?</nav>',s,re.S);assert m
  rows=re.findall(r'<a href="([^"]+)" class="city-sign city-sign-\d+"><span class="city-sign-copy"><strong>(.*?)</strong><small>(.*?)</small></span>.*?</a>',m[0],re.S);assert len(rows)==6,(u,len(rows))
  # A single editorial navigation rail, with a vector motif and responsive magnetic indicator.
  links=[]
  for i,(href,label,short) in enumerate(rows):
   links.append(f'<a href="{href}" class="urban-route" style="--route-color:{COLOR[i]};--route-tint:{TINT[i]}" data-route="{i}"><span class="urban-route-symbol">{svg(QUICK_GLYPHS[i])}</span><span class="urban-route-type">{label}</span><span class="urban-route-detail">{short}</span></a>')
  rail=f'<nav class="urban-ribbon" aria-label="{e(kicker)}"><div class="urban-ribbon-track" aria-hidden="true"><i></i></div><div class="urban-ribbon-links">{"".join(links)}</div></nav>'
  s=s.replace(m[0],rail,1)
  m=re.search(r'<section class="category-hubs city-index">.*?</section>',s,re.S);assert m
  title=re.search(r'<h2>(.*?)</h2>',m[0],re.S)[1]
  rows=re.findall(r'<a href="([^"]+)" class="home-category-link"><span>(.*?)</span>(<svg.*?</svg>)</a>',m[0],re.S)
  assert len(rows)==12,(u,len(rows))
  buttons=[];panels=[]
  for g in range(3):
   buttons.append(f'<button type="button" class="city-route-tab" id="route-tab-{g}" role="tab" data-line="{g}" aria-controls="route-panel-{g}" aria-selected="{str(g==0).lower()}" style="--line:{GROUPCOLOR[g]}"><i aria-hidden="true"></i><span>{e(tabs[g])}</span></button>')
   nodes=[]
   for n,(href,label,icon) in enumerate(rows[g*4:g*4+4]):
    nodes.append(f'<a class="city-stop city-stop-{n}" href="{href}"><span class="city-stop-marker">{icon}</span><span class="city-stop-label">{label}</span><span class="city-stop-extra">{e(subs[g*4+n])}</span></a>')
   panels.append(f'<div class="city-route-panel" id="route-panel-{g}" role="tabpanel" aria-labelledby="route-tab-{g}" style="--line:{GROUPCOLOR[g]};--line-tint:{GROUPTINT[g]}"><div class="city-route-diagram"><svg class="city-route-canvas" aria-hidden="true" focusable="false"><path class="city-route-ghost"/><path class="city-route-path"/><circle class="city-route-tracer" r="4"/></svg>{"".join(nodes)}</div></div>')
  atlas=f'<section class="city-atlas" aria-labelledby="city-atlas-title"><div class="city-atlas-top"><h2 id="city-atlas-title">{title}</h2><div class="city-route-tabs" role="tablist" aria-label="{e(html.unescape(title))}">{"".join(buttons)}<span class="city-tab-ink" aria-hidden="true"></span></div></div><div class="city-atlas-stage">{"".join(panels)}</div></section>'
  s=s.replace(m[0],atlas,1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-city-routes.css?v=1"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/home-city-routes.js?v=1"></script></body>',1)
  s=s.replace('/assets/district-map.js?v=herozoom9','/assets/district-map.js?v=cityroutes1')
  write(u,s)
