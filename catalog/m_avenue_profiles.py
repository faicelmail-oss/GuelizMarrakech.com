"""Apply source-led M Avenue profiles only to ephemeral build output."""
import json,re,unicodedata,html,hashlib
from pathlib import Path
LANG=('fr','en','ar','es')
PREFIX=('','en/','ar/','es/')
PATHS={'hotel':('hotels','hotels','fanadiq','hoteles'),'restaurant':('restaurants','restaurants','mataem','restaurantes'),'cafe':('cafes','cafes','maqahi','cafes'),'night':('sortir','nightlife','sahar','ocio-nocturno'),'culture':('art-culture','art-and-culture','fann-wa-thaqafa','arte-y-cultura'),'shop':('shopping','shopping','tasawwoq','compras'),'health':('sante','health','sihha','salud'),'wellness':('sport-bien-etre','fitness-wellness','riyada-wa-rafah','deporte-bienestar'),'cowork':('espaces-coworking','coworking-spaces','fadaat-al-amal','espacios-coworking'),'property':('immobilier','property','aqarat','inmobiliaria'),'services':('entreprises','business','aamal','negocios'),'walk':('decouvrir','explore','iktashif','descubrir')}
MAV_PARENT=tuple('/'+PREFIX[j]+PATHS['shop'][j]+'/m-avenue-marrakech/' for j in range(4))
MUSEUM_PATHS=tuple(MAV_PARENT[j]+child+'/' for j,child in enumerate(('musee-art-culinaire-marocain','moroccan-culinary-art-museum','moroccan-culinary-art-museum','museo-arte-culinario-marroqui')))
MOSQUE_PATHS=tuple(MAV_PARENT[j]+child+'/' for j,child in enumerate(('mosquee','mosque','masjid','mezquita')))

MUSEUM_NAME=('Musée de l’Art Culinaire Marocain','Moroccan Culinary Art Museum','متحف فن الطبخ المغربي','Museo de Arte Culinario Marroquí')
MUSEUM_DESC=('Ce musée est situé dans la médina de Marrakech, rue Riad Zitoun El Jdid, et présente le patrimoine culinaire marocain. Il figure dans les adresses présentées par M Avenue, mais ne se trouve pas sur l’avenue.','This museum is on Rue Riad Zitoun El Jdid in Marrakech’s Medina and presents Moroccan culinary heritage. M Avenue lists the museum in its venue directory, but it is not located on the avenue.','يقع هذا المتحف في المدينة العتيقة بمراكش، في زنقة رياض الزيتون الجديد، ويعرض التراث المرتبط بفن الطبخ المغربي. يرد اسمه ضمن العناوين التي يقدمها إم أفنيو، لكنه ليس موجوداً في الجادة نفسها.','Este museo se encuentra en la medina de Marrakech, en rue Riad Zitoun El Jdid, y presenta el patrimonio culinario marroquí. Figura en las direcciones que presenta M Avenue, pero no se encuentra en la avenida.')
MUSEUM_LABEL=('Médina · hors M Avenue','Medina · outside M Avenue','المدينة العتيقة · خارج إم أفنيو','Medina · fuera de M Avenue')
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def former_route(d):
 from locales import T
 g=T[d['type']][0]
 if g=='food':g='cafe' if d['type'] in ('cafe','bakery','bakerycafe','icecream') else 'restaurant'
 if d['type'] in ('cowork','wellnesscowork'):g='cowork'
 return {l:'/'+PREFIX[j]+PATHS[g][j]+'/'+slug(d['name'])+'/' for j,l in enumerate(LANG)}
def child_slug(d,key):
 v=slug(d['name']).removesuffix('-m-avenue').removesuffix('-marrakech')
 return 'mtech' if key=='11436' else v
def route(d):
 return {l:MAV_PARENT[j]+d['mavenueChildSlug']+'/' for j,l in enumerate(LANG)}
