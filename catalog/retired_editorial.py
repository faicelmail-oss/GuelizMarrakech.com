"""Clear previously served content from retired static URLs.

The static host can retain assets absent from a newer release. Explicit, unindexed
withdrawal pages and empty transparent assets replace those stale responses until
hosting removes the prior objects. These destinations must never enter navigation,
search/sitemap, or be selected as images for new content.
"""
from base64 import b64decode
from html import escape
from pathlib import Path

NEWS = ('gueliz-voyageurs-reservation-autocars-gare-al-azzouzia','m-avenue-marrakech-cinq-ans-bilan-2026','projet-hotel-cinq-etoiles-gueliz-lhs')
EVENTS = ('buddha-bar-midnight-circus-2027','ikoya-nye-2027','kechmara-nye-2027','malak-emeraude-nye-2027','meydene-aissaoua-achraf-abdesslam-20270109','nosh-nye-2027','patron-de-la-mer-nye-2027','tindouf-berhiss-seeds-stars-2026','vita-nova-nye-2027','zama-zama-nye-2027')
PHOTOS = ('street.webp','avenue.webp','tea.webp','theatre.webp','night.webp','harti.webp','gueliz-street.webp','m-avenue/m-square-2022.webp','m-avenue/m-avenue-2026.webp')
EMPTY_WEBP = b64decode('UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==')
LOCALES = {
 'fr':('/actualites/','/agenda/evenement/','/agenda/','/actualites/evenement/','Cette page n’est plus disponible.','Actualités de Guéliz','Agenda de Guéliz'),
 'en':('/en/news/','/en/whats-on/event/','/en/whats-on/','/en/whats-new/event/','This page is no longer available.','Guéliz news','What’s on in Guéliz'),
 'ar':('/ar/akhbar/','/ar/faaliyat/hadath/','/ar/faaliyat/','/ar/akhbar/hadath/','هذه الصفحة لم تعد متاحة.','أخبار جليز','فعاليات جليز'),
 'es':('/es/actualidad/','/es/agenda/evento/','/es/agenda/','/es/actualidad/evento/','Esta página ya no está disponible.','Noticias de Guéliz','Agenda de Guéliz'),
}

def build(root: Path, indexed):
    published = set(indexed)
    out = root/'public'
    count=0
    for lang,(news,event,agenda,old,title,news_label,agenda_label) in LOCALES.items():
        for path in [news+i+'/' for i in NEWS]+[event+i+'/' for i in EVENTS]+[old+'tindouf-berhiss-seeds-stars-2026/']:
            if path in published or 'https://guelizmarrakech.com'+path in published:
                raise ValueError('Retired content unexpectedly restored: '+path)
            target=out/path.strip('/')/'index.html'
            if target.exists() and 'data-retired-editorial' not in target.read_text():
                raise ValueError('Unexpected live route at '+path)
            target.parent.mkdir(parents=True,exist_ok=True)
            direction=' dir="rtl"' if lang=='ar' else ''
            target.write_text(f'<!doctype html><html lang="{lang}"{direction}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,follow"><title>{escape(title)} | Guéliz Marrakech</title><style>body{{font:1rem/1.6 system-ui,sans-serif;color:#202625;background:#fff;margin:0}}main{{max-width:680px;margin:12vh auto;padding:24px}}h1{{font-size:clamp(1.7rem,5vw,2.4rem);line-height:1.2}}p{{font-size:1.1rem}}a{{color:#205d54;margin-inline-end:1.3rem;font-weight:600}}small{{text-transform:uppercase;letter-spacing:.13em;color:#205d54;font-weight:700}}</style></head><body data-retired-editorial><main><small>Guéliz Marrakech</small><h1>{escape(title)}</h1><p><a href="{news}">{escape(news_label)}</a><a href="{agenda}">{escape(agenda_label)}</a></p></main></body></html>',encoding='utf-8')
            count+=1
    for name in PHOTOS:
        f=out/'assets'/name
        f.parent.mkdir(parents=True,exist_ok=True)
        if f.exists() and f.read_bytes()!=EMPTY_WEBP:
            raise ValueError('Retired photo still present after cleanup: '+name)
        f.write_bytes(EMPTY_WEBP)
    print(f'Retired {count} unindexed editorial routes and replaced {len(PHOTOS)} stale photo files with transparent pixels.')
