"""Public local-service inquiry page. No web intake, booking, payment, or provider claims."""
import html,json,re
from urllib.parse import quote
LANG=['fr','en','ar','es']
HOME=['/','/en/','/ar/','/es/']
BASE=['/services-prives/','/en/private-services/','/ar/khadamat-khassa/','/es/servicios-privados/']
SHELL=['/decouvrir/','/en/explore/','/ar/iktashif/','/es/descubrir/']
PRIVACY=['/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/']
BUSINESS=['/entreprises/','/en/business/','/ar/aamal/','/es/negocios/']
EMAIL='commercial@guelizmarrakech.com'
def e(x):return html.escape(str(x),quote=True)
def build(root,origin,read,write,meta,lg,setgraph,indexed,lastmod):
    copy=json.loads((root/'catalog/private-services-copy.json').read_text())
    credit=json.loads((root/'catalog/private-services-photo.json').read_text())
    for i,lang in enumerate(LANG):
        d=copy[lang];u=BASE[i]
        t=lambda k:e(d[k])
        groups=[];titles=[]
        for title,rows in d['groups']:
            items=[]
            for name,desc in rows:
                titles.append(name);ix=len(titles)
                items.append(f'<article class="ps-service"><div><h3><a href="#request" class="ps-choose" data-category="{ix}">{e(name)}</a></h3><p>{e(desc)}</p></div><a href="#request" class="ps-symbol ps-choose" data-category="{ix}" aria-label="{t("choose")} {e(name)}">{t("choose")}</a></article>')
            groups.append(f'<div class="ps-service-group"><h3 class="ps-group-heading">{e(title)}</h3>{"".join(items)}</div>')
        options=''.join(f'<option value="{ix}">{e(name)}</option>' for ix,name in enumerate(titles,1))
        mail='mailto:'+EMAIL+'?subject='+quote(d['subject'].rstrip())
        steps=''.join(f'<li>{e(x)}</li>' for x in d['steps'])
        labels={k:d[k] for k in ('missing','email_status','subject','category','detail_label','location','timeline')}
        payload=e(json.dumps(labels,ensure_ascii=False,separators=(',',':')))
        breadcrumb=f'<nav class="ps-breadcrumb" aria-label="{e(["Fil d’Ariane","Breadcrumb","مسار التنقل","Ruta de navegación"][i])}"><a href="{HOME[i]}">{t("home")}</a><span aria-hidden="true">/</span><span aria-current="page">{t("all")}</span></nav>'
        source=['Source','Source','المصدر','Fuente'][i];license=['Licence','License','الرخصة','Licencia'][i]
        body=f'''<main class="ps-main" id="main">
{breadcrumb}<section class="ps-intro" aria-labelledby="service-title"><div class="ps-intro-copy"><p class="ps-mark">{t('label')}</p><h1 id="service-title">{t('title')}</h1><p>{t('intro')}</p><a class="ps-intro-cta" href="#request">{t('cta')}</a></div>
<figure class="ps-photo"><img src="/assets/gueliz-street.webp" alt="{t('photoalt')}" width="1280" height="720" fetchpriority="high"><figcaption>{t('photocredit')} · <a href="{e(credit['source'])}">{source}</a> · <a href="{e(credit['license_url'])}">{license}</a></figcaption></figure></section>
<section class="ps-services" aria-labelledby="service-index-title"><h2 id="service-index-title">{t('heading')}</h2><p>{t('sub')}</p><div class="ps-columns">{"".join(groups)}</div></section>
<section class="ps-request" id="request" aria-labelledby="request-title"><div class="ps-request-heading"><h2 id="request-title">{t('request')}</h2><p>{t('requestdesc')}</p><ol class="ps-steps" aria-label="{t('process')}">{steps}</ol><p class="ps-contact">{t('email')}: <a href="{e(mail)}" dir="ltr">{EMAIL}</a></p><p class="ps-privacy-note">{t('private')} <a href="{PRIVACY[i]}">{t('privacy')}</a></p></div>
<div class="ps-form" data-private-services data-copy="{payload}">
<div class="ps-field"><label for="ps-category">{t('category')}</label><select id="ps-category" required><option value="">{t('select')}</option>{options}</select></div>
<div class="ps-field"><label for="ps-details">{t('details')}</label><textarea id="ps-details" minlength="10" maxlength="800" required placeholder="{t('placeholder')}"></textarea></div>
<div class="ps-fields-pair"><div class="ps-field"><label for="ps-area">{t('location')}</label><input id="ps-area" maxlength="120" type="text" placeholder="{t('location_placeholder')}"></div><div class="ps-field"><label for="ps-time">{t('timeline')}</label><input id="ps-time" maxlength="120" type="text" placeholder="{t('timeline_placeholder')}"></div></div>
<button type="button" id="ps-prepare">{t('next')}</button><p class="ps-preview-note" role="status" id="ps-status">{t('preview')}</p><p class="ps-preview-note">{t('contact_note')}</p>
<noscript><a href="{e(mail)}">{t('email')}</a></noscript></div></section>
<aside class="ps-travel"><h3>{t('travelheading')}</h3><p>{t('travelcopy')}</p></aside></main>'''
        shell=lg(meta(read(SHELL[i]),d['title']+' | Guéliz Marrakech',d['meta'],u,BASE),i,BASE)
        shell=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',shell)
        shell=re.sub(r'<body\b([^>]*)>',lambda m:'<body'+re.sub(r'class="([^"]*)"',lambda z:'class="'+z[1]+' private-services"',m[1],count=1)+'>',shell,count=1)
        if 'private-services"' not in shell.split('>',2)[-1] and not re.search(r'<body[^>]*class="[^"]*private-services',shell):
            shell=shell.replace('<body>','<body class="private-services">',1)
        shell,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,shell,count=1,flags=re.S);assert n==1
        shell=shell.replace('</head>','<link rel="stylesheet" href="/assets/private-services.css?v=1"><script defer src="/assets/private-services.js?v=1"></script></head>',1)
        bc={'@type':'BreadcrumbList','@id':origin+u+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':1,'name':d['home'],'item':origin+HOME[i]},{'@type':'ListItem','position':2,'name':d['all'],'item':origin+u}]}
        page={'@type':'WebPage','@id':origin+u+'#webpage','url':origin+u,'name':d['title'],'description':d['meta'],'inLanguage':lang,'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':bc['@id']}}
        shell=setgraph(shell,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech'},page,bc]})
        assert 'id="reviews"' not in shell and 'data-place=' not in shell
        write(u,shell);indexed.append(u);lastmod[u]='2026-12-27'
    # Existing shared navigation, including the compact menu. No hero modification.
    for u in indexed:
        i=next((k for k in [1,2,3] if u.startswith(HOME[k])),0)
        s=read(u);label=copy[LANG[i]]['all'];route=BASE[i]
        link=f'<a href="{route}"'+(' aria-current="page"' if route==u else '')+'>'+e(label)+'</a>'
        def add(m):
            nav=m[0]
            if f'href="{route}"' in nav:return nav
            if 'class="nav"' in nav:nav=nav.replace('class="nav"','class="nav" data-private-services-nav',1)
            if u==route:nav=nav.replace(' aria-current="page"','')
            target=re.compile(r'<a\b[^>]*href="'+re.escape(BUSINESS[i])+r'"[^>]*>.*?</a>',re.S)
            if target.search(nav):return target.sub(lambda a:a[0]+link,nav,count=1)
            return nav.replace('</nav>',link+'</nav>',1)
        # Shared top level navigation only. Do not edit other menus or local page content.
        s=re.sub(r'<nav\b[^>]*(?:class="nav"|id="menu")[^>]*>.*?</nav>',add,s,flags=re.S)
        if 'data-private-services-nav' in s:s=s.replace('</head>','<link rel="stylesheet" href="/assets/private-services-nav.css?v=1"></head>',1)
        write(u,s)
    indexed.sort()