def load_records(root):
 # Pure shared catalogue merge used by the static generator and community workers.
 # The raw source is never edited here. The static build can pass its already
 # merged ephemeral catalogue to a second reader without re-adding records.
 c=root/'catalog'
 est=json.loads((c/'establishments.json').read_text())
 by={slug(x['name']):x for x in est}
 if len(by)!=len(est):raise ValueError('Duplicate catalogue slug')
 manifest=c/'m_avenue_profiles.json'
 if not manifest.exists():return est
 m=json.loads(manifest.read_text())
 seen=set()
 for x in m['existing']:
  key=x['officialId'];d=by[slug(x['existingName'])]
  if d['name']!=x['existingName'] or key in seen:raise ValueError('Invalid existing M Avenue identity')
  seen.add(key)
  if d.get('mavenueChildSlug'):
   if d.get('officialId')!=key or d['mavenueChildSlug']!=child_slug(d,key):raise ValueError('Existing M Avenue identity mismatch')
   continue
  d.update(x['patch'])
  if d['name']!=x['existingName']:raise ValueError('M Avenue existing identity renamed')
  d['mavenueChildSlug']=child_slug(d,key);d['officialId']=key
 for x in m['records']:
  key=x['officialId'];d=dict(x['record']);ss=slug(d['name'])
  if key in seen or key in ('14523','11404'):raise ValueError('Invalid M Avenue business identity')
  seen.add(key)
  if ss in by:
   present=by[ss]
   if present['name']!=d['name'] or present.get('officialId')!=key or present.get('mavenueChildSlug')!=child_slug(d,key):raise ValueError('Duplicate or mismatched M Avenue identity')
   continue
  d['officialId']=key;d['slug']=ss;d['mavenueChildSlug']=child_slug(d,key);d.setdefault('id','mavenue-'+key)
  by[ss]=d;est.append(d)
 assert len(seen)==99 and len({slug(d['name']) for d in est})==len(est)
 return est

