"""Category-specific dining information, rendered from verified localized records."""
from pathlib import Path
from html import escape
from datetime import date
import json,re
from urllib.parse import urlsplit
P=Path(__file__).with_name('restaurant-dining-details.json')
DATA=json.loads(P.read_text())
TITLES=['À la carte','On the menu','من قائمة الطعام','En la carta']
DELIVERY=['Sélection pour la livraison','Delivery menu selection','مختارات من قائمة التوصيل','Selección de platos a domicilio']
EXAMPLES=['Plats servis précédemment','Previously served dishes','أطباق قُدّمت سابقًا','Platos servidos anteriormente']
VISIT=['Informations pratiques','Dining information','معلومات عملية','Información práctica']
MONTHS=[['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'],['January','February','March','April','May','June','July','August','September','October','November','December'],['يناير','فبراير','مارس','أبريل','ماي','يونيو','يوليوز','غشت','شتنبر','أكتوبر','نونبر','دجنبر'],['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']]
DIETS={'VegetarianDiet':['Végétarien','Vegetarian','نباتي','Vegetariano'],'VeganDiet':['Végan','Vegan','نباتي صرف','Vegano'],'GlutenFreeDiet':['Sans gluten','Gluten-free','خالٍ من الغلوتين','Sin gluten']}
def localized(v):
 return isinstance(v,list) and len(v)==4 and all(isinstance(x,str) and x.strip() for x in v)
def https(v):
 u=urlsplit(v);return u.scheme=='https' and u.hostname and not u.username
def sections(r):
 return r.get('groups') or [{'name':TITLES,'dishes':r['dishes']}]
def validate(r):
 date.fromisoformat(r['checked'])
 if r.get('menuDate'):date.fromisoformat(r['menuDate'])
 if r.get('menuUrl'):assert https(r['menuUrl'])
 if r.get('cuisine'):assert localized(r['cuisine'])
 if r.get('reportedLabel'):assert r.get('sourceKind')=='reported' and localized(r['reportedLabel'])
 if r.get('paymentAccepted'):assert localized(r['paymentAccepted']) and any(x['basis']=='operator' and x['label'][1]=='Payment' for x in r.get('visit',[]))
 if 'acceptsReservations' in r:assert r['acceptsReservations'] is False and not r.get('reservationUrl') and not any(x.get('role')=='reservation' for x in r.get('links',[]))
 if r.get('reservationUrl'):assert https(r['reservationUrl']) and any(x.get('role')=='reservation' and x['url']==r['reservationUrl'] for x in r.get('links',[]))
 if r.get('menuYear'):assert 1900<=r['menuYear']<=date.fromisoformat(r['checked']).year
 groups=sections(r);assert 1<=len(groups)<=12
 assert all(localized(g['name']) and 1<=len(g['dishes'])<=8 for g in groups)
 items=[x for g in groups for x in g['dishes']];assert 0<len(items)<=48
 assert len({x['name'][1] for x in items})==len(items)
 for x in items:
  assert localized(x['name']) and localized(x['description'])
  assert all(t in DIETS for t in x.get('diet',[]))
 for x in r.get('visit',[]):
  assert localized(x['label']) and localized(x['text']) and x['basis'] in ('operator','recurring','uncertain')
  if 'feature' in x:
   assert x['basis']=='operator' and localized(x['feature']) and isinstance(x.get('value'),bool)
 for x in r.get('links',[]):assert localized(x['label']) and https(x['url']) and x.get('role','menu') in ('menu','reservation')
 assert r.get('sources') and all(https(s) for s in r['sources'])
 return r
def has(d):return d.get('slug') in DATA
def menu_title(r,j):
 return (r.get('reportedLabel',EXAMPLES) if r.get('sourceKind')=='reported' else DELIVERY if r.get('sourceKind')=='delivery' else TITLES)[j]
