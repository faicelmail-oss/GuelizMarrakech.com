"""Shared visual hierarchy for existing ordinary place profiles only.
All identity, address, descriptions, actions and sources are existing HTML.
No catalog or community state is changed. Brand assets must be independently verified.
"""
import json,re,html,hashlib
from pathlib import Path
LANG=('fr','en','ar','es')
DIRECTORIES=('/adresses/','/en/places/','/ar/dalil/','/es/lugares/')
SHOPPING=('/shopping/','/en/shopping/','/ar/tasawwoq/','/es/compras/')
SHOPPING_LABEL=('Shopping','Shopping','التسوق','Compras')
CSS='<link rel="stylesheet" href="/assets/profile-masthead.css?v=1">'
PLACE=re.compile(r'<div class="place-heading"([^>]*)><div>(.*?)</div><div class="contact-actions">(.*?)</div></div>',re.S)
ABOUT=re.compile(r'<section\b[^>]*\bid="about"[^>]*>(.*?)</section>',re.S)
DESC=re.compile(r'<p class="description">(.*?)</p>',re.S)
NAV=re.compile(r'<nav\b(?=[^>]*(?:class="nav"|id="menu"))[^>]*>.*?</nav>',re.S)
ANCHOR=re.compile(r'<a\b[^>]*href="([^"]+)"[^>]*>.*?</a>',re.S)
def mark_assets(root):
 p=root/'catalog/profile-brand-marks.json'
 if not p.exists():return {}
 records=json.loads(p.read_text())['records'];result={}
 for slug,mark in records.items():
  asset=mark['asset']
  assert re.fullmatch(r'/assets/[a-zA-Z0-9._/-]+',asset) and '..' not in asset and mark['source'].startswith('https://'),(slug,asset)
  f=root/'public'/asset.lstrip('/')
  assert f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==mark['sha256'],(slug,asset)
  result[slug]=asset
 return result
def dedup_nav(s):
 count=0
 def nav(m):
  nonlocal count
  seen=set();desktop='class="nav"' in m[0]
  def anchor(a):
   nonlocal count
   href=a[1]
   if href not in DIRECTORIES:return a[0]
   if href in seen:count+=1;return ''
   seen.add(href)
   return a[0]
  result=ANCHOR.sub(anchor,m[0])
  if desktop and seen:
   directory=next(iter(seen));j=DIRECTORIES.index(directory)
   if SHOPPING[j] not in [a[1] for a in ANCHOR.finditer(result)]:
    result=ANCHOR.sub(lambda a:'<a href="'+SHOPPING[j]+'">'+SHOPPING_LABEL[j]+'</a>'+a[0] if a[1]==directory else a[0],result)
  return result
 return NAV.sub(nav,s),count
def standard(s,slug,asset=None):
 m=PLACE.search(s); assert m,slug
 about=ABOUT.search(s);assert about,slug
 desc=DESC.search(about[1]);assert desc,slug
 lead='<p class="profile-masthead-lead" id="about">'+desc[1]+'</p>'
 remaining=about[1][:desc.start()]+about[1][desc.end():]
 replacement='' if re.fullmatch(r'\s*<h2[^>]*>.*?</h2>\s*',remaining,re.S) else about[0].replace('id="about"','id="profile-details"',1).replace(desc[0],'',1)
 s=s[:about.start()]+replacement+s[about.end():]
 m=PLACE.search(s);assert m,slug
 mark=('<div class="profile-masthead-brand"><img src="'+html.escape(asset,quote=True)+'" alt="" width="205" height="116" decoding="async"></div>') if asset else ''
 hero='<div class="place-heading profile-masthead"'+m[1]+'><div class="profile-masthead-intro'+(' has-brand' if asset else '')+'">'+mark+'<div class="profile-masthead-identity">'+m[2]+lead+'</div></div><div class="contact-actions">'+m[3]+'</div></div>'
 return (s[:m.start()]+hero+s[m.end():]).replace('</head>',CSS+'</head>',1)
def civic(s,j,kind):
 # Address and existing working links are repeated in the overview only; the
 # source prayer schedule, historical body, and contact panel remain intact.
 m=re.search(r'<header class="hub-intro worship-intro"><div class="hub-intro-copy">(.*?)</div></header>',s,re.S)
 a=re.search(r'<aside class="worship-address-panel"><h2>.*?</h2><p>(.*?)</p>(.*?)</aside>',s,re.S)
 assert m and a,kind
 title=re.search(r'<h1>.*?</h1>',m[1],re.S);assert title
 goods=m[1][title.end():]
 before=m[1][:title.start()]
 if not before:
  label={'Mosque':['Mosquée','Mosque','مسجد','Mezquita'],'Church':['Église','Church','كنيسة','Iglesia'],'Synagogue':['Synagogue','Synagogue','معبد يهودي','Sinagoga']}[kind][j]
  before='<p class="place-type">'+label+'</p>'
 else:before=before.replace('<p>','<p class="place-type">',1)
 goods=goods.replace('<p>','<p class="profile-masthead-lead">',1)
 actions=[]
 for link in ANCHOR.finditer(a[2]):
  raw=re.sub(r'\sclass="[^"]*"','',link[0],count=1)
  klass='action-secondary' if link[1].startswith('tel:') else 'action-main'
  actions.append(raw.replace('<a ','<a class="'+klass+'" ',1))
 hero='<div class="place-heading profile-masthead civic-profile-masthead"><div class="profile-masthead-intro"><div class="profile-masthead-identity">'+before+title[0]+'<p class="place-address">'+a[1]+'</p>'+goods+'</div></div><div class="contact-actions">'+''.join(actions)+'</div></div>'
 return (s[:m.start()]+hero+s[m.end():]).replace('</head>',CSS+'</head>',1)
def apply(root,indexed,read,write,mapping,parents,worship_routes,museum_routes):
 marks=mark_assets(root)
 ordinary={route:slug for route,slug in mapping.items() if route not in parents}
 unknown=set(marks)-set(mapping.values())
 assert not unknown,unknown
 count=nav_count=civic_count=logo_count=0
 for u in indexed:
  s=read(u);old=s
  s,n=dedup_nav(s);nav_count+=n
  if u in ordinary and 'mav-profile-header' not in s:
   slug=ordinary[u];s=standard(s,slug,marks.get(slug));count+=1;logo_count+=bool(marks.get(slug))
  elif u in worship_routes:
   j,kind=worship_routes[u];s=civic(s,j,kind);civic_count+=1
  elif u in museum_routes:
   s=civic(s,museum_routes[u],'Museum');civic_count+=1
  if s!=old:write(u,s)
 print(f'Shared profile mastheads: {count} ordinary localized profiles, {civic_count} civic/informational, {logo_count} authentic brand placements; removed {nav_count} duplicate exact directory navigation links.')
