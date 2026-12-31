"""One independently verified current venue, one historical operator record.

The operator's original 101 entries remain represented; the existing NĀMA
catalogue identity is added to the M Avenue destination, not duplicated.
Never assign a fictitious operator ID or claim an unverified closure date.
"""
from pathlib import Path
import json,re,html
from m_avenue_profiles import MAV_PARENT
LANG=('fr','en','ar','es')
OLD='akira-back-the-rooftop-m-avenue'
NEW='nama-rooftop-marrakech'
URL='https://www.namarooftopmarrakech.com/'
SOURCES=('https://akirabackmarrakech.com/concept/',URL,'https://www.pestana.com/en/hotel/pestana-cr7-marrakech','https://www.therooftopguide.com/rooftop-bars-in-marrakech/akira-back-the-rooftop.html')
PRIOR=('/restaurants/nama-rooftop-marrakech/','/en/restaurants/nama-rooftop-marrakech/','/ar/mataem/nama-rooftop-marrakech/','/es/restaurantes/nama-rooftop-marrakech/')
ROUTES={l:MAV_PARENT[j]+'nama-rooftop/' for j,l in enumerate(LANG)}
LABELS=('Ancienne adresse','Former venue','عنوان سابق','Antiguo establecimiento')
CURRENT=('Voir Nāma Rooftop','View Nāma Rooftop','عرض ناما روفتوب','Ver Nāma Rooftop')
def load(p):return json.loads(p.read_text())
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def prepare(root):
 cat=root/'catalog';a=root/'public/assets/m-avenue'
 p=cat/'establishments.json';records=load(p)
 old=next(x for x in records if x['name']=='Akira Back The Rooftop M Avenue')
 new=next(x for x in records if x['name']=='Nāma Rooftop Marrakech')
 assert old['officialId']=='9719' and old['id']=='m-avenue-9719' and old['mavenueChildSlug']=='akira-back-the-rooftop'
 assert old.get('reference')==URL and not any(old.get(k) for k in ('phone','email','website','instagram','menu','officialHours'))
 assert new['website']==URL and new['type']=='fusion' and 'Pestana CR7' in new['address'] and not new.get('mavenueChildSlug')
 # metadata only; no new DB identity or fictitious operator ID.
 old['formerVenue']=True
 new['mavenueSupplement']=True;new['mavenueChildSlug']='nama-rooftop'
 dump(p,records)
 p=cat/'m_avenue_nested_redirects.json';aliases=load(p)
 assert not any(u in aliases for u in PRIOR)
 aliases.update(zip(PRIOR,ROUTES.values()));dump(p,aliases)
 p=cat/'m_avenue_data.json';rows=load(p)
 assert len(rows)==101
 aold=next(x for x in rows if str(x.get('officialId'))=='9719')
 assert aold['name']=='AKIRA BACK THE ROOFTOP'
 aold['former']=True;aold['replacement']=ROUTES
 rows.append({'name':'NĀMA ROOFTOP MARRAKECH','category':'dining','localKey':NEW,'source':URL,'local':ROUTES,'supplemental':True,'zone':None,'side':None})
 assert len(rows)==102 and sum(not x.get('offsite') and not x.get('former') for x in rows)==100
 dump(p,rows);(a/'data.js').write_text('window.MAvenueData='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n')
 p=a/'intent-data.js';s=p.read_text();m=re.search(r'(\{.*\})\s*;?\s*$',s,re.S);v=json.loads(m[1])
 v['records']['9719']['former']=True
 v['records']['9719']['paths']=[]
 v['records']['9719']['evidence'].append({'url':URL,'facts':'Current rooftop venue identifies the location as Pestana CR7, M Avenue.'})
 v['labels']['eurasian']=dict(zip(LANG,('Cuisine eurasienne','Eurasian food','المطبخ الأوراسي','Cocina euroasiática')))
 v['records'][NEW]={'name':'NĀMA ROOFTOP MARRAKECH','paths':[['dining','eurasian'],['dining','eurasian','sushi'],['dining','eurasian','seafood']], 'detailSource':URL,'evidence':[{'url':URL,'facts':'Current venue’s official website confirms Eurasian cuisine, food menu and direct booking at Pestana CR7 rooftop.'},{'url':new['menu'],'facts':'Published official restaurant menu supplies the sushi and seafood groupings.'}]}
 p.write_text(s[:m.start(1)]+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';\n')
 p=cat/'m_avenue_destination.json';guide=load(p);sec=next(x for x in guide['sections'] if x.get('id')=='dining')
 original=sec['description']
 replacements=(('japonaise contemporaine et influences coréennes chez Akira Back','eurasienne chez Nāma Rooftop'),('modern Japanese with Korean influences at Akira Back','Eurasian at Nāma Rooftop'),('والياباني العصري بلمسات كورية في أكيرا باك','والأوراسي في ناما روفتوب'),('japonesa contemporánea con influencias coreanas en Akira Back','euroasiática en Nāma Rooftop'))
 for j,l in enumerate(LANG):
  a0,b0=replacements[j];assert a0 in original[l];original[l]=original[l].replace(a0,b0)
 oldfeature=next(x for x in sec['features'] if x['name']=='AKIRA BACK THE ROOFTOP');pos=sec['features'].index(oldfeature)
 sec['features'][pos]={'name':'NĀMA ROOFTOP MARRAKECH','description':dict(zip(LANG,('Cuisine eurasienne, rooftop du Pestana CR7','Eurasian food, Pestana CR7 rooftop','مطبخ أوراسي على سطح بيستانا سي آر 7','Cocina euroasiática, azotea de Pestana CR7'))),'officialSource':URL,'profileLinks':ROUTES,'mapZone':None}
 dump(p,guide)
 print('M Avenue current rooftop: 102 represented; 100 active on site, one former, one outside; exact existing NĀMA ID retained.')
def former_schema(g,j,description):
 # Preserve old stable entity ID and indexing without advertising an active restaurant.
 for n in g['@graph']:
  if n.get('@id','').endswith('#place'):
   keep={k:v for k,v in n.items() if k in ('@id','name','address','description','containedInPlace')}
   n.clear();n.update({'@type':'Place',**keep,'description':description})
 return g
def former_page(s,j):
 # Archived visitor page: no active directions, booking, owner claim or new review prompts.
 # No underlying community record or historical moderated contribution is altered.
 s=re.sub(r'<button\b[^>]*data-action="(?:like|save|review|photo|follow)"[^>]*>.*?</button>','',s,flags=re.S)
 s=re.sub(r'<div class="profile-correction">.*?</div>','',s,count=1,flags=re.S)
 s=re.sub(r'<section\b[^>]*id="business-questions"[^>]*>.*?</section>','',s,count=1,flags=re.S)
 s=re.sub(r'<a href="#business-questions">.*?</a>','',s,flags=re.S)
 s=re.sub(r'<script[^>]+src="/assets/(?:business-qa|business-publications)\.js[^"]*"[^>]*></script>','',s)
 s=re.sub(r'<(?:a)\b[^>]*href="https://www\.google\.com/maps/[^"]*"[^>]*>.*?</a>','',s,flags=re.S)
 s=re.sub(r'<div class="detail-row"><dt>[^<]*</dt><dd>\s*</dd></div>','',s)
 return s
