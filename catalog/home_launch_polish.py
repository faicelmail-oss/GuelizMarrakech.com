"""One name autocomplete and map, compact navigation, and complete localized footer."""
import html,re,json
from section_routes import AGENDA,NEWS
from smart_search import PATHS
HOME=['/','/en/','/ar/','/es/']
ABOUT=['/a-propos/','/en/about/','/ar/man-nahnou/','/es/quienes-somos/']
DIR=['/adresses/','/en/places/','/ar/dalil/','/es/lugares/']
LABEL=[
 ['Que cherchez-vous à Guéliz ?','Rechercher un lieu ou une activité','Rechercher','Toutes les adresses','Explorer','Sorties et culture','Informations et services','Agenda','Actualités','À propos','Crédits photos','Recherche','À proximité','Guéliz, Marrakech','Adresses et services du quartier','Voir tous les résultats'],
 ['What are you looking for in Guéliz?','Search a place or activity','Search','All places','Explore','Things to do','Information and services','What’s on','News','About us','Photo credits','Search','Near me','Guéliz, Marrakech','Local places and services','See all results'],
 ['عمّ تبحث في جليز؟','ابحث عن مكان أو نشاط','بحث','جميع العناوين','اكتشف','الأنشطة والثقافة','المعلومات والخدمات','الفعاليات','الأخبار','من نحن','حقوق الصور','بحث','بالقرب مني','جليز، مراكش','عناوين وخدمات الحي','عرض جميع النتائج'],
 ['¿Qué buscas en Guéliz?','Buscar un lugar o actividad','Buscar','Todos los lugares','Explorar','Ocio y cultura','Información y servicios','Agenda','Noticias','Quiénes somos','Créditos de fotos','Buscar','Cerca de mí','Guéliz, Marrakech','Lugares y servicios del barrio','Ver todos los resultados']]
