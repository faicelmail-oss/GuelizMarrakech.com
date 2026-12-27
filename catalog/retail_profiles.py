"""Concise, original editorial retail profiles. No prices, stock, delivery or return terms."""
import html,json,re
from pathlib import Path
DATA=json.loads((Path(__file__).parent/'retail-profiles.json').read_text())['profiles']
def e(value):return html.escape(str(value),quote=True)
def schema(node,d,j):
 p=DATA.get(d['slug'])
 if not p:return
 previous=node.get('description','')
 node['description']=(previous+' '+p['overview'][j]).strip()
def enrich(s,d,j):
 p=DATA.get(d['slug'])
 if not p:return s
 # Preserve short business summary; add local context and a compact overview of the range.
 s,n=re.subn(r'(<section[^>]*id="about"[^>]*>.*?<p class="description">.*?</p>)',lambda m:m[0]+f'<p class="retail-overview">{e(p["overview"][j])}</p>',s,count=1,flags=re.S)
 assert n==1,d['slug']
 title=['Les univers de la boutique','What you’ll find','أقسام المتجر','Qué encontrarás'][j]
 rows=''.join(f'<div class="retail-range-row"><dt>{e(g["title"][j])}</dt><dd>{e(g["description"][j])}</dd></div>' for g in p['collections'])
 block=f'<section class="information-section retail-editorial" id="retail-collections"><h2>{e(title)}</h2><dl class="retail-range">{rows}</dl></section>'
 m=re.search(r'<section[^>]*id="about"[^>]*>.*?</section>',s,re.S);assert m
 s=s[:m.end()]+block+s[m.end():]
 def jump(m):
  nav=m[0];a=re.search(r'<a href="#about">.*?</a>',nav,re.S)
  if not a:return nav
  return nav[:a.end()]+f'<a href="#retail-collections">{e(title)}</a>'+nav[a.end():]
 s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',jump,s,count=1,flags=re.S)
 return s.replace('</head>','<link rel="stylesheet" href="/assets/retail-profiles.css?v=2"></head>',1)
