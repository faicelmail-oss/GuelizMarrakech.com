"""Comprehensive, illustrated food families based on reviewed menus and venue sources.

The full menu/practical panels and existing M Avenue profiles remain intact.
No prices, availability promises or new business/dish facts are introduced.
"""
from pathlib import Path
from datetime import date
from html import escape
import json,re
from restaurant_dining_details import DATA,sections,note
from m_avenue_location_content import COPY,LANG
from restaurant_food_families import FAMILIES, grouped, display_labels
OVERRIDES=json.loads(Path(__file__).with_name("restaurant-family-overrides.json").read_text())
P=Path(__file__).with_name('restaurant-illustrated-offerings.json')
CATALOG=json.loads(P.read_text())
MAV_CSS='<link rel="stylesheet" href="/assets/m-avenue/profile-location.css?v=2">'
CSS='<link rel="stylesheet" href="/assets/restaurant-illustrated-offerings.css?v=2">'
HISTORIC=['Exemples de spécialités documentées','Previously documented specialties','أمثلة على الأطباق الموثقة سابقًا','Especialidades documentadas anteriormente']
DELIVERY=['Spécialités de la carte de livraison','Delivery menu specialties','مختارات من قائمة التوصيل','Especialidades de la carta a domicilio']
MENU=['Voir la carte','View the menu','عرض قائمة الطعام','Ver la carta']
REPORT_LINK=['Voir les plats documentés','View documented dishes','عرض الأطباق الموثقة','Ver los platos documentados']
DELIVERY_LINK=['Voir la sélection de livraison','View the delivery selection','عرض مختارات التوصيل','Ver la selección a domicilio']
CHANGE=['La carte peut évoluer','Current menu may differ','قد تتغير القائمة','La carta puede variar']
SERVICE_NOTE=['Offres documentées de l’établissement','Documented offerings at this venue','عروض المؤسسة الموثقة','Oferta documentada del local']
# Original M Avenue mini/profile icon artwork is reused for matching food forms.
# Where no matching pictogram exists, these 40x40 silhouettes retain its exact
# solid, warm ochre/teal/rust vocabulary; no misleading pizza-shaped pita icon.
NEW_ICONS={
 'gratin':'<path d="M2 14h36v6H2z" fill="#9c533c"/><path d="M5 16h30l-5 17H10z" fill="#d69848"/><ellipse cx="20" cy="14" rx="15" ry="7" fill="#efb140"/><path d="m9 13 5-2m4 5 5-4m4 3 4-2" stroke="#9c533c" stroke-width="2.5" stroke-linecap="round"/><path d="M11 29h18" stroke="#fff2cd" stroke-width="2"/>',
 'tagine':'<ellipse cx="20" cy="31" rx="18" ry="6" fill="#9c533c"/><path d="M4 28 17 10h6l13 18z" fill="#d69848"/><path d="m20 10 5 18h11L23 10z" fill="#b7783d"/><rect x="16" y="7" width="8" height="4" rx="2" fill="#9c533c"/><ellipse cx="20" cy="29" rx="17" ry="3" fill="#efb140"/>',
 'couscous':'<ellipse cx="20" cy="18" rx="17" ry="10" fill="#efb140"/><path d="M3 19h34q0 17-17 17T3 19z" fill="#277d71"/><path d="M10 15l4-7 5 8M23 15l6-8 4 9" stroke="#326e55" stroke-width="3" stroke-linecap="round" fill="none"/><circle cx="13" cy="16" r="3" fill="#d65b45"/><circle cx="24" cy="12" r="3" fill="#efb140"/><path d="M11 30h18" stroke="#b8dbd2" stroke-width="2"/>',
 'rice':'<ellipse cx="20" cy="15" rx="16" ry="9" fill="#efb140"/><path d="M4 16h32q0 19-16 19T4 16z" fill="#277d71"/><path d="m11 12 4 2m4-5 4 2m4 3 4 2m-13 1 4 1" stroke="#fffdf7" stroke-width="2.5" stroke-linecap="round"/><circle cx="12" cy="17" r="2" fill="#d65b45"/><circle cx="27" cy="10" r="2" fill="#326e55"/><path d="M12 30h16" stroke="#b8dbd2" stroke-width="2"/>',
 'pasta':'<circle cx="20" cy="20" r="18" fill="#277d71"/><circle cx="20" cy="20" r="14" fill="#fffdf7"/><path d="M11 13c14-7 22 3 8 6S8 31 27 26 10 15 16 24s16 1 13-7" fill="none" stroke="#efb140" stroke-width="4" stroke-linecap="round"/><circle cx="16" cy="17" r="2.5" fill="#d65b45"/><circle cx="25" cy="23" r="2.5" fill="#d65b45"/><path d="m24 13 3-3 3 3" fill="#326e55"/>',
 'pastilla':'<path d="M4 18q16-10 32 0v9q-16 13-32 0z" fill="#b7783d"/><ellipse cx="20" cy="17" rx="16" ry="9" fill="#efb140"/><path d="m10 14 19 6m-15-9 13 8m-9-10 10 9M12 21l17-9m-18 5 14-7" stroke="#fff2cd" stroke-width="1.7" stroke-linecap="round"/><ellipse cx="20" cy="31" rx="11" ry="2" fill="#326e55" opacity=".8"/>',
 'poultry':'<path d="M4 9c6-8 18-7 22 0 5 8 1 15-7 17l-5 5-8-7 6-7C6 19 1 15 4 9z" fill="#bd754e"/><path d="m15 24 11 11 4-2 2 3a4 4 0 0 0 6-5l-3-3 2-3a4 4 0 0 0-5-5l-3 3-3-2-5 5z" fill="#f3e7d0"/><path d="M8 11q6-5 12 0" stroke="#efb140" fill="none" stroke-width="2.5" stroke-linecap="round"/>',
 'soup':'<path d="M4 16h32q0 19-16 19T4 16z" fill="#277d71"/><ellipse cx="20" cy="16" rx="16" ry="6" fill="#d65b45"/><path d="m10 16 6-2m4 3 6-3m3 2 3-1" stroke="#efb140" stroke-width="2.5" stroke-linecap="round"/><path d="M14 9c-4-3 3-5 0-8m10 8c-4-3 3-5 0-8" fill="none" stroke="#9c533c" stroke-width="2" stroke-linecap="round"/><path d="M11 30h18" stroke="#b8dbd2" stroke-width="2"/>',
 'sandwich':'<path d="M3 16 15 5h10l12 11z" fill="#efb140"/><path d="m3 18 34 0-2 5-7 3-8-3-8 3-7-3z" fill="#326e55"/><path d="M3 23h34v5H3z" fill="#d65b45"/><path d="M3 28h34l-4 6H7z" fill="#d69848"/><path d="m9 13 6-3m9 0 7 3" stroke="#b7783d" stroke-width="2" stroke-linecap="round"/>',
 'flatbread':'<path d="M3 20Q11 4 20 4t17 16q-6 15-17 15T3 20z" fill="#d69848"/><path d="M8 20Q14 9 20 9t12 11q-5 10-12 10T8 20z" fill="#efb140"/><path d="m12 18 5-3m5 7 6-3m-12 7 6-5" stroke="#9c533c" stroke-width="2" stroke-linecap="round"/><circle cx="20" cy="14" r="2" fill="#326e55"/><circle cx="26" cy="25" r="2" fill="#d65b45"/>',
 'dumpling':'<path d="M2 25q0-12 9-15l7 3 5-5q9 0 14 11l1 7Q20 37 2 25z" fill="#efb140"/><path d="M5 24q15 9 30-1M10 11l3 8m5-5 3 7m3-12 3 9" stroke="#b7783d" stroke-width="2" fill="none" stroke-linecap="round"/><path d="M7 31h26" stroke="#277d71" stroke-width="3" stroke-linecap="round"/>',
 'drink':'<path d="M7 8h26l-3 22H10z" fill="#277d71"/><path d="M10 17h20l-2 11H12z" fill="#efb140"/><path d="m23 21 5-16h6" fill="none" stroke="#192d28" stroke-width="2.5" stroke-linecap="round"/><path d="M8 8a7 7 0 0 1 12 0z" fill="#d65b45"/><path d="M9 33h22" stroke="#9c533c" stroke-width="2" stroke-linecap="round"/>',
 'wine':'<path d="M10 4h20l2 11q0 10-12 10T8 15z" fill="#277d71"/><path d="M10 13h20q0 10-10 10T10 13z" fill="#9c533c"/><path d="M18.5 24h3v10h-3zM11 34h18v3H11z" fill="#192d28"/>',
 'sharing':'<rect x="2" y="9" width="36" height="23" rx="5" fill="#d69848"/><path d="m8 16 7-3 5 7-7 4z" fill="#fff2cd"/><circle cx="25" cy="17" r="5" fill="#9c533c"/><circle cx="30" cy="24" r="4" fill="#d65b45"/><circle cx="17" cy="27" r="2.5" fill="#326e55"/>',
}
# Complete approved food-only icon set. A source-selected record using an
# unknown key is a build error, not a generic visual placeholder.
APPROVED={'dining','burger','coffee','pizza','dessert','pancakes','sushi','seafood','steak','tacos','crepes','brunch','breakfast','wraps','bowls','salads','mezze','kebab','shawarma'}
def e(s):return escape(str(s),quote=True)
def icon(location,key):
 if key in NEW_ICONS:return '<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false">'+NEW_ICONS[key]+'</svg>'
 assert key in APPROVED,key
 return location.icon(key)

