"""Specific verified offerings and relevant nearby M Avenue places, not global stock."""
from pathlib import Path
import json,re,html
from urllib.parse import urlsplit
LANG=('fr','en','ar','es')
COPY={
 'fr':('Ce que vous trouverez','Produits et services','Local','Plan officiel de M Avenue','Fiche M Avenue','Autres adresses à M Avenue','Voir les autres enseignes','Site de la marque','Localisateur de boutiques','Catalogue de la marque','Site officiel'),
 'en':('What you’ll find','Products and services','Unit','Official M Avenue plan','M Avenue listing','Also at M Avenue','Explore other establishments','Brand website','Store locator','Brand catalogue','Official website'),
 'ar':('ما ستجده هنا','المنتجات والخدمات','رقم المحل','المخطط الرسمي لإم أفنيو','صفحة إم أفنيو','أماكن أخرى في إم أفنيو','استكشف المؤسسات الأخرى','موقع العلامة التجارية','محدد مواقع المتاجر','كتالوج العلامة التجارية','الموقع الرسمي'),
 'es':('Qué encontrarás','Productos y servicios','Local','Plano oficial de M Avenue','Ficha de M Avenue','También en M Avenue','Explorar otros establecimientos','Sitio de la marca','Localizador de tiendas','Catálogo de la marca','Sitio oficial'),
}
# These exact published links were verified from first-party branch/local catalogue
# evidence in the prior 71/28 profile audit. A national or regional catalogue is
# explicitly labeled as such, never as branch inventory.
EXTRA_BRAND={
 '11849':('catalog','https://www.adidas.co.ma/fr'),
 '13346':('catalog','https://shop.mango.com/ma/fr'),
 '13749':('brand','https://www.nectarome.com/'),
 '15530':('catalog','https://www.cotebougie.com/fr/285-diffuseurs-en-ceramique'),
 '15643':('brand','https://www.samsung.com/n_africa/'),
 '15590':('locator','https://safari.ma/stores'),
 '15595':('locator','https://safari.ma/stores'),
}
# Exact category-specific links already validated in original source audit.
# None is represented as an on-site inventory or current stock page.
CATEGORY_CATALOGUES={
 ('11849','shoes'):'https://www.adidas.co.ma/fr/shoes',
 ('13346','womenswear'):'https://shop.mango.com/ma/fr/h/femme',
 ('12055','jewellery'):'https://www.calirra.com/bijoux',
 ('15568','kaftans'):'https://maisonfatim.com/caftan',
 ('15617','womenswear'):'https://variations.ma/categorie-produit/gerard-darel/',
}
LOCATORS={'13460','15612','15504','15523','15573','13257','13760','15279','13251','13682','13658','15584'}
NOT_PRIMARY={'15600','13754'} # distributor announcement or France-only catalogue; preserved in editorial links.
# Supplements from the source-verified editorial rows of the existing 101
# profile audit, not generated stock. 'catalogue' identifies brand-wide or
# published range categories; unqualified values have explicit branch evidence.
PROFILE_SUPPLEMENT={
 '10858':(['visual-arts','robotics','dance','music','theatre','workshops'],[]),
 '13690':(['womenswear','kaftans','accessories','bags','jewellery'],[]),
 '15595':(['fashion'],[]),
 '15568':(['takchitas','eveningwear','design-appointments','fittings'],[]),
 '15617':([],['jeans','leather-goods','bags']),
 '13257':(['computers','phones','tablets','tech-accessories'],[]),
 '15314':(['property-buying','property-rental','property-selling'],[]),
 '15279':(['coffee'],[]),
 '13118':(['mezze','steak','salads'],[]),
 '13251':([],['gift-boxes']),
 '13107':(['kebab','shawarma'],[]),
 '15284':(['liege-waffles','waffines','savoury-waffles'],[]),
 '12055':([],['jewellery','rings','necklaces','bracelets','earrings']),
 '15600':([],['menswear','womenswear','jeans','underwear','shoes','accessories']),
 '13864':(['fashion'],[]),
 '15536':(['nightwear'],[]),
 '13847':(['womenswear'],[]),
 '15497':(['oud-incense','amber-fragrance','floral-fragrance'],[]),
}
ADDITIONAL_LABELS={
 'visual-arts':('Arts visuels','Visual arts','الفنون البصرية','Artes visuales'),
 'robotics':('Robotique','Robotics','الروبوتات','Robótica'),
 'dance':('Danse','Dance','الرقص','Danza'),
 'music':('Musique','Music','الموسيقى','Música'),
 'workshops':('Ateliers','Workshops','ورشات','Talleres'),
 'takchitas':('Takchitas','Takchitas','تكشيطات','Takchitas'),
 'eveningwear':('Tenues de soirée','Eveningwear','ملابس السهرة','Ropa de noche'),
 'design-appointments':('Consultations couture','Couture consultations','استشارات الخياطة الراقية','Consultas de alta costura'),
 'fittings':('Essayages','Fittings','أخذ القياسات والتجربة','Pruebas de ropa'),
 'computers':('Ordinateurs','Computers','حواسيب','Ordenadores'),
 'tablets':('Tablettes','Tablets','أجهزة لوحية','Tabletas'),
 'tech-accessories':('Accessoires numériques','Tech accessories','ملحقات الأجهزة','Accesorios tecnológicos'),
 'property-buying':('Achat immobilier','Property purchase','شراء العقار','Compra de inmuebles'),
 'property-rental':('Location immobilière','Property rental','كراء العقار','Alquiler de inmuebles'),
 'property-selling':('Vente immobilière','Property sales','بيع العقار','Venta de inmuebles'),
 'mezze':('Mezzés','Mezze','مقبلات المزة','Mezze'),
 'salads':('Salades','Salads','سلطات','Ensaladas'),
 'wraps':('Wraps','Wraps','لفائف','Wraps'),
 'bowls':('Bowls','Bowls','أطباق الباول','Boles'),
 'kabsa':('Kabsa','Kabsa','كبسة','Kabsa'),
 'mandi':('Mandi','Mandi','مندي','Mandi'),
 'gift-boxes':('Coffrets cadeaux','Gift boxes','علب الهدايا','Cajas de regalo'),
 'kebab':('Kebabs','Kebabs','كباب','Kebabs'),
 'shawarma':('Shawarma','Shawarma','شاورما','Shawarma'),
 'liege-waffles':('Gaufres de Liège','Liège waffles','وافل لييج','Gofres de Lieja'),
 'waffines':('Waffines','Waffines','وافين','Waffines'),
 'savoury-waffles':('Gaufres salées','Savoury waffles','وافل مالح','Gofres salados'),
 'necklaces':('Colliers','Necklaces','قلائد','Collares'),
 'underwear':('Sous-vêtements','Underwear','ملابس داخلية','Ropa interior'),
 'amber-fragrance':('Notes ambrées','Amber fragrances','عطور عنبرية','Fragancias ambaradas'),
 'floral-fragrance':('Notes florales','Floral fragrances','عطور زهرية','Fragancias florales'),
}
# Additional category pictograms follow the existing solid/duotone venue icon
# palette; icons label an offering category and do not indicate actual stock.
PROFILE_ICONS={
 'tacos':'<path d="M3 29a17 17 0 0 1 34 0z" fill="#efb140" stroke="#a5682d" stroke-width="2"/><path d="M7 25q3-13 13-13 10 0 13 13z" fill="#326e55"/><path d="M8 24q5-7 12 0 6-7 12 0v5H8z" fill="#d65b45"/><path d="M4 29a16 16 0 0 1 32 0z" fill="#efb140"/><circle cx="13" cy="27" r="1.5" fill="#a5682d"/><circle cx="24" cy="22" r="1.5" fill="#a5682d"/>',
 'crepes':'<path d="M3 8q18-8 34 0L20 37z" fill="#efb140"/><path d="M20 5 37 8 20 37 11 22z" fill="#d69848"/><path d="M4 9q13 4 25-2M11 18l7 3m6-7 5 2" stroke="#b57a39" stroke-width="2" fill="none" stroke-linecap="round"/>',
 'brunch':'<circle cx="20" cy="20" r="18" fill="#277d71"/><circle cx="20" cy="20" r="14" fill="#fffdf7"/><path d="M10 15c2-7 12-6 14 0 5 6-3 13-9 10s-8-4-5-10z" fill="#f3e7d0"/><circle cx="17" cy="17" r="4" fill="#efb140"/><rect x="23" y="18" width="10" height="9" rx="3" fill="#ce553d"/>',
 'breakfast':'<path d="M3 19h17v11c0 6-17 6-17 0z" fill="#277d71"/><path d="M20 20h3a5 5 0 0 1-3 9" stroke="#192d28" stroke-width="3" fill="none"/><path d="M26 10q8-2 12 9l-10 15-7-6q10-2 5-18z" fill="#efb140"/><path d="M29 15l4 4m-7 1 4 5m-6 1 3 3" stroke="#bd8835" stroke-width="2"/>',
 'wraps':'<path d="M6 4q12-4 19 2l12 24-20 8z" fill="#efb140"/><path d="m6 4 13-1 6 3-11 13z" fill="#326e55"/><path d="m9 6 4 5 6-6m-2 13 10-7" stroke="#d65b45" stroke-width="3" fill="none"/><path d="m17 38 20-8-14-12z" fill="#d69848"/>',
 'bowls':'<ellipse cx="20" cy="12" rx="17" ry="7" fill="#326e55"/><path d="M3 13h34q0 20-17 23T3 13z" fill="#277d71"/><path d="M9 10q5-5 11 1 5-5 11-1" stroke="#efb140" stroke-width="4" fill="none"/><path d="M11 30h18" stroke="#b8dbd2" stroke-width="3"/>',
 'salads':'<path d="M3 17h34q0 20-17 20T3 17z" fill="#277d71"/><path d="M6 19q-4-7 4-9 0-9 8-5 6-7 10 2 9-1 8 12z" fill="#4a8f5c"/><circle cx="14" cy="13" r="4" fill="#d65b45"/><circle cx="27" cy="12" r="3" fill="#efb140"/>',
 'mezze':'<circle cx="20" cy="20" r="18" fill="#277d71"/><circle cx="20" cy="20" r="14" fill="#fffdf7"/><circle cx="14" cy="15" r="6" fill="#efb140"/><circle cx="26" cy="17" r="6" fill="#d65b45"/><circle cx="18" cy="26" r="5" fill="#326e55"/>',
 'kebab':'<path d="m5 35 30-30" stroke="#192d28" stroke-width="3" stroke-linecap="round"/><rect x="8" y="22" width="12" height="9" rx="3" transform="rotate(-45 14 26)" fill="#9c533c"/><rect x="16" y="14" width="12" height="9" rx="3" transform="rotate(-45 22 18)" fill="#d65b45"/><rect x="24" y="6" width="12" height="9" rx="3" transform="rotate(-45 30 10)" fill="#9c533c"/>',
 'shawarma':'<rect x="18" y="3" width="4" height="35" rx="2" fill="#192d28"/><path d="M8 9q12-8 24 0l-4 25H12z" fill="#9c533c"/><path d="M10 14h20M12 21h16M13 28h14" stroke="#d7795d" stroke-width="3" stroke-linecap="round"/>',
 'accessories':'<path d="M7 16h26l4 20H3z" fill="#277d71"/><path d="M13 18v-6a7 7 0 0 1 14 0v6" stroke="#192d28" stroke-width="4" fill="none" stroke-linecap="round"/><rect x="16" y="23" width="8" height="4" rx="1" fill="#efb140"/>',
 'sports-goods':'<path d="M13 12V8a7 7 0 0 1 14 0v4h-5V8a2 2 0 0 0-4 0v4z" fill="#192d28"/><path d="M20 11c-8 0-15 9-15 17 0 7 6 10 15 10s15-3 15-10c0-8-7-17-15-17z" fill="#277d71"/><path d="M12 26c0-5 3-9 7-11" stroke="#b8dbd2" stroke-width="3" stroke-linecap="round" fill="none"/>',
 'menswear':'<path d="M7 4h26l-5 11 8 21H4l8-21z" fill="#277d71"/><path d="m14 4 6 8 6-8-6 28z" fill="#fffdf7"/><path d="m20 12 3 6-3 12-3-12z" fill="#d65b45"/>',
 'womenswear':'<path d="m13 3 7 5 7-5 5 11-7 6 10 17H5l10-17-7-6z" fill="#d65b45"/><path d="M15 20h10v4H15z" fill="#efb140"/>',
 'kidswear':'<path d="m12 6 8 5 8-5 8 7-4 8-5-3v18H13V18l-5 3-4-8z" fill="#efb140"/><path d="m15 8 5 5 5-5" stroke="#fffdf7" stroke-width="3" fill="none"/><circle cx="23" cy="21" r="3" fill="#277d71"/>',
 'bags':'<path d="M6 17h28l3 20H3z" fill="#d65b45"/><path d="M13 18v-6a7 7 0 0 1 14 0v6" stroke="#192d28" stroke-width="4" fill="none"/><rect x="15" y="24" width="10" height="5" rx="2" fill="#efb140"/>',
 'luggage':'<rect x="8" y="10" width="24" height="26" rx="5" fill="#277d71"/><path d="M16 10V4h8v6" stroke="#192d28" stroke-width="3" fill="none"/><path d="M13 15v16m7-16v16m7-16v16" stroke="#b8dbd2" stroke-width="2"/><circle cx="12" cy="36" r="2" fill="#192d28"/><circle cx="28" cy="36" r="2" fill="#192d28"/>',
 'watches':'<path d="M15 2h10l2 11-2 25H15l-2-25z" fill="#277d71"/><circle cx="20" cy="20" r="13" fill="#efb140"/><circle cx="20" cy="20" r="10" fill="#fffdf7"/><path d="M20 13v7l5 4" stroke="#192d28" stroke-width="2.5" stroke-linecap="round" fill="none"/>',
 'office':'<rect x="2" y="14" width="36" height="6" rx="2" fill="#277d71"/><path d="M7 20h5v17H7zm21 0h5v17h-5z" fill="#192d28"/><rect x="14" y="3" width="19" height="13" rx="2" fill="#7cb6c1" stroke="#192d28" stroke-width="2"/><path d="M20 16h8v4h-8z" fill="#efb140"/>',
 'coworking':'<rect x="2" y="24" width="36" height="5" rx="2" fill="#277d71"/><circle cx="11" cy="9" r="5" fill="#efb140"/><circle cx="29" cy="9" r="5" fill="#d65b45"/><path d="M3 22v-3a8 8 0 0 1 16 0v3zm18 0v-3a8 8 0 0 1 16 0v3z" fill="#192d28"/><path d="M6 29h5v8H6zm23 0h5v8h-5z" fill="#192d28"/>',
 'meeting-room':'<ellipse cx="20" cy="22" rx="13" ry="9" fill="#277d71"/><circle cx="20" cy="5" r="4" fill="#efb140"/><circle cx="5" cy="20" r="4" fill="#d65b45"/><circle cx="35" cy="20" r="4" fill="#efb140"/><circle cx="20" cy="36" r="4" fill="#192d28"/>',
 'visitor-info':'<circle cx="20" cy="20" r="17" fill="#277d71"/><circle cx="20" cy="10" r="3" fill="#fffdf7"/><path d="M17 16h6v15h-6z" fill="#fffdf7"/>',
 'dry-cleaning':'<path d="M19 11a5 5 0 1 1 6-5c0 3-5 5-5 8v3l17 11v5H3v-5l17-11" stroke="#192d28" stroke-width="3" fill="#277d71" stroke-linejoin="round"/><path d="M10 28h20" stroke="#b8dbd2" stroke-width="3"/>',
}
def e(s):return html.escape(str(s),quote=True)
class LocationContent:
 def __init__(self,root):
  a=root/'public/assets/m-avenue'
  def js(name):
   s=(a/name).read_text();return json.loads(re.search(r'(\{.*\})\s*;?\s*$',s,re.S)[1])
  self.data=json.loads((root/'catalog/m_avenue_data.json').read_text())
  i=js('intent-data.js');self.labels=i['labels'];self.records=i['records']
  self.labels.update({k:dict(zip(LANG,v)) for k,v in ADDITIONAL_LABELS.items()})
  self.marks=js('logo-variants.js')
  finder=(a/'finder.js').read_text()
  mini=finder.split('const mini={',1)[1].split('};',1)[0]
  self.icons=dict(re.findall(r"(?m)^\s*([a-z]+):'([^']*)'",mini))
  art=finder.split('const artFor=(id)=>',1)[1].split('return Object.keys(groups)',1)[0]
  self.art={k:v for v,group in re.findall(r'([a-z]+):\[([^\]]*)\]',art) for k in re.findall(r"'([^']+)'",group)}
  assert len(self.icons)>=19 and 'generic' in self.icons
  self.by={str(x.get('officialId','cote-sud')):x for x in self.data if not x.get('offsite') and not x.get('supplemental') and x.get('officialId')!=14523}
  assert len(self.by)==99
 def leaves(self,k,include_catalogue=True):
  rec=self.records[k];item=self.by[k];assert rec['name']==item['name'],k
  base=[p[-1] for p in rec['paths'] if len(p)>=2 and p[-1] in self.labels]
  branch,cat=PROFILE_SUPPLEMENT.get(k,([],[]))
  return list(dict.fromkeys(base+branch+(cat if include_catalogue else [])))
 def label(self,k,l):return self.labels[k][l]
 def icon(self,key):
  if key in PROFILE_ICONS:return '<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false">'+PROFILE_ICONS[key]+'</svg>'
  aliases={'visual-arts':'arts','robotics':'technology','dance':'arts','music':'arts','workshops':'arts','takchitas':'fashion','eveningwear':'fashion','design-appointments':'fashion','fittings':'fashion','computers':'technology','tablets':'technology','tech-accessories':'technology','property-buying':'home','property-rental':'home','property-selling':'home','mezze':'dining','salads':'dining','wraps':'burger','bowls':'dining','kabsa':'dining','mandi':'dining','gift-boxes':'dessert','shawarma':'burger','liege-waffles':'dessert','waffines':'dessert','savoury-waffles':'dessert','necklaces':'jewellery','underwear':'fashion','amber-fragrance':'beauty','floral-fragrance':'beauty'}
  art=key if key in self.icons else aliases.get(key,self.art.get(key,'generic'))
  if art not in self.icons:art='generic'
  return '<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false">'+self.icons[art]+'</svg>'
 def related(self,k):
  item=self.by[k];ours=set(self.leaves(k,False));scores=[]
  for key,other in self.by.items():
   if k==key or other.get('former') or other['category']!=item['category']:continue
   common=ours&set(self.leaves(key,False))
   if common:scores.append((-len(common),other['name'].casefold(),key,sorted(common)))
  return sorted(scores)[:3]
 def brand_link(self,d,j):
  key=d['officialId'];t=COPY[LANG[j]]
  if key in EXTRA_BRAND:
   kind,url=EXTRA_BRAND[key]
  else:
   url=d.get('website') or ''
   if key in NOT_PRIMARY or not url or urlsplit(url).hostname in ('m-avenue.ma','www.m-avenue.ma'):return None
   # Only actual previously reviewed first-party website field, not arbitrary logos or search results.
   kind='locator' if key in LOCATORS else 'brand' if self.by[key]['category']=='shopping' else 'official'
  return (url, t[{'brand':7,'locator':8,'catalog':9,'official':10}[kind]])
 def hero(self,s,d,j):
  loc=LANG[j];t=COPY[loc];item=self.by[d['officialId']]
  # Preserve the exact existing title, type, address and stat, and actual verified artwork.
  # Move existing About prose into the masthead so the branch purpose is visible on first screen;
  # do not duplicate it in the editorial body. Keep additional original About details.
  about=re.search(r'<section\b[^>]*\bid="about"[^>]*>(.*?)</section>',s,re.S)
  assert about,d['name']
  desc=re.search(r'<p class="description">(.*?)</p>',about[1],re.S)
  assert desc,d['name']
  lead=f'<p class="mav-profile-lead" id="about">{desc[1]}</p>'
  remaining=about[1][:desc.start()]+about[1][desc.end():]
  if re.fullmatch(r'\s*<h2[^>]*>.*?</h2>\s*',remaining,re.S):replacement=''
  else:replacement=about[0].replace('id="about"','id="profile-details"',1).replace(desc[0],'',1)
  s=s[:about.start()]+replacement+s[about.end():]
  m=re.search(r'<div class="place-heading"([^>]*)><div>(.*?)</div><div class="contact-actions">(.*?)</div></div>',s,re.S)
  assert m,d['name']
  identity=m[2];art=re.search(r'<img class="mav-profile-brand"[^>]*>',identity);logo=''
  if art:
   logo='<div class="mav-brand-lockup">'+art[0]+'</div>'
   identity=identity[:art.start()]+identity[art.end():]
  actions=m[3]
  old=d.get('website')
  if old:
   actions=re.sub(r'<a\b[^>]*href="'+re.escape(e(old))+r'"[^>]*>.*?</a>','',actions,count=1,flags=re.S)
  if item.get('former'):
   from m_avenue_current_rooftop import CURRENT,LABELS
   actions=''
   url,label=item['replacement'][loc],CURRENT[j]
   identity=re.sub(r'<p class="place-type">.*?</p>',lambda _:f'<p class="place-type">{e(LABELS[j])}</p>',identity,count=1,flags=re.S)
  else:
   brand=self.brand_link(d,j)
   url,label=brand if brand else (item['source'],t[4])
  target='' if item.get('former') else ' target="_blank" rel="noopener noreferrer"'
  actions+=f'<a class="action-secondary mav-brand-action" href="{e(url)}"{target}>{e(label)}</a>'
  hero=f'<div class="place-heading mav-profile-header"{m[1]}><div class="mav-profile-intro{" has-brand" if logo else ""}">{logo}<div class="mav-profile-identity">{identity}{lead}</div></div><div class="contact-actions">{actions}</div></div>'
  s=s[:m.start()]+hero+s[m.end():]
  # Accurate operator label in contact details even if source website was an operator listing.
  if old and urlsplit(old).hostname in ('m-avenue.ma','www.m-avenue.ma'):
   s=re.sub(r'(<div class="detail-row"><dt>)[^<]*(</dt><dd><a\b[^>]*href="'+re.escape(e(old))+r'")',lambda m:m[1]+e(t[4])+m[2],s,count=1)
  return s
 def render(self,d,j):
  key=d['officialId'];loc=LANG[j];t=COPY[loc];item=self.by[key]
  leaves=self.leaves(key)
  match=re.match(r'\s*([LN]\s*\d+(?:\s*/\s*[LN]\s*\d+)?)\s*,',d['address'],re.I)
  unit=f'<div class="mav-location-unit"><span>{e(t[2])}</span><strong>{e(match[1])}</strong></div>' if match else ''
  catalogue_only=set(PROFILE_SUPPLEMENT.get(key,([],[]))[1])-set(self.leaves(key,False))
  tags=''.join(f'<li>{self.icon(x)}<div><span>{e(self.label(x,loc))}</span>'+ (f'<a href="{e(CATEGORY_CATALOGUES[key,x])}" target="_blank" rel="noopener noreferrer">{e(t[9])}</a>' if (key,x) in CATEGORY_CATALOGUES else f'<small>{e(t[9])}</small>' if x in catalogue_only else '')+'</div></li>' for x in leaves)
  offers=(f'<ul class="mav-location-offerings" aria-label="{e(t[1])}">{tags}</ul>') if tags else ''
  links=f'<div class="mav-location-plan">{unit}<a href="{e(item["source"])}" target="_blank" rel="noopener noreferrer">{e(t[4])}</a><a href="https://m-avenue.ma/plan/" target="_blank" rel="noopener noreferrer">{e(t[3])}</a></div>'
  related=[]
  for _,_,k,common in self.related(key):
   other=self.by[k];shared=' · '.join(self.label(x,loc) for x in common)
   mark=self.marks.get(k)
   art=f'<img src="{e(mark["asset"])}" alt="" aria-hidden="true" loading="lazy" decoding="async" width="56" height="38">' if mark else ''
   related.append(f'<li><a href="{e(other["local"][loc])}">{art}<div><strong>{e(other["name"])}</strong><span>{e(shared)}</span></div><span class="mav-related-arrow" aria-hidden="true">→</span></a></li>')
  related_html=f'<div class="mav-location-related"><h3>{e(t[5])}</h3><ul>{"".join(related)}</ul></div>' if related else ''
  parent=item['local'][loc].rsplit('/',2)[0]+'/'
  location=f'<section id="at-this-location" class="information-section mav-location"><div class="mav-location-title"><h2>{e(t[0])}</h2><a href="{e(parent)}">{e(t[6])}</a></div><div class="mav-location-columns">{offers}{links}</div></section>'
  return location,related_html
 def enrich(self,s,d,j):
  s=self.hero(s,d,j)
  if self.by[d['officialId']].get('former'):
   return s.replace('</head>','<link rel="stylesheet" href="/assets/m-avenue/profile-location.css?v=2"></head>',1)
  body,related=self.render(d,j)
  # The practical overview sits directly below the profile actions, before longer editorial content.
  s,n=re.subn(r'(<div class="info-columns">)',lambda m:body+m[1],s,count=1)
  assert n==1,d['name']
  if related:
   s,n=re.subn(r'(<section id="reviews")',lambda m:related+m[1],s,count=1)
   assert n==1,d['name']
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/m-avenue/profile-location.css?v=2"></head>',1)
  s=re.sub(r'(<nav class="section-nav"[^>]*>.*?<a href="#about">.*?</a>)',lambda m:m[1]+f'<a href="#at-this-location">{e(COPY[LANG[j]][0])}</a>',s,count=1,flags=re.S)
  return s
