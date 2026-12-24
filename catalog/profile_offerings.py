"""Specific establishment offerings. Rendered HTML is crawlable; price facts are sampled, not stock guarantees."""
from pathlib import Path
import json,html,re
DATA=json.loads((Path(__file__).parent/'profile-offerings.json').read_text())['profiles']
L=['fr','en','ar','es']
def e(s):return html.escape(str(s),quote=True)
def sect(id,title,inner):return f'<section class="information-section profile-offerings" id="{id}"><h2>{e(title)}</h2>{inner}</section>'
def ext(url,label):return f'<a class="offer-link" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
def section(d,j,all_data,new):
 slug=d['slug'];p=DATA.get(slug)
 if not p:return ''
 out=''
 if p.get('groups'):
  title=(['Carte et prix','Menu and prices','القائمة والأسعار','Carta y precios'] if p['kind']=='menu' else ['Produits de la maison','Products from the bakery','منتجات الدار','Productos de la pastelería'])[j]
  rows=[];total=sum(len(g['items']) for g in p['groups'])
  for g in p['groups']:
   items=[]
   for item in g['items']:
    price=f'<span class="offer-price">{item["price"]} <small>MAD</small></span>' if item.get('price') is not None else ''
    detail=f'<span class="offer-detail">{e(item["detail"][j])}</span>' if item.get('detail') else ''
    diet=f'<span class="offer-diet">{["Végétarien","Vegetarian","نباتي","Vegetariano"][j]}</span>' if item.get('diet')=='vegetarian' else ''
    items.append(f'<li class="offer-row"><div><span class="offer-name">{e(item["name"][j])}</span>{detail}{diet}</div>{price}</li>')
   rows.append(f'<div class="offer-group" data-offer-group><h3>{e(g["name"][j])}</h3><ul>{"".join(items)}</ul></div>')
  search=''
  if total>=10:
   hint=['Rechercher un plat','Find a dish','ابحث عن طبق','Buscar un plato'][j]
   no=['Aucun plat correspondant dans cette sélection.','No matching dish in this selection.','لا توجد أطباق مطابقة ضمن هذه المختارات.','No hay platos que coincidan en esta selección.'][j]
   search=f'<div class="offer-search"><label><span>{hint}</span><input type="search" data-offer-search placeholder="{hint}" autocomplete="off"></label><p class="offer-empty" data-offer-empty hidden role="status">{no}</p></div>'
  linktext=['Carte complète','Full menu','القائمة الكاملة','Carta completa'][j] if p['kind']=='menu' else ['Site de la maison','Bakery website','موقع الدار','Web de la pastelería'][j]
  content=f'<p class="offer-intro">{e(p["note"][j])}</p>'+search+'<div class="offer-groups">'+''.join(rows)+'</div>'+ext(p['url'],linktext)
  if p.get('branchLink'):
   dest=next(x for x in all_data if x['slug']==p['branchLink'])
   copy=['Autre boutique','Other shop','الفرع الآخر','Otra tienda'][j]
   content+=f'<p class="offer-branch">{copy}: <a href="{new(j,dest)}">{e(dest["name"])}</a> <span>({e(dest["address"])})</span></p>'
  out+=sect('products-menu',title,content)
 if p.get('rooms'):
  title=['Chambres et suites','Rooms and suites','الغرف والأجنحة','Habitaciones y suites'][j]
  roomnote=['Catégories et capacités annoncées par l’hôtel ; tarifs et disponibilités dépendent des dates.','Room categories and capacities listed by the hotel; rates and availability depend on your dates.','فئات الغرف والسعات المعلنة لدى الفندق؛ تعتمد الأسعار والتوفر على التواريخ.','Categorías y capacidades anunciadas por el hotel; tarifas y disponibilidad dependen de las fechas.'][j]
  rows=[]
  for r in p['rooms']:
   adults=str(r['adults'])+' '+['adultes max.','adults max.','بالغين كحد أقصى','adultos máx.'][j]
   if r.get('children'):adults+=' + '+str(r['children'])+' '+['enfants (0–12 ans)','children (0–12)','طفل (0–12 سنة)','niños (0–12 años)'][j]
   size=f'<span class="room-size">{r["m2"]} m²</span>' if r.get('m2') else ''
   rows.append(f'<li class="room-row"><div><strong>{e(r["name"][j])}</strong><span class="room-details">{e(adults)} · {e(r["beds"][j])}</span></div>{size}</li>')
  out+=sect('room-types',title,f'<p class="offer-intro">{roomnote}</p><ul class="room-list">{"".join(rows)}</ul>'+ext(p['url'],['Consulter les chambres et réserver','View rooms and book','عرض الغرف والحجز','Consultar habitaciones y reservar'][j]))
 if p.get('meetings'):
  title=['Salles de réunion et événements','Meeting and event spaces','قاعات الاجتماعات والفعاليات','Salas de reuniones y eventos'][j]
  rows=[]
  for r in p['meetings']:
   rows.append(f'<li class="room-row"><div><strong>{e(r["name"])}</strong><span class="room-details">{e(r["detail"][j])}</span></div><span class="room-size">{r["m2"]} m²</span></li>')
  out+=sect('event-spaces',title,'<ul class="room-list">'+''.join(rows)+'</ul>'+ext('https://www.radissonhotels.com/en-us/hotels/radisson-blu-marrakech-carre-eden/meeting-events',['Toutes les salles','All meeting spaces','جميع قاعات الاجتماعات','Todas las salas'][j])+'<p class="offer-contact">'+['Service commercial','Sales contact','قسم المبيعات','Contacto comercial'][j]+': <a href="mailto:sales.marrakech@radissonblu.com">sales.marrakech@radissonblu.com</a></p>')
 if p.get('questions'):
  title=['Questions pratiques','Good to know','معلومات عملية','Preguntas prácticas'][j]
  rows=''.join(f'<div><dt>{e(q[j])}</dt><dd>{e(a[j])}</dd></div>' for q,a in p['questions'])
  out+=sect('visit-questions',title,'<dl class="profile-questions">'+rows+'</dl>')
 return out
