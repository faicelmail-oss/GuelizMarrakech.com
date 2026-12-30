"""M Avenue explorer. No changes to profile metadata. Operator directory and dated map; exact routes are localized."""
from pathlib import Path
from html import escape
import json
DATA=json.loads((Path(__file__).parent/'m_avenue_data.json').read_text(encoding='utf-8'))
COPY={
'fr':('Explorer l’avenue','Boutiques, restaurants, culture et services à Hivernage.','Enseignes répertoriées','Plan officiel de M Avenue','Informations pratiques','Boutiques : 10h–21h minimum quotidiennement. Restaurants et cafés : 11h–23h du dimanche au jeudi ; vendredi et samedi jusqu’à minuit minimum. Services : 8h–23h minimum.','Parking souterrain : 460 places, cinq zones. Les horaires des établissements peuvent varier.','Le plan officiel date de mai 2025. Les positions sont approximatives et la sélection n’est pas exhaustive.'),
'en':('Explore the avenue','Shopping, restaurants, culture and services in Hivernage.','Listed establishments','Official M Avenue map','Practical information','Shops: daily 10am–9pm minimum. Restaurants and cafés: Sunday–Thursday 11am–11pm; Friday and Saturday until midnight minimum. Services: 8am–11pm minimum.','Underground parking: 460 spaces, five zones. Individual establishment hours may vary.','The official map is dated May 2025. Locations are approximate and the selection is not exhaustive.'),
'es':('Explora la avenida','Tiendas, restaurantes, cultura y servicios en Hivernage.','Establecimientos registrados','Plano oficial de M Avenue','Información práctica','Tiendas: 10:00–21:00 como mínimo todos los días. Restaurantes y cafés: de domingo a jueves 11:00–23:00; viernes y sábado hasta medianoche como mínimo. Servicios: 8:00–23:00 como mínimo.','Aparcamiento subterráneo: 460 plazas, cinco zonas. Los horarios de cada establecimiento pueden variar.','El plano oficial es de mayo de 2025. Las ubicaciones son aproximadas y la selección no es exhaustiva.'),
'ar':('اكتشف إم أفنيو','التسوق والمطاعم والثقافة والخدمات في الحي الشتوي.','المؤسسات المدرجة','المخطط الرسمي لإم أفنيو','معلومات عملية','المتاجر: يومياً 10:00–21:00 كحد أدنى. المطاعم والمقاهي: الأحد–الخميس 11:00–23:00؛ الجمعة–السبت حتى منتصف الليل كحد أدنى. الخدمات: 8:00–23:00 كحد أدنى.','موقف سيارات تحت الأرض: 460 مكاناً في خمس مناطق. قد تختلف أوقات المؤسسات.','المخطط الرسمي مؤرخ في مايو 2025. المواقع تقريبية والقائمة غير شاملة.')}
MAP='https://m-avenue.ma/wp-content/uploads/2026/01/Plan-de-Mass-M-Avenue-Marrakech-May-2025-44.5-x-130-cm-print-1-1-3-scaled.jpg'
def render(locale: str) -> str:
    if locale not in COPY: raise ValueError(f'Unsupported locale: {locale}')
    a,b,c,d,e,f,g,h=COPY[locale]
    links=''.join(f'<li><a href="{escape(x["local"].get(locale,x["source"]),quote=True)}">{escape(x["name"])}</a></li>' for x in DATA)
    return (f'<link rel="stylesheet" href="/assets/m-avenue/experience.css">'
      f'<section class="mav mav-static" data-m-avenue-experience aria-label="{escape(a,quote=True)}">'
      f'<header class="mav-hero"><div class="mav-hero-text"><p class="mav-eyebrow">HIVERNAGE / MARRAKECH</p><h2 class="mav-title">{escape(a)}</h2><p class="mav-subtitle">{escape(b)}</p></div><div class="mav-hero-count"><strong>{len(DATA)}</strong><span>{escape(c)}</span></div></header>'
      f'<div class="mav-practical"><p>{escape(h)}</p><a href="{MAP}" target="_blank" rel="noopener noreferrer">{escape(d)}</a><h3>{escape(c)}</h3><ul class="mav-static-list">{links}</ul><h3>{escape(e)}</h3><p>{escape(f)}</p><p>{escape(g)}</p><a href="https://m-avenue.ma/en/infos-pratiques/" target="_blank" rel="noopener noreferrer">{escape(e)}</a></div></section>'
      '<script defer src="/assets/m-avenue/data.js"></script><script defer src="/assets/m-avenue/experience.js"></script>')

def embed_m_avenue(page: str, locale: str) -> str:
    """Place the explorer after existing hero/actions/community photo block, before profile columns."""
    if 'data-m-avenue-experience' in page:return page
    marker='<div class="info-columns">'
    if page.count(marker)!=1:raise ValueError('M Avenue full-width profile insertion marker missing or ambiguous')
    return page.replace(marker,render(locale)+marker,1)
