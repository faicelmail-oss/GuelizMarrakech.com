"""Generate the four locale About pages from editorial content and existing website shell."""
from pathlib import Path
import json,re,html,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'public'; ORIGIN='https://gueliz-marrakech.onrender.com'
data=json.loads((ROOT/'catalog/about-content.json').read_text())
langs=data['languages'];paths=data['paths'];homes=['/','/en/','/ar/','/es/']
explores=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
links={
'street':['/rues/avenue-mohammed-v/','/en/streets/avenue-mohammed-v/','/ar/chawari/mohammed-v/','/es/calles/avenida-mohammed-v/'],
'liberte':['/rues/rue-de-la-liberte/','/en/streets/rue-de-la-liberte/','/ar/chawari/horriya/','/es/calles/calle-de-la-liberte/'],
'yougo':['/rues/rue-de-yougoslavie/','/en/streets/rue-de-yougoslavie/','/ar/chawari/yougoslavie/','/es/calles/calle-de-yougoslavie/'],
'restaurant':['/restaurants/','/en/restaurants/','/ar/mataem/','/es/restaurantes/'],
'cafe':['/cafes/','/en/cafes/','/ar/maqahi/','/es/cafes/'],
'shop':['/shopping/','/en/shopping/','/ar/tasawwoq/','/es/compras/'],
'culture':['/art-culture/','/en/art-and-culture/','/ar/fann-wa-thaqafa/','/es/arte-y-cultura/'],
'night':['/sortir/','/en/nightlife/','/ar/sahar/','/es/ocio-nocturno/'],
'news':['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/'],
'hotel':['/hotels/','/en/hotels/','/ar/fanadiq/','/es/hoteles/'],
'property':['/immobilier/','/en/property/','/ar/aqarat/','/es/inmobiliaria/'],
'health':['/sante/','/en/health/','/ar/sihha/','/es/salud/'],
'wellness':['/sport-bien-etre/','/en/fitness-wellness/','/ar/riyada-wa-rafah/','/es/deporte-bienestar/'],
'cowork':['/espaces-coworking/','/en/coworking-spaces/','/ar/fadaat-al-amal/','/es/espacios-coworking/'],
'business':['/entreprises/','/en/business/','/ar/aamal/','/es/negocios/'],
'explore':explores,
'directory':['/adresses/','/en/places/','/ar/dalil/','/es/lugares/'],
'map':[x+'#adresses' for x in homes],
}
historical=[
('https://www.carlosperezmarin.com/malhounoasis-contexte-historique',['Le plan de lotissement de 1913','The 1913 subdivision plan','مخطط تقسيم الأراضي لسنة 1913','El plano de parcelación de 1913']),
('https://www.rahmouni.ma/fondation/',['Patrimoine architectural de Guéliz','Guéliz architectural heritage','التراث المعماري لكيليز','Patrimonio arquitectónico de Guéliz']),
('https://mice.visitmarrakech.com/fr/prestataires/carre-eden',['L’ancien marché central et Carré Eden','The former central market and Carré Eden','السوق المركزي القديم وكاري إيدن','El antiguo mercado central y Carré Eden'])
]
e=lambda x:html.escape(x,quote=True)
def file(p):return OUT/p.strip('/')/'index.html'
def nav(j,entries):return '<nav class="about-links" aria-label="'+e(['À découvrir','Explore these places','اكتشف هذه الأماكن','Descubre estos lugares'][j])+'">'+''.join(f'<a href="{links[k][j]}">{e(v[j])}</a>' for k,*v in entries)+'</nav>'
def photo(j,kind):
 if kind=='street':
  path='/assets/street.webp';author='Mustaphabelkasse';source='https://commons.wikimedia.org/wiki/File:Street_in_Marrakech.jpg';license='3.0';date='2015'
  captions=['Une rue de Guéliz, 2015.','A street in Guéliz, 2015.','شارع في كيليز، 2015.','Una calle de Guéliz, 2015.'];w,h=1280,720
 else:
  path='/assets/avenue.webp';author='mwanasimba';source='https://commons.wikimedia.org/wiki/File:Gueliz_Marrakech_(2844899921).jpg';license='2.0';date='2006'
  captions=['Guéliz en 2006, photographie d’archives.','Guéliz in 2006, archive photograph.','كيليز سنة 2006، صورة أرشيفية.','Guéliz en 2006, fotografía de archivo.'];w,h=1600,1200
 webcopy=['image adaptée au web','web-formatted image','نسخة مهيأة للويب','imagen adaptada a la web'][j]
 return f'<figure class="about-photo about-photo-{kind}"><img src="{path}" alt="{e(captions[j])}" width="{w}" height="{h}" '+('fetchpriority="high"' if kind=='street' else 'loading="lazy"')+f'><figcaption>{e(captions[j])} <span><a href="{source}" rel="noopener">{author}</a> · <a href="https://creativecommons.org/licenses/by-sa/{license}/">CC BY-SA {license}</a> · {webcopy}</span></figcaption></figure>'
