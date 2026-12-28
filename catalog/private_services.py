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
                items.append(f'<button type="button" class="ps-service-choice" data-category="{ix}" aria-pressed="{str(ix==1).lower()}"><span>{e(name)}</span><small>{e(d["fields"][ix-1][0])}</small></button>')
            groups.append(f'<div class="ps-choice-group"><h3>{e(title)}</h3>{"".join(items)}</div>')
        mail='mailto:'+EMAIL+'?subject='+quote(d['subject'].rstrip())
        steps=''.join(f'<div><h3>{e(head)}</h3><p>{e(x)}</p></div>' for head,x in zip(d['step_headers'],d['steps']))
        labels={k:d[k] for k in ('missing','email_status','subject','category','detail_label','location','timeline','selected','extra','optional','fields','form_title')};labels['titles']=titles
        payload=e(json.dumps(labels,ensure_ascii=False,separators=(',',':')))
        breadcrumb=f'<nav class="ps-breadcrumb" aria-label="{e(["Fil d’Ariane","Breadcrumb","مسار التنقل","Ruta de navegación"][i])}"><a href="{HOME[i]}">{t("home")}</a><span aria-hidden="true">/</span><span aria-current="page">{t("all")}</span></nav>'
        source=['Source','Source','المصدر','Fuente'][i];license=['Licence','License','الرخصة','Licencia'][i]
        body=f'''<main class="ps-main" id="main">
<section class="ps-hero"><div class="ps-hero-inner"><div class="ps-hero-content">{breadcrumb}<p class="ps-kicker">GUÉLIZ MARRAKECH</p><h1>{t('hero_title')}</h1><h2>{t('hero_subtitle')}</h2><p>{t('hero_text')}</p><a class="ps-primary" href="#request">{t('cta')}</a></div><figure class="ps-image"><img src="/assets/gueliz-street.webp" alt="{t('photoalt')}" width="1280" height="720" fetchpriority="high"><figcaption>{t('photocredit')} · <a href="{e(credit['source'])}">{source}</a> · <a href="{e(credit['license_url'])}">{license}</a></figcaption></figure></div></section>
<section class="ps-content" id="request"><div class="ps-content-top"><div><p class="ps-kicker">{t('select_title')}</p><h2>{t('form_title')}</h2></div><p>{t('form_intro')}</p></div>
<div class="ps-workspace" data-private-services data-copy="{payload}"><aside class="ps-service-selector" aria-label="{t('select_title')}">{"".join(groups)}</aside>
<div class="ps-request"><div class="ps-request-title"><p id="ps-selection-label">{t('selected')}</p><h3 id="ps-selection-title">{e(titles[0])}</h3></div>
<input type="hidden" id="ps-category" value="1">
<div class="ps-field"><label id="ps-description-label" for="ps-details">{e(d['fields'][0][1])}</label><textarea id="ps-details" minlength="10" maxlength="800" required placeholder="{e(d['fields'][0][3])}"></textarea></div>
<div class="ps-two-fields"><div class="ps-field"><label for="ps-area">{t('location')}</label><input id="ps-area" maxlength="120" type="text" placeholder="{t('location_placeholder')}"></div><div class="ps-field"><label id="ps-specific-label" for="ps-extra">{e(d['fields'][0][2])}</label><input id="ps-extra" maxlength="120" type="text"></div></div>
<div class="ps-field"><label for="ps-time">{t('timeline')}</label><input id="ps-time" maxlength="120" type="text" placeholder="{t('timeline_placeholder')}"></div>
<div class="ps-action"><button type="button" class="ps-primary" id="ps-prepare">{t('next')}</button><p class="ps-fee">{t('fee')}</p></div>
<p class="ps-status" role="status" id="ps-status">{t('preview')}</p><p class="ps-safety">{t('private')} <a href="{PRIVACY[i]}">{t('privacy')}</a></p>
<noscript><p>{t('email')}: <a href="{e(mail)}">{EMAIL}</a></p></noscript></div></div></section>
<section class="ps-process"><div class="ps-process-inner"><h2>{t('process')}</h2><div class="ps-process-steps">{steps}</div></div></section>
<section class="ps-contact-line"><div><h2>{t('email')}</h2><a href="{e(mail)}" dir="ltr">{EMAIL}</a></div><p>{t('scope')}</p></section>
</main>'''
        shell=lg(meta(read(SHELL[i]),d['title']+' | Guéliz Marrakech',d['meta'],u,BASE),i,BASE)
        shell=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',shell)
        shell=re.sub(r'<body\b([^>]*)>',lambda m:'<body'+re.sub(r'class="([^"]*)"',lambda z:'class="'+z[1]+' private-services"',m[1],count=1)+'>',shell,count=1)
        if 'private-services"' not in shell.split('>',2)[-1] and not re.search(r'<body[^>]*class="[^"]*private-services',shell):
            shell=shell.replace('<body>','<body class="private-services">',1)
        shell,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,shell,count=1,flags=re.S);assert n==1
        shell=shell.replace('</head>','<link rel="stylesheet" href="/assets/private-services.css?v=2"><script defer src="/assets/private-services.js?v=2"></script></head>',1)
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
            if f'href="{route}"' in nav:
                if u==route:
                    nav=nav.replace(' aria-current="page"','')
                    nav=nav.replace(f'href="{route}"',f'href="{route}" aria-current="page"',1)
                return nav
            if 'class="nav"' in nav:nav=nav.replace('class="nav"','class="nav" data-private-services-nav',1)
            if u==route:nav=nav.replace(' aria-current="page"','')
            target=re.compile(r'<a\b[^>]*href="'+re.escape(BUSINESS[i])+r'"[^>]*>.*?</a>',re.S)
            if target.search(nav):return target.sub(lambda a:a[0]+link,nav,count=1)
            return nav.replace('</nav>',link+'</nav>',1)
        # Shared top level navigation only. Do not edit other menus or local page content.
        s=re.sub(r'<nav\b[^>]*(?:class="nav"|id="menu")[^>]*>.*?</nav>',add,s,flags=re.S)
        if 'data-private-services-nav' in s:s=s.replace('</head>','<link rel="stylesheet" href="/assets/private-services-nav.css?v=2"></head>',1)
        write(u,s)
    indexed.sort()