def prepare(root):
 import worship
 c=root/'catalog';a=root/'public/assets/m-avenue'
 m=json.loads((c/'m_avenue_profiles.json').read_text())
 p=c/'establishments.json';est=load_records(root);by={x['name']:x for x in est}
 links={};previous={};published={}
 for x in m['existing']:
  d=by[x['existingName']];links[x['officialId']]=route(d); previous.update(zip(x['routes'].values(),links[x['officialId']].values()));published.update(zip(x['routes'].values(),links[x['officialId']].values()))
 for x in m['records']:
  d=by[x['record']['name']];links[x['officialId']]=route(d);previous.update(zip(former_route(d).values(),links[x['officialId']].values()))
 assert len(links)==99 and len({u for v in links.values() for u in v.values()})==396 and len(published)==112 and len({slug(d['name']) for d in est})==len(est)
 dump(p,est)
 dump(c/'m_avenue_nested_redirects.json',previous)
 dump(c/'m_avenue_public_redirects.json',published)
 # Source destination feature links formerly pointing to existing standalone profiles.
 p=c/'m_avenue_destination.json';g=p.read_text()
 for old,new in previous.items():g=g.replace(old,new)
 p.write_text(g)
 p=c/'map_coordinates.json';coords=json.loads(p.read_text());coords.update(m['coordinates']);dump(p,coords)
 p=c/'visitor-profile-evidence.json';v=json.loads(p.read_text());
 v['new_slugs']=sorted(set(v['new_slugs'])|{slug(x['record']['name']) for x in m['records']});v['existing_slugs']=sorted(set(v['existing_slugs'])|{slug(x['existingName']) for x in m['existing']});dump(p,v)
 addr=['M Avenue, avenue de la Ménara, Marrakech','M Avenue, Avenue de la Ménara, Marrakech','إم أفنيو، شارع المنارة، مراكش','M Avenue, avenida de la Menara, Marrakech']
 mos={'slug':'mosquee-m-avenue','type':0,'name':['Mosquée M Avenue','M Avenue Mosque','مسجد إم أفنيو','Mezquita M Avenue'],'address':addr,'desc':['Un lieu de prière musulman au sein de M Avenue.','A Muslim place of worship in M Avenue.','مكان للصلاة الإسلامية في إم أفنيو.','Un lugar de oración musulmana en M Avenue.'],'info':['Consultez les informations officielles du lieu.','Check visitor information from the venue.','راجع معلومات المكان الرسمية.','Consulta la información oficial del lugar.'],'source':'https://m-avenue.ma/en/experience-m-avenue-/mosquee/','map':'M Avenue Avenue de la Ménara Marrakech','evidence':['https://m-avenue.ma/en/experience-m-avenue-/mosquee/']}
 mos['profileUrls']=list(MOSQUE_PATHS);mos['mavenueParents']=list(MAV_PARENT);worship.PLACES.append(mos)
 worship.FACTS[mos['slug']]={'phone':'','email':'','kind':['Islam · Mosquée','Islam · Mosque','الإسلام · مسجد','Islam · Mezquita'],'schedule':['Consultez le calendrier officiel de Marrakech.','See Marrakech’s official prayer calendar.','راجع مواقيت الصلاة الرسمية لمراكش.','Consulta el calendario oficial de oración de Marrakech.'],'access':['Lieu de prière.','Place of worship.','مكان للصلاة.','Lugar de oración.'],'sourceLabel':['Informations du lieu','Venue information','معلومات المكان','Información del lugar']}
 links['14523']={l:worship.url(j,mos) for j,l in enumerate(LANG)};links['11404']=dict(zip(LANG,MUSEUM_PATHS))
 p=c/'m_avenue_data.json';rows=json.loads(p.read_text());assert len(rows)==len(links)==101
 for d in rows:
  k=str(d['officialId']) if d.get('officialId') is not None else 'cote-sud'
  d['local']=links[k]
  if k=='11436':d['category']='stay'
  if k=='11404':
   d['offsite']=True
   for f in ('planY','side','zone'):d.pop(f,None)
   d['source']='https://www.moroccan-cam.com/'
 dump(p,rows)
 (a/'data.js').write_text('window.MAvenueData='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n')
 p=a/'intent-data.js';s=p.read_text();m=re.search(r'(\{.*\})\s*;?\s*$',s,re.S);v=json.loads(m[1]);v['records']['11404']['paths']=[];v['records']['11404']['offsite']=True
 # Moroccan Benetton branch is explicitly a kids-only location.
 b=v['records']['15573'];b['paths']=[x for x in b['paths'] if not any(k in ('women','men','menswear','womenswear') for k in x)]
 b['evidence'].append({'url':'https://ma.benetton.com/nos-boutiques/','facts':'Morocco brand store locator identifies M Avenue as the kids store.'})
 p.write_text(s[:m.start(1)]+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';\n')
 print('M Avenue profile coverage:',len(links),'(99 business, 1 civic, 1 outside venue).')
def verified_brand_assets(root):
 p=root/'public/assets/m-avenue/logo-variants.js'
 data=json.loads(re.search(r'(\{.*\})\s*;?\s*$',p.read_text(),re.S)[1])
 for k,v in data.items():
  file=root/'public'/v['asset'].lstrip('/')
  assert file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==v['sha256'],k
 return data
def add_brand_mark(s,d,marks):
 mark=marks.get(d.get('officialId',''))
 if not mark:return s
 tag=f'<img class="mav-profile-brand" src="{html.escape(mark["asset"],quote=True)}" alt="" aria-hidden="true" decoding="async" width="148" height="62">'
 s,n=re.subn(r'(<div class="place-heading"[^>]*><div>)',lambda m:m[1]+tag,s,count=1)
 assert n==1,d['name']
 return s.replace('</head>','<link rel="stylesheet" href="/assets/m-avenue/profile-brand.css?v=1"></head>',1)
def build_related(root,origin,read,write,meta,lg,setgraph,indexed,lastmod):
 from worship import nav
 esc=html.escape
 for j,u in enumerate(MUSEUM_PATHS):
  title=MUSEUM_NAME[j]+' · '+('Médina de Marrakech','Marrakech Medina','المدينة العتيقة بمراكش','Medina de Marrakech')[j]
  shell=read(['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/'][j]);shell=lg(meta(shell,title+' | Guéliz Marrakech',MUSEUM_DESC[j],u,list(MUSEUM_PATHS)),j,list(MUSEUM_PATHS))
  shell=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',shell)
  mav=MAV_PARENT[j]
  trail=[('Accueil','Home','الرئيسية','Inicio')[j],'/']
  crumbs=nav(j,[(trail[0],'/' +PREFIX[j]),('M Avenue',mav),(MUSEUM_NAME[j],u)])
  body=f'<main class="wrap worship-page" id="main">{crumbs}<header class="hub-intro worship-intro"><div class="hub-intro-copy"><p>{esc(MUSEUM_LABEL[j])}</p><h1>{esc(MUSEUM_NAME[j])}</h1><p>{esc(MUSEUM_DESC[j])}</p></div></header><div class="worship-profile"><div class="worship-story"><h2 class="mav-museum-section">{esc(("Préparer la visite","Plan your visit","خطط للزيارة","Planifica la visita")[j])}</h2><p>{esc(("Installé dans un ancien palais restauré, le musée présente l’histoire de la cuisine marocaine, ses traditions et recettes. Il organise également des ateliers de cuisine animés par des dadas, avec dégustation des plats préparés.","Housed in a restored palace, the museum explores the history, traditions and recipes of Moroccan cooking. It also offers hands-on classes led by traditional Moroccan cooks, followed by tasting the dishes prepared.","يضم المتحف، المقام في قصر تاريخي تم ترميمه، معارض حول تاريخ الطبخ المغربي وتقاليده ووصفاته. كما يقدم ورشات للطبخ بإشراف طباخات تقليديات، تتبعها فرصة لتذوق الأطباق المحضرة.","Ubicado en un palacio restaurado, el museo aborda la historia, las tradiciones y las recetas de la cocina marroquí. También ofrece talleres dirigidos por cocineras tradicionales, seguidos de una degustación de los platos preparados.")[j])}</p><p><a href="https://www.moroccan-cam.com/moroccancookingclass" target="_blank" rel="noopener noreferrer">{esc(("Ateliers de cuisine","Cooking classes","ورشات الطبخ","Talleres de cocina")[j])}</a> · {esc(("Horaires annoncés : tous les jours de 9 h à 20 h.","Published opening hours: daily 9 am–8 pm.","المواعيد المعلنة: يومياً من التاسعة صباحاً إلى الثامنة مساءً.","Horario publicado: todos los días de 9 a 20 h.")[j])}</p></div><aside class="worship-address-panel"><h2>{esc(("Adresse","Address","العنوان","Dirección")[j])}</h2><p>Rue Riad Zitoun El Jdid, Médina, Marrakech</p><a class="worship-directions" href="https://www.moroccan-cam.com/" target="_blank" rel="noopener noreferrer">{esc(("Site officiel","Official website","الموقع الرسمي","Sitio oficial")[j])}</a></aside></div></main>'
  shell,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,shell,count=1,flags=re.S);assert n==1
  shell=shell.replace('</head>','<link rel="stylesheet" href="/assets/worship.css?v=4"><link rel="stylesheet" href="/assets/m-avenue/profile-brand.css?v=1"></head>',1)
  page={'@type':'WebPage','@id':origin+u+'#webpage','url':origin+u,'name':title,'description':MUSEUM_DESC[j],'inLanguage':LANG[j],'isPartOf':{'@id':origin+'/#website'}}
  shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech'},page]})
  write(u,shell);indexed.append(u);lastmod[u]='2026-12-31'
