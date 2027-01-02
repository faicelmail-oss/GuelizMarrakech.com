"""Reviewed service and product-family cards; local records only, no stock promise.
Use the approved restaurant grid and icon vocabulary. Detailed evidence remains
in each profile's existing editorial sections. No global redesign or guesswork.
"""
from pathlib import Path
import json,re,html
from urllib.parse import urlsplit
from profile_hotel_info import P as HOTEL_ICON
from restaurant_illustrated_offerings import icon as food_icon
from m_avenue_location_content import PROFILE_ICONS
RECORDS=json.loads(Path(__file__).with_name('verified-service-offerings.json').read_text())
LABEL=('Ce que vous trouverez','What you’ll find','ما ستجده هنا','Qué encontrarás')
WEBSITE=('Site officiel','Official website','الموقع الرسمي','Sitio oficial')
CATALOG=('Catalogue de la marque','Brand catalogue','كتالوج العلامة التجارية','Catálogo de la marca')
# Small conventional pictograms for the actual service; not fake product imagery.
# Use the same stroke/fill hierarchy as the existing hotel facts where no direct
# matching filled M Avenue symbol exists.
LINE={
 'dress':'<path d="M8 3h8l-1 6 6 12H3L9 9zM8 3l4 4 4-4M7 14h10"/>',
 'book':'<path d="M12 5c-3-3-7-3-10-2v17c3-1 7-1 10 2 3-3 7-3 10-2V3c-3-1-7-1-10 2zM12 5v17"/>',
 'puzzle':'<path d="M3 3h7v4c2-3 6-2 6 1s-2 4-4 3v3h5c-1-2 1-4 3-3 3 1 3 5 0 6h-3v4h-7v-4c-2 3-6 2-6-1s2-4 4-3v-3H3z"/>',
 'arts':'<path d="M12 3a9 9 0 1 0 0 18h2c2 0 3-2 2-4-1-2 1-3 3-3h1c3 0 1-5-1-7-2-3-5-4-7-4z"/><circle cx="7" cy="10" r="1"/><circle cx="11" cy="7" r="1"/><circle cx="16" cy="8" r="1"/>',
 'teddy':'<circle cx="6" cy="5" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="12" cy="10" r="7"/><path d="M9 10h.1m6 0h.1m-5 3q2 2 4 0M6 17c-4 0-5 4-1 5h14c4-1 3-5-1-5"/>',
 'phone-fixed':'<path d="M4 13h16l2 8H2zM8 13v-3h8v3M3 9c-1-5 3-6 9-6s10 1 9 6l-4 1-2-3H9l-2 3zM8 17h8"/>',
 'warehouse':'<path d="M2 9l10-6 10 6v12H2zM5 21V12h14v9M5 15h14M5 18h14"/>',
 'building':'<path d="M5 21V6l7-4 7 4v15zM9 8h1m4 0h1m-6 4h1m4 0h1m-6 4h1m4 0h1M10 21v-3h4v3"/>',
 'interior':'<path d="M3 21v-9h18v9M5 12V6h14v6M3 16h18M7 21v-5m10 5v-5"/>',
 'planning':'<path d="M3 3h18v18H3zM3 9h8V3m0 6v12m0-7h10M7 14H3"/>',
 'garden':'<path d="M12 21V9M12 13c-7 0-9-5-8-9 5 0 8 3 8 9zm0 0c7 0 9-5 8-9-5 0-8 3-8 9zM5 21h14"/>',
 'search':'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
 'glasses':'<circle cx="7" cy="12" r="5"/><circle cx="17" cy="12" r="5"/><path d="M12 12h0M2 12l1-5m19 5-1-5"/>',
 'sunglasses':'<path d="M2 8h20l-1 6c-1 3-6 4-8 0l-1-2-1 2c-2 4-7 3-8 0zM2 8l2-3m18 3-2-3" fill="none"/><path d="m5 10 3 3m8-3 3 3"/>',
 'glasses-tool':'<circle cx="7" cy="11" r="4"/><circle cx="17" cy="11" r="4"/><path d="M11 11h2M4 19h16m-8-4v4"/>',
 'eye':'<path d="M2 12c3-5 6-7 10-7s7 2 10 7c-3 5-6 7-10 7s-7-2-10-7z"/><circle cx="12" cy="12" r="3"/>',
 'contactlens':'<ellipse cx="12" cy="12" rx="10" ry="5"/><path d="M2 12c2 6 6 9 10 9s8-3 10-9M8 11c2-1 6-1 8 0"/>',
 'tooth':'<path d="M12 5c-7-6-12 0-8 8l3 8c1 2 3 0 3-4s4-4 4 0 2 6 3 4l3-8c4-8-1-14-8-8z"/>',
 'tooth-shine':'<path d="M11 6C4 1 1 7 5 14l3 7c1 2 3 0 3-4s3-4 3 0 2 6 3 4l2-7M18 2v8m-4-4h8"/>',
 'tooth-implant':'<path d="M5 8c-2-6 6-8 7-3 1-5 9-3 7 3l-2 4H7zM10 12v10m4-10v10M8 15h8m-7 4h6"/>',
 'tooth-gum':'<path d="M3 4c2-3 5-1 9 1 4-2 7-4 9-1 2 4-2 9-4 12l-2-4c-2-2-4-2-6 0l-2 4C5 13 1 8 3 4zM2 19q5-4 10 0t10 0"/>',
 'xray':'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 7c-3 3 0 7 1 11l3-5 3 5c1-4 4-8 1-11-2-2-3 0-4 0s-2-2-4 0z"/>',
 'ems':'<path d="M12 2 6 13h5l-1 9 8-12h-5l1-8z"/>',
 'kettlebell':'<path d="M8 10V7a4 4 0 0 1 8 0v3M5 10c-2 2-2 5-1 8 1 3 4 4 8 4s7-1 8-4c1-3 1-6-1-8z"/>',
 'sandal':'<path d="M3 16c5-1 7-5 10-9l7 7 1 5H3zM8 12l6 4m-3-7 6 5M3 19h18"/>',
 'knit':'<path d="m8 3 4 3 4-3 6 6-4 4-2-2v10H8V11l-2 2-4-4zM10 15l4 4m0-4-4 4"/>',
 'coat':'<path d="m8 3 4 3 4-3 6 6-4 4-2-2v10H8V11l-2 2-4-4zM12 6v15m-4-18 4 7 4-7"/>',
 'praline':'<rect x="3" y="6" width="8" height="8" rx="3"/><rect x="13" y="10" width="8" height="8" rx="3"/><path d="m6 9 2 2m8 3 2 2"/>',
 'chocolate':'<rect x="4" y="2" width="16" height="20" rx="1"/><path d="M12 2v20M4 8h16M4 15h16"/>',
 'candy':'<rect x="7" y="7" width="10" height="10" rx="2"/><path d="m7 9-5-3v12l5-3m10-6 5-3v12l-5-3"/>',
 'wafer':'<path d="m5 17 10-12 5 4-10 12zM7 15l5 4m-2-7 5 4m-2-7 5 4"/>',
 'bankcard':'<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 9h20M6 15h5"/>',
 'mobile':'<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M10 5h4m-3 14h2"/>',
 'razor':'<path d="M5 3h14v5H5zM10 8v3l-2 2v8h8v-8l-2-2V8M7 5h10"/>',
 'hairdryer':'<path d="M3 7h12l5 3v5H8L3 12zM9 15l2 6h4l-1-6M20 10h2v5h-2"/>',
 'washer':'<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M4 7h16M7 4h3m5 0h2"/><circle cx="12" cy="14" r="5"/><path d="M7.5 14q2-2 4.5 0t4.5 0"/>',
 'dryer':'<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M4 7h16M7 4h3m5 0h2"/><circle cx="12" cy="14" r="5"/><path d="M10 18c-2-3 3-4 0-7m4 7c-2-3 3-4 0-7"/>',
 'blood':'<path d="M12 2C8 8 4 11 4 16a8 8 0 0 0 16 0c0-5-4-8-8-14zM8 16a4 4 0 0 0 4 4"/>',
 'testtube':'<path d="M9 3h6m-5 0v11l-4 5a2 2 0 0 0 2 3h8a2 2 0 0 0 2-3l-4-5V3M8 17h8"/>',
 'specimen':'<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M4 3h16v3H4zM8 11h8m-8 4h6"/>',
 'breath':'<path d="M11 4v8h2V4M11 10C7 8 3 12 3 18c0 3 5 4 8 1v-5m2-4c4-2 8 2 8 8 0 3-5 4-8 1v-5"/>',
 'home':'<path d="m3 11 9-8 9 8M5 10v11h14V10M10 21v-7h4v7"/>',
 'hammam':'<path d="M3 15h18v2a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4zM7 12c-3-3 3-4 0-7m5 7c-3-3 3-4 0-7m5 7c-3-3 3-4 0-7"/>',
 'massage':'<path d="M3 14h18v4H3zM5 18v3m14-3v3M5 14V9h5m5 5v-2a3 3 0 0 0-3-3h-2"/><circle cx="7" cy="7" r="2"/>',
 'face':'<path d="M6 9c0-6 12-6 12 0v5c0 4-3 7-6 7s-6-3-6-7zM8 11h2m4 0h2m-5 5h2M4 5l1-2m15 2-1-2"/>',
 'nails':'<path d="M5 12V6a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v7l2-2a1.7 1.7 0 0 1 2 2l-4 5a4 4 0 0 1-3 2H9a4 4 0 0 1-4-4z"/>',
 'hair':'<circle cx="6" cy="18" r="3"/><circle cx="18" cy="18" r="3"/><path d="M8 16 19 3M16 16 5 3M12 9l2 3"/>',
 'yoga':'<circle cx="12" cy="4" r="2"/><path d="M12 7v7m-5-4 5-2 5 2m-10 4-4 4 9 2 9-2-4-4M7 14h10"/>',
 'dance':'<circle cx="12" cy="4" r="2"/><path d="m3 9 9 2 8-5M12 7v8m0 0-7 6m7-6 7 6"/>',
 'shoe-flat':'<path d="M3 14c5 1 7-2 9-7l5 6 4 2v4H3zM3 19h18"/>',
 'shoe-heel':'<path d="M3 10c6 0 6 8 11 8h7v3H12l-4-4v4H5v-9z"/>',
 'boot':'<path d="M6 3h7v10l7 3v4H4v-5l2-3zM4 20h16"/>',
 'food-bag':'<path d="M5 6h14l2 15H3zM8 8V5a4 4 0 0 1 8 0v3M12 12v6m0-2 4-4m-4 4-4-4"/>',
 'grain':'<path d="M12 22V3m0 6c-6 0-7-5-7-5 5 0 7 5 7 5Zm0 5c-6 0-7-5-7-5 5 0 7 5 7 5Zm0-5c6 0 7-5 7-5-5 0-7 5-7 5Zm0 5c6 0 7-5 7-5-5 0-7 5-7 5Z"/>',
 'bottle':'<path d="M9 3h6v5l3 3v10H6V11l3-3zM9 3h6M9 14h6m-6 4h6"/>',
 'cosmetics':'<path d="M3 12h8v9H3zM5 12V8h4v4m5-7h6v16h-6zM14 5V3h6v2M5 16h4"/>',
 'van':'<path d="M3 7h15l3 5v7H3zM12 7v7m-9 0h18"/><circle cx="7" cy="19" r="2" fill="#fffdf7"/><circle cx="17" cy="19" r="2" fill="#fffdf7"/>',
 'suv':'<path d="M3 12l3-6h10l4 6 1 2v5H3zM6 12h14M11 6v6"/><circle cx="7" cy="19" r="2" fill="#fffdf7"/><circle cx="17" cy="19" r="2" fill="#fffdf7"/>',
 'bowling':'<path d="M8 3h4v5c0 2 3 4 3 8a4.5 4.5 0 0 1-9 0c0-4 2-6 2-8zM8 8h4"/><circle cx="18" cy="17" r="4"/><path d="M17 15h.1m2 0h.1m-1 2h.1"/>',
 'gift':'<path d="M4 9h16v12H4zM3 6h18v4H3zM12 6v15M12 6c-9 0-6-6-2-3l2 3Zm0 0c9 0 6-6 2-3l-2 3Z"/>',
 'icecream':'<path d="M5 12h14l-7 10zM5 12a7 7 0 0 1 14 0Z"/><path d="m8 16 5 3m2-4-5 4"/>',
 'perfume':'<rect x="5" y="9" width="14" height="12" rx="3"/><path d="M9 9V5h6v4M10 5V3h4v2M9 13h6m-6 4h6"/>',
 'makeup':'<path d="M4 12h7v9H4zm2 0V6l3-3v9m6 0h6v9h-6zM15 12V8a3 3 0 0 1 6 0v4"/>',
 'clothes':'<path d="m8 4 4 2 4-2 5 4-3 4-2-1v10H8V11l-2 1-3-4z"/>',
 'denim':'<path d="M6 3h12l2 18h-7l-1-11-1 11H4zM6 7h12M9 7l1 3m5-3-1 3"/>',
 'watch':'<rect x="7" y="7" width="10" height="10" rx="3"/><path d="M9 7V2h6v5m-6 10v5h6v-5m-3-7v3h3"/>',
 'jewelry':'<path d="m7 4 5 6 5-6 5 5-10 12L2 9zM2 9h20M12 10v11"/>',
}
def _esc(v):return html.escape(str(v),quote=True)
def _url(v):
 u=urlsplit(v);assert u.scheme=='https' and u.hostname and not u.username and not u.password,v
