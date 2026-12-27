"""Verified, localized restaurant food examples and visit facts.
No imported review ratings, external review copies, prices or inferred diet labels.
"""
from pathlib import Path
from html import escape
from datetime import date
import json,re
from urllib.parse import urlsplit
P=Path(__file__).with_name('restaurant-dining-details.json')
DATA=json.loads(P.read_text())
TITLES=['Quelques plats à la carte','Selected dishes','مختارات من الأطباق','Algunos platos de la carta']
VISIT=['Pour préparer votre visite','Planning your visit','معلومات قبل الزيارة','Antes de tu visita']
MONTHS=[['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'],['January','February','March','April','May','June','July','August','September','October','November','December'],['يناير','فبراير','مارس','أبريل','ماي','يونيو','يوليوز','غشت','شتنبر','أكتوبر','نونبر','دجنبر'],['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']]
def stamp(v,j):
 d=date.fromisoformat(v)
 f=[f'{d.day} {MONTHS[j][d.month-1]} {d.year}',f'{MONTHS[j][d.month-1]} {d.day}, {d.year}',f'{d.day} {MONTHS[j][d.month-1]} {d.year}',f'{d.day} de {MONTHS[j][d.month-1]} de {d.year}']
 return f[j]
def localized(v):
 return isinstance(v,list) and len(v)==4 and all(isinstance(x,str) and x.strip() for x in v)
def validate(r):
 date.fromisoformat(r['checked'])
 if r.get('menuDate'):date.fromisoformat(r['menuDate'])
 if r.get('menuUrl'):
  u=urlsplit(r['menuUrl']);assert u.scheme=='https' and u.hostname and not u.username
 items=r.get('dishes',[]);assert 0<len(items)<=8
 for x in items:assert localized(x['name']) and localized(x['description'])
 for x in r.get('visit',[]):
  assert localized(x['label']) and localized(x['text']) and x['basis'] in ('operator','recurring','uncertain')
  if 'feature' in x:
   assert x['basis']=='operator' and localized(x['feature']) and isinstance(x.get('value'),bool)
 assert r.get('sources') and all(urlsplit(s).scheme=='https' for s in r['sources'])
 return r
def has(d):return d.get('slug') in DATA
def note(r,j):
 t=stamp(r['checked'],j)
 if r.get('menuDate'):
  m=stamp(r['menuDate'],j)
  return [f'Sélection de la carte publiée le {m}, consultée le {t}. Les plats peuvent évoluer.',f'Examples from the menu dated {m}, checked {t}. Dishes may change.',f'مختارات من القائمة المؤرخة في {m}، تمت مراجعتها في {t}. قد تتغيّر الأطباق.',f'Selección de la carta del {m}, consultada el {t}. Los platos pueden cambiar.'][j]
 return [f'Sélection de la carte consultée le {t}. Les plats peuvent évoluer.',f'Examples from the menu checked {t}. Dishes may change.',f'مختارات من القائمة التي تمت مراجعتها في {t}. قد تتغيّر الأطباق.',f'Selección de la carta consultada el {t}. Los platos pueden cambiar.'][j]
def apply_schema(node,d,j):
 r=DATA.get(d.get('slug'))
 if not r:return
 validate(r)
 menu={'@type':'Menu','name':TITLES[j],'description':note(r,j),'inLanguage':['fr','en','ar','es'][j],'hasMenuSection':{'@type':'MenuSection','name':TITLES[j],'hasMenuItem':[{'@type':'MenuItem','name':x['name'][j],'description':x['description'][j]} for x in r['dishes']]}}
 if r.get('menuUrl'):menu['url']=r['menuUrl']
 node['hasMenu']=menu
 if r.get('menuUrl'):node['menu']=r['menuUrl']
 features=[{'@type':'LocationFeatureSpecification','name':x['feature'][j],'value':x['value']} for x in r.get('visit',[]) if 'feature' in x]
 if features:
  existing=node.get('amenityFeature',[])
  if not isinstance(existing,list):existing=[existing]
  node['amenityFeature']=existing+features
def render(s,d,j):
 r=DATA.get(d.get('slug'))
 if not r:return s
 validate(r)
 if 'id="selected-dishes"' in s:return s
 dishes=''.join(f'<article class="restaurant-menu-row no-document"><div class="restaurant-menu-copy"><h3>{escape(x["name"][j])}</h3><p>{escape(x["description"][j])}</p></div></article>' for x in r['dishes'])
 body=f'<section class="information-section restaurant-menus" id="selected-dishes"><h2>{TITLES[j]}</h2><p class="description">{escape(note(r,j))}</p><div class="restaurant-menu-list">{dishes}</div></section>'
 if r.get('visit'):
  rows=''.join(f'<div><dt>{escape(x["label"][j])}</dt><dd>{escape(x["text"][j])}</dd></div>' for x in r['visit'])
  body+=f'<section class="information-section restaurant-menus" id="dining-visit"><h2>{VISIT[j]}</h2><dl class="restaurant-visit-facts">{rows}</dl></section>'
 m=re.search(r'<section\b[^>]*id="about"[^>]*>.*?</section>',s,re.S)
 assert m,'Missing About section '+d.get('slug','')
 s=s[:m.end()]+body+s[m.end():]
 def nav(m):
  t=m[0]; a=re.search(r'<a href="#about">.*?</a>',t,re.S)
  if not a:return t
  return t[:a.end()]+f'<a href="#selected-dishes">{TITLES[j]}</a>'+t[a.end():]
 s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',nav,s,count=1,flags=re.S)
 css='<link rel="stylesheet" href="/assets/editorial-profile.css">'
 if 'editorial-profile.css' not in s:s=s.replace('</head>',css+'</head>',1)
 return s
