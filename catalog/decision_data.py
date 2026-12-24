"""Private verified meal-service facts and local relationships; shared structured output."""
import json,html,re,math,unicodedata
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parent
D=json.loads((ROOT/'decision-data.json').read_text())
MEALS=['breakfast','brunch','lunch','dinner']
MEAL_LABEL={'breakfast':['Petit-déjeuner','Breakfast','فطور','Desayuno'],'brunch':['Brunch','Brunch','برانش','Brunch'],'lunch':['Déjeuner','Lunch','غداء','Almuerzo'],'dinner':['Dîner','Dinner','عشاء','Cena']}
DAY_NAMES=[['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'],['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد'],['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']]
DAY_SCHEMA=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
EXTRA_FEATURES={'bespoke':['Sur mesure','Made to measure','حسب القياس','A medida'],'alterations':['Retouches','Alterations','تعديلات الملابس','Arreglos'],'rental':['Location de vêtements','Clothing rental','كراء الملابس','Alquiler de ropa'],'uniforms':['Uniformes professionnels','Staff uniforms','ملابس موحدة مهنية','Uniformes profesionales'],'accessible_room':['Chambre adaptée annoncée','Accessible room listed','غرفة مهيأة معلنة','Habitación adaptada anunciada'],'airport_transfer':['Transfert aéroport','Airport transfer','نقل إلى المطار','Traslado al aeropuerto'],'meeting_room':['Salle de réunion','Meeting room','قاعة اجتماعات','Sala de reuniones']}
STREETS=[
('neighbourhood.json','street',['/rues/avenue-mohammed-v/','/en/streets/avenue-mohammed-v/','/ar/chawari/mohammed-v/','/es/calles/avenida-mohammed-v/'],['Avenue Mohammed V','Avenue Mohammed V','شارع محمد الخامس','Avenida Mohammed V']),
('liberte-guide.json',None,['/rues/rue-de-la-liberte/','/en/streets/rue-de-la-liberte/','/ar/chawari/horriya/','/es/calles/calle-de-la-liberte/'],['Rue de la Liberté','Rue de la Liberté','زنقة الحرية','Rue de la Liberté']),
('yougoslavie-guide.json',None,['/rues/rue-de-yougoslavie/','/en/streets/rue-de-yougoslavie/','/ar/chawari/yougoslavie/','/es/calles/calle-de-yougoslavie/'],['Rue de Yougoslavie','Rue de Yougoslavie','زنقة يوغوسلافيا','Rue de Yougoslavie']),
('mansour-guide.json',None,['/rues/boulevard-el-mansour-eddahbi/','/en/streets/boulevard-el-mansour-eddahbi/','/ar/chawari/mansour-eddahbi/','/es/calles/bulevar-el-mansour-eddahbi/'],['Boulevard El Mansour Eddahbi','Boulevard El Mansour Eddahbi','شارع المنصور الذهبي','Bulevar El Mansour Eddahbi']),
('elbeqal-guide.json',None,['/rues/rue-mohammed-el-beqal/','/en/streets/rue-mohammed-el-beqal/','/ar/chawari/mohammed-el-beqal/','/es/calles/calle-mohammed-el-beqal/'],['Rue Mohammed El Beqal','Rue Mohammed El Beqal','زنقة محمد البقال','Rue Mohammed El Beqal']),
('tariq-guide.json',None,['/rues/rue-tariq-ibn-ziad/','/en/streets/rue-tariq-ibn-ziad/','/ar/chawari/tariq-ibn-ziad/','/es/calles/calle-tariq-ibn-ziad/'],['Rue Tariq Ibn Ziad','Rue Tariq Ibn Ziad','زنقة طارق بن زياد','Rue Tariq Ibn Ziad']),
('loubnane-guide.json',None,['/rues/rue-loubnane/','/en/streets/rue-loubnane/','/ar/chawari/loubnane/','/es/calles/calle-loubnane/'],['Rue Loubnane','Rue Loubnane','زنقة لبنان','Rue Loubnane']),
('zerktouni-guide.json',None,['/rues/boulevard-mohamed-zerktouni/','/en/streets/boulevard-mohamed-zerktouni/','/ar/chawari/mohamed-zerktouni/','/es/calles/bulevar-mohamed-zerktouni/'],['Boulevard Mohamed Zerktouni','Boulevard Mohamed Zerktouni','شارع محمد الزرقطوني','Bulevar Mohamed Zerktouni']),
('khattabi-guide.json',None,['/rues/boulevard-abdelkrim-el-khattabi/','/en/streets/boulevard-abdelkrim-el-khattabi/','/ar/chawari/abdelkrim-el-khattabi/','/es/calles/bulevar-abdelkrim-el-khattabi/'],['Boulevard Abdelkrim El Khattabi','Boulevard Abdelkrim El Khattabi','شارع عبد الكريم الخطابي','Bulevar Abdelkrim El Khattabi']),
('dmm-guide.json',None,['/rues/avenue-4eme-dmm/','/en/streets/avenue-4eme-dmm/','/ar/chawari/4eme-dmm/','/es/calles/avenida-4eme-dmm/'],['Avenue de la 4e D.M.M.','Avenue de la 4e D.M.M.','شارع الفرقة الرابعة الجبلية','Avenida de la 4.ª D.M.M.'])
]
street_by={}
from similar_addresses import recommendations
for f,k,urls,labels in STREETS:
 v=json.loads((ROOT/f).read_text());v=v[k] if k else v
 for p in v['places']:street_by.setdefault(p['slug'],[]).append((urls,labels))
