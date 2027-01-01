"""Approved local concierge design with an existing private inquiry service.
No online reservation, paid service activation, or partner representation."""
import html,json,re
from urllib.parse import quote
LANG=['fr','en','ar','es']
HOME=['/','/en/','/ar/','/es/']
ROUTES=['/experiences-marrakech/','/en/marrakech-experiences/','/ar/tajarib-marrakech/','/es/experiencias-marrakech/']
EXPLORE=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
PRIVACY=['/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/']
ART='/assets/marrakech-private-evening.webp'
MAIL='commercial@guelizmarrakech.com'
ARROW='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h15m-6-6 6 6-6 6"/></svg>'
def e(x):return html.escape(str(x),quote=True)
def build(root,origin,read,write,meta,lg,setgraph,crumbs,navcrumb,indexed,lastmod):
 c=json.loads((root/'catalog/modern_experience_copy.json').read_text())
 provenance=json.loads((root/'catalog/modern_experience_assets.json').read_text())['hero']
 assert (root/'public'/ART.lstrip('/')).is_file() and provenance['path']==ART
 for i,l in enumerate(LANG):
  d=c[l];u=ROUTES[i];t=lambda k:e(d[k])
  contact=f'/site-contact?lang={l}&amp;topic=business'
  mail='mailto:'+MAIL+'?subject='+quote(d['headingmail'])
  langs=''.join(f'<a href="{p}" lang="{k}" hreflang="{k}"'+(' aria-current="page"' if k==l else '')+f'>{e(a)}</a>' for k,p,a in zip(LANG,ROUTES,['FR','EN','ع','ES']))
  logo=f'<a href="{HOME[i]}" class="brand" aria-label="{t("home")}"><img src="/assets/gueliz-icon.svg" alt="" width="37" height="37"><span class="mark">{t("brand")}<small>{t("subbrand")}</small></span></a>'
  nav=''.join(f'<a href="#{key}">{e(label)}</a>' for key,label in zip(['experience-request','how','confirmation'],d['nav']))
  categories=''.join(f'<button type="button" class="choice" aria-pressed="false" aria-expanded="false" aria-controls="details" data-kind="{k}"><span class="num">0{k+1} /</span><strong>{e(row[0])}</strong><small>{e(row[1])}</small>{ARROW}</button>' for k,row in enumerate(d['categories']))
  strip=''.join(f'<span><i></i>{e(x)}</span>' for x in d['ticker'])
  sample=''.join(f'<li><span>{e(a)}</span><span class="status {["confirm","pending","pending",""][k]}">{("✓ " if k==0 else "")+e(b)}</span></li>' for k,(a,b) in enumerate(d['samplerows']))
  how=''.join(f'<div class="how-item"><b>0{k+1}</b><h3>{e(a)}</h3><p>{e(b)}</p></div>' for k,(a,b) in enumerate(d['how']))
  pay=e(json.dumps({k:d[k] for k in ('categories','headingmail','name','email','date','guests','plan','notes','budget','unset','send','sending','success','successbody','error','duplicate')},ensure_ascii=False,separators=(',',':')))
  headline=f'{e(d["headline"][0])}<br><strong>{e(d["headline"][1])}</strong>'
  skip={'en':'Skip to content','fr':'Aller au contenu','ar':'انتقل إلى المحتوى','es':'Ir al contenido'}[l]
  body=f'''<body class="mx-experience">
<a href="#main" class="skip">{skip}</a><header class="top"><div class="wrap nav">{logo}<nav class="nav-center" aria-label="{t("label")}">{nav}</nav><div class="nav-right"><nav class="languages" aria-label="{t("langlabel")}">{langs}</nav><a href="#experience-request" class="small-cta">{t("start")}</a></div></div></header>
<main id="main">
<section class="hero"><div class="wrap hero-grid"><div class="hero-copy"><div class="eyebrow"><span class="dot"></span>{t("eyebrow")}</div><h1>{headline}</h1><p>{t("intro")}</p><div class="hero-actions"><a class="cta" href="#experience-request">{t("cta")} {ARROW}</a><a class="secondary" href="#how">{e(d["nav"][1])}</a></div></div><figure class="hero-photo"><img src="{ART}" alt="{t("alt")}" width="1500" height="2000" fetchpriority="high" decoding="async"><figcaption class="photo-label"><strong>{t("photolabel")}</strong>{t("photodesc")}</figcaption></figure></div></section>
<div class="strip"><div class="wrap">{strip}</div></div>
<section class="request wrap" id="experience-request" aria-labelledby="request-heading"><div class="section-top"><h2 id="request-heading">{t("formtitle")}</h2><p>{t("formlead")}</p></div><div class="choices" aria-label="{t("formtitle")}">{categories}</div>
<div class="selection-panel" id="details" data-px-copy="{pay}" data-px-lang="{l}" aria-labelledby="choice-title"><div class="question-head"><h3 id="choice-title" tabindex="-1">{t("formtitle")}</h3><button id="close" type="button">{t("close")} ×</button></div><p>{t("question")}</p><form id="px-form">
<div class="inputs"><label>{t("date")}<input type="date" id="px-date"></label><label>{t("guests")}<input type="number" id="px-guests" min="1" max="100" value="2" required inputmode="numeric"></label><label>{t("plan")}<select id="px-style" required></select></label></div>
<div class="details"><label>{t("budget")}<input id="px-budget" maxlength="100" type="text"></label><label>{t("notes")}<textarea id="px-notes" maxlength="1200" placeholder="{t("placeholder")}"></textarea></label></div>
<div class="selection-actions"><button type="button" class="cta" id="review">{t("review")} {ARROW}</button><a class="secondary" href="{contact}">{t("message")}</a></div>
<section class="result" id="result" hidden><h3 tabindex="-1">{t("summary")}</h3><p id="summary"></p></section>
<section id="px-contact" hidden><h3 tabindex="-1">{t("contacthead")}</h3><p>{t("contactlead")}</p><div class="contact-grid"><label>{t("name")}<input id="px-name" name="name" autocomplete="name" maxlength="100" required disabled></label><label>{t("email")}<input id="px-email" type="email" name="email" autocomplete="email" maxlength="254" required disabled></label></div><label class="honeypot" aria-hidden="true">Leave blank<input id="px-fax" name="fax" tabindex="-1" autocomplete="off"></label><p>{t("notice")}</p><p><a class="privacy" href="{PRIVACY[i]}">{t("privacy")}</a></p><div class="selection-actions"><button class="cta" id="px-submit" type="submit" disabled>{t("send")} {ARROW}</button></div></section>
<div id="px-status" role="status" aria-live="polite" tabindex="-1" hidden></div></form>
<section id="px-success" tabindex="-1" role="status" hidden><h3>{t("success")}</h3><p>{t("successbody")}</p></section></div><noscript><p><a class="secondary" href="{contact}">{t("secure")}</a></p></noscript>
</section>
<section class="proof" id="confirmation"><div class="wrap proof-grid"><div><div class="eyebrow"><span class="dot"></span>{t("proofkicker")}</div><h2>{t("proofhead")}</h2><p>{t("prooftext")}</p></div><div class="sample"><div class="sample-top"><span>{t("sampletop")}</span><b>{t("sampletag")}</b></div><h3>{t("sampletitle")}</h3><p>{t("sampledesc")}</p><ul>{sample}</ul><small>{t("samplenote")}</small></div></div></section>
<section class="wrap how" id="how"><div class="how-top"><h2>{t("howhead")}</h2><p>{t("howlead")}</p></div><div class="how-list">{how}</div></section>
<section class="final"><div class="wrap"><h2>{t("closing")}</h2><a href="#experience-request" class="cta">{t("start")} {ARROW}</a></div></section>
</main><footer class="foot"><div class="wrap"><span><strong>Guéliz Marrakech</strong> · {t("independent")}</span><span><a class="secondary" href="{contact}">{t("message")}</a> &nbsp; <a href="{PRIVACY[i]}">{t("privacy")}</a> &nbsp; <a href="{e(mail)}" dir="ltr">{MAIL}</a></span></div></footer><script defer src="/assets/modern-experience.js?v=4"></script></body>'''
  shell=lg(meta(read(EXPLORE[i]),d['title'],d['meta'],u,ROUTES),i,ROUTES)
  shell=re.sub(r'<link\b[^>]+rel="stylesheet"[^>]*>','',shell)
  shell,n=re.subn(r'<body\b[^>]*>.*?</body>',lambda _:body,shell,count=1,flags=re.S);assert n==1
  shell=re.sub(r'<meta\b[^>]*(?:property|name)="(?:og:image|og:image:alt|twitter:image|twitter:title|twitter:description|twitter:card)"[^>]*>','',shell)
  shell=shell.replace('</head>',f'<meta property="og:image" content="{origin+ART}"><meta property="og:image:alt" content="{t("alt")}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t("title")}"><meta name="twitter:description" content="{t("meta")}"><meta name="twitter:image" content="{origin+ART}"><link rel="stylesheet" href="/assets/experience-fonts/fonts.css"><link rel="stylesheet" href="/assets/modern-experience.css?v=4"></head>',1)
  bc=crumbs(i,u,d['label']);org={'@type':'Organization','@id':origin+'/#publisher','name':'Guéliz Marrakech','url':origin+'/'}
  service={'@type':'Service','@id':origin+u+'#planning','name':d['label'],'serviceType':d['label'],'description':d['meta'],'provider':{'@id':org['@id']},'areaServed':{'@type':'City','name':'Marrakech','containedInPlace':{'@type':'Country','name':'Morocco'}},'availableChannel':{'@type':'ServiceChannel','serviceUrl':origin+u+'#experience-request'}}
  page={'@type':'WebPage','@id':origin+u+'#webpage','url':origin+u,'name':d['title'],'description':d['meta'],'inLanguage':l,'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']},'mainEntity':{'@id':service['@id']},'primaryImageOfPage':{'@type':'ImageObject','url':origin+ART,'caption':d['alt'],'creditText':provenance['photographer'],'license':provenance['license'],'acquireLicensePage':provenance['source'],'width':1500,'height':2000},'datePublished':'2026-12-31','dateModified':'2026-12-31'}
  shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech','inLanguage':LANG},org,service,page,bc]})
  write(u,shell);indexed.append(u);lastmod[u]='2026-12-31'
  teaser=f'<section class="mx-teaser"><div><h2>{t("teaser")}</h2><p>{t("teasertext")}</p></div><a href="{u}">{t("more")}</a></section>'
  # Keep the homepage free of concierge promotion; the discovery and service pages stay live.
  p=EXPLORE[i];marker='<div class="discovery-layout">'
  h=read(p);assert marker in h,(p,marker)
  h=h.replace(marker,teaser+marker,1).replace('</head>','<link rel="stylesheet" href="/assets/concierge-teaser.css?v=1"></head>',1);write(p,h)
 for p in indexed:
  if p in HOME:continue
  i=next((k for k in (1,2,3) if p.startswith(HOME[k])),0)
  s=read(p);marker='<div class="institutional-about">'
  if marker in s:
   s=s.replace(marker,marker+f'<a href="{ROUTES[i]}">'+e(c[LANG[i]]['label'])+'</a>',1);write(p,s)
 indexed.sort()
 print('Four standalone localized Guéliz concierge pages and private inquiry links generated.')