for j in range(4):
 s=file(explores[j]).read_text(); p=paths[j]; canonical=ORIGIN+p; title=data['pageTitle'][j];desc=data['meta'][j]
 s=re.sub(r'<title>.*?</title>',lambda m:f'<title>{e(title)}</title>',s,count=1,flags=re.S)
 for name,val in [('description',desc),('og:title',title),('og:description',desc),('og:url',canonical),('twitter:title',title),('twitter:description',desc)]:
  s=re.sub(r'(<meta (?:name|property)="'+re.escape(name)+r'" content=")[^"]*(">)',lambda m:m[1]+e(val)+m[2],s)
 s=re.sub(r'(<link rel="canonical" href=")[^"]*(">)',lambda m:m[1]+canonical+m[2],s)
 s=re.sub(r'(<link rel="alternate" hreflang=")([^"]+)(" href=")[^"]*(">)',lambda m:m[1]+m[2]+m[3]+ORIGIN+paths[langs.index(m[2]) if m[2] in langs else 0]+m[4],s)
 def langnav(m):
  t=m[0]
  for k,x in enumerate(explores):t=t.replace('href="'+x+'"','href="'+paths[k]+'"')
  return t
 s=re.sub(r'<nav class="lang-options"[^>]*>.*?</nav>',langnav,s,flags=re.S)
 s=s.replace('</head>','<link rel="stylesheet" href="/assets/about.css"></head>')
 breadcrumb={'@type':'BreadcrumbList','@id':canonical+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':1,'name':['Accueil','Home','الرئيسية','Inicio'][j],'item':ORIGIN+homes[j]},{'@type':'ListItem','position':2,'name':data['labels'][j],'item':canonical}]}
 publisher={'@type':'Organization','@id':ORIGIN+'/#publisher','name':'Guéliz Marrakech','url':ORIGIN+'/', 'description':['Initiative indépendante dédiée à Guéliz, à ses commerces, entreprises, habitants et visiteurs.','Independent initiative dedicated to Guéliz, its businesses, residents and visitors.','مبادرة مستقلة مخصصة لحي كيليز وتجارِه ومقاولاته وسكانه وزواره.','Iniciativa independiente dedicada a Guéliz, sus comercios, empresas, habitantes y visitantes.'][j],'knowsLanguage':langs}
 place={'@type':'Place','@id':ORIGIN+'/#gueliz','name':['Guéliz, Marrakech','Guéliz, Marrakech','كيليز، مراكش','Guéliz, Marrakech'][j],'alternateName':['Gueliz','Guéliz','كيليز','كليز'],'containedInPlace':{'@type':'City','name':'Marrakech','containedInPlace':{'@type':'Country','name':'Morocco'}}}
 img={'@type':'ImageObject','url':ORIGIN+'/assets/street.webp','creditText':'Mustaphabelkasse / Wikimedia Commons','license':'https://creativecommons.org/licenses/by-sa/3.0/','caption':['Une rue de Guéliz, 2015.','A street in Guéliz, 2015.','شارع في كيليز، 2015.','Una calle de Guéliz, 2015.'][j]}
 graph={'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':ORIGIN+'/#website','url':ORIGIN+'/','name':'Guéliz Marrakech','inLanguage':langs,'publisher':{'@id':ORIGIN+'/#publisher'}},publisher,place,{'@type':'AboutPage','@id':canonical+'#webpage','url':canonical,'name':title,'description':desc,'inLanguage':langs[j],'isPartOf':{'@id':ORIGIN+'/#website'},'mainEntity':{'@id':ORIGIN+'/#publisher'},'about':[{'@id':ORIGIN+'/#publisher'},{'@id':ORIGIN+'/#gueliz'}],'breadcrumb':{'@id':breadcrumb['@id']},'datePublished':'2026-12-24','dateModified':'2026-12-24','primaryImageOfPage':img,'citation':[x[0] for x in historical]},breadcrumb]}
 s=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda m:'<script type="application/ld+json">'+json.dumps(graph,ensure_ascii=False).replace('</','<\\/')+'</script>',s,count=1,flags=re.S)
 body=f'<nav class="crumbs" aria-label="{e(["Fil d’Ariane","Breadcrumb","مسار التنقل","Ruta de navegación"][j])}"><a href="{homes[j]}">{["Accueil","Home","الرئيسية","Inicio"][j]}</a> <span aria-hidden="true">/</span> <span aria-current="page">{e(data["labels"][j])}</span></nav>'
 body+=f'<header class="about-hero"><div class="about-intro"><h1>{e(data["h1"][j])}</h1><p class="about-strap">{e(data["strap"][j])}</p><p class="about-lead">{e(data["lead"][j])}</p></div>{photo(j,"street")}</header>'
 for i in data.get('sectionOrder',[list(range(len(data['sections'])))]*4)[j]:
  sec=data['sections'][i]
  paras=''.join(f'<p>{e(x)}</p>' for x in sec['paragraphs'][j]);refs=''
  if i==0:
   refs='<p class="about-historical">'+e(['Repères historiques :','Historical references:','مراجع تاريخية:','Referencias históricas:'][j])+' '+ ' · '.join(f'<a href="{url}" rel="noopener">{e(names[j])}</a>' for url,names in historical)+ '</p>'
  body+=f'<section class="about-section" aria-labelledby="about-section-{i}"><h2 id="about-section-{i}">{e(sec["title"][j])}</h2><div class="about-prose">{paras}{refs}{nav(j,sec["links"])}</div></section>'
  if i==0:body+=f'<div class="about-archive">{photo(j,"avenue")}</div>'
 s=re.sub(r'<main\b[^>]*>.*?</main>',lambda m:'<main id="main" class="wrap about-page">'+body+'</main>',s,flags=re.S,count=1)
 f=file(p);f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
# Append reciprocal about entries, idempotent.
f=OUT/'sitemap.xml';tree=ET.parse(f);rt=tree.getroot();S='http://www.sitemaps.org/schemas/sitemap/0.9';X='http://www.w3.org/1999/xhtml';ET.register_namespace('',S);ET.register_namespace('xhtml',X)
existing={u.findtext('{'+S+'}loc') for u in rt}
for j,p in enumerate(paths):
 if ORIGIN+p in existing:continue
 u=ET.SubElement(rt,'{'+S+'}url');ET.SubElement(u,'{'+S+'}loc').text=ORIGIN+p;ET.SubElement(u,'{'+S+'}lastmod').text='2026-12-24'
 for k,l in enumerate(langs+['x-default']):ET.SubElement(u,'{'+X+'}link',{'rel':'alternate','hreflang':l,'href':ORIGIN+paths[k if k<4 else 0]})
tree.write(f,encoding='utf-8',xml_declaration=True)
print('Four About pages written, with reciprocal language links and factual schema.')
