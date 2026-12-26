from pathlib import Path
import json,re,html,unicodedata,urllib.parse,xml.etree.ElementTree as ET
from locales import GROUPS,T,ADVICE
from notes import N
ROOT=Path(__file__).resolve().parent.parent; OUT=ROOT/'public'
D=json.loads((Path(__file__).parent/'establishments.json').read_text())
L=['fr','en','ar','es']; HOST='https://gueliz-marrakech.onrender.com'
H={l:'/' if l=='fr' else '/'+l+'/' for l in L}; LOC=['fr_MA','en_GB','ar_MA','es_ES']; LANG=['Français','English','العربية','Español']
DIR=['adresses','places','dalil','lugares']; PROFILE=['etablissement','place','makan','establecimiento']
DATE='2026-12-23'
def e(x):return html.escape(str(x),quote=True)
def slug(x):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower()).strip('-')
def route(l,d=None):return H[l]+(PROFILE[L.index(l)]+'/'+d['slug']+'/' if d else DIR[L.index(l)]+'/')
def write(url,s):
 p=OUT/url.lstrip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def maps(d):
 if d.get('mapUnverified'):return 'https://www.google.com/maps/search/?api=1&query='+urllib.parse.quote(d['address'])
 return 'https://www.google.com/maps/search/?api=1&query='+urllib.parse.quote(d['name']+' '+d['address'])+('&query_place_id='+d['id'] if d.get('id','').startswith('ChIJ') else '')
