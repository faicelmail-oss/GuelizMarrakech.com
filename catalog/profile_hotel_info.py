"""Add hotel-specific verified practical details without replacing the profile."""
from pathlib import Path
import json,re,html
DATA=json.loads((Path(__file__).parent/'hotel-info.json').read_text())
LABELS={
'room':['Hébergement','Accommodation','الإقامة','Alojamiento'],
'clock':['Arrivée / départ','Check-in / out','الوصول / المغادرة','Entrada / salida'],
'pool':['Piscine','Pool','المسبح','Piscina'],
'wifi':['Wi-Fi','Wi-Fi','واي فاي','Wi-Fi'],
'breakfast':['Petit-déjeuner','Breakfast','الفطور','Desayuno'],
'food':['Restauration','Dining','المطعم','Restauración'],
'spa':['Bien-être','Wellness','العناية والاسترخاء','Bienestar'],
'gym':['Fitness','Fitness','اللياقة البدنية','Fitness'],
'parking':['Stationnement','Parking','موقف السيارات','Aparcamiento'],
'access':['Accessibilité','Accessibility','إمكانية الوصول','Accesibilidad'],
'transfer':['Transfert aéroport','Airport transfer','نقل المطار','Traslado aeropuerto'],
'meeting':['Réunions','Meetings','الاجتماعات','Reuniones'],
'family':['Familles','Families','العائلات','Familias'],
'ac':['Climatisation','Air conditioning','التكييف','Aire acondicionado'],
'policy':['Conditions de séjour','Stay policy','شروط الإقامة','Condiciones de estancia'],
'kitchen':['Cuisine','Kitchen','المطبخ','Cocina'],
'desk':['Accueil','Reception','الاستقبال','Recepción']}
P={
'room':'<path d="M3 19V5m18 14V9M3 15h18M3 11h7a2 2 0 0 1 2 2v2m0-4h7a2 2 0 0 1 2 2v2"/>',
'clock':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
'pool':'<path d="M3 16c2 0 2-2 4-2s2 2 5 2 3-2 5-2 2 2 4 2M3 20c2 0 2-2 4-2s2 2 5 2 3-2 5-2 2 2 4 2M7 12V5a2 2 0 0 1 4 0M15 12V5a2 2 0 0 1 4 0M7 8h8"/>',
'wifi':'<path d="M3 9a15 15 0 0 1 18 0M6 13a10 10 0 0 1 12 0m-9 4a5 5 0 0 1 6 0"/><circle cx="12" cy="20" r=".7"/>',
'breakfast':'<path d="M4 8h13v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16M8 3v2m5-2v2"/>',
'food':'<path d="M5 3v6a3 3 0 0 0 6 0V3M8 3v18m11 0V3c-3 3-4 6-4 10h4"/>',
'spa':'<path d="M12 21C9 17 8 11 12 5c4 6 3 12 0 16Zm0 0C6 20 3 16 3 11c5 0 7 3 9 10Zm0 0c6-1 9-5 9-10-5 0-7 3-9 10Z"/>',
'gym':'<path d="M3 10v4m3-7v10M9 10h6m3-3v10m3-7v4"/>',
'parking':'<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M9 17V7h4a3 3 0 0 1 0 6H9"/>',
'access':'<circle cx="12" cy="4" r="2"/><path d="M12 7v6h6l3 5M12 10h5m-8 1a5 5 0 1 0 7 6"/>',
'transfer':'<path d="M22 2 9 15m13-13-7 20-6-7-7-6Z"/>',
'meeting':'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4m-5 0h10M7 9h10m-9 3h7"/>',
'family':'<circle cx="8" cy="6" r="3"/><circle cx="17" cy="7" r="2"/><path d="M2 21v-4a6 6 0 0 1 12 0v4m2-9a5 5 0 0 1 6 5v4"/>',
'ac':'<path d="M12 3v18M4 7l16 10M4 17 20 7M9 4l3 3 3-3M9 20l3-3 3 3"/>',
'policy':'<path d="M7 3h10v18H7zM10 8h4m-4 4h4m-4 4h3"/>',
'kitchen':'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 10h16M8 6h2m4 0h2M8 14h8v4H8z"/>',
'desk':'<path d="M3 11h18v10H3zM6 11V7h12v4M10 5h4M7 15h3"/>',
'star':'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9Z"/>'}
def svg(key):
 return f'<svg class="fact-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{P[key]}</svg>'