ICONS=['M3 19V5m18 14V9H3m0 5h18M6 9V7h5v2','M4 3v7c0 3 6 3 6 0V3M7 3v18M17 3c-3 3-3 7 0 9h3M20 3v18','M3 7h15v6a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5V7Zm15 1h2a3 3 0 0 1 0 6h-2M3 21h17','M3 3h18l-9 10L3 3Zm9 10v8M7 21h10','M3 21h18M5 18V9m5 9V9m4 9V9m5 9V9M2 7l10-5 10 5Z','M3 8h18l-1 13H4L3 8Zm5 1V6a4 4 0 0 1 8 0v3','M9 3h6v6h6v6h-6v6H9v-6H3V9h6V3Z','M3 10v4m3-7v10m12-10v10m3-7v4M6 12h12','M3 5h18v13H3Zm5 16h8m-4-3v3','M3 11l9-8 9 8v10H3V11Zm6 10v-7h6v7','M3 7h18v14H3V7Zm5 0V3h8v4M3 12h18','M12 21v-7m0 0c-6 0-8-4-7-8 4 0 6 2 7 5 1-3 3-5 7-5 1 4-1 8-7 8Z']
def e(x):return html.escape(str(x),quote=True)
def svg(i):return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+ICONS[i]+'"/></svg>'
def build(root,read,write,indexed,hub):
 for j,u in enumerate(HOME):
  s=read(u);l=LABEL[j]
  m=re.search(r'<section class="hero district-hero illustrated-hero">.*?</section>',s,re.S);assert m
  hero=m[0]
  hero=re.sub(r'<a class="primary"[^>]*>.*?</a>','',hero,count=1,flags=re.S)
  hero=re.sub(r'<small id="district-count"[^>]*>.*?</small>','',hero,count=1,flags=re.S)
  hero=re.sub(r'<button id="district-mode"[^>]*>.*?</button>','',hero,count=1,flags=re.S)
  form=f'<form class="hero-autocomplete" action="{PATHS[j]}" method="get" role="search"><label for="query">{e(l[0])}</label><div class="hero-search-field"><input id="query" name="q" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="home-suggestions" autocomplete="off" placeholder="{e(l[1])}" required maxlength="240"><button type="submit" aria-label="{e(l[2])}"><svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></svg></button></div><div id="home-suggestions" role="listbox" hidden></div></form>'
  hero=hero.replace('<figure class="district-landmark-art">',form+'<figure class="district-landmark-art">',1)
  s=s.replace(m[0],hero,1)
  s=re.sub(r'<section class="smart-home hd-search">.*?</section>','',s,count=1,flags=re.S)
  # Remove only redundant homepage listing. Crawlable full catalogue remains linked.
  s=re.sub(r'<section class="directory" id="adresses">.*?</section>','',s,count=1,flags=re.S)
  s=re.sub(r'<div class="living-image">.*?</div>','',s,count=1,flags=re.S)
  # Grouped neighborhood index, not twelve identical cards.
  headings=[
   [('À table et séjourner','Restaurants, pauses et nuits à Guéliz'),('Découvertes et loisirs','Culture, boutiques et détente'),('Le quotidien','Santé, travail et projets immobiliers')],
   [('Eat, drink & stay','Dining, cafes, hotels and evenings'),('Explore & enjoy','Culture, shopping and time outdoors'),('Everyday life','Health, work and property')],
   [('المطاعم والإقامة','الأكل والمقاهي والفنادق والسهر'),('اكتشف واستمتع','الثقافة والتسوق والراحة'),('الحياة اليومية','الصحة والعمل والعقارات')],
   [('Comer y alojarse','Mesas, cafés, hoteles y noches'),('Descubrir y disfrutar','Cultura, compras y aire libre'),('El día a día','Salud, trabajo e inmuebles')]
  ][j]
  def cats(m):
   rows=re.findall(r'<a href="([^"]+)">(.*?)<span>(\d+)</span></a>',m[0],re.S)
   if len(rows)!=12:raise ValueError(f'Expected 12 category links, got {len(rows)}')
   groups=[[1,2,0,3],[4,5,11,7],[6,8,9,10]]
   title=re.search(r'<h2>.*?</h2>',m[0],re.S)[0]
   columns=[]
   for k,indices in enumerate(groups):
    h,sub=headings[k]
    items=''.join(f'<a href="{rows[i][0]}" class="home-category-link"><span>{rows[i][1]}</span>{svg(i)}</a>' for i in indices)
    columns.append(f'<div class="city-index-group city-index-{k}"><header><h3>{e(h)}</h3><p>{e(sub)}</p></header><nav aria-label="{e(h)}">{items}</nav></div>')
   return f'<section class="category-hubs city-index">{title}<div class="city-index-columns">{"".join(columns)}</div></section>'
  s=re.sub(r'<section class="category-hubs">.*?</section>',cats,s,count=1,flags=re.S)
  short=[
   ['Restaurants & cafés','Soirées et bars','Musées et galeries','Boutiques et marchés','Achat et location','Services et professionnels'],
   ['Restaurants & cafes','Bars and evenings','Museums and galleries','Shops and markets','Buy and rent','Local businesses'],
   ['فطور وغداء وعشاء','موسيقى وسهرات','متاحف وأروقة','محلات وأسواق','شراء وكراء','خدمات ومؤسسات'],
   ['Restaurantes y cafés','Bares y noches','Museos y galerías','Tiendas y mercados','Compra y alquiler','Servicios y negocios']
  ][j]
  def quick(m):
   rows=re.findall(r'<a href="([^"]+)"><span class="qicon">.*?</span>\s*<span[^>]*>(.*?)</span></a>',m[0],re.S)
   if len(rows)!=6:raise ValueError(f'Expected 6 primary navigation routes: {len(rows)}')
   order=[1,3,4,5,9,10]
   links=''.join(f'<a href="{u}" class="city-sign city-sign-{i}"><span class="city-sign-copy"><strong>{t}</strong><small>{e(short[i])}</small></span><span class="city-sign-mark">{svg(order[i])}</span></a>' for i,(u,t) in enumerate(rows))
   return '<nav class="quicknav city-signs" aria-label="'+e(LABEL[j][4])+'">'+links+'</nav>'
  s=re.sub(r'<div class="quicknav">.*?</div>',quick,s,count=1,flags=re.S)
  # Preserve only map state and original modal/business/menu behavior.
  s=re.sub(r'function render\(\)\{.*?(?=function modal\()',lambda _:r"""function render(){const y=$('#year');if(y)y.textContent=new Date().getFullYear();renderSpots();}
function normalizeHome(x){return String(x||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[’']/g,'');}
function renderSpots(){const term=normalizeHome($('#query').value).trim();const list=data.filter(d=>(active==='all'||d.c===active||d.extra?.includes(active))&&(!term||normalizeHome(d.n+' '+(d['n'+lang]||'')+' '+d[lang]+' '+d['d'+lang]).includes(term)));updateMap(list);}
function filter(c,scroll=true){active=c;$('#query').value='';renderSpots();$('#query').dispatchEvent(new Event('input'));if(scroll)$('#map').scrollIntoView({behavior:'smooth'});}
""",s,count=1,flags=re.S)
  s=s.replace("$('#searchTop').addEventListener('click',()=>{filter('all');setTimeout(()=>$('#query').focus({preventScroll:true}),350)})","$('#searchTop')?.addEventListener('click',()=>{$('#query').focus();$('#query').scrollIntoView({block:'center',behavior:'smooth'})})")
  s=s.replace('/assets/district-map.js"','/assets/district-map.js?v=always3d"')
  s=s.replace('</body>',f'<script type="application/json" id="home-search-labels">{json.dumps([l[15],DIR[j]],ensure_ascii=False)}</script><script defer src="/assets/home-autocomplete.js?v=1"></script></body>',1)
  write(u,s)
 # All canonical pages share a navigable, localized footer; preserve credits and legal notices.
 for u in indexed:
  j=next((i for i in [1,2,3] if u.startswith(HOME[i])),0);l=LABEL[j];s=read(u)
  m=re.search(r'<footer\b[^>]*>.*?</footer>',s,re.S)
  if not m:continue
  old=m[0]
  brand=re.search(r'<a[^>]*class="wordmark"[^>]*>.*?</a>',old,re.S)
  if not brand:continue
  # Use actual category hub labels and preserve nonmunicipal legal notice.
  labels=[['Hôtels','Restaurants','Cafés','Shopping','Santé','Sport et bien-être','Coworking','Immobilier','Entreprises et services','Art et culture','Vie nocturne','Découvrir Guéliz'],['Hotels','Restaurants','Cafes','Shopping','Healthcare','Fitness and wellness','Coworking','Real estate','Business and services','Art and culture','Nightlife','Explore Guéliz'],['فنادق','مطاعم','مقاهٍ','تسوق','صحة','رياضة وعافية','فضاءات العمل','عقارات','مؤسسات وخدمات','فن وثقافة','سهرات','اكتشف جليز'],['Hoteles','Restaurantes','Cafeterías','Compras','Salud','Deporte y bienestar','Coworking','Inmuebles','Negocios y servicios','Arte y cultura','Vida nocturna','Descubrir Guéliz']][j]
  keys=['hotel','restaurant','cafe','shop','health','wellness','cowork','property','services','culture','night','walk']
  def a(path,txt):return f'<a href="{e(path)}">{e(txt)}</a>'
  links=[a(hub(j,k),v) for k,v in zip(keys,labels)]
  bottom=re.search(r'<div class="footer-bottom">.*?</div>',old,re.S)
  credits=re.search(r'<button id="credits"[^>]*>.*?</button>',old,re.S)
  extra=[]
  for x in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',old,re.S):
   if re.search(r'privacy|legal|terms|confidential|mentions|politica|shurut|khususia',x[0],re.I):extra.append(a(x[0],re.sub('<[^>]+>','',html.unescape(x[1]))))
  body=f'<footer class="foot full-footer"><div class="wrap"><div class="footer-main"><div class="footer-brand">{brand[0]}<p>{e(l[14])}</p></div><div><strong>{e(l[4])}</strong>{links[0]}{links[1]}{links[2]}{links[3]}{links[4]}{links[5]}{a(DIR[j],l[3])}</div><div><strong>{e(l[5])}</strong>{links[9]}{links[10]}{links[11]}{a(AGENDA[j],l[7])}{a(NEWS[j],l[8])}</div><div><strong>{e(l[6])}</strong>{links[6]}{links[7]}{links[8]}{a(PATHS[j],l[11])}{a(ABOUT[j],l[9])}{"".join(extra)}{credits[0] if credits else a(HOME[j]+"#credits",l[10])}</div></div>{bottom[0] if bottom else ""}</div></footer>'
  s=s.replace(old,body,1).replace('</head>','<link rel="stylesheet" href="/assets/home-launch-polish.css?v=3"></head>',1);write(u,s)