def coords(d):
 if d.get('mapUnverified'):return None
 supplement=Path(__file__).parent/'map_coordinates.json'
 if supplement.exists():
  mapped=json.loads(supplement.read_text()).get(d['name'])
  if mapped:return mapped['coordinates']
 old={'Grand Café de la Poste':[31.63312,-8.01001],'Al Fassia Guéliz':[31.63599,-8.01336],'Comptoir des Mines Galerie':[31.63549,-8.00884],'Jardin El Harti':[31.62976,-8.0103],'Carré Eden Shopping Center':[31.63497,-8.01142],'Théâtre Royal':[31.62971,-8.01484],'Gare de Marrakech':[31.63043,-8.01767],'Jardin Majorelle':[31.64137,-8.00292]}
 if d['name'] in old:return old[d['name']]
 # Recover a short plus code in the immediate Marrakech reference area. Precision comes from the source code, not street interpolation.
 m=re.search(r'\b([23456789CFGHJMPQRVWX]{4})\+([23456789CFGHJMPQRVWX]{2,3})\b',d['address'])
 if not m:return None
 ab='23456789CFGHJMPQRVWX'; c='8C3H'+m[1]+m[2];lat=-90;lng=-180
 for i in range(5):res=20/(20**i);lat+=ab.index(c[2*i])*res;lng+=ab.index(c[2*i+1])*res
 if len(c)==11:
  ix=ab.index(c[10]);lat+=(ix//4+.5)*res/5;lng+=(ix%4+.5)*res/4
 else:lat+=res/2;lng+=res/2
 if 31.61<lat<31.66 and -8.05<lng<-7.97:return [round(lat,6),round(lng,6)]
 return None
for d in D:
 d['slug']=slug(d['name']); d['group'],d['schema'],types,services=T[d['type']];d['types']=types.split('|');d['services']=d.get('profileServices',services.split('|'));d['coord']=coords(d)
 d['name']=d['name'].strip()
 if d.get('sourceType')=='editorial':d['reference']=d.pop('website')
 if d.get('sourceType')=='association':d['reference']=d.pop('website')
 d['maps']=maps(d)
 d['nearby']=d['name']=='Jardin Majorelle'
 assert d['slug'] and len(d['types'])==4 and len(d['services'])==4
assert len(set(d['slug'] for d in D))==len(D)
D.sort(key=lambda d:unicodedata.normalize('NFKD',d['name']).casefold())
# Native UI
U=[
['Toutes les adresses','Les établissements de Guéliz','Restaurants, hôtels, commerces, galeries, services et adresses du quotidien.','Rechercher un nom, une rue, une activité…','Tout','établissements','Voir la fiche','À propos','Prestations & activité','Informations pratiques','Adresse','Téléphone','Site officiel','Itinéraire','Horaires','Horaires indicatifs — à confirmer directement','Non confirmés','Sources & mise à jour','Site de l’établissement','Fiche publique / carte','Informations consultées le 23 décembre 2026. Vérifiez les détails directement avant votre visite.','Autres adresses','Avant votre visite','Accueil','Adresses','Marrakech, Maroc','Plan du quartier','Les repères sur la carte ont des coordonnées disponibles ; toutes les fiches proposent un itinéraire.','Aucun résultat','À proximité de Guéliz','Photo du quartier, pas de l’établissement','Contact','Annuaire professionnel','Recherche','Référence publique','Adresse publiée','Localisation cartographique','Informations publiées','Message'],
['All places','Explore the businesses of Guéliz','Restaurants, hotels, shops, galleries, local services and everyday essentials.','Search by name, street or activity…','All','places','View profile','About','Services & activities','Practical information','Address','Telephone','Official website','Directions','Opening hours','Published hours — confirm directly','Not confirmed','Sources & updates','Establishment website','Public listing / map','Information reviewed 23 December 2026. Confirm details directly before visiting.','More places','Before your visit','Home','Places','Marrakech, Morocco','Neighbourhood map','Pins have available coordinates; every profile includes a directions link.','No results','Neighbouring Guéliz','Neighbourhood photograph, not the establishment','Contact','Business directory','Search','Public reference','Published address','Map location','Published information','Message'],
['جميع العناوين','مقاولات ومحلات كيليز','مطاعم وفنادق ومتاجر وأروقة فنية وخدمات وأماكن للحياة اليومية.','ابحث بالاسم أو الشارع أو النشاط…','الكل','عنوان','عرض البطاقة','نبذة عن المكان','الخدمات والأنشطة','معلومات عملية','العنوان','الهاتف','الموقع الرسمي','الاتجاهات','أوقات العمل','أوقات منشورة — تأكد منها مباشرة','غير مؤكدة','المصادر والتحديث','موقع المؤسسة','البطاقة العامة والخريطة','تمت مراجعة المعلومات في 23 دجنبر 2026. تأكد من التفاصيل مباشرة قبل الزيارة.','عناوين أخرى','قبل الزيارة','الرئيسية','العناوين','مراكش، المغرب','خريطة الحي','تظهر العلامات التي تتوفر لها إحداثيات؛ لكل بطاقة رابط للاتجاهات.','لا توجد نتائج','بالقرب من كيليز','صورة للحي وليست للمؤسسة','التواصل','دليل المقاولات','بحث','مرجع عام','العنوان المنشور','الموقع على الخريطة','المعلومات المنشورة','رسالة'],
['Todos los lugares','Los establecimientos de Guéliz','Restaurantes, hoteles, tiendas, galerías, servicios locales y comercios de proximidad.','Busca por nombre, calle o actividad…','Todos','lugares','Ver ficha','Sobre el lugar','Servicios y actividad','Información práctica','Dirección','Teléfono','Web oficial','Cómo llegar','Horarios','Horarios publicados; confirma con el establecimiento','Sin confirmar','Fuentes y actualización','Web del establecimiento','Ficha pública / mapa','Información consultada el 23 de diciembre de 2026. Confirma los datos antes de visitar.','Otros lugares','Antes de tu visita','Inicio','Lugares','Marrakech, Marruecos','Mapa del barrio','Los marcadores tienen coordenadas disponibles; todas las fichas incluyen un enlace de indicaciones.','Sin resultados','Junto a Guéliz','Foto del barrio, no del establecimiento','Contacto','Directorio profesional','Buscar','Referencia pública','Dirección publicada','Ubicación en el mapa','Información publicada','Mensaje']]
DAYS=[('Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'),('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'),('الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد'),('Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo')]
IC={'food':'◉','night':'☾','hotel':'◆','culture':'✦','shop':'▦','health':'✚','wellness':'✳','property':'▥','services':'▣','walk':'✿'}
COL={'food':'#f9dd54','night':'#e5e9ff','hotel':'#f6c6af','culture':'#d5ecae','shop':'#f9dd54','health':'#d5ecae','wellness':'#e5e9ff','property':'#f6c6af','services':'#e5e9ff','walk':'#d5ecae'}
def info(d,j):
 if d.get('profileDescriptions'):return d['profileDescriptions'][j]
 if d['name'] in N:return N[d['name']][j]
 a=d['address'].split(', Marrakech')[0].split(', Marrakesh')[0].rstrip(' ,')
 return [f'{d["name"]} est une adresse de type {d["types"][0].lower()} située à {a}. Son activité publiée concerne les services suivants : {d["services"][0].lower()}.',f'{d["name"]} is a {d["types"][1].lower()} in Guéliz, at {a}. Its listed activity is {d["services"][1].lower()}.',f'{d["name"]}، {d["types"][2]} في كيليز. العنوان المنشور: {a}. النشاط: {d["services"][2]}.',f'{d["name"]} es un establecimiento de tipo {d["types"][3].lower()} en Guéliz, en {a}. Su actividad publicada: {d["services"][3].lower()}.'][j]
def hours(d):
 a={}
 if d.get('hours') and re.fullmatch(r'\d\d:\d\d-\d\d:\d\d',d['hours']):return {day:[d['hours']] for day in DAYS[1]}
 for day,h in re.findall(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (open 24 hours|\d\d:\d\d-\d\d:\d\d)',d.get('hours') or ''):
  a.setdefault(day,[]).append('00:00-24:00' if h=='open 24 hours' else h)
 return a
# Existing source pages are preserved, updated in-place from uniform catalogue.
base={l:(OUT/H[l].lstrip('/')/'index.html').read_text() for l in L}
def shell(l,body,title,description,current,d=None,items=None):
 j=L.index(l);u=U[j]; p=HOST+current
 ptype='WebPage' if d else 'CollectionPage'
 graph=[{'@type':'WebSite','@id':HOST+'/#website','url':HOST+'/','name':'Guéliz Marrakech','inLanguage':L},
 {'@type':ptype,'@id':p+'#webpage','url':p,'name':title,'description':description,'inLanguage':l,'isPartOf':{'@id':HOST+'/#website'},'breadcrumb':{'@id':p+'#breadcrumb'}}]
 crumbs=[(u[23],HOST+H[l]),(u[24],HOST+route(l))]
 if d:crumbs.append((d['name'],p))
 graph.append({'@type':'BreadcrumbList','@id':p+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':url} for i,(n,url) in enumerate(crumbs)]})
 if d:
  ent={'@type':d['schema'],'@id':p+'#place','name':d['name'],'description':info(d,j),'url':p,'address':{'@type':'PostalAddress','streetAddress':d['address'].split(', Marrakech')[0].split(', Marrakesh')[0],'addressLocality':'Marrakech','addressCountry':'MA'},'hasMap':d['maps']}
  if d.get('phone'):ent['telephone']=d['phone']
  if d.get('website'):ent['sameAs']=[d['website']]
  if d.get('email'):ent['email']=d['email']
  if d['coord']:ent['geo']={'@type':'GeoCoordinates','latitude':d['coord'][0],'longitude':d['coord'][1]}
  if d['type']=='moroccan':ent['servesCuisine']='Moroccan'
  if d['type']=='italian':ent['servesCuisine']='Italian'
  if d['type']=='french':ent['servesCuisine']='French'
  # Only authoritative published hours in markup, display other public hours with clear qualification.
  if d.get('officialHours'):
   vals=[]
   for dy,spans in hours(d).items():
    for span in spans:
     a,b=span.split('-');vals.append({'@type':'OpeningHoursSpecification','dayOfWeek':'https://schema.org/'+dy,'opens':a,'closes':b})
   if vals:ent['openingHoursSpecification']=vals
  graph[1]['mainEntity']={'@id':ent['@id']};graph.append(ent)
 else:graph[1]['mainEntity']={'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i+1,'url':HOST+route(l,x),'name':x['name']} for i,x in enumerate(items or D)]}
 ld=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('</','<\\/')
 css=re.search(r'<link rel="stylesheet" href="https://fonts.googleapis.com/[^>]+>',base[l]).group()
 alt=''.join(f'<link rel="alternate" hreflang="{k}" href="{HOST+route(k,d)}">' for k in L)+f'<link rel="alternate" hreflang="x-default" href="{HOST+route("fr",d)}">'
 head=f'<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(description)}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{p}">{alt}<meta property="og:type" content="website"><meta property="og:site_name" content="Guéliz Marrakech"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{p}"><meta property="og:locale" content="{LOC[j]}"><meta property="og:image" content="{HOST}/assets/street.webp"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/assets/gueliz-icon.svg" type="image/svg+xml"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>{css}<link rel="stylesheet" href="/assets/editorial.css"><link rel="stylesheet" href="/assets/catalog.css"><script type="application/ld+json">{ld}</script></head>'
 header=re.search(r'<header>.*?</header>',base[l],re.S).group()
 header=re.sub(r'<nav class="lang-options">.*?</nav>', '<nav class="lang-options">'+''.join(f'<a href="{route(k,d)}" hreflang="{k}" lang="{k}"'+(' aria-current="page"' if k==l else '')+'>'+LANG[i]+'</a>' for i,k in enumerate(L))+'</nav>',header,flags=re.S)
 header=re.sub(r'<button class="searchbtn".*?</button>',f'<a class="searchbtn" href="{route(l)}">{u[33]}</a>',header,flags=re.S)
 header=header.replace('<nav class="nav"', '<nav class="nav"').replace('<nav id="menu">',f'<nav id="menu"><a href="{route(l)}">{u[0]}</a>')
 header=header.replace('</nav><div class="tools">',f'<a href="{route(l)}">{u[24]}</a></nav><div class="tools">',1)
 footer=re.search(r'<footer.*?</footer>',base[l],re.S).group()
 footer=re.sub(r'<button id="(credits|about)"[^>]*>(.*?)</button>',lambda m:f'<a href="{H[l]}#{m[1]}">{m[2]}</a>',footer)
 footer=footer.replace('</div><div><strong',f'<a href="{route(l)}">{u[0]}</a></div><div><strong',1)
 top=f'<div class="top"><div class="wrap"><span>✳ {u[25]}</span><span>المغرب</span></div></div>'
 skip=f'<a class="skip" href="#main">{["Aller au contenu","Skip to content","انتقل إلى المحتوى","Saltar al contenido"][j]}</a>'
 return f'<!doctype html><html lang="{l}" dir="{"rtl" if l=="ar" else "ltr"}">{head}<body class="catalog">{top}{skip}{header}<main class="wrap" id="main">{body}</main>{footer}<script src="/assets/catalog.js" defer></script></body></html>'
def card(d,l,j):
 u=U[j];return f'<article class="catalog-card" data-group="{d["group"]}" data-search="{e(d["name"]+" "+d["address"]+" "+d["types"][j]+" "+d["services"][j])}"><a href="{route(l,d)}"><span class="tile-icon" style="--tile:{COL[d["group"]]}" aria-hidden="true">{IC[d["group"]]}</span><div class="card-text"><span class="category-label">{e(d["types"][j])}</span><h3>{e(d["name"])}</h3><p>{e(d["address"].replace(", Morocco",""))}</p><span class="card-action">{u[6]}</span></div></a></article>'
def profile(d,l):
 j=L.index(l);u=U[j];name=d['name'];ty=d['types'][j];group=d['group']
 title=f'{name} – {ty} | Guéliz Marrakech';desc=info(d,j)[:170]
 phone=d.get('phone');website=d.get('website');email=d.get('email')
 address=d['address']; hrs=hours(d); hrshtml=''
 if hrs:
  hrshtml='<div class="week-grid">'+''.join(f'<div><strong>{DAYS[j][i]}</strong><span dir="ltr">{e(" / ".join(hrs.get(dy,[]))) if dy in hrs else u[16]}</span></div>' for i,dy in enumerate(DAYS[1]))+'</div>'
 else:hrshtml=f'<p class="unknown">{u[16]}</p>'
 tel=f'<a href="tel:{re.sub(r"[^+0-9]","",phone)}" dir="ltr">{e(phone)}</a>' if phone else u[16]
 site=f'<a href="{e(website)}" rel="noopener" target="_blank">{u[12]}</a>' if website else ''
 emailhtml=f'<div class="fact"><span>Email</span><a href="mailto:{e(email)}" dir="ltr">{e(email)}</a></div>' if email else ''
 more=[x for x in D if x['group']==group and x!=d][:4]
 if len(more)<3:more=more+[x for x in D if x['group']!=group][:3-len(more)]
 source=(f'<a href="{e(website)}" target="_blank" rel="noopener">{u[18]}</a>' if website else '')+(f'<a href="{e(d["reference"])}" target="_blank" rel="noopener">{u[34]}</a>' if d.get('reference') else '')
 source+=f'<a href="{e(d["maps"])}" rel="noopener" target="_blank">{u[19]}</a>'
 # Street imagery is district context, not a purported business photograph.
 nearby=f'<span class="nearby">{u[29]}</span>' if d['nearby'] else ''
 content=f'''<nav class="breadcrumb"><a href="{H[l]}">{u[23]}</a><span>/</span><a href="{route(l)}">{u[24]}</a><span>/</span><span>{e(name)}</span></nav>
<section class="place-top" style="--tile:{COL[group]}"><div class="place-title"><div class="place-kicker"><span aria-hidden="true">{IC[group]}</span> {e(ty)} {nearby}</div><h1>{e(name)}</h1><p>{e(address)}</p><div class="place-cta"><a class="primary" href="{e(d['maps'])}" target="_blank" rel="noopener">{u[13]}</a>{f'<a class="outline" href="tel:{re.sub(r"[^+0-9]","",phone)}">{u[11]}</a>' if phone else ''}{f'<a class="outline" href="{e(website)}" target="_blank" rel="noopener">{u[12]}</a>' if website else ''}</div></div><div class="place-picture"><img src="/assets/street.webp" alt="{e(u[30])}" fetchpriority="high"><span>{u[30]} · <a href="{H[l]}#credits">{["Crédits","Credits","حقوق الصور","Créditos"][j]}</a></span></div></section>
<div class="profile-layout"><div class="profile-body"><section class="profile-panel"><h2>{u[7]}</h2><p class="about-text">{e(info(d,j))}</p><h3>{u[8]}</h3><div class="service-tags">{''.join(f'<span>{e(x.strip())}</span>' for x in d["services"][j].split("•"))}</div></section><section class="profile-panel"><h2>{u[14]}</h2><p class="muted">{u[15]}</p>{hrshtml}</section><section class="profile-panel visit"><h2>{u[22]}</h2><p>{e(ADVICE[group][j])}</p></section></div>
<aside class="profile-contact"><h2>{u[9]}</h2><div class="fact"><span>{u[10]}</span><strong>{e(address)}</strong></div><div class="fact"><span>{u[11]}</span>{tel}</div>{emailhtml}{f'<div class="fact"><span>{u[12]}</span>{site}</div>' if website else ''}<a class="primary" href="{e(d['maps'])}" target="_blank" rel="noopener">{u[13]}</a><div class="sources"><h3>{u[17]}</h3>{source}<p>{u[20]}</p></div></aside></div>
<section class="related-section"><div class="catalog-heading"><h2>{u[21]}</h2><a href="{route(l)}">{u[0]}</a></div><div class="catalog-grid">{''.join(card(x,l,j) for x in more)}</div></section>'''
 return shell(l,content,title,desc,route(l,d),d)
for l in L:
 j=L.index(l);u=U[j]
 body=f'''<nav class="breadcrumb"><a href="{H[l]}">{u[23]}</a><span>/</span><span>{u[24]}</span></nav><section class="directory-hero"><div><span class="eyebrow">{u[32]}</span><h1>{u[1]}</h1><p>{u[2]}</p><strong class="catalog-total">{len(D)} <span>{u[5]}</span></strong></div><div class="directory-photo"><img src="/assets/street.webp" alt="{u[30]}"><span>{u[30]}</span></div></section><section class="catalog-search"><label for="catalog-query">{u[33]}</label><input id="catalog-query" type="search" placeholder="{e(u[3])}" autocomplete="off"><div class="catalog-filters" role="group" aria-label="{u[24]}"><button data-catalog-filter="all" aria-pressed="true">{u[4]} <small>{len(D)}</small></button>{''.join(f'<button data-catalog-filter="{g}" aria-pressed="false">{e(v[j])} <small>{sum(x["group"]==g for x in D)}</small></button>' for g,v in GROUPS.items())}</div><p id="catalog-count" aria-live="polite">{len(D)} {u[5]}</p></section><div id="catalog-results" class="catalog-grid" data-label="{u[5]}" data-empty="{u[28]}">{''.join(card(x,l,j) for x in D)}</div><p class="catalog-map-link"><a class="primary" href="{H[l]}#adresses">{u[26]}</a> {u[27]}</p>'''
 write(route(l),shell(l,body,f'{u[0]} | Guéliz Marrakech',u[2],route(l),items=D))
 for d in D:write(route(l,d),profile(d,l))
# Update sitemap with all profile and directory locale routes
sitemap=OUT/'sitemap.xml'
s=sitemap.read_text();s=re.sub(r'<url><loc>[^<]+/(?:adresses|places|dalil|lugares|etablissement/[^/]+|place/[^/]+|makan/[^/]+|establecimiento/[^/]+)/</loc>.*?</url>','',s,flags=re.S)
rows=[]
for d in [None]+D:
 for l in L:
  url=HOST+route(l,d);alts=''.join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{HOST+route(k,d)}"/>' for k in L)+f'<xhtml:link rel="alternate" hreflang="x-default" href="{HOST+route("fr",d)}"/>'
  rows.append(f'<url><loc>{url}</loc><lastmod>{DATE}</lastmod>{alts}</url>')
sitemap.write_text(s.replace('</urlset>','\n'+'\n'.join(rows)+'\n</urlset>'))
# update homepage maps and categories; transparent count of geocoded subset.
SECTIONS=[('decouvrir','explore','iktashif','descubrir'),('restaurants-cafes','food-and-drink','mataem-wa-maqahi','restaurantes-cafes'),('sortir','nightlife','sahar','ocio-nocturno'),('art-culture','art-and-culture','fann-wa-thaqafa','arte-y-cultura'),('shopping','shopping','tasawwoq','compras'),('immobilier','property','aqarat','inmobiliaria'),('entreprises','business','aamal','negocios')]
for l in L:
 j=L.index(l);u=U[j];s=base[l]
 # All business cards are static crawlable, with interactive filtering and only sourced map coordinates.
 data=[]
 for x in D:
  d={'n':x['name'],'c':x['group'],'i':IC[x['group']],'extra':(['food'] if x['group']=='night' else []),'profile':route(l,x),'mapurl':x['maps'],'url':x.get('website','')}
  for k in L:
   z=L.index(k);d[k]=x['types'][z]+' · '+x['address'].replace(', Morocco','');d['d'+k]=info(x,z)
  data.append(d)
 s=re.sub(r'const data=.*?;\nconst cats=',lambda m:'const data='+json.dumps(data,ensure_ascii=False).replace('</','<\\/')+';\nconst cats=',s,flags=re.S)
 cats={'all':[U[i][4] for i in range(4)],**GROUPS}
 s=re.sub(r'const cats=.*?;\nconst coords=',lambda m:'const cats='+json.dumps(cats,ensure_ascii=False)+';\nconst coords=',s,flags=re.S)
 s=re.sub(r'const coords=.*?;',lambda m:'const coords='+json.dumps([x['coord'] for x in D])+';',s,count=1)
 s=s.replace("'<article class=\"spot\"><div class=\"spot-icon\" aria-hidden=\"true\">'+d.i+'</div><div><h3>'+esc(d['n'+lang]||d.n)+'</h3><p>'+esc(d[lang])+'</p></div><button data-spot=\"'+data.indexOf(d)+'\">'+t('Détails','Details')+'</button></article>'", "'<article class=\"spot\"><div class=\"spot-icon\" aria-hidden=\"true\">'+d.i+'</div><div><h3><a href=\"'+d.profile+'\">'+esc(d.n)+'</a></h3><p>'+esc(d[lang])+'</p></div><a class=\"spot-link\" href=\"'+d.profile+'\">'+t('Détails','Details')+'</a></article>'")
 # marker click routes to individual profile without duplicating modal.
 s=s.replace("marker.on('click',()=>spot(i));","marker.on('click',()=>{window.location.href=d.profile});")
 cards=''.join(f'<article class="spot"><div class="spot-icon" aria-hidden="true">{d["i"]}</div><div><h3><a href="{d["profile"]}">{e(d["n"])}</a></h3><p>{e(d[l])}</p></div><a class="spot-link" href="{d["profile"]}">{u[6]}</a></article>' for d in data)
 s=re.sub(r'(<div id="spots" aria-live="polite">).*?(</div></div><div class="map-wrap">)',lambda m:m[1]+cards+m[2],s,flags=re.S)
 s=s.replace('<div class="filters" id="filters">',f'<div class="catalog-home-link"><a class="primary" href="{route(l)}">{u[0]} · {len(D)}</a><p>{u[27]}</p></div><div class="filters" id="filters">')
 s=s.replace('<link rel="stylesheet" href="/assets/editorial.css">','<link rel="stylesheet" href="/assets/editorial.css"><link rel="stylesheet" href="/assets/catalog.css">')
 s=s.replace('</nav><div class="tools">',f'<a href="{route(l)}">{u[24]}</a></nav><div class="tools">',1)
 s=s.replace('<nav id="menu">',f'<nav id="menu"><a href="{route(l)}">{u[0]}</a>',1)
 # Homepage static schema reflects actual crawlable business profiles, not third-party site links.
 def repl(m):
  ld=json.loads(m[1]); page=next(x for x in ld['@graph'] if x['@type']=='WebPage')
  page['mainEntity']={'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i+1,'name':d['name'],'url':HOST+route(l,d)} for i,d in enumerate(D)]}
  return '<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>'
 s=re.sub(r'<script type="application/ld\+json">(.*?)</script>',repl,s,count=1,flags=re.S)
 write(H[l],s)
 for i,ss in enumerate(SECTIONS):
  p=OUT/(H[l]+ss[j]+'/index.html').lstrip('/')
  page=p.read_text()
  groups=[{'walk','hotel','culture'},{'food','night'},{'night'},{'culture'},{'shop'},{'property'},{'services','health','wellness'}][i]
  items=[d for d in D if d['group'] in groups]
  def ldcat(m):
   ld=json.loads(m[1]);pg=next(x for x in ld['@graph'] if x['@type']=='CollectionPage')
   pg['mainEntity']={'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':idx+1,'name':d['name'],'url':HOST+route(l,d)} for idx,d in enumerate(items)]}
   return '<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>'
  page=re.sub(r'<script type="application/ld\+json">(.*?)</script>',ldcat,page,count=1,flags=re.S)
  page=re.sub(r'<div class="place-grid">.*?</div></section>',lambda m:'<div class="catalog-grid">'+''.join(card(d,l,j) for d in items)+'</div></section>',page,flags=re.S)
  page=page.replace('<link rel="stylesheet" href="/assets/editorial.css">','<link rel="stylesheet" href="/assets/editorial.css"><link rel="stylesheet" href="/assets/catalog.css">')
  page=page.replace('</nav><div class="tools">',f'<a href="{route(l)}">{u[24]}</a></nav><div class="tools">',1).replace('<nav id="menu">',f'<nav id="menu"><a href="{route(l)}">{u[0]}</a>',1)
  p.write_text(page)
print(len(D),'profiles x',len(L),'languages;',sum(1 for d in D if d['coord']),'mapped;',sum(1 for d in D if d.get("website")),'primary website references')