def note(r,j):
 if r.get('sourceKind')=='reported':
  return ['La carte peut évoluer','Current menu may differ','قد تتغير القائمة','La carta puede variar'][j]
 if r.get('menuYear'):
  y=r['menuYear'];return [f'Carte de {y}',f'{y} menu',f'قائمة {y}',f'Carta de {y}'][j]
 v=date.fromisoformat(r.get('menuDate') or r['checked'])
 mon=MONTHS[j][v.month-1];y=v.year
 return [f'Sélection · {mon} {y}',f'Selection · {mon} {y}',f'مختارات · {mon} {y}',f'Selección · {mon} {y}'][j]
def apply_schema(node,d,j):
 r=DATA.get(d.get('slug'))
 if not r:return
 validate(r)
 if r.get('cuisine'):node['servesCuisine']=r['cuisine'][j]
 if r.get('reservationUrl'):node['acceptsReservations']=r['reservationUrl']
 elif r.get('acceptsReservations') is False:node['acceptsReservations']=False
 if r.get('paymentAccepted'):node['paymentAccepted']=r['paymentAccepted'][j]
 if r.get('sourceKind')=='reported':
  # Older pre-rendered profiles may carry a generic menu URL. Historical
  # examples must never be represented as a verified current menu.
  node.pop('hasMenu',None)
  node.pop('menu',None)
 else:
  menu_sections=[]
  for group in sections(r):
   items=[]
   for x in group['dishes']:
    item={'@type':'MenuItem','name':x['name'][j],'description':x['description'][j]}
    if x.get('diet'):item['suitableForDiet']=['https://schema.org/'+t for t in x['diet']]
    items.append(item)
   menu_sections.append({'@type':'MenuSection','name':group['name'][j],'hasMenuItem':items})
  menu={'@type':'Menu','name':menu_title(r,j),'description':note(r,j),'inLanguage':['fr','en','ar','es'][j],'hasMenuSection':menu_sections if r.get('groups') else menu_sections[0]}
  if r.get('menuUrl'):menu['url']=r['menuUrl']
  node['hasMenu']=menu
  if r.get('menuUrl'):node['menu']=r['menuUrl']
  elif r.get('sourceKind')=='delivery':node.pop('menu',None)
 features=[{'@type':'LocationFeatureSpecification','name':x['feature'][j],'value':x['value']} for x in r.get('visit',[]) if 'feature' in x]
 if features:
  existing=node.get('amenityFeature',[])
  if not isinstance(existing,list):existing=[existing]
  node['amenityFeature']=existing+[x for x in features if x not in existing]
def remove_id(s,id):
 return re.sub(r'<section\b[^>]*id="'+re.escape(id)+r'"[^>]*>.*?</section>','',s,count=1,flags=re.S)