MAV_IDS={'15238','9648','13100','13118','9146','cote-sud','15255','13111','13135','15243','13142','13107','15260','11040'}
# Source gaps are not silently promoted into an official menu. These two
# profiles have reported dishes but no establishment-authored food menu.
UNVERIFIED={'bouillon-gueliz','petanque-social-club','buddha-bar-marrakech'}
GAP=['Carte à consulter auprès de l’établissement','Ask the restaurant for its menu','استفسر من المطعم عن قائمة الطعام','Consulta la carta con el restaurante']
GAP_DETAIL=['Pour connaître les plats du moment, contactez le restaurant.','Contact the restaurant for current dishes.','تواصل مع المطعم لمعرفة الأطباق الحالية.','Consulta al restaurante los platos del momento.']
OFFICIAL=['Carte ou spécialités publiées par l’établissement','Menu or specialties published by the venue','قائمة أو أطباق منشورة من طرف المطعم','Carta o especialidades publicadas por el establecimiento']
HISTORY_SOURCE=['Carte antérieure · la carte peut évoluer','Previously published menu · current menu may differ','قائمة سابقة · قد تتغير قائمة الطعام','Carta publicada anteriormente · puede variar']
SOURCE=['Carte officielle','Official menu','القائمة الرسمية','Carta oficial']
MORE=['Voir la carte détaillée','See detailed menu','عرض القائمة المفصلة','Ver la carta detallada']
# Reported records with corroborated operator menu links can retain all
# existing menu entries as historical examples. Others display only
# source-backed family categories reviewed separately.
REPORTED_MENUS={'al-fassia-gueliz':'https://alfassia.com/wp-content/uploads/2022/08/menu%20al%20fassia%20tagine.pdf',
 'farmers-marrakech':'https://cdn.prod.website-files.com/6613006e0483587c79f206db/6adcd96a9956dd5f4f7de14f_Menu.pdf',
 'the-lotus-club':'https://www.lelotusclub.com/wp-content/uploads/2025/07/Lotus-Club-Menu.pdf',
 'nativkitchen-m-avenue':'https://nativkitchen66.godaddysites.com/menu',
 'sushi-box-m-avenue':'https://mavenue.sushibox.ma/',
 'oryana-m-avenue':'https://menu-oryana-restaurant.com/'}
