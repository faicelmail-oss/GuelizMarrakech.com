"""Private, tailor-made modern Marrakech visits: distinct commercial microsite.
The existing same-origin contact service receives enquiries, not payments or bookings.
"""
import html,json,re
from urllib.parse import quote
LANG=['fr','en','ar','es']
HOME=['/','/en/','/ar/','/es/']
ROUTES=['/experiences-marrakech/','/en/marrakech-experiences/','/ar/tajarib-marrakech/','/es/experiencias-marrakech/']
EXPLORE=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
PRIVACY=['/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/']
ART='/assets/marrakech-private-evening.webp'
MAIL='commercial@guelizmarrakech.com'
def e(x):return html.escape(str(x),quote=True)
def choices(items):return ''.join(f'<option value="{e(x)}">{e(x)}</option>' for x in items)
def flatbutton(text,href='#experience-request',extra=''):
 return f'<a class="mx-button {extra}" href="{href}">{e(text)} <span aria-hidden="true">→</span></a>'
def build(root,origin,read,write,meta,lg,setgraph,crumbs,navcrumb,indexed,lastmod):
 c=json.loads((root/'catalog/modern_experience_copy.json').read_text())
 provenance=json.loads((root/'catalog/modern_experience_assets.json').read_text())['hero']
 assert (root/'public'/ART.lstrip('/')).is_file() and provenance['path']==ART
 for i,l in enumerate(LANG):
  d=c[l];u=ROUTES[i];t=lambda k:e(d[k])
  contact=f'/site-contact?lang={l}&amp;topic=business'
  mail='mailto:'+MAIL+'?subject='+quote(d['headingmail'])
  langs=''.join(f'<a href="{p}" lang="{k}" hreflang="{k}"'+(' aria-current="page"' if k==l else '')+f'>{e(a)}</a>' for k,p,a in zip(LANG,ROUTES,['FR','EN','ع','ES']))
  logo=f'<a class="mx-brand" href="{HOME[i]}" aria-label="{t("home")}">{t("brand")}</a>'
  nav=f'<div class="mx-nav">{logo}<span class="mx-nav-caption">{t("tagline")}</span><div class="mx-nav-actions"><nav aria-label="{t("langlabel")}" class="mx-langs">{langs}</nav><a href="{contact}" class="mx-nav-contact">{t("message")}</a></div></div>'
  interest=''.join(f'<label class="mx-interest"><input type="checkbox" name="interest" value="{e(row[0])}"><span class="mx-check" aria-hidden="true"></span><span>{e(row[0])}<small>{e(row[1])}</small></span></label>' for row in d['interests'])
  steps=''.join(f'<span data-step-label="{k}"><b>0{k+1}</b> {e(label)}</span>' for k,label in enumerate(d['steps']))
  pay=e(json.dumps({k:d[k] for k in ('headingmail','name','email','selected','date','guests','duration','language','pickup','notes','send','sending','success','successbody','error','duplicate','steps')},ensure_ascii=False,separators=(',',':')))
  feature=''.join(f'<article class="mx-feature"><span class="mx-feature-no" aria-hidden="true">0{k+1}</span><div><h3>{e(row[0])}</h3><p>{e(row[1])}</p></div></article>' for k,row in enumerate(d['features']))
  how=''.join(f'<li><h3>{e(row[0])}</h3><p>{e(row[1])}</p></li>' for row in d['how'])
  faq=''.join(f'<details><summary>{e(q)}<span aria-hidden="true">+</span></summary><p>{e(a)}</p></details>' for q,a in d['faq'])
  headline=''.join(f'<span>{e(line)}</span>' for line in d['headline'])
  ticker=''.join(f'<span>{e(s)}</span>' for s in d['ticker'])
  skip={'en':'Skip to content','fr':'Aller au contenu','ar':'انتقل إلى المحتوى','es':'Ir al contenido'}[l]
  body=f'''<body class="mx-experience">
 <a href="#main" class="mx-skip">{skip}</a>
 {nav}
 <main id="main" class="mx-page">
  <section class="mx-hero">
   <div class="mx-hero-meta"><span class="mx-issue"><span class="mx-red-dot"></span>{t("eyebrow")}</span><span class="mx-coords" dir="ltr">31°37′ N &nbsp; / &nbsp; 08°00′ W</span></div>
   <h1>{headline}</h1>
   <div class="mx-introduction"><figure class="mx-photo mx-hero-photo"><img src="{ART}" alt="{t("alt")}" width="1500" height="2000" fetchpriority="high" decoding="async"><figcaption>{t("photolabel")}</figcaption></figure><div class="mx-intro-copy"><p class="mx-lead">{t("lead")}</p><p class="mx-intro">{t("intro")}</p><div class="mx-hero-action">{flatbutton(d["cta"])}<a class="mx-message" href="{contact}">{t("message")}</a></div></div></div>
  </section>
  <div class="mx-promise-strip" aria-label="{t("tagline")}">{ticker}</div>
  <section id="experience-request" class="mx-planner" aria-labelledby="mx-form-title">
    <div class="mx-planner-heading"><p class="mx-section-tag">{t("tagline")}</p><h2 id="mx-form-title">{t("formtitle")}</h2><p>{t("formlead")}</p><div class="mx-planner-contact"><a class="mx-message" href="{contact}">{t("message")}</a><p>{t("reply")}</p></div></div>
    <div class="mx-planner-panel" data-px-copy="{pay}" data-px-lang="{l}">
      <form id="px-form" novalidate>
        <div class="mx-steps" aria-label="{t("formtitle")}">{steps}</div>
        <div class="mx-step" data-step="0"><h3 tabindex="-1">{t("question1")}</h3><p>{t("optional")}</p><div class="mx-interests">{interest}</div><div class="mx-step-controls"><span class="mx-step-note">{t("skipquestion")}</span><button type="button" class="mx-button" data-next>{t("next")} <span aria-hidden="true">→</span></button></div></div>
        <div class="mx-step" data-step="1" hidden><h3 tabindex="-1">{t("question2")}</h3><div class="mx-fields"><label>{t("date")}<input id="px-date" name="date" type="date"></label><label>{t("numlabel")}<input id="px-guests" name="guests" type="number" min="1" max="100" value="2" required inputmode="numeric"></label><label>{t("duration")}<select id="px-duration" name="duration">{choices(d["durations"])}</select></label><label>{t("language")}<select id="px-language" name="language">{choices(d["languages"])}</select></label><label class="mx-full">{t("pickup")}<select id="px-pickup" name="pickup">{choices(d["pickupopts"])}</select></label></div><div class="mx-step-controls"><button type="button" class="mx-back" data-back>{t("back")}</button><button type="button" class="mx-button" data-next>{t("next")} <span aria-hidden="true">→</span></button></div></div>
        <div class="mx-step" data-step="2" hidden><h3 tabindex="-1">{t("question3")}</h3><div class="mx-fields"><label>{t("name")}<input id="px-name" name="name" type="text" autocomplete="name" required maxlength="100"></label><label>{t("email")}<input id="px-email" name="email" type="email" autocomplete="email" required maxlength="254"></label><label class="mx-full">{t("details")}<textarea id="px-notes" name="notes" rows="4" maxlength="1200" placeholder="{t("placeholder")}"></textarea></label></div><label class="mx-honeypot" aria-hidden="true">Leave blank<input id="px-fax" name="fax" tabindex="-1" autocomplete="off"></label><p class="mx-terms">{t("notice")}</p><div class="mx-step-controls"><button type="button" class="mx-back" data-back>{t("back")}</button><button id="px-submit" class="mx-button" type="submit" disabled>{t("send")} <span aria-hidden="true">→</span></button></div><p class="mx-policy"><a href="{PRIVACY[i]}">{t("privacy")}</a></p></div>
        <div id="px-status" role="status" aria-live="polite" tabindex="-1" hidden></div>
      </form>
      <section id="px-success" class="mx-success" tabindex="-1" hidden><strong aria-hidden="true">✓</strong><h3>{t("success")}</h3><p>{t("successbody")}</p></section>
      <noscript><style>#px-form{{display:none}}</style><p>{t("reply")} <a href="{contact}">{t("secure")}</a></p></noscript>
    </div>
  </section>
  <section class="mx-city">
    <div class="mx-city-top"><h2>{t("featurehead")}</h2><p>{t("featurelead")}</p></div>
    <div class="mx-feature-layout">
      
      <div class="mx-features">{feature}<div class="mx-feature-link">{flatbutton(d["featurecta"])}</div></div>
    </div>
  </section>
  <section class="mx-method"><h2>{t("howhead")}</h2><ol>{how}</ol></section>
  <section class="mx-faq"><h2>{t("faqhead")}</h2><div>{faq}</div></section>
  <section class="mx-last"><h2>{t("closing")}</h2><p>{t("closingtext")}</p>{flatbutton(d["cta"],extra='mx-white-button')}</section>
 </main>
 <div class="mx-footer">{logo}<div><a href="{contact}">{t("message")}</a><a href="{PRIVACY[i]}">{t("privacy")}</a><a href="{e(mail)}" dir="ltr">{MAIL}</a></div></div>
 <script defer src="/assets/modern-experience.js?v=3"></script></body>'''
  shell=lg(meta(read(EXPLORE[i]),d['title'],d['meta'],u,ROUTES),i,ROUTES)
  # This is intentionally a separate commercial layout, not the directory's
  # header, footer, cards, icons, type system or colour treatment.
  shell=re.sub(r'<link\b[^>]+rel="stylesheet"[^>]*>','',shell)
  shell,n=re.subn(r'<body\b[^>]*>.*?</body>',lambda _:body,shell,count=1,flags=re.S);assert n==1
  shell=re.sub(r'<meta\b[^>]*(?:property|name)="(?:og:image|og:image:alt|twitter:image|twitter:title|twitter:description|twitter:card)"[^>]*>','',shell)
  shell=shell.replace('</head>',f'<meta property="og:image" content="{origin+ART}"><meta property="og:image:alt" content="{t("alt")}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t("title")}"><meta name="twitter:description" content="{t("meta")}"><meta name="twitter:image" content="{origin+ART}"><link rel="stylesheet" href="/assets/experience-fonts/fonts.css"><link rel="stylesheet" href="/assets/modern-experience.css?v=3"></head>',1)
  bc=crumbs(i,u,d['label']);org={'@type':'Organization','@id':origin+'/#publisher','name':'Guéliz Marrakech','url':origin+'/'}
  service={'@type':'Service','@id':origin+u+'#planning','name':d['label'],'serviceType':d['label'],'description':d['meta'],'provider':{'@id':org['@id']},'areaServed':{'@type':'City','name':'Marrakech','containedInPlace':{'@type':'Country','name':'Morocco'}},'availableChannel':{'@type':'ServiceChannel','serviceUrl':origin+u+'#experience-request'}}
  page={'@type':['WebPage','FAQPage'],'@id':origin+u+'#webpage','url':origin+u,'name':d['title'],'description':d['meta'],'inLanguage':l,'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']},'about':{'@id':service['@id']},'primaryImageOfPage':{'@type':'ImageObject','url':origin+ART,'caption':d['alt'],'creditText':provenance['photographer'],'license':provenance['license'],'acquireLicensePage':provenance['source'],'width':1500,'height':2000},'datePublished':'2026-12-31','dateModified':'2026-12-31','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in d['faq']]}
  shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANG},org,service,page,bc]})
  write(u,shell);indexed.append(u);lastmod[u]='2026-12-31'
  teaser=f'<section class="mx-teaser"><div><h2>{t("teaser")}</h2><p>{t("teasertext")}</p></div><a href="{u}">{t("more")}</a></section>'
  for p,marker in ((HOME[i],'<section class="gx-explorer"'),(EXPLORE[i],'<div class="discovery-layout">')):
   h=read(p);assert marker in h,(p,marker)
   h=h.replace(marker,teaser+marker,1).replace('</head>','<link rel="stylesheet" href="/assets/modern-experience.css?v=3"></head>',1);write(p,h)
 for p in indexed:
  i=next((k for k in (1,2,3) if p.startswith(HOME[k])),0)
  s=read(p);marker='<div class="institutional-about">'
  if marker in s:
   s=s.replace(marker,marker+f'<a href="{ROUTES[i]}">'+e(c[LANG[i]]['label'])+'</a>',1);write(p,s)
 indexed.sort()
 print('Four standalone modern Marrakech commercial experiences and private enquiry links generated.')