N=json.loads((ROOT/'neighbourhood.json').read_text())
NEWS=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/']
LANDMARKS={'gare-de-marrakech':['Gare de Marrakech','Marrakech railway station','محطة قطار مراكش','Estación de Marrakech'],'theatre-royal':['Théâtre Royal','Royal Theatre','المسرح الملكي','Teatro Real'],'jardin-el-harti':['Jardin El Harti','El Harti Garden','حديقة الحارتي','Jardín El Harti'],'jardin-majorelle':['Jardin Majorelle','Majorelle Garden','حديقة ماجوريل','Jardín Majorelle'],'carre-eden-shopping-center':['Carré Eden','Carré Eden','كاري إيدن','Carré Eden'],'marrakech-plaza':['Marrakech Plaza']*4}
def e(s):return html.escape(str(s),quote=True)
def meal_codes(slug):
 return {meal:sorted({day for win in wins for day in win['days']}) for meal,wins in D['meals'].get(slug,{}).get('services',{}).items()}
def days_text(days,j):
 if days==list(range(7)):return ['Tous les jours','Every day','كل يوم','Todos los días'][j]
 if days==list(range(6)):return ['Du lundi au samedi','Monday–Saturday','من الاثنين إلى السبت','Lunes–sábado'][j]
 return ', '.join(DAY_NAMES[j][d] for d in days)
def meal_filter(j,items):
 codes={k for d in items for k in meal_codes(d['slug'])}
 if not codes:return ''
 title=['Jour et repas','Day and meal','اليوم والوجبة','Día y comida'][j];day=['Jour','Day','اليوم','Día'][j];meal=['Repas','Meal','الوجبة','Comida'][j]
 anyday=['Peu importe le jour','Any day','أي يوم','Cualquier día'][j];anymeal=['Tous les repas','Any meal','أي وجبة','Cualquier comida'][j]
 note=['Ce filtre affiche uniquement les services de repas confirmés. Les horaires non renseignés ne sont pas assimilés à une fermeture.','This filter shows only confirmed meal service. Unconfirmed details do not mean a venue is closed.','يعرض هذا الفلتر خدمات الوجبات المؤكدة فقط؛ عدم توفر المعلومة لا يعني أن المطعم مغلق.','Este filtro muestra únicamente servicios de comida confirmados. La falta de datos no implica que el local esté cerrado.'][j]
 days=''.join(f'<option value="{i}">{e(n)}</option>' for i,n in enumerate(DAY_NAMES[j]))
 meals=''.join(f'<option value="{k}">{e(MEAL_LABEL[k][j])}</option>' for k in MEALS if k in codes)
 return f'<div class="facet-row meal-facet"><span class="facet-label">{title}</span><div class="meal-selects"><label>{day}<select id="hub-meal-day"><option value="">{anyday}</option>{days}</select></label><label>{meal}<select id="hub-meal-kind"><option value="">{anymeal}</option>{meals}</select></label></div><p class="meal-note">{note}</p></div>'