def _icon(key,location):
 if key.startswith('line:'):
  k=key.removeprefix('line:');p=LINE.get(k) or HOTEL_ICON.get(k);assert p,k
  return '<svg viewBox="0 0 24 24" fill="none" stroke="#226b62" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'+p+'</svg>'
 if key.startswith('food:'):return food_icon(location,key.removeprefix('food:'))
 assert key in location.icons and key!='generic' or key in PROFILE_ICONS,key
 return location.icon(key)
def render(s,d,j,location):
 p=RECORDS.get(d['slug'])
 if not p:return s
 # Every profile is manually checked against named primary sources.
 assert p['name']==d['name'] and len(p['rows'])>=3 and len(p['sources'])>=1,d['slug']
 assert not d.get('mavenueChildSlug') and 'id="restaurant-offerings-overview"' not in s and 'id="at-this-location"' not in s,d['slug']
 for source in p['sources']:_url(source)
 assert p['link'] in p['sources'];rows=[]
 for row in p['rows']:
  assert len(row['title'])==4 and len(row['detail'])==4 and all(s.strip() for s in row['title']+row['detail'])
  rows.append('<li>'+_icon(row['icon'],location)+'<div><span>'+_esc(row['title'][j])+'</span><small class="restaurant-family-examples">'+_esc(row['detail'][j])+'</small></div></li>')
 label=LABEL[j];link=CATALOG[j] if p.get('catalogue') else WEBSITE[j]
 subtitle=''
 if p.get('catalogue'):
  subtitle='<p class="restaurant-offering-note">'+_esc(('Les collections et disponibilités varient en boutique.','Collections and availability vary by store.','تختلف التشكيلات والتوفر حسب المتجر.','Las colecciones y disponibilidad varían según la tienda.')[j])+'</p>'
 block=f'<section id="service-offerings-overview" class="information-section mav-location restaurant-offering-overview service-offering-overview"><div class="mav-location-title"><h2>{_esc(label)}</h2><div class="restaurant-family-source"><a href="{_esc(p["link"])}" target="_blank" rel="noopener noreferrer">{_esc(link)}</a></div></div>{subtitle}<ul class="mav-location-offerings restaurant-family-grid" aria-label="{_esc(label)}">{"".join(rows)}</ul></section>'
 s,n=re.subn(r'(<div class="info-columns">)',lambda m:block+m[1],s,count=1);assert n==1,d['slug']
 s,n=re.subn(r'(<nav class="section-nav"[^>]*>.*?<a href="#about">.*?</a>)',lambda m:m[1]+f'<a href="#service-offerings-overview">{_esc(label)}</a>',s,count=1,flags=re.S);assert n==1,d['slug']
 for css in ['<link rel="stylesheet" href="/assets/m-avenue/profile-location.css?v=2">','<link rel="stylesheet" href="/assets/restaurant-illustrated-offerings.css?v=2">']:
  if css not in s:s=s.replace('</head>',css+'</head>',1)
 return s
