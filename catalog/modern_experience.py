"""Commercial landing page for private modern Marrakech experience planning.
Real, recent, licensed photography; direct enquiry uses the existing private site-contact service.
No fixed packages, payments, booking guarantees, or claims of supplier partnerships.
"""
import html,json,re
from urllib.parse import quote
LANG=['fr','en','ar','es']
HOME=['/','/en/','/ar/','/es/']
ROUTES=['/experiences-marrakech/','/en/marrakech-experiences/','/ar/tajarib-marrakech/','/es/experiencias-marrakech/']
EXPLORE=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
PRIVACY=['/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/']
ART='/assets/marrakech-private-majorelle.webp'
MAIL='commercial@guelizmarrakech.com'
# Original visual symbols: drawn in the page's own high-contrast color language.
# Not reused from the homepage. No supposed photographs, maps or logos.
SYMBOLS=[
 '<path d="M8 52V17l24-12 24 12v35H8z" fill="currentColor"/><path d="M16 20h32v4H16zm2 10h10v22H18zm18 0h10v22H36z" fill="#f2bd43"/><path d="M4 54h56v4H4z" fill="currentColor"/>',
 '<path d="M8 18h38v20a19 19 0 0 1-38 0zM46 22h7a8 8 0 0 1 0 16h-9" fill="none" stroke="currentColor" stroke-width="6"/><path d="M5 52h53v6H5z" fill="currentColor"/><path d="M21 5v8m13-8v8" stroke="#d48d21" stroke-width="3" stroke-linecap="square"/>',
 '<path d="M32 5l24 14-7 12-8-4v30H23V27l-8 4-7-12z" fill="currentColor"/><path d="M23 10l9 10 9-10" fill="none" stroke="#f2bd43" stroke-width="4"/>',
 '<circle cx="30" cy="30" r="23" fill="currentColor"/><path d="M46 7a24 24 0 0 0 13 40A24 24 0 0 1 46 7z" fill="#f2bd43"/><path d="M17 25l2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="#fff"/>',
 '<path d="M32 57C11 55 5 43 5 23c18 0 27 9 27 26 0-17 9-26 27-26 0 20-6 32-27 34zM32 37C20 24 23 10 32 2c9 8 12 22 0 35z" fill="currentColor"/><path d="M32 57V24" stroke="#f2bd43" stroke-width="3"/>',
 '<path d="M31 2l6 23 23 6-23 6-6 23-6-23-23-6 23-6z" fill="currentColor"/><circle cx="47" cy="16" r="5" fill="#f2bd43"/><circle cx="17" cy="48" r="4" fill="#f2bd43"/>'
]
def e(x):return html.escape(str(x),quote=True)
def icon(i):return '<svg class="px-interest-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false">'+SYMBOLS[i]+'</svg>'
def choices(items):return ''.join(f'<option value="{e(x)}">{e(x)}</option>' for x in items)
def build(root,origin,read,write,meta,lg,setgraph,crumbs,navcrumb,indexed,lastmod):
 c=json.loads((root/'catalog/modern_experience_copy.json').read_text()); provenance=json.loads((root/'catalog/modern_experience_assets.json').read_text())['hero']
 assert (root/'public'/ART.lstrip('/')).is_file() and provenance['path']==ART
 for i,l in enumerate(LANG):
  d=c[l];u=ROUTES[i];t=lambda k:e(d[k]);
  services=''.join(f'<div class="px-service"><span class="px-service-n" aria-hidden="true">0{k+1}</span><div><h3>{e(row[0])}</h3><p>{e(row[1])}</p></div></div>' for k,row in enumerate(d['services']))
  interests=''.join(f'<label class="px-interest"><input type="checkbox" name="interest" value="{e(row[0])}">{icon(k)}<span class="px-interest-content"><strong>{e(row[0])}</strong><small>{e(row[1])}</small></span><span class="px-selectmark" aria-hidden="true"></span></label>' for k,row in enumerate(d['interests']))
  examples=''.join(f'<article class="px-moment"><span class="px-moment-dot" aria-hidden="true"></span><p class="px-moment-time">{e(row[0])}</p><h3>{e(row[1])}</h3><p>{e(row[2])}</p></article>' for row in d['day'])
  faq=''.join(f'<details class="px-faq-line"><summary>{e(q)}<span aria-hidden="true">+</span></summary><p>{e(a)}</p></details>' for q,a in d['faq'])
  pay=e(json.dumps({k:d[k] for k in ('headingmail','name','email','selected','date','guests','duration','language','pickup','notes','send','sending','success','successbody','error','duplicate')},ensure_ascii=False,separators=(',',':')))
  contact=f'/site-contact?lang={l}&amp;topic=business';mail='mailto:'+MAIL+'?subject='+quote(d['headingmail'])
  body=f'''<main class="px-main" id="main">
  <div class="px-hero"><div class="px-hero-copy"><div class="px-hero-inner"><p class="px-kicker"><span aria-hidden="true" class="px-line"></span>{t('eyebrow')}</p><h1>{t('h1')}</h1><p class="px-hero-lead">{t('lead')}</p><p class="px-intro">{t('intro')}</p><a class="px-cta px-cta-gold" href="#experience-request">{t('cta')} <span aria-hidden="true">↗</span></a><p class="px-hero-bottom">{t('promise')}</p></div></div><figure class="px-hero-photo"><img src="{ART}" width="1350" height="2025" alt="{t('alt')}" fetchpriority="high" decoding="async"><figcaption><span class="px-photo-dot" aria-hidden="true"></span>{t('photo')}</figcaption></figure></div>
  <section class="px-service-band" aria-labelledby="px-service-heading"><div class="px-wide"><h2 id="px-service-heading">{t('servicehead')}</h2><div class="px-services">{services}</div></div></section>
  <section class="px-context" aria-labelledby="px-context-heading"><div class="px-wide px-context-grid"><div class="px-context-title"><p class="px-kicker"><span class="px-line" aria-hidden="true"></span>{t('eyebrow')}</p><h2 id="px-context-heading">{t('different')}</h2></div><p>{t('differentbody')}</p></div></section>
  <section id="experience-request" class="px-book" aria-labelledby="px-requesthead"><div class="px-wide px-book-grid"><aside class="px-book-copy"><p class="px-kicker"><span class="px-line" aria-hidden="true"></span>{t('label')}</p><h2 id="px-requesthead">{t('requesthead')}</h2><p>{t('requesttext')}</p><div class="px-book-quote">{t('requestsub')}</div><p class="px-book-note">{t('notice')}</p><p class="px-email">{t('fallback')} <a dir="ltr" href="{e(mail)}">{MAIL}</a></p></aside><div class="px-book-form" data-px-copy="{pay}" data-px-lang="{l}"><form id="px-form" novalidate><fieldset class="px-interests"><legend>{t('interesthead')}</legend><p>{t('interestlead')}</p><div class="px-interest-grid">{interests}</div></fieldset><div class="px-fields"><label>{t('name')}<input id="px-name" name="name" type="text" autocomplete="name" required maxlength="100"></label><label>{t('email')}<input id="px-email" name="email" type="email" autocomplete="email" required maxlength="254"></label><label>{t('date')}<input id="px-date" name="date" type="date"></label><label>{t('guests')}<input id="px-guests" name="guests" type="number" min="1" max="100" value="2" required inputmode="numeric"></label><label>{t('duration')}<select id="px-duration" name="duration">{choices(d['durations'])}</select></label><label>{t('language')}<select id="px-language" name="language">{choices(d['languages'])}</select></label><label class="px-span">{t('pickup')}<select id="px-pickup" name="pickup">{choices(d['pickupopts'])}</select></label></div><label class="px-notes">{t('details')}<textarea id="px-notes" name="notes" rows="3" maxlength="1200" placeholder="{t('placeholder')}"></textarea></label><label class="px-honeypot" aria-hidden="true">Leave blank<input id="px-fax" name="fax" tabindex="-1" autocomplete="off"></label><button class="px-cta px-cta-blue" id="px-submit" type="submit" disabled>{t('send')} <span aria-hidden="true">↗</span></button><p class="px-privacy"><a href="{PRIVACY[i]}">{t('privacy')}</a> · <a href="{contact}">{t('secure')}</a></p><div id="px-status" role="status" aria-live="polite" tabindex="-1" hidden></div></form><section id="px-success" class="px-success" hidden tabindex="-1"><span aria-hidden="true">✓</span><h3>{t('success')}</h3><p>{t('successbody')}</p></section><noscript><style>#px-form{{display:none}}</style><p>{t('fallback')} <a href="{e(mail)}" dir="ltr">{MAIL}</a> · <a href="{contact}">{t('secure')}</a></p></noscript></div></div></section>
  <section class="px-example" aria-labelledby="px-examplehead"><div class="px-wide"><div class="px-example-head"><h2 id="px-examplehead">{t('dayhead')}</h2><p>{t('daynote')}</p></div><div class="px-timeline">{examples}</div><div class="px-example-action"><a class="px-cta px-cta-gold" href="#experience-request">{t('cta')} <span aria-hidden="true">↗</span></a></div></div></section>
  <section class="px-faq px-wide"><h2>{t('faqhead')}</h2><div>{faq}</div></section>
  <section class="px-close"><div class="px-wide px-close-inner"><div><h2>{t('closing')}</h2><p>{t('closingtext')}</p></div><a class="px-cta px-cta-blue" href="#experience-request">{t('cta')} <span aria-hidden="true">↗</span></a></div></section></main>'''
  shell=lg(meta(read(EXPLORE[i]),d['title'],d['meta'],u,ROUTES),i,ROUTES)
  shell=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',shell)
  shell=re.sub(r'<link rel="stylesheet" href="/assets/(?:leaflet|category-hubs)\.css[^"]*">','',shell)
  shell=re.sub(r'<body\b[^>]*>','<body class="private-experience-commercial">',shell,count=1)
  shell,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,shell,count=1,flags=re.S);assert n==1
  shell=re.sub(r'<meta\b[^>]*(?:property|name)="(?:og:image|og:image:alt|twitter:image|twitter:title|twitter:description|twitter:card)"[^>]*>','',shell)
  shell=shell.replace('</head>',f'<meta property="og:image" content="{origin+ART}"><meta property="og:image:alt" content="{t("alt")}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t("title")}"><meta name="twitter:description" content="{t("meta")}"><meta name="twitter:image" content="{origin+ART}"><link rel="stylesheet" href="/assets/modern-experience.css?v=2"></head>',1)
  shell=shell.replace('</body>','<script defer src="/assets/modern-experience.js?v=2"></script></body>',1)
  bc=crumbs(i,u,d['label']); org={'@type':'Organization','@id':origin+'/#publisher','name':'Guéliz Marrakech','url':origin+'/'}
  service={'@type':'Service','@id':origin+u+'#planning','name':d['label'],'serviceType':d['label'],'description':d['meta'],'provider':{'@id':org['@id']},'areaServed':{'@type':'City','name':'Marrakech','containedInPlace':{'@type':'Country','name':'Morocco'}},'availableChannel':{'@type':'ServiceChannel','serviceUrl':origin+u+'#experience-request'}}
  page={'@type':['WebPage','FAQPage'],'@id':origin+u+'#webpage','url':origin+u,'name':d['title'],'description':d['meta'],'inLanguage':l,'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']},'about':{'@id':service['@id']},'primaryImageOfPage':{'@type':'ImageObject','url':origin+ART,'caption':d['alt'],'creditText':provenance['photographer'],'license':provenance['license'],'acquireLicensePage':provenance['source'],'width':1350,'height':2025},'datePublished':'2026-12-31','dateModified':'2026-12-31','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in d['faq']]}
  shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANG},org,service,page,bc]})
  def localize_footer(m):
   x=m[0]
   for h,p in zip(HOME,ROUTES):x=x.replace('href="'+h+'"','href="'+p+'"')
   return x
  shell=re.sub(r'<div class="institutional-bottom">.*?</nav>',localize_footer,shell,count=1,flags=re.S)
  write(u,shell);indexed.append(u);lastmod[u]='2026-12-31'
  # Compact navigation feature only on the four home and explore pages; leave all
  # other established page designs and service categories untouched.
  teaser=f'<section class="px-teaser" aria-labelledby="px-teaser-title"><div class="px-teaser-stamp" aria-hidden="true"><svg viewBox="0 0 64 64"><path d="M8 38l24-30 24 30H42v18H22V38z" fill="currentColor"/><path d="M32 22v19m-9-9h18" stroke="#f2bd43" stroke-width="4"/></svg></div><div><h2 id="px-teaser-title">{t("teaser")}</h2><p>{t("teasertext")}</p></div><a href="{u}">{t("more")} <span aria-hidden="true">↗</span></a></section>'
  for p,marker in ((HOME[i],'<section class="gx-explorer"'),(EXPLORE[i],'<div class="discovery-layout">')):
   h=read(p);assert marker in h,(p,marker)
   h=h.replace(marker,teaser+marker,1).replace('</head>','<link rel="stylesheet" href="/assets/modern-experience.css?v=2"></head>',1);write(p,h)
 for p in indexed:
  i=next((k for k in (1,2,3) if p.startswith(HOME[k])),0)
  s=read(p);marker='<div class="institutional-about">'
  if marker in s:
   s=s.replace(marker,marker+f'<a href="{ROUTES[i]}"'+(' aria-current="page"' if p==ROUTES[i] else '')+'>'+e(c[LANG[i]]['label'])+'</a>',1);write(p,s)
 indexed.sort()
 print('Four commercial modern Marrakech pages and secure enquiry links generated.')
