"""Generate private, noindex account routes with the site's actual header/footer.
Only the public page shell is generated: personal data is fetched after sign-in.
"""
import re, json, html
NAV={
'fr':('/compte/',{'home':'','saved':'lieux-enregistres/','contributions':'contributions/','business':'entreprises/','settings':'parametres/'},['Mon compte','Lieux enregistrés','Mes contributions','Mes entreprises','Paramètres']),
'en':('/en/account/',{'home':'','saved':'saved-places/','contributions':'contributions/','business':'businesses/','settings':'settings/'},['My account','Saved places','My contributions','My businesses','Settings']),
'ar':('/ar/hisabi/',{'home':'','saved':'amakin-mahfouza/','contributions':'mosahamat/','business':'moassasati/','settings':'idadat/'},['حسابي','الأماكن المحفوظة','مساهماتي','مؤسساتي','الإعدادات']),
'es':('/es/cuenta/',{'home':'','saved':'lugares-guardados/','contributions':'contribuciones/','business':'negocios/','settings':'configuracion/'},['Mi cuenta','Lugares guardados','Mis contribuciones','Mis negocios','Configuración'])}
CONTACT={'fr':'/contact/','en':'/en/contact/','ar':'/ar/ittisal/','es':'/es/contacto/'}
# The actual localized contact route can be found from generated alternate metadata.
ICONS={'home':'<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>','saved':'<path d="M6 4h12v17l-6-4-6 4z"/>','contributions':'<path d="M5 4h14v16H5zM8 9h8M8 13h8M8 17h5"/>','business':'<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V4h8v3M3 12h18m-12 0v2h6v-2"/>','settings':'<circle cx="12" cy="12" r="3"/><path d="M12 3v3m0 12v3M3 12h3m12 0h3m-15-6 2 2m8 8 2 2m0-14-2 2m-8 8-2 2"/>'}
def icon(k):return '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ICONS[k]+'</svg>'
def build(OUT,ORIGIN,read,write,indexed):
    routes={}
    for lang,(base,slugs,labels) in NAV.items():routes[lang]={k:base+v for k,v in slugs.items()}
    (OUT/'assets/account-routes.json').write_text(json.dumps(routes,ensure_ascii=False,separators=(',',':')))
    for lang,(base,slugs,labels) in NAV.items():
        template=CONTACT[lang]
        if template not in indexed:
            options=[u for u in indexed if (u.startswith('/'+lang+'/') if lang!='fr' else not u.startswith(('/en/','/ar/','/es/'))) and re.search(r'<main[^>]*contact-page',read(u))]
            if not options:raise RuntimeError('No localized account shell: '+lang)
            template=options[0]
        source=read(template)
        for i,k in enumerate(slugs):
            route=base+slugs[k];title=labels[i] if k!="business" else {"fr":"Espace professionnel","en":"Business workspace","ar":"فضاء المهنيين","es":"Espacio profesional"}[lang]
            nav=''.join(f'<a href="{html.escape(base+slugs[key])}" class="member-nav-link"'+(' aria-current="page"' if key==k else '')+'>'+icon(key)+f'<span>{html.escape(labels[n])}</span></a>' for n,key in enumerate(slugs))
            pane=f'<main id="main" class="wrap member-page" data-account-page="{k}"><div class="member-title"><h1>{html.escape(title)}</h1></div><div class="member-layout"><aside class="member-side"><nav class="member-nav" aria-label="{html.escape(labels[0])}">{nav}</nav></aside><section class="member-content" id="member-content" aria-live="polite"><div class="member-loading" aria-hidden="true"><span></span><span></span><span></span></div></section></div></main>'
            if k=='business':
                faq_label={"fr":"Questions fréquentes sur la gestion d’une fiche","en":"Business owner FAQ","ar":"الأسئلة الشائعة للمهنيين","es":"Preguntas frecuentes para profesionales"}[lang]
                pane=f'<main id="main" class="wrap member-page business-member-page" data-account-page="business"><div class="member-title"><h1>{html.escape(title)}</h1><p><a href="/owner/help?lang={lang}">{html.escape(faq_label)}</a></p></div><section class="member-content" id="member-content" aria-live="polite"><div class="member-loading" aria-hidden="true"><span></span><span></span><span></span></div></section></main>'
            s=re.sub(r'<main\b[^>]*>.*?</main>',lambda _:pane,source,count=1,flags=re.S)
            s=re.sub(r'<title>.*?</title>',lambda _:f'<title>{html.escape(title)} | Guéliz Marrakech</title>',s,count=1,flags=re.S)
            s=re.sub(r'<meta name="(?:description|robots)"[^>]*>','',s,flags=re.I)
            s=re.sub(r'<meta (?:property|name)="(?:og:|twitter:)[^"]*"[^>]*>','',s,flags=re.I)
            s=re.sub(r'<script type="application/ld\+json">.*?</script>','',s,flags=re.S)
            s=re.sub(r'<link rel="(?:canonical|alternate)"[^>]*>','',s,flags=re.I)
            s=s.replace('</head>',f'<meta name="robots" content="noindex,nofollow,noarchive"><link rel="canonical" href="{ORIGIN}{route}"><link rel="stylesheet" href="/assets/account-portal.css?v=3"><link rel="stylesheet" href="/assets/review-experience.css?v=9"></head>',1)
            # Localized language switch links on private pages lead to equivalent account route, not a contact page.
            for other,paths in routes.items():
                contact=CONTACT[other]
                s=s.replace(f'href="{contact}" hreflang="{other}"',f'href="{paths[k]}" hreflang="{other}"')
            s=s.replace('</head>','<link rel="stylesheet" href="/assets/community-impact.css?v=1"></head>',1)
            s=s.replace('</body>','<script src="/assets/review-experience.js?v=impact1" defer></script><script src="/assets/community-impact.js?v=1" defer></script><script src="/assets/account-portal.js?v=9" defer></script></body>',1)
            if k=='business':
                s=re.sub(r'(/assets/community\.js)(?:\?[^"\']*)?',r'\1?v=business7',s)
            write(route,s)
            assert 'noindex,nofollow,noarchive' in s and 'data-account-page' in s
    print('Generated 20 private account pages, excluded from the public sitemap.')
