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
# Original geometric symbols: compact solid vector signs, not emoji or stock outline icons.
MOTIFS=[
'M3 3h7v7H3z M14 3h7v18h-7z M3 14h7v7H3z',
'M12 2c5 0 9 4 9 9 0 6-5 10-10 10-3 0-5-1-7-3 6 1 11-4 11-10 0-2-1-4-3-6z',
'M3 21V10L12 3l9 7v11h-5V11l-4-3-4 3v10z',
'M3 3h18v5H3z M3 10h12v5H3z M3 17h18v4H3z',
'M3 11l9-8 9 8v10h-7v-7h-4v7H3z',
'M3 3h8v8H3z M13 3h8v8h-8z M3 13h8v8H3z M13 13h8v8h-8z'
]
def motif(path):
 return '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="'+path+'"/></svg>'
def build(root,read,write):
 for j,u in enumerate(HOME):
  s=read(u);kicker,tabs,subs=COPY[j]
  m=re.search(r'<nav class="quicknav city-signs".*?</nav>',s,re.S);assert m
  rows=re.findall(r'<a href="([^"]+)" class="city-sign city-sign-\d+"><span class="city-sign-copy"><strong>(.*?)</strong><small>(.*?)</small></span>.*?</a>',m[0],re.S);assert len(rows)==6,(u,len(rows))
  links=[]
  for i,(href,label,short) in enumerate(rows):
   links.append(f'<a href="{href}" class="quarter-jump" style="--jump-ink:{COLOR[i]}"><span class="quarter-symbol">{motif(MOTIFS[i])}</span><span class="quarter-label">{label}</span></a>')
  rail=f'<nav class="quarter-wayfinding" aria-label="{e(kicker)}">{"".join(links)}</nav>'
  s=s.replace(m[0],rail,1)
  m=re.search(r'<section class="category-hubs city-index">.*?</section>',s,re.S);assert m
  title=re.search(r'<h2>(.*?)</h2>',m[0],re.S)[1]
  rows=re.findall(r'<a href="([^"]+)" class="home-category-link"><span>(.*?)</span>(<svg.*?</svg>)</a>',m[0],re.S)
  assert len(rows)==12,(u,len(rows))
  panels=[]
  for g in range(3):
   items=[]
   for n,(href,label,icon) in enumerate(rows[g*4:g*4+4]):
    items.append(f'<a class="quarter-destination" href="{href}"><span class="quarter-destination-label">{label}</span><span class="quarter-destination-mark" aria-hidden="true"></span></a>')
   palette=['#f3d9ce','#d9e3f2','#f2dfaf'][g]
   dark=['#9c3224','#234a81','#70500b'][g]
   mini=' · '.join(html.unescape(row[1]) for row in rows[g*4:g*4+4])
   panels.append(f'<details class="quarter-chapter" style="--chapter-paper:{palette};--chapter-ink:{dark}"'+(' open' if g==0 else '')+f'><summary><span class="quarter-chapter-numeral" aria-hidden="true">0{g+1}</span><span class="quarter-chapter-name">{e(tabs[g])}</span><span class="quarter-chapter-switch" aria-hidden="true"></span><span class="quarter-chapter-preview">{e(mini)}</span></summary><div class="quarter-chapter-body"><div class="quarter-destinations">{"".join(items)}</div></div></details>')
  section=f'<section class="quarter-explorer" aria-labelledby="quarter-explorer-title"><h2 id="quarter-explorer-title">{title}</h2><div class="quarter-chapters">{"".join(panels)}</div></section>'
  s=s.replace(m[0],section,1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-city-routes.css?v=2"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/home-city-routes.js?v=2"></script></body>',1)
  s=s.replace('/assets/district-map.js?v=herozoom9','/assets/district-map.js?v=cityroutes1')
  write(u,s)
