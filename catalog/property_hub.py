"""Guéliz's own property service, replacing the agency category landing."""
import html,json,re,sys
from urllib.parse import urlencode
from pathlib import Path
BACKEND='https://gueliz-community.onrender.com'
def build(root,origin,read,write,meta,lg,setgraph,crumbs):
 sys.path.insert(0,str(root/'community'))
 from property_copy import LANGS,PATHS,TITLE,DESC,TYPES,DEALS,LAND,EXTRA,PERIODS,FIELDS
 def e(s):return html.escape(str(s),quote=True)
 def link(kind,j,**kw):return BACKEND+'/real-estate/'+kind+'?'+urlencode({'lang':LANGS[j],'site':origin,**kw})
 for j,u in enumerate(PATHS):
  t=LAND[j];a=EXTRA[j];s=read(u);s=meta(s,TITLE[j],DESC[j],u,PATHS);s=lg(s,j,PATHS)
  # A service page, not an agency list or an invented stock of property offers.
  g={'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':list(LANGS)},{'@type':'WebPage','@id':origin+u+'#webpage','url':origin+u,'name':TITLE[j],'description':DESC[j],'inLanguage':LANGS[j],'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':origin+u+'#breadcrumb'},'mainEntity':{'@id':origin+u+'#service'}},crumbs(j,u,t[0]),{'@type':'Service','@id':origin+u+'#service','name':t[0],'serviceType':t[5],'description':DESC[j],'provider':{'@type':'Organization','name':'Guéliz Marrakech','url':origin+'/'},'areaServed':{'@type':'Place','name':'Guéliz, Marrakech'},'url':origin+u}]}
  s=setgraph(s,g)
  types=''.join(f'<option value="{e(k)}">{e(x[j])}</option>' for k,x in TYPES.items())
  deals=''.join(f'<option value="{e(k)}">{e(x[j])}</option>' for k,x in DEALS.items())
  periods=''.join(f'<option value="{e(k)}">{e(x[j])}</option>' for k,x in PERIODS.items())
  cfg={'locale':LANGS[j],'types':{k:v[j] for k,v in TYPES.items()},'deals':{k:v[j] for k,v in DEALS.items()},'periods':{k:v[j] for k,v in PERIODS.items()},'contact':t[12],'price':t[13],'empty':t[11],'noMatch':a[6],'error':t[20],'area':a[7],'bedrooms':a[1],'bathrooms':a[2],'offer':link('offer',j),'search':link('search',j),'backend':BACKEND,'attrs':{k:{'label':v[0][j],'opts':{k:x[j] for k,x in v[1].items()} if isinstance(v[1],dict) else None} for k,v in FIELDS.items()}}
  rows=''.join(f'<a href="{e(link("search",j,type=k))}">{e(v[j])}</a>' for k,v in TYPES.items())
  crumbs_nav='<nav class="crumbs" aria-label="Breadcrumb"><a href="'+['/','/en/','/ar/','/es/'][j]+'">'+['Accueil','Home','الرئيسية','Inicio'][j]+'</a> / <span aria-current="page">'+e(t[0])+'</span></nav>'
  body=f'''<main class="wrap property-hub" id="main">{crumbs_nav}<header class="estate-heading"><p class="estate-eyebrow">{e(["Achat · Vente · Location","Buy · Sell · Rent","شراء · بيع · كراء","Compra · Venta · Alquiler"][j])}</p><h1>{e(t[0])}</h1><p><strong>{e(t[1])}</strong> {e(t[2])}</p><div class="estate-actions"><a class="estate-primary" href="{e(link('offer',j))}">{e(t[3])}</a><a class="estate-secondary" href="{e(link('search',j))}">{e(t[4])}</a></div></header>
<section class="estate-inventory"><div class="estate-section-title"><h2>{e(t[10])}</h2></div><form class="estate-filters" id="estate-filters"><label>{e(t[6])}<select name="deal"><option value="">{e(t[8])}</option>{deals}</select></label><label>{e(t[7])}<select name="type"><option value="">{e(t[9])}</option>{types}</select></label><label>{e(a[0])}<select name="period"><option value="">—</option>{periods}</select></label><label>{e(a[3])}<input type="number" min="1" name="budget" inputmode="numeric" placeholder="MAD"></label><label>{e(a[4])}<input type="number" min="1" name="surface" inputmode="numeric" placeholder="m²"></label><button type="reset">{e(a[5])}</button></form>
<p id="estate-status" role="status">{e(t[11])}</p><div id="estate-results" class="estate-results"></div><a id="estate-search" class="estate-secondary" href="{e(link('search',j))}">{e(t[4])}</a></section>
<section class="estate-types"><h2>{e(t[7])}</h2><nav aria-label="{e(t[7])}">{rows}</nav></section>
<section class="estate-process"><h2>{e(t[15])}</h2><ol>{''.join('<li>'+e(x[3:])+'</li>' for x in t[16:19])}</ol><p>{e(t[19])}</p><a class="estate-primary" href="{e(link('offer',j))}">{e(t[3])}</a></section>
<script type="application/json" id="estate-config">{json.dumps(cfg,ensure_ascii=False).replace('</','<\\/')}</script></main>'''
  s=re.sub(r'<main\b[^>]*>.*?</main>',lambda _:body,s,count=1,flags=re.S)
  s=re.sub(r'<script[^>]*src="/assets/(?:category-hubs|leaflet)\.js[^"]*"[^>]*></script>','',s)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/property-hub.css?v=1"></head>',1).replace('</body>','<script defer src="/assets/property-hub.js?v=2"></script></body>',1)
  write(u,s)
  # Existing home property block: direct commercial project routes, not other agencies.
  home=['/','/en/','/ar/','/es/'][j];s=read(home)
  section=f'<section class="section wrap" id="vivre"><div class="living"><div class="living-copy"><div class="eyebrow">{e(t[0])}</div><h2>{e(t[1])}</h2><p>{e(t[2])}</p><div class="living-links"><a href="{e(u)}">{e(t[10])}</a><a href="{e(link("offer",j))}">{e(t[3])}</a><a href="{e(link("search",j))}">{e(t[4])}</a></div></div></div></section>'
  s=re.sub(r'<section class="section wrap" id="vivre">.*?</section>',lambda _:section,s,count=1,flags=re.S);write(home,s)
