"""Editorial retail profiles: verified collection categories, designers and visitor choices.
No price or in-stock claims, no embedded third-party media."""
import html,json,re
from pathlib import Path
DATA=json.loads((Path(__file__).parent/'retail-profiles.json').read_text())['profiles']
LANGS=['fr','en','ar','es']
def e(value):return html.escape(str(value),quote=True)
def link(url,label):return f'<a class="retail-link" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
def schema(node,d,j):
 p=DATA.get(d['slug'])
 if not p:return
 previous=node.get('description','')
 node['description']=(previous+' '+p['overview'][j]).strip()
 existing=node.get('additionalProperty',[])
 if not isinstance(existing,list):existing=[existing]
 node['additionalProperty']=existing+[{'@type':'PropertyValue','name':g['title'][j],'value':g['examples'][j]} for g in p['collections']]
def enrich(s,d,j):
 p=DATA.get(d['slug'])
 if not p:return s
 # Preserve the site's existing summary, then expand the About section with editorial context.
 s,n=re.subn(r'(<section[^>]*id="about"[^>]*>.*?<p class="description">.*?</p>)',lambda m:m[0]+f'<p class="retail-overview">{e(p["overview"][j])}</p>',s,count=1,flags=re.S)
 assert n==1,d['slug']
 titles=[['Découvrir les collections','Créateurs à découvrir','Préparer votre visite','Voir la collection','Voir les créations','En savoir plus'],['Explore the collections','Designers to discover','Plan your visit','View collection','View the designs','Learn more'],['اكتشف التشكيلات','مصممون يستحقون الاكتشاف','خطط لزيارتك','عرض التشكيلة','عرض التصاميم','معلومات إضافية'],['Explora las colecciones','Diseñadores que descubrir','Organiza tu visita','Ver colección','Ver diseños','Más información']][j]
 note=['Parcourez les univers qui composent le concept store. Les collections changent et la disponibilité des articles est à vérifier en boutique ou en ligne.','Explore the different worlds within the concept store. Collections change; check availability in the shop or online.','استكشف أقسام المتجر المختلفة. تتغير التشكيلات، لذا تحقق من توفر المنتجات في المتجر أو عبر الإنترنت.','Explora las distintas secciones de la tienda. Las colecciones cambian; comprueba la disponibilidad en tienda o en línea.'][j]
 # An editorial two-column index, not a copied product catalog or fake offer.
 groups=''.join(f'<article class="retail-collection"><header><span class="retail-num">{i+1:02d}</span><h3>{e(g["title"][j])}</h3></header><p>{e(g["description"][j])}</p><p class="retail-examples">{e(g["examples"][j])}</p>{link(g["url"],titles[3])}</article>' for i,g in enumerate(p['collections']))
 designers=''.join(f'<article class="retail-designer"><h3>{e(g["name"])}</h3><div><p>{e(g["description"][j])}</p>{link(g["url"],titles[4])}</div></article>' for g in p['designers'])
 questions=''.join(f'<div class="retail-question"><dt>{e(g["q"][j])}</dt><dd>{e(g["a"][j])} {link(g["url"],titles[5])}</dd></div>' for g in p['questions'])
 block=f'<section class="information-section retail-editorial" id="retail-collections"><h2>{e(titles[0])}</h2><p class="retail-note">{e(note)}</p><div class="retail-collection-grid">{groups}</div></section><section class="information-section retail-editorial" id="retail-designers"><h2>{e(titles[1])}</h2><div class="retail-designers">{designers}</div></section><section class="information-section retail-editorial" id="retail-visit"><h2>{e(titles[2])}</h2><dl class="retail-questions">{questions}</dl></section>'
 m=re.search(r'<section[^>]*id="about"[^>]*>.*?</section>',s,re.S);assert m
 s=s[:m.end()]+block+s[m.end():]
 def jump(m):
  nav=m[0]
  a=re.search(r'<a href="#about">.*?</a>',nav,re.S)
  if not a:return nav
  insertion=''.join(f'<a href="#retail-{i}">{e(t)}</a>' for i,t in zip(('collections','designers','visit'),titles[:3]))
  return nav[:a.end()]+insertion+nav[a.end():]
 s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',jump,s,count=1,flags=re.S)
 return s.replace('</head>','<link rel="stylesheet" href="/assets/retail-profiles.css?v=1"></head>',1)