def rows(d,j,location=None):
 k=d['slug'];record=DATA.get(k);mav=str(d.get('officialId','')) in MAV_IDS and not d.get('mavenueSupplement')
 if k not in CATALOG['menu'] and k not in CATALOG['services'] and not mav:return [],None
 if k in UNVERIFIED:return [],{'gap':True}
 if k in OVERRIDES:
  override=OVERRIDES[k];out=[]
  for key,examples in override['families'].items():
   fam=FAMILIES[key];out.append((fam[j],fam[4],[x[j] for x in examples]))
  return out,{'override':override,'record':record}
 if record:
  reviewed=grouped(record,sections)
  out=[(display_labels(key,r)[j],r['icon'],[x[j] for x in r['examples']]) for key,r in reviewed.items()]
  return out,{'record':record}
 if k in CATALOG['services']:
  source=d['profileServices'][j].split(' • ')
  out=[]
  for item in CATALOG['services'][k]:
   assert item['labels'][j]==source[item['index']],(k,j,item)
   out.append((source[item['index']],item['icon'],[]))
  return out,{'service':True}
 if mav:
  assert location,k
  out=[]
  for leaf in location.leaves(str(d['officialId']),False):
   out.append((location.label(leaf,LANG[j]),'dining',[]))
  return out,{'service':True}
 return [],None