LABELS.update({
'bath':['Salle de bains','Bathroom','الحمام','Baño'],
'safe':['Sécurité en chambre','In-room safe','خزنة الغرفة','Caja fuerte'],
'tv':['Télévision','Television','التلفاز','Televisión'],
'lift':['Ascenseur','Lift','المصعد','Ascensor'],
'tea':['Thé et café','Tea and coffee','شاي وقهوة','Té y café'],
'laundry':['Entretien & linge','Housekeeping & laundry','التنظيف والغسيل','Limpieza y lavandería'],
'minibar':['Minibar','Minibar','ميني بار','Minibar']})
P.update({
'bath':'<path d="M4 13h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM3 13h18M6 13V5a2 2 0 0 1 4 0m-1 0h3m8 15 1 2M4 20l-1 2"/>',
'safe':'<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="13" cy="12" r="3"/><path d="M13 9v6m-3-3h6M6 8v8"/>',
'tv':'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 17v4M8 21h8"/>',
'lift':'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M12 8v13M9 7l3-3 3 3"/>',
'tea':'<path d="M4 8h13v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16M8 3v2m5-2v2"/>',
'laundry':'<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="13" r="5"/><path d="M4 7h16M8 5h.1m3 0h.1m-2 9c2-2 4 2 6 0"/>',
'minibar':'<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M6 10h12M9 7v1m0 5v3"/>',
'hotel':'<path d="M3 21h18M5 21V4h14v17M9 4V2h6v2M9 8v3m6-3v3M9 14v2m6-2v2M10 21v-3h4v3"/>'})
GROUPS=[
(['Chambres & confort','Rooms & comfort','الغرف والراحة','Habitaciones y confort'],['room','family','bath','ac','wifi','tv','safe','minibar','tea','kitchen','laundry']),
(['Équipements & restauration','Facilities & dining','المرافق والطعام','Instalaciones y restauración'],['pool','breakfast','food','spa','gym','meeting']),
(['Informations de séjour','Stay essentials','معلومات الإقامة','Información de estancia'],['clock','desk','parking','access','lift','transfer','policy'])
]
def decorate(s,slug,j):
 d=DATA.get(slug)
 if not d:return s
 # Preserve original semantic category text for screen readers, render only the icon.
 m=re.search(r'<p class="place-type">(.*?)</p>',s,re.S)
 if m:
  original=m[1].split('<span class="hotel-classification"')[0].split('<span class="hotel-star-strip"')[0]
  prior=re.search(r'<span class="category-sr-only">(.*?)</span>',original,re.S)
  if prior:original=prior[1]
  else:original=re.sub(r'<[^>]+>','',original).strip()
  n=d['stars']
  star_text=[f'Hôtel {n} étoiles',f'{n}-star hotel',f'فندق {n} نجوم',f'Hotel de {n} estrellas'][j]
  explanation=['Classement annoncé par l’hôtel','Classification published by the hotel','التصنيف المعلن من الفندق','Clasificación publicada por el hotel'][j] if d['official'] else ['Classement indiqué sur les sites de réservation','Classification listed by booking providers','التصنيف المنشور على منصات الحجز','Clasificación indicada por plataformas de reserva'][j]
  if d.get('classificationSource')=='association':
   explanation=['Classement publié par l’association hôtelière régionale','Classification published by the regional hotel association','التصنيف المنشور من الجمعية الجهوية للفنادق','Clasificación publicada por la asociación hotelera regional'][j]
  star_svg='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="m12 2.5 2.94 5.96 6.58.96-4.76 4.64 1.12 6.55L12 17.52l-5.88 3.09 1.12-6.55-4.76-4.64 6.58-.96z"/></svg>'
  stars=f'<span class="hotel-star-strip" role="img" aria-label="{html.escape(star_text)}" title="{html.escape(explanation)}">{star_svg*n}<span class="hotel-star-text" aria-hidden="true">{html.escape(star_text)}</span></span>' if n else ''
  icon=svg('hotel').replace('class="fact-icon"','class="hotel-category-symbol category-symbol"')
  new=f'<p class="place-type hotel-type">{icon}<span class="category-sr-only">{original}</span>{stars}</p>'
  s=s[:m.start()]+new+s[m.end():]
 else:
  m=re.search(r'<p class="place-type hotel-type">(.*?)</p>',s,re.S)
  if m:
   original=re.search(r'<span class="category-sr-only">(.*?)</span>',m[1],re.S)[1]
   s=s[:m.start()]+f'<p class="place-type">{original}</p>'+s[m.end():]
   return decorate(s,slug,j)
 s=re.sub(r'<section class="hotel-essentials".*?</section>','',s,flags=re.S)
 # Separate useful groups instead of mixing room, dining and reception facts.
 heading=['Équipements de l’hôtel','Hotel amenities','مرافق الفندق','Servicios del hotel'][j]
 sections=[]
 for head,keys in GROUPS:
  rows=''.join(f'<li>{svg(k)}<div><span class="fact-label">{LABELS[k][j]}</span><span class="fact-value">{html.escape(d["facts"][k][j])}</span></div></li>' for k in keys if k in d['facts'])
  if rows:sections.append(f'<div class="hotel-fact-group"><h3>{head[j]}</h3><ul class="hotel-facts">{rows}</ul></div>')
 assert set(d['facts'])<=set(k for _,keys in GROUPS for k in keys)
 foot=['Les conditions d’accès, horaires et éventuels suppléments varient selon le séjour.','Access, opening hours and charges may vary by stay.','تختلف شروط الدخول والمواعيد والرسوم حسب الإقامة.','El acceso, los horarios y posibles suplementos varían según la estancia.'][j]
 section=f'<section class="hotel-essentials" id="hotel-essentials"><h2>{heading}</h2><div class="hotel-fact-groups">{"".join(sections)}</div><p class="hotel-facts-note">{foot}</p></section>'
 s=s.replace('<div class="info-columns">',section+'<div class="info-columns">',1)
 def update(m):
  ld=json.loads(m[1]);entity=next((x for x in ld.get('@graph',[]) if x.get('@id','').endswith('#place')),None)
  if entity is not None:
   if d['stars']:entity['starRating']={'@type':'Rating','ratingValue':d['stars'],'bestRating':5}
   entity['amenityFeature']=[{'@type':'LocationFeatureSpecification','name':LABELS[k][j],'value':v[j]} for k,v in d['facts'].items() if k not in ('room','clock','policy','family')]
  return '<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>'
 return re.sub(r'<script type="application/ld\+json">(.*?)</script>',update,s,count=1,flags=re.S)
if __name__=='__main__':
 root=Path(__file__).parent.parent/'public'
 for slug in DATA:
  for j,part in enumerate(['etablissement','en/place','ar/makan','es/establecimiento']):
   p=root/part/slug/'index.html'; p.write_text(decorate(p.read_text(),slug,j))
