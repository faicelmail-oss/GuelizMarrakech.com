import re,json
from pathlib import Path
NAMES=('street.webp','avenue.webp','tea.webp','theatre.webp','night.webp','harti.webp')
ASSET=re.compile(r'/assets/(?:street|avenue|tea|theatre|night|harti)\.webp(?:\?[^"\s<]*)?')
def build(root,read,write,indexed,graph,setgraph):
 def clean(x):
  if isinstance(x,dict):
   if isinstance(x.get('url'),str) and ASSET.search(x['url']) and x.get('@type')=='ImageObject':return None
   return {k:v for k,y in x.items() if (v:=clean(y)) is not None}
  if isinstance(x,list):return [v for y in x if (v:=clean(y)) is not None]
  if isinstance(x,str) and ASSET.search(x):return None
  return x
 for u in indexed:
  s=read(u)
  if not ASSET.search(s):continue
  # Remove legacy default share photos; preserve exact event/poster imagery.
  s=re.sub(r'<meta\b[^>]*content="[^"]*/assets/(?:street|avenue|tea|theatre|night|harti)\.webp[^"]*"[^>]*>','',s,flags=re.I)
  s=re.sub(r'<figure\b[^>]*>\s*<img\b[^>]*src="/assets/(?:street|avenue|tea|theatre|night|harti)\.webp"[^>]*>.*?</figure>','',s,flags=re.S|re.I)
  s=re.sub(r'<div class="about-archive">\s*</div>','',s)
  s=re.sub(r'<div class="hero-photo">\s*<img\b[^>]*src="/assets/(?:street|avenue|tea|theatre|night|harti)\.webp"[^>]*>\s*</div>','',s,flags=re.S|re.I)
  s=re.sub(r'<img\b[^>]*src="/assets/(?:street|avenue|tea|theatre|night|harti)\.webp"[^>]*>','',s,flags=re.I)
  g=graph(s);s=setgraph(s,clean(g))
  # Only affected archive-view templates are rebalanced. No individual establishment redesigned.
  s=s.replace('<header class="about-hero">','<header class="about-hero archive-free">')
  s=re.sub(r'<section class="section-hero">(?=(?:(?!</section>).)*?</section>)',lambda m:m[0],s,count=1,flags=re.S)
  if '<section class="section-hero">' in s and 'class="hero-photo"' not in s:s=s.replace('<section class="section-hero">','<section class="section-hero archive-free">')
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/archive-free.css?v=1"></head>',1)
  if ASSET.search(s):raise ValueError('Unresolved licensed archive photo reference: '+u)
  write(u,s)
 # Preserve original source in Git history, but do not distribute these uncredited photos.
 for name in NAMES:
  p=root/'public/assets'/name
  if p.is_file():p.unlink()

 # Further retired archive assets, with corresponding public captions removed.
 for name in ("gueliz-street.webp","m-avenue/m-square-2022.webp","m-avenue/m-avenue-2026.webp"):
  p=root/"public/assets"/name
  if p.is_file():p.unlink()