def render(s,d,j,location):
 if d.get('formerVenue'):return s
 offers,metadata=rows(d,j,location)
 if metadata is None:return s
 mav=str(d.get('officialId','')) in MAV_IDS and not d.get('mavenueSupplement')
 # Fresh ordinary pages reference no grid; an existing deployed section is
 # also supported for offline exact-content comparisons.
 old=re.search(r'<section id="restaurant-offerings-overview".*?</section>',s,re.S)
 if old:
  s=s.replace(old[0],'',1)
  s=re.sub(r'<a href="#restaurant-offerings-overview">.*?</a>','',s,count=1)
  s=s.replace('<link rel="stylesheet" href="/assets/restaurant-illustrated-offerings.css?v=1">','',1)
 if metadata.get('gap'):return s
 title=COPY[LANG[j]][0];record=metadata.get('record');override=metadata.get('override');qualifier='';url=None
 if metadata.get('gap'):
  qualifier=GAP_DETAIL[j]
 elif override:
  url=override['source']
  if override.get('historic'):qualifier=HISTORY_SOURCE[j]
 elif record:
  previous=record.get('sourceKind')=='reported' or bool(record.get('menuYear') and record['menuYear']<date.fromisoformat(record['checked']).year)
  delivery=record.get('sourceKind')=='delivery'
  if previous:qualifier=HISTORY_SOURCE[j]
  elif delivery:qualifier=['Carte de livraison','Delivery menu','قائمة التوصيل','Carta a domicilio'][j]
  else:qualifier=''
  url=record.get('menuUrl') or REPORTED_MENUS.get(d['slug'])
 elif metadata.get('service'):qualifier=''
 link=f'<a href="#selected-dishes">{e(MORE[j])}</a>' if 'id="selected-dishes"' in s and not metadata.get('gap') else ''
 # Direct provenance for the source-backed summary, without extra menu pricing.
 if url:link+=f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(SOURCE[j] if not override or "menu" in url or ".pdf" in url or "carte" in url else COPY[LANG[j]][10])}</a>'
 tags=[]
 for label,key,examples in offers:
  # Display a concise selection of varieties, all source families remain.
  # Catanzaro's explicitly checked family details are already compact.
  visible=examples[:4] if override else examples[:3]
  examples_html=f'<small class="restaurant-family-examples">{e(" · ".join(visible))}</small>' if visible else ''
  tags.append(f'<li>{icon(location,key)}<div><span>{e(label)}</span>{examples_html}</div></li>')
 grid=(f'<ul class="mav-location-offerings restaurant-family-grid" aria-label="{e(title)}">{"".join(tags)}</ul>') if tags else ""
 note_html=f'<p class="restaurant-offering-note">{e(qualifier)}</p>' if qualifier else ''
 if mav:
  # Replace only the old food grid, retaining approved M Avenue plan links,
  # official venue link, related listings and masthead.
  m=re.search(r'<section id="at-this-location"[^>]*>.*?</section>',s,re.S);assert m,d['slug']
  body,n=re.subn(r'<ul class="mav-location-offerings"[^>]*>.*?</ul>',lambda _:grid,m[0],count=1,flags=re.S);assert n==1,d['slug']
  body=body.replace('class="information-section mav-location"','class="information-section mav-location restaurant-offering-overview"',1)
  if link:body=body.replace('<div class="mav-location-columns">',f'<div class="restaurant-family-source">{link}</div><div class="mav-location-columns">',1)
  body=body.replace('<div class="mav-location-columns">',note_html+'<div class="mav-location-columns">',1)
  s=s.replace(m[0],body,1)
 else:
  body=(f'<section id="restaurant-offerings-overview" class="information-section mav-location restaurant-offering-overview">'
       f'<div class="mav-location-title"><h2>{e(title)}</h2><div class="restaurant-family-source">{link}</div></div>{note_html}{grid}</section>')
  s,n=re.subn(r'(<div class="info-columns">)',lambda m:body+m[1],s,count=1);assert n==1,d['slug']
  s,n=re.subn(r'(<nav class="section-nav"[^>]*>.*?<a href="#about">.*?</a>)',lambda m:m[1]+f'<a href="#restaurant-offerings-overview">{e(title)}</a>',s,count=1,flags=re.S);assert n==1,d['slug']
 if MAV_CSS not in s:s=s.replace('</head>',MAV_CSS+'</head>',1)
 if CSS not in s:s=s.replace('</head>',CSS+'</head>',1)
 return s
