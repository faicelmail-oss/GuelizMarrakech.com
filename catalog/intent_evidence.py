"""Conservative structured discovery facts: no deduction from an establishment name or absence."""
import re
LABELS={
 'romantic':['Ambiance romantique','Romantic setting','أجواء رومانسية','Ambiente romántico'],
 'jazz':['Jazz (programmes habituels)','Jazz (regular programming)','جاز (برنامج معتاد)','Jazz (programación habitual)'],
 'wheelchair':['Accès fauteuil roulant indiqué','Wheelchair access listed','ولوج الكراسي المتحركة مذكور','Acceso en silla de ruedas indicado'],
 'gluten_free':['Options sans gluten indiquées','Gluten-free options listed','خيارات دون غلوتين مذكورة','Opciones sin gluten indicadas'],
 'vegan':['Options végétaliennes indiquées','Vegan options listed','خيارات نباتية صرفة مذكورة','Opciones veganas indicadas'],
 'quiet':['Ambiance calme confirmée','Quiet setting confirmed','أجواء هادئة مؤكدة','Ambiente tranquilo confirmado'],
}
# Only concrete reviewed facts present in the existing profile and its cited source.
PROFILE={
 'grand-cafe-de-la-poste':['jazz','gluten_free','dinner','live_music'],
 'monquotidien-gueliz':['gluten_free'],
 'pensee-cafe-restaurant':['wheelchair','dinner','lunch','live_music'],
 'maison-lissac-marrakech':['wheelchair'],
 'le-tire-bouchon':['wheelchair'],
 'othello':['gluten_free'],
 'vita-nova-marrakech':['gluten_free'],
 # The bar hosts jazz among several genres, not necessarily every night.
 'montecristo-marrakech':['jazz','live_music'],
 'azalai-urban-souk':['vegan'],
}
# The following groups are clear individual meal components, not sharing or deposits.
GROUPS={
 'grand-cafe-de-la-poste':(['Starters'],['Main courses'],['Desserts']),
 'catanzaro':(['Starters'],['Wood-fired pizzas','Pasta and baked dishes'],['Desserts']),
 'azalai-urban-souk':(['Starters'],['Main courses'],['Desserts']),
 'la-trattoria':(['Starters'],['Pasta and risotto','Fish and meat'],['Desserts'])
}
def meal_price(slug,offer):
 if slug=='pensee-cafe-restaurant':
  return {'amount':150,'currency':'MAD','kind':'dinner_buffet','source':'https://penseemarrakech.com/buffet-diner-marrakech/','items':[]}
 if slug not in GROUPS:return None
 choices=[]
 for group_names in GROUPS[slug]:
  candidates=[]
  for group in offer.get('groups',[]):
   if group.get('name',[None,None])[1] not in group_names:continue
   for item in group['items']:
    if not isinstance(item.get('price'),(int,float)) or not isinstance(item.get('name'),list):continue
    en=' '.join(str(x) for x in [item['name'][1],(item.get('detail') or ['',''])[1]])
    if re.search(r'for (?:two|2|sharing)|to share|lunch only|breakfast|per kg|per 100g',en,re.I):continue
    candidates.append(item)
  if not candidates:return None
  choices.append(min(candidates,key=lambda x:x['price']))
 return {'amount':sum(x['price'] for x in choices),'currency':'MAD','kind':'example_meal','source':offer['url'],'items':[{'name':x['name'],'price':x['price']} for x in choices]}
# Source lowPrice is a starting admission/package price, never the full cost where unknown.
def event_price(e):
 if e.get('lowPrice') is None or e.get('currency') not in ('MAD','EUR'):return None
 return {'amount':e['lowPrice'],'currency':e['currency'],'kind':'advertised_from','source':e['url']}

EVIDENCE_NOTES={
 'grand-cafe-de-la-poste':{'jazz':['Jazz le dimanche ; piano du lundi au jeudi et soul le vendredi selon le programme habituel.','Sunday jazz; Monday–Thursday piano and Friday soul under the regular program.','جاز الأحد وبيانو من الاثنين إلى الخميس وسول الجمعة حسب البرنامج المعتاد.','Jazz los domingos; piano de lunes a jueves y soul los viernes según la programación habitual.']},
 'montecristo-marrakech':{'jazz':['Le Sinatra Bar propose plusieurs styles dont le jazz ; la programmation exacte varie.','Sinatra Bar lists several genres including jazz; the exact program varies.','يقدم Sinatra Bar عدة أنماط منها الجاز؛ البرنامج المحدد متغير.','Sinatra Bar ofrece varios géneros, incluido el jazz; el programa exacto varía.']},
 'pensee-cafe-restaurant':{'live_music':['Le buffet dîner quotidien 20h–22h30 est accompagné de oud et percussions.','The daily 8–10:30 pm dinner buffet includes live oud and percussion.','بوفيه العشاء اليومي 20:00–22:30 مع عود وإيقاعات حية.','El bufé diario de 20:00–22:30 incluye oud y percusión en directo.']}
}
