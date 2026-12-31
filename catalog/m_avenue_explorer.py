"""M Avenue: source-plan-guided spatial illustration, authentic photographs, visitor and venue guide."""
from pathlib import Path
from html import escape
import json
BASE=Path(__file__).parent
DATA=json.loads((BASE/'m_avenue_data.json').read_text(encoding='utf-8'))
GUIDE=json.loads((BASE/'m_avenue_destination.json').read_text(encoding='utf-8'))
TEXT={
'fr':('Explorer M Avenue','Préparer votre visite','Toutes les enseignes','Informations officielles','Photographies : versions redimensionnées','Voir le plan officiel','M Avenue'),
'en':('Explore M Avenue','Plan your visit','All establishments','Official visitor information','Photographs: resized versions','View the official plan','M Avenue'),
'es':('Explorar M Avenue','Planifica tu visita','Todos los establecimientos','Información oficial','Fotografías: versiones redimensionadas','Consultar el plano oficial','M Avenue'),
'ar':('استكشف إم أفنيو','خطط لزيارتك','جميع المؤسسات','المعلومات الرسمية','الصور: نسخ مصغرة','عرض المخطط الرسمي','إم أفنيو')}
def text(obj,locale):
    return escape(str(obj[locale] if isinstance(obj,dict) else obj))
def a(href,label):
    return f'<a href="{escape(href,quote=True)}">{escape(label)}</a>'
def render(locale):
    title,practical,all_brands,official,photo,plan,ma=TEXT[locale]
    intro, *chapters=GUIDE['sections']
    media=GUIDE['media']
    credit=' · '.join(a(m['source'],m['author'])+' ('+a(m['licenseUrl'],m['license'])+', '+escape(m['date'])+')' for m in media)
    # Genuine photographed overview, source-based details, with full directory accessible without JS.
    offsite={'fr':' · Médina, hors M Avenue','en':' · Medina, outside M Avenue','ar':' · المدينة العتيقة، خارج إم أفنيو','es':' · Medina, fuera de M Avenue'}[locale]
    former={'fr':' · Ancienne adresse','en':' · Former venue','ar':' · عنوان سابق','es':' · Antiguo establecimiento'}[locale]
    link_rows=''.join(f'<li>{a(x["local"].get(locale,x["source"]),x["name"])}{escape(offsite) if x.get("offsite") else escape(former) if x.get("former") else ""}</li>' for x in DATA)
    sections=[]
    for sec in chapters:
        features=''.join(f'<li>{a(f["profileLinks"].get(locale,f["officialSource"]),f["name"])} <span>· {text(f["description"],locale)}</span></li>' for f in sec['features'])
        sections.append(f'<article class="mav-content-section"><h3>{text(sec["title"],locale)}</h3><p>{text(sec["description"],locale)}</p><ul>{features}</ul></article>')
    practical_items=[]
    for k,item in GUIDE['practical'].items():
        if k=='hours':
            body='<ul>'+''.join(f'<li><strong>{text(r["name"],locale)}</strong><br>{text(r["value"],locale)}</li>' for r in item['rows'])+'</ul><p>'+text(item['caveat'],locale)+'</p>'
        elif k=='contact':
            body='<p>'+a('mailto:'+item['email'],item['email'])+'<br>'+a('tel:'+item['phone'],item['phone'])+'<br>'+a(item['url'],official)+'</p>'
        else:body='<p>'+text(item['value'],locale)+'</p>'
        practical_items.append(f'<article><h3>{text(item["label"],locale)}</h3>{body}</article>')
    return (f'<link rel="stylesheet" href="/assets/m-avenue/experience.css?v=4"><link rel="stylesheet" href="/assets/m-avenue/finder.css?v=8">'
      f'<section class="mav mav-static" data-m-avenue-experience aria-label="{escape(title,quote=True)}">'
      f'<header class="mav-hero"><h2>{escape(title)}</h2><p>{text(GUIDE["hero"]["lead"],locale)}</p></header>'
      f'<div class="mav-practical"><p>{a("https://m-avenue.ma/plan/",plan)}</p><details><summary>{escape(all_brands)} ({len(DATA)})</summary><ul class="mav-static-list">{link_rows}</ul></details></div>'
      f'<section class="mav-content"><div class="mav-content-lead"><div><span class="mv2-kicker">M AVENUE</span><h2>{text(intro["title"],locale)}</h2><p>{text(intro["description"],locale)}</p><p>{a("https://m-avenue.ma/plan/",plan)}</p></div>'
      f'<figure><img src="/assets/m-avenue/m-avenue-2026.webp" width="{media[1]["webDimensions"][0]}" height="{media[1]["webDimensions"][1]}" loading="lazy" decoding="async" alt="{text(media[1]["alt"],locale)}"><figcaption>{escape(photo)}: {credit}.</figcaption></figure></div>'
      f'<div class="mav-content-band">{"".join(sections)}</div><section class="mav-practical-v2"><h2>{escape(practical)}</h2>{"".join(practical_items)}</section></section></section>'
      '<script defer src="/assets/m-avenue/data.js?v=10"></script><script defer src="/assets/m-avenue/intent-data.js?v=10"></script><script defer src="/assets/m-avenue/logo-variants.js?v=9"></script><script defer src="/assets/m-avenue/experience.js?v=10"></script><script defer src="/assets/m-avenue/finder.js?v=10"></script>')
def embed_m_avenue(page, locale):
    if 'data-m-avenue-experience' in page:return page
    marker='<div class="info-columns">'
    if page.count(marker)!=1:raise ValueError('M Avenue full-width profile insertion marker missing or ambiguous')
    return page.replace(marker,render(locale)+marker,1)