def schema(node,d,j):
 p=DATA.get(d['slug'])
 if not p:return
 if p.get('groups') and p['kind']=='menu':
  groups=[]
  for g in p['groups']:
   items=[]
   for item in g['items']:
    i={'@type':'MenuItem','name':item['name'][j]}
    if item.get('detail'):i['description']=item['detail'][j]
    if item.get('price') is not None:i['offers']={'@type':'Offer','price':item['price'],'priceCurrency':'MAD'}
    if item.get('diet')=='vegetarian':i['suitableForDiet']='https://schema.org/VegetarianDiet'
    items.append(i)
   groups.append({'@type':'MenuSection','name':g['name'][j],'hasMenuItem':items})
  node['hasMenu']={'@type':'Menu','name':['Sélection de la carte','Menu selection','مختارات القائمة','Selección de la carta'][j],'url':p['url'],'hasMenuSection':groups}
 elif p.get('groups') and p['kind']=='products':
  # Broad product categories are not individual retail offers. Describe the range
  # without claiming product availability, pricing, or eligibility for product rich results.
  ranges=[{'@type':'PropertyValue','name':g['name'][j],'value':', '.join(i['name'][j] for i in g['items'])} for g in p['groups']]
  node['additionalProperty']=(node.get('additionalProperty',[]) if isinstance(node.get('additionalProperty',[]),list) else [node['additionalProperty']])+ranges
  # Shared brand website is not a distinct identity for two branches.
  if d['slug'].startswith('amandine-'):
   node.pop('sameAs',None)
   node['brand']={'@type':'Brand','name':'Amandine Marrakech','url':'https://www.amandinemarrakech.com/','sameAs':['https://www.instagram.com/amandinemarrakech/']}
 if p.get('rooms'):
  types=[]
  for r in p['rooms']:
   room={'@type':'HotelRoom','name':r['name'][j],'bed':r['beds'][j]}
   if r.get('m2'):room['floorSize']={'@type':'QuantitativeValue','value':r['m2'],'unitCode':'MTK'}
   if not r.get('children'):room['occupancy']={'@type':'QuantitativeValue','maxValue':r['adults'],'unitText':['adulte','adult','بالغ','adulto'][j]}
   types.append(room)
  node['containsPlace']=types