def meal_section(slug,j):
 services=D['meals'].get(slug,{}).get('services',{})
 if not services:return ''
 title=['Services de repas','Meal service','مواعيد الوجبات','Servicio de comidas'][j];note=['Horaires habituels ; réservations et jours fériés à confirmer.','Regular service; confirm holiday hours and reservations.','المواعيد المعتادة؛ يُرجى التأكد من الحجز ومواعيد العطل.','Horario habitual; confirmar festivos y reservas.'][j]
 rows=[]
 for kind in MEALS:
  for w in services.get(kind,[]):
   time=(w['from']+'–'+w['to']) if w.get('from') and w.get('to') else (['Dès ','From ','ابتداء من ','Desde '][j]+w['from'] if w.get('from') else ['Horaire exact à confirmer','Exact time to confirm','يُرجى تأكيد التوقيت','Horario exacto por confirmar'][j])
   rows.append(f'<div class="meal-row"><dt>{e(MEAL_LABEL[kind][j])}</dt><dd>{e(days_text(w["days"],j))}<small>{e(time)}</small></dd></div>')
 return f'<section class="information-section" id="meal-service"><h2>{title}</h2><dl class="meal-schedule">{"".join(rows)}</dl><p class="meal-note">{note}</p></section>'
def service_section(slug,j):
 vals=D['serviceCatalog'].get(slug,[])
 if not vals:return ''
 title=['Services proposés','Services available','الخدمات المتوفرة','Servicios disponibles'][j]
 return f'<section class="information-section" id="verified-services"><h2>{title}</h2><ul class="practical-facts">{"".join("<li>"+e(v[j])+"</li>" for v in vals)}</ul></section>'
def km(a,b):
 x,y=[math.radians(v) for v in a];z,w=[math.radians(v) for v in b]
 q=math.sin((z-x)/2)**2+math.cos(x)*math.cos(z)*math.sin((w-y)/2)**2
 return 12742*math.asin(min(1,math.sqrt(q)))
def street_text(s):
 s=''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold()) if not unicodedata.combining(c))
 s=re.sub(r'[^a-z0-9]+',' ',s).strip()
 for a,b in [('mohamed','mohammed'),('ziyad','ziad'),('bnou','ibn'),('ben ziad','ibn ziad'),('ed dahbi','eddahbi'),('beqal','beqal'),('bekal','beqal')]:s=s.replace(a,b)
 return ' '+s+' '
def exact_street(address,label):
 # Only actual address text, not the street-guide membership (some guide entries are nearby).
 a=street_text(address)
 name=street_text(label).strip()
 name=re.sub(r'^(?:rue|avenue|boulevard|av|bd)\s+(?:(?:de la|de l|du|de)\s+)?','',name)
 if not name:return False
 return bool(re.search(r'\b'+re.escape(name)+r'\b',a))
