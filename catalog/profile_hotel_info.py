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
def decorate(s,slug,j):
 d=DATA.get(slug)
 if not d:return s
 # Idempotent: existing main area may have already been enhanced.
 s=re.sub(r'<span class="hotel-classification".*?</span></span>','',s,flags=re.S)
 s=re.sub(r'<section class="hotel-essentials".*?</section>','',s,flags=re.S)
 n=d['stars']
 if n:
  stars=[f'{n} étoiles',f'{n}-star',f'{n} نجوم',f'{n} estrellas'][j]
  description=['Classement annoncé par l’hôtel','Classification published by the hotel','التصنيف المعلن من الفندق','Clasificación publicada por el hotel'][j] if d['official'] else ['Classement indiqué sur les sites de réservation','Classification listed by booking providers','التصنيف المنشور على منصات الحجز','Clasificación indicada por plataformas de reserva'][j]
  badge=f'<span class="hotel-classification" title="{html.escape(description)}">{svg("star")}<span>{stars}</span></span>'
  s=re.sub(r'(<p class="place-type">.*?)(</p>)',lambda m:m[1]+badge+m[2],s,count=1,flags=re.S)
 heading=['Équipements et informations clés','Amenities and key information','المرافق والمعلومات الأساسية','Servicios e información clave'][j]
 rows=''.join(f'<li>{svg(k)}<div><span class="fact-label">{LABELS[k][j]}</span><span class="fact-value">{html.escape(v[j])}</span></div></li>' for k,v in d['facts'].items())
 foot=['Les équipements et services peuvent être soumis à des horaires, disponibilités ou suppléments.','Amenities may have opening hours, availability limits or extra charges.','قد تخضع المرافق والخدمات لمواعيد محددة أو للتوفر أو لرسوم إضافية.','Los servicios pueden estar sujetos a horarios, disponibilidad o suplementos.'][j]
 section=f'<section class="hotel-essentials" id="hotel-essentials"><h2>{heading}</h2><ul class="hotel-facts">{rows}</ul><p class="hotel-facts-note">{foot}</p></section>'
 s=s.replace('<div class="info-columns">',section+'<div class="info-columns">',1)
 def update(m):
  ld=json.loads(m[1]);entity=next((x for x in ld.get('@graph',[]) if x.get('@id','').endswith('#place')),None)
  if entity is not None:
   if n:entity['starRating']={'@type':'Rating','ratingValue':n,'bestRating':5}
   entity['amenityFeature']=[{'@type':'LocationFeatureSpecification','name':LABELS[k][j],'value':v[j]} for k,v in d['facts'].items() if k not in ('room','clock','policy','family')]
  return '<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>'
 return re.sub(r'<script type="application/ld\+json">(.*?)</script>',update,s,count=1,flags=re.S)
if __name__=='__main__':
 root=Path(__file__).parent.parent/'public'
 for slug in DATA:
  for j,part in enumerate(['etablissement','en/place','ar/makan','es/establecimiento']):
   p=root/part/slug/'index.html'; p.write_text(decorate(p.read_text(),slug,j))