def render(s,d,j):
 r=DATA.get(d.get('slug'))
 if not r:return s
 validate(r)
 if 'data-dining-layout="2"' in s:return s
 title=menu_title(r,j)
 # The compact menu and practical panels replace the earlier duplicated,
 # sprawling restaurant-specific summaries. Never remove other profile sections.
 for id in ('selected-dishes','dining-visit'):
  s=remove_id(s,id)
 if r.get('replaceMealService'):s=remove_id(s,'meal-service')
 # Drop only the known empty-hours placeholder for reviewed venues with conflicting schedules.
 hide_hours=False
 if r.get('hideUnknownHours') and not d.get('hours'):
  old_hours=re.search(r'<section\b[^>]*id="hours"[^>]*>.*?</section>',s,re.S)
  unknown=['Non confirmés','Not confirmed','غير مؤكدة','Sin confirmar'][j]
  if old_hours and f'<p class="quiet">{unknown}</p>' in old_hours[0] and '<table' not in old_hours[0] and 'time' not in old_hours[0]:
   s=s[:old_hours.start()]+s[old_hours.end():];hide_hours=True
 if r.get('replacePractical'):
  s=remove_id(s,'practical')
  if d.get('slug')=='spicy-asian-kitchen':s=remove_id(s,'editorial-profile-2')
 else:
  # For not-yet-migrated practical content, preserve the original.
  s=re.sub(r'(<section\b[^>]*?)id="practical"',r'\1id="original-practical"',s,count=1)
 if r.get('sourceKind')!='reported':
  s=remove_id(s,'products-menu')
  # Remove detached menu-specific question blocks only when explicitly superseded.
  if r.get('replacePractical'):s=remove_id(s,'visit-questions')
 def dish_list(group):
  dishes=[]
  for x in group['dishes']:
   diets=''.join(f'<span class="dining-diet">{escape(DIETS[t][j])}</span>' for t in x.get('diet',[]))
   dishes.append(f'<li class="dining-dish"><div class="dining-dish-name">{escape(x["name"][j])}</div><p>{escape(x["description"][j])}</p>{diets}</li>')
  return f'<ul class="dining-dishes">{"".join(dishes)}</ul>'
 def link_list(role):
  return ''.join(f'<a href="{escape(x["url"],quote=True)}" target="_blank" rel="noopener noreferrer">{escape(x["label"][j])}</a>' for x in r.get('links',[]) if x.get('role','menu')==role)
 links=link_list('menu');booking_links=link_list('reservation')
 menu_html=dish_list(sections(r)[0])
 if r.get('groups'):
  menu_html='<div class="dining-groups">'+''.join(f'<div class="dining-group"><h3>{escape(g["name"][j])}</h3>{dish_list(g)}</div>' for g in sections(r))+'</div>'
 menu_body=f'<section class="information-section restaurant-dining dining-menu" id="selected-dishes" data-dining-layout="2"><div class="dining-heading"><h2>{escape(title)}</h2><span class="dining-date">{escape(note(r,j))}</span></div>{menu_html}'
 if links:menu_body+=f'<div class="dining-links">{links}</div>'
 menu_body+='</section>'
 facts=''
 if r.get('cuisine'):
  facts=f'<div class="dining-fact"><dt>{["Cuisine","Cuisine","المطبخ","Cocina"][j]}</dt><dd>{escape(r["cuisine"][j])}</dd></div>'
 facts+=''.join(f'<div class="dining-fact"><dt>{escape(x["label"][j])}</dt><dd>{escape(x["text"][j])}</dd></div>' for x in r.get('visit',[]))
 practical_body=f'<section class="information-section restaurant-dining dining-practical" id="practical"><h2>{VISIT[j]}</h2><dl class="dining-facts">{facts}</dl>'
 if booking_links:practical_body+=f'<div class="dining-links">{booking_links}</div>'
 practical_body+='</section>'
 body=practical_body+menu_body if r.get('fullProfileReviewed') else menu_body+practical_body
 m=re.search(r'<section\b[^>]*id="about"[^>]*>.*?</section>',s,re.S);assert m,'Missing About section '+d.get('slug','')
 s=s[:m.end()]+body+s[m.end():]
 def nav(m):
  t=m[0]
  t=re.sub(r'<a href="#(?:selected-dishes|practical|products-menu|visit-questions)">.*?</a>','',t,flags=re.S)
  if hide_hours:t=re.sub(r'<a href="#hours">.*?</a>','',t,flags=re.S)
  if r.get('replaceMealService'):t=re.sub(r'<a href="#meal-service">.*?</a>','',t,flags=re.S)
  a=re.search(r'<a href="#about">.*?</a>',t,re.S)
  if not a:return t
  menu_link=f'<a href="#selected-dishes">{escape(title)}</a>';practical_link=f'<a href="#practical">{VISIT[j]}</a>'
  return t[:a.end()]+(practical_link+menu_link if r.get('fullProfileReviewed') else menu_link+practical_link)+t[a.end():]
 s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',nav,s,count=1,flags=re.S)
 css='<link rel="stylesheet" href="/assets/restaurant-dining-details.css?v=3">'
 if 'restaurant-dining-details.css' not in s:s=s.replace('</head>',css+'</head>',1)
 return s