def related_section(d,j,all_data,new):
 slug=d['slug'];bits=[];seen={slug}
 similar={x['slug'] for _,_,x in recommendations(d,all_data)}
 def link(url,label,secondary=''):
  return f'<li><a href="{e(url)}">{e(label)}</a>'+(f'<small>{e(secondary)}</small>' if secondary else '')+'</li>'
 # Street information is useful even without exact map coordinates. Use only actual
 # establishment addresses that explicitly name the street, never assume proximity.
 guides=street_by.get(slug,[])
 exact=[(u,n) for u,n in guides if exact_street(d.get('address',''),n[0])]
 if not exact:
  exact=[(u,n) for _,_,u,n in STREETS if exact_street(d.get('address',''),n[0])]
 for u,n in exact[:2]:
  matches=[x for x in all_data if x['slug'] not in seen|similar and exact_street(x.get('address',''),n[0])]
  def ordering(x):
   dist=km(d['coord'],x['coord']) if d.get('coord') and x.get('coord') else float('inf')
   # True distance when available; otherwise rank by compatible activity, not guessed distance.
   complementary={'restaurant':{'cafe','culture','shop','walk'},'cafe':{'restaurant','shop','culture','walk'},'shop':{'restaurant','cafe','culture'},'hotel':{'restaurant','cafe','culture','health'},'cowork':{'cafe','restaurant'},'culture':{'cafe','restaurant','shop'},'health':{'cafe','health'},'services':{'cafe','services'}}
   relevance=0 if x['category']==d['category'] else 1 if x['category'] in complementary.get(d['category'],set()) else 2
   return (dist,relevance,x['name'].casefold())
  matches.sort(key=ordering)
  if matches:
   chosen=matches[:4];seen.update(x['slug'] for x in chosen)
   rows=[link(new(j,x),x['name'],x['types'][j]) for x in chosen]
   guide='<a class="local-street-guide" href="'+e(u[j])+'">'+e(['Explorer la rue','Explore the street','اكتشف الشارع','Explorar la calle'][j])+'</a>'
   bits.append((n[j],rows,guide))
 if d.get('coord'):
  points=sorted([(km(d['coord'],x['coord']),x) for x in all_data if x['slug'] not in seen and x['slug'] in LANDMARKS and x.get('coord')],key=lambda t:t[0])
  chosen=[x for dist,x in points[:3] if dist<=0.75];seen.update(x['slug'] for x in chosen)
  if chosen:bits.append((['Repères à proximité','Nearby landmarks','معالم قريبة','Lugares de referencia cercanos'][j],[link(new(j,x),LANDMARKS[x['slug']][j]) for x in chosen],''))
  categories={'restaurant':{'culture','walk','shop','cafe'},'cafe':{'culture','walk','shop'},'hotel':{'restaurant','cafe','culture','health'},'shop':{'restaurant','cafe','culture'},'culture':{'restaurant','cafe','shop'},'health':{'cafe','services'},'services':{'cafe','shop'},'wellness':{'cafe','shop'},'cowork':{'cafe','restaurant'},'walk':{'cafe','restaurant','culture'},'night':{'restaurant','hotel'},'property':{'services','cafe'}}
  near=sorted([(km(d['coord'],x['coord']),x) for x in all_data if x['slug'] not in seen|similar and x['slug'] not in LANDMARKS and x.get('coord') and x['category'] in categories.get(d['category'],set())],key=lambda t:t[0])
  chosen=[x for dist,x in near[:3] if dist<=0.45];seen.update(x['slug'] for x in chosen)
  if chosen:bits.append((['Adresses proches','Places nearby','عناوين قريبة','Lugares cercanos'][j],[link(new(j,x),x['name'],x['types'][j]) for x in chosen],''))
 events=[]
 today=datetime.now(ZoneInfo('Africa/Casablanca')).date().isoformat()
 for ev in N['events']:
  if N['venues'][ev['venue']]['slug']!=slug or ev['end']<today:continue
  name=ev['title'][j] if isinstance(ev['title'],list) else ev['title']
  events.append(link(NEWS[j]+['evenement/','event/','hadath/','evento/'][j]+ev['id']+'/',name,ev['start']+(' – '+ev['end'] if ev['end']!=ev['start'] else '')))
 if events:bits.append((['À cette adresse','At this venue','فعاليات في هذا المكان','En este establecimiento'][j],events,''))
 if not bits:
  if not (exact or guides):return ''
  u,n=(exact or guides)[0]
  label=['Explorer la rue','Explore the street','اكتشف الشارع','Explorar la calle'][j] if exact else ['Découvrir les environs','Explore the surrounding streets','اكتشف الشوارع القريبة','Descubrir las calles del entorno'][j]
  return '<p class="local-connection-compact">'+e(label)+': <a href="'+e(u[j])+'">'+e(n[j])+'</a></p>'
 title=['Autour de cette adresse','Around this address','محيط هذا العنوان','Alrededor de este lugar'][j]
 return f'<section class="information-section" id="local-connections"><h2>{title}</h2><div class="local-connections">{"".join("<div><h3>"+e(label)+"</h3><ul>"+"".join(links)+"</ul>"+guide+"</div>" for label,links,guide in bits)}</div></section>'
def structured(node,d,j):
 services=D['meals'].get(d['slug'],{}).get('services',{})
 offered=[]
 for kind,wins in services.items():
  service={'@type':'Service','name':MEAL_LABEL[kind][j]}
  hours=[{'@type':'OpeningHoursSpecification','dayOfWeek':['https://schema.org/'+DAY_SCHEMA[day] for day in w['days']],'opens':w['from'],'closes':w['to']} for w in wins if w.get('from') and w.get('to')]
  if hours:service['hoursAvailable']=hours
  offered.append({'@type':'Offer','itemOffered':service})
 for v in D['serviceCatalog'].get(d['slug'],[]):offered.append({'@type':'Offer','itemOffered':{'@type':'Service','name':v[j]}})
 if offered:node['hasOfferCatalog']={'@type':'OfferCatalog','name':['Services','Services','الخدمات','Servicios'][j],'itemListElement':offered}
