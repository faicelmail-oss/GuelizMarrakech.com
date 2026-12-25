"""One bilingual/RTL-aware editorial explorer, built from existing canonical links."""
import re, html
HOME=['/','/en/','/ar/','/es/']
COPY=[
 (['Explorer','Guéliz'],'Toutes les catégories','Voir les adresses','Glisser pour explorer','Fermer','Agenda','Proposer un bien','Rechercher un bien','Boutiques & marchés'),
 (['Explore','Guéliz'],'All categories','View places','Swipe to explore','Close','What’s on','List a property','Find a property','Shops & markets'),
 (['اكتشف','جليز'],'جميع الفئات','تصفح العناوين','مرر للاستكشاف','إغلاق','الفعاليات','اعرض عقارك','ابحث عن عقار','متاجر وأسواق'),
 (['Explora','Guéliz'],'Todas las categorías','Ver lugares','Desliza para explorar','Cerrar','Agenda','Anuncia tu inmueble','Encuentra un inmueble','Tiendas y mercados')
]
AGENDA=['/agenda/','/en/whats-on/','/ar/fi3aliyat/','/es/agenda/']
def e(value): return html.escape(html.unescape(value),quote=True)
def route_icon():
 # Original code-native Guéliz Art Deco curves and stair. No images or emojis.
 return '''<svg class="gx-geometry" viewBox="0 0 208 145" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
 <g class="gx-lines" stroke="currentColor" stroke-width="2.7" stroke-linecap="square" stroke-linejoin="miter">
  <path class="gx-path" pathLength="1" d="M22 145V86C22 34 61 3 114 3H190"/>
  <path class="gx-path" pathLength="1" d="M34 145V86C34 41 66 15 114 15H190"/>
  <path class="gx-path" pathLength="1" d="M46 145V86C46 51 71 27 114 27H190"/>
  <path class="gx-stair" d="M46 91H70V106H94V121H118V136H142V145"/>
 </g>
 <g transform="translate(134 72)"><g class="gx-star" fill="currentColor">
  <path d="M-5-25H5V-5L19-19 26-12 12 2H31V12H12L26 26 19 33 5 19V39H-5V19L-19 33-26 26-12 12H-31V2H-12L-26-12-19-19-5-5Z"/>
 </g></g>
 </svg>'''
def build(root,read,write):
 for j,u in enumerate(HOME):
  s=read(u); words,all_label,cta,hint,close,agenda_label,offer_label,search_label,shops_label=COPY[j]
  m=re.search(r'<nav class="quicknav city-signs".*?</nav>',s,re.S);assert m,u
  quick=re.findall(r'<a href="([^"]+)" class="city-sign city-sign-\d+"><span class="city-sign-copy"><strong>(.*?)</strong><small>(.*?)</small></span>.*?</a>',m[0],re.S);assert len(quick)==6,(u,len(quick))
  s=s.replace(m[0],'',1)
  m=re.search(r'<section class="category-hubs city-index">.*?</section>',s,re.S);assert m,u
  rows=re.findall(r'<a href="([^"]+)" class="home-category-link"><span>(.*?)</span>(<svg.*?</svg>)</a>',m[0],re.S);assert len(rows)==12,(u,len(rows))
  cats=[(uri,label) for uri,label,_ in rows]
  # Use only the canonical paths already supplied by the existing build.
  # The agenda is optional; use the actual homepage anchor href, not a guessed locale route.
  ag=re.search(r'<a\b[^>]*href="([^"]+)"[^>]*>(?:Tout l’agenda|Everything on|All events|جميع الفعاليات|Toda la agenda)',s)
  # Capture the actual link from the localized homepage agenda section if present.
  agsec=re.search(r'<section[^>]*id="agenda"[^>]*>.*?</section>',s,re.S)
  if agsec:
   am=re.search(r'<a\b[^>]*href="([^"]+)"',agsec[0]);aguri=am[1] if am else None
  else: aguri=None
  groups=[[cats[0],cats[1]],[cats[3]], [cats[4],cats[6]],[(quick[3][0],shops_label)],[cats[10]],[cats[11],cats[9]]]
  if aguri and aguri.startswith('/') and aguri!=cats[3][0]:groups[1].append((aguri,agenda_label))
  # All twelve categories are also present as direct anchors in the index.
  tabs=[];panels=[];steps=[]
  for i,(href,label,short) in enumerate(quick):
   tabs.append(f'<button type="button" class="gx-tab" id="gx-tab-{i}" role="tab" aria-controls="gx-panel-{i}" aria-selected="{str(i==0).lower()}" tabindex="{0 if i==0 else -1}">{label}</button>')
   links=''.join(f'<a class="gx-destination" href="{e(uri)}">{e(lab)}</a>' for uri,lab in groups[i])
   # Single-category tabs need no duplicate large call-to-action. The other tabs
   # link to the original broader destination as well as independent topic links.
   if len(groups[i])==1 and groups[i][0][0]==href: action=''
   else: action=f'<a class="gx-cta" href="{e(href)}">{e(cta)}<span aria-hidden="true"></span></a>'
   panels.append(f'<div class="gx-panel" id="gx-panel-{i}" role="tabpanel" aria-labelledby="gx-tab-{i}"><div class="gx-links">{links}</div>{action}</div>')
   steps.append(f'<button type="button" aria-label="{e(label)}" aria-current="{str(i==0).lower()}" data-gx-index="{i}"></button>')
  index=''.join(f'<a href="{e(uri)}">{e(label)}</a>' for uri,label in cats)
  section=f'''<section class="gx-explorer" aria-labelledby="gx-title">
  <div class="gx-inner"><div class="gx-head"><div class="gx-heading"><h2 id="gx-title"><span>{e(words[0])}</span> <span>{e(words[1])}</span></h2>
  <button class="gx-all" aria-expanded="false" aria-controls="gx-index" type="button">{e(all_label)}<i aria-hidden="true"></i></button></div>{route_icon()}</div>
  <div class="gx-index" id="gx-index"><div class="gx-index-links">{index}</div></div>
  <div class="gx-tab-window"><div class="gx-tabs" role="tablist" aria-label="{e(' '.join(words))}">{"".join(tabs)}<span class="gx-tab-indicator" aria-hidden="true"></span></div></div>
  <div class="gx-stage">{"".join(panels)}</div>
  <div class="gx-progress" aria-label="{e(hint)}">{"".join(steps)}<span class="gx-hint">{e(hint)}</span></div><div class="gx-corner" aria-hidden="true"></div></div></section>'''
  s=s.replace(m[0],section,1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-city-routes.css?v=3"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/home-city-routes.js?v=3"></script></body>',1)
  s=s.replace('/assets/district-map.js?v=herozoom9','/assets/district-map.js?v=cityroutes1')
  write(u,s)
