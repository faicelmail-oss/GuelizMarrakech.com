"""Four-language editorial landing page and private enquiry builder.
No reservation, checkout, or new backend. Authorized arrangements remain conditional.
"""
import html,json,re
from urllib.parse import quote
LANG=['fr','en','ar','es']
HOME=['/','/en/','/ar/','/es/']
ROUTES=['/experiences-marrakech/','/en/marrakech-experiences/','/ar/tajarib-marrakech/','/es/experiencias-marrakech/']
EXPLORE=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
PRIVACY=['/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/']
DEST=[
 ['/decouvrir/jardin-majorelle/','/art-culture/','/restaurants/','/shopping/m-avenue-marrakech/','/sortir/'],
 ['/en/explore/jardin-majorelle/','/en/art-and-culture/','/en/restaurants/','/en/shopping/m-avenue-marrakech/','/en/nightlife/'],
 ['/ar/iktashif/jardin-majorelle/','/ar/fann-wa-thaqafa/','/ar/mataem/','/ar/tasawwoq/m-avenue-marrakech/','/ar/sahar/'],
 ['/es/descubrir/jardin-majorelle/','/es/arte-y-cultura/','/es/restaurantes/','/es/compras/m-avenue-marrakech/','/es/ocio-nocturno/']]
ART='/assets/gueliz-landmark-sketches.webp'
# Original two-tone pictograms, not stock photographs or false venue images.
ICONS=[
 '<path fill="#264a3c" d="M8 37h48v17H8zM14 24h36v10H14zM18 10h28v10H18z"/><path fill="#f34b32" d="M22 10 32 2l10 8v10H22z"/><path fill="#efd052" d="M23 39h6v15h-6zm12 0h6v15h-6z"/><path fill="#f1d45b" d="M4 20h8v34H4zm48 0h8v34h-8z"/>',
 '<circle cx="33" cy="30" r="24" fill="#efce68"/><circle cx="33" cy="30" r="17" fill="#f34b32"/><circle cx="33" cy="30" r="10" fill="#fff"/><path fill="#264a3c" d="M7 5h4v15h4V5h4v15h4V5h4v20a8 8 0 0 1-8 8v26h-6V33a8 8 0 0 1-6-8zm48 0c-8 7-11 20-9 30h7v24h6V5z"/>',
 '<path fill="#264a3c" d="m32 3 19 10-7 12-6-3v37H13V22l-5 3-7-12L20 3l6 8h6l6-8z"/><path fill="#f34b32" d="M44 21 62 35 46 58l-16-14z"/><circle cx="46" cy="39" r="4" fill="#efd052"/><path fill="#efd052" d="M18 5 26 15 34 5l-3 15H21z"/>',
 '<circle cx="35" cy="30" r="26" fill="#264a3c"/><path fill="#efd052" d="m34 9 2 11 11 2-11 3-2 11-3-11-11-3 11-2z"/><path fill="#f34b32" d="M7 38h9V18h6v38H7zM39 37h13v6H39zM48 43h4v13h-4z"/><circle cx="47" cy="10" r="4" fill="#f34b32"/>',
 '<circle cx="32" cy="24" r="15" fill="#efd052"/><path fill="#264a3c" d="M32 58C15 56 4 44 4 31c16 0 23 10 28 20 5-10 12-20 28-20 0 13-11 25-28 27z"/><path fill="#f34b32" d="M32 48C21 37 19 25 32 12c13 13 11 25 0 36z"/>'
]
def e(s):return html.escape(str(s),quote=True)
def icon(i):return '<svg viewBox="0 0 64 64" class="mx-icon" aria-hidden="true" focusable="false">'+ICONS[i]+'</svg>'
def choices(items):return ''.join(f'<option value="{e(x)}">{e(x)}</option>' for x in items)
def build(root,origin,read,write,meta,lg,setgraph,crumbs,navcrumb,indexed,lastmod):
 c=json.loads((root/'catalog/modern_experience_copy.json').read_text())
 for i,l in enumerate(LANG):
  d=c[l];u=ROUTES[i];t=lambda k:e(d[k]);
  themes=''.join(f'<article class="mx-theme">{icon(k)}<div><h3>{e(row[0])}</h3><p>{e(row[1])}</p><small>{e(row[2])}</small></div></article>' for k,row in enumerate(d['themes']))
  days=''.join(f'<article class="mx-day"><span class="mx-numeral">0{k+1}</span><h3>{e(row[0])}</h3><ol>'+''.join(f'<li><span>{e(row[n])}</span><strong>{e(row[n+1])}</strong></li>' for n in (1,3,5))+'</ol></article>' for k,row in enumerate(d['days']))
  coord=''.join(f'<div class="mx-step"><span>0{k+1}</span><div><h3>{e(row[0])}</h3><p>{e(row[1])}</p></div></div>' for k,row in enumerate(d['coord']))
  links=''.join(f'<a href="{p}">{e(n)} <span aria-hidden="true">↗</span></a>' for p,n in zip(DEST[i],d['links']))
  tags=''.join(f'<label class="mx-chip"><input type="checkbox" value="{e(x)}"><span>{e(x)}</span></label>' for x in d['choices'])
  payload=e(json.dumps({k:d[k] for k in ('subject','interests','date','party','duration','language','details','ready','copied','nointerests')},ensure_ascii=False,separators=(',',':')))
  mail='mailto:commercial@guelizmarrakech.com?subject='+quote(d['subject'])
  body=f'''<main id="main" class="mx-main">
  <div class="mx-wrap">{navcrumb(i,u,d['label'])}<div class="mx-hero"><div class="mx-intro"><p class="mx-kicker"><span aria-hidden="true">✳</span>{t('eyebrow')}</p><h1>{e(d['headline'][0])}<span>{e(d['headline'][1])}</span></h1><p class="mx-sub">{t('subtitle')}</p><p class="mx-intro-text">{t('intro')}</p><div class="mx-actions"><a class="mx-primary" href="#experience-request">{t('cta')} <span aria-hidden="true">↘</span></a><a class="mx-secondary" href="#possibilities">{t('explore')}</a></div></div><div class="mx-art"><picture><source media="(max-width:560px)" srcset="/assets/gueliz-landmark-sketches-small.webp"><img src="{ART}" width="1400" height="1050" fetchpriority="high" alt="{t('alt')}"></picture><div class="mx-art-accent" aria-hidden="true"></div></div></div>
  <div class="mx-strap">{''.join('<span><b aria-hidden="true">✳</b>'+e(x)+'</span>' for x in d['strap'])}</div></div>
  <section class="mx-wrap mx-possibilities" id="possibilities"><div class="mx-section-head"><h2>{t('section1')}</h2><p>{t('section1lead')}</p></div><div class="mx-themes">{themes}</div><nav class="mx-local-links" aria-label="{t('explore')}">{links}</nav></section>
  <section class="mx-dayband"><div class="mx-wrap"><div class="mx-section-head"><h2>{t('daytitle')}</h2><p>{t('daylead')}</p></div><div class="mx-days">{days}</div></div></section>
  <section class="mx-wrap mx-planning"><div><p class="mx-kicker"><span aria-hidden="true">✳</span>{t('label')}</p><h2>{t('coordtitle')}</h2><p>{t('coordlead')}</p><a class="mx-secondary" href="#experience-request">{t('cta')} <span aria-hidden="true">↘</span></a></div><div class="mx-steps">{coord}</div></section>
  <section class="mx-request" id="experience-request"><div class="mx-wrap mx-request-grid"><div class="mx-request-intro"><p class="mx-kicker"><span aria-hidden="true">✳</span>{t('label')}</p><h2>{t('formtitle')}</h2><p>{t('formlead')}</p><p class="mx-request-note">{t('notice')}</p><p>{t('fallback')} <a href="{e(mail)}" dir="ltr">commercial@guelizmarrakech.com</a></p><a class="mx-privacy" href="{PRIVACY[i]}">{t('privacy')}</a></div>
  <div class="mx-form" data-mx-copy="{payload}"><form id="mx-interest-form" novalidate><fieldset class="mx-fieldset"><legend>{t('interests')}</legend><div class="mx-chips">{tags}</div></fieldset><div class="mx-fields"><label>{t('date')}<input id="mx-date" type="date"></label><label>{t('party')}<input id="mx-party" type="number" min="1" max="100" value="2" required inputmode="numeric"></label><label>{t('duration')}<select id="mx-duration">{choices(d['durations'])}</select></label><label>{t('language')}<select id="mx-language">{choices(d['languages'])}</select></label></div><label class="mx-textarea">{t('details')}<textarea id="mx-details" rows="4" maxlength="850" placeholder="{t('placeholder')}"></textarea></label><button class="mx-primary" type="submit">{t('prepare')} <span aria-hidden="true">↘</span></button></form><div id="mx-summary" class="mx-summary" hidden><label for="mx-message">{t('summary')}</label><p>{t('ready')}</p><textarea id="mx-message" rows="8" readonly></textarea><div class="mx-send-actions"><a class="mx-primary" id="mx-mail" href="{e(mail)}">{t('mail')}</a><button type="button" class="mx-secondary" id="mx-copy">{t('copy')}</button><a class="mx-secondary" href="/site-contact?lang={l}&amp;topic=business" target="_blank" rel="noopener">{t('contact')}</a></div><p id="mx-copy-status" role="status" aria-live="polite"></p></div><noscript><style>#mx-interest-form{{display:none}}</style><p>{t('fallback')} <a href="{e(mail)}" dir="ltr">commercial@guelizmarrakech.com</a> · <a href="/site-contact?lang={l}&amp;topic=business">{t('contact')}</a></p></noscript></div></div></section>
  <section class="mx-wrap mx-closing"><span aria-hidden="true">✳</span><div><h2>{t('closing')}</h2><p>{t('closingtext')}</p></div><a class="mx-primary" href="#experience-request">{t('cta')}</a></section></main>'''
  shell=lg(meta(read(EXPLORE[i]),d['title'],d['meta'],u,ROUTES),i,ROUTES)
  shell=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',shell)
  shell=re.sub(r'<link rel="stylesheet" href="/assets/(?:leaflet|category-hubs)\.css[^"]*">','',shell)
  shell=re.sub(r'<body\b[^>]*>','<body class="modern-experience">',shell,count=1)
  shell,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,shell,count=1,flags=re.S);assert n==1
  shell=re.sub(r'<meta\b[^>]*(?:property|name)="(?:og:image|twitter:image|twitter:title|twitter:description|twitter:card)"[^>]*>','',shell)
  shell=shell.replace('</head>',f'<meta property="og:image" content="{origin+ART}"><meta property="og:image:alt" content="{t("alt")}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t("title")}"><meta name="twitter:description" content="{t("meta")}"><meta name="twitter:image" content="{origin+ART}"><link rel="stylesheet" href="/assets/modern-experience.css?v=1"></head>',1)
  shell=shell.replace('</body>','<script defer src="/assets/modern-experience.js?v=1"></script></body>',1)
  bc=crumbs(i,u,d['label'])
  page={'@type':'WebPage','@id':origin+u+'#webpage','url':origin+u,'name':d['title'],'description':d['meta'],'inLanguage':l,'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']},'about':{'@type':'City','name':'Marrakech','containedInPlace':{'@type':'Country','name':'Morocco'}},'primaryImageOfPage':{'@type':'ImageObject','url':origin+ART,'caption':d['alt']},'datePublished':'2026-12-31','dateModified':'2026-12-31','relatedLink':[origin+p for p in DEST[i]]}
  shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANG},page,bc]})
  def localize_footer(m):
   x=m[0]
   for h,p in zip(HOME,ROUTES):x=x.replace('href="'+h+'"','href="'+p+'"')
   return x
  shell=re.sub(r'<div class="institutional-bottom">.*?</nav>',localize_footer,shell, count=1,flags=re.S)
  write(u,shell);indexed.append(u);lastmod[u]='2026-12-31'
  teaser=f'<section class="mx-teaser" aria-labelledby="mx-teaser-title"><div class="mx-teaser-mark" aria-hidden="true">✳</div><div><span>{t("label")}</span><h2 id="mx-teaser-title">{t("teaser")}</h2><p>{t("teasertext")}</p></div><a href="{u}">{t("more")} <span aria-hidden="true">↗</span></a></section>'
  for p,marker in ((HOME[i],'<section class="gx-explorer"'),(EXPLORE[i],'<div class="discovery-layout">')):
   h=read(p);assert marker in h,(p,marker)
   h=h.replace(marker,teaser+marker,1).replace('</head>','<link rel="stylesheet" href="/assets/modern-experience.css?v=1"></head>',1);write(p,h)
 # Link from the existing footer (without expanding the already dense main nav).
 for p in indexed:
  i=next((k for k in (1,2,3) if p.startswith(HOME[k])),0)
  s=read(p);marker='<div class="institutional-about">'
  if marker in s:
   s=s.replace(marker,marker+f'<a href="{ROUTES[i]}"'+(' aria-current="page"' if p==ROUTES[i] else '')+'>'+e(c[LANG[i]]['label'])+'</a>',1);write(p,s)
 indexed.sort()
 print('Four modern Marrakech experience pages and localized discovery links generated.')
