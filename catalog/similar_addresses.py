"""Related establishments based on compatible type, verified products and verified location."""
import html,math,re,unicodedata
HEAD=['Adresses similaires','Similar places','أماكن مماثلة','Lugares similares']
NEAR=['Adresses similaires à proximité','Similar places nearby','أماكن مماثلة بالجوار','Lugares similares cercanos']
MORE=['Toutes les adresses','All places','جميع العناوين','Ver todos los lugares']
MORE_BY_CATEGORY={
 'restaurant':['Tous les restaurants','All restaurants','جميع المطاعم','Todos los restaurantes'],
 'hotel':['Tous les hôtels','All hotels','جميع الفنادق','Todos los hoteles'],
 'shop':['Toutes les boutiques','All shops','جميع المتاجر','Todas las tiendas'],
 'cafe':['Tous les cafés et pâtisseries','All cafés and bakeries','جميع المقاهي والمخابز','Todos los cafés y pastelerías'],
 'culture':['Art & culture','Art & culture','الفن والثقافة','Arte y cultura'],
 'health':['Santé','Healthcare','الصحة','Salud'],
 'night':['Sortir à Guéliz','Nightlife','السهر والخروج','Ocio nocturno'],
 'cowork':['Espaces de coworking','Coworking spaces','فضاءات العمل المشترك','Espacios de coworking'],
 'wellness':['Bien-être et sport','Fitness & wellness','الرياضة والعناية','Bienestar y deporte'],
 'property':['Immobilier','Real estate','العقار','Inmobiliaria'],
 'services':['Entreprises et services','Business and services','الشركات والخدمات','Empresas y servicios']}

FOOT=['Chaussures proposées','Footwear in the product range','أحذية ضمن المنتجات','Calzado en su catálogo']
GROUPS=[
 {'bakery','bakerycafe'}, {'salon','salonspa'}, {'spa','salonspa','gymspa'}, {'gym','gymspa','wellnesscowork'},
 {'cowork','wellnesscowork'}, {'agency','agencycommercial'}, {'hotel','hotelspa','boutiquehotel','aparthotel'},
 {'clothingstore','moroccanfashion','tailor','boutique'}, {'rugshop','artdecor','homestore','furniture'},
 {'bookshop','stationery'}, {'market','supermarket','finegrocery'}, {'park','garden'},
 {'winebar','cocktailbar','restaurantbar','restaurantlounge'},
 {'museum','gallery','culturalinstitute'}, {'cinema','theatre'},
]
# Only these broad groups are sufficiently compatible for category fallback.
BROAD={'restaurant','hotel','cafe'}
# Narrower groups override broad tags such as Shopping and Healthcare.
def normalized(s):
 return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
def footwear(d):
 if d['type']=='shoestore':return True
 # Reviewed French service list, not the broad business category or an unverified inferred capability.
 return bool(re.search(r'\b(?:chaussures?|mocassins?|souliers?|baskets?)\b',normalized(d.get('profileServices',[''])[0])))
def bags(d):
 return bool(re.search(r'\b(?:sacs?|maroquinerie|bagagerie|pochettes?)\b',normalized(d.get('profileServices',[''])[0])))
def apparel(d):
 return bool(re.search(r'\b(?:pret-a-porter|pret a porter|vetements?|caftans?|takchitas?|djellabas?|costumes?|robes?|vestes?|foulards?|hijabs?)\b',normalized(d.get('profileServices',[''])[0])))
def traditional(d):
 return bool(re.search(r'\b(?:caftans?|takchitas?|djellabas?|jabadors?|gandouras?)\b',normalized(d.get('profileServices',[''])[0])))
def cuisines(d):
 t=d['type'];text=normalized(d.get('profileServices',[''])[0]);out=set()
 for key,pattern in {'moroccan':r'marocain', 'french':r'francais', 'italian':r'italien','spanish':r'espagnol','portuguese':r'portugais','lebanese':r'libanais', 'mediterranean':r'mediterrane', 'japanese':r'japonais', 'turkish':r'turqu|turc','vietnamese':r'vietnamien','australian':r'australien'}.items():
  if t==key or re.search(pattern,text):out.add(key)
 if t in {'brasserie','bistrot','french'} and 'francais' in text:out.add('french')
 return out
def km(a,b):
 x,y=map(math.radians,a);z,w=map(math.radians,b)
 h=math.sin((z-x)/2)**2+math.cos(x)*math.cos(z)*math.sin((w-y)/2)**2
 return 12742*math.asin(min(1,math.sqrt(h)))
def rank(target,candidate):
 a,b=target['type'],candidate['type']
 if target['slug']==candidate['slug']:return None
 if a=='shoestore':return 0 if b=='shoestore' else (1 if footwear(candidate) else None)
 if a=='boutique':
  # Boutique can be bags or fashion. Require a real overlapping product group.
  ab,ac=bags(target),apparel(target)
  if (ab or ac) and not ((ab and bags(candidate)) or (ac and apparel(candidate))):return None
  if candidate['category']!='shop':return None
  if b=='boutique':return 0
  return 1
 if a=='moroccanfashion':return 0 if b==a else (1 if candidate['category']=='shop' and traditional(candidate) else None)
 if a in {'clothingstore','tailor'}:
  if candidate['category']!='shop' or not apparel(candidate):return None
  if b==a:return 0
  if b in {'clothingstore','moroccanfashion','tailor','boutique'}:return 1
  return None
 if a=='leatherstore':
  # Actual leather stores or verified bags/accessories, not unrelated home decor.
  return 0 if b=='leatherstore' else (1 if candidate['category']=='shop' and bags(candidate) else None)
 if a==b:return 0
 if target['category']==candidate['category']=='restaurant':
  if cuisines(target)&cuisines(candidate):return 1
  # General restaurant alternatives follow closer culinary matches, never imply the same cuisine.
  return 2
 if target['category']==candidate['category'] and target['category'] in BROAD:
  return 1
 for group in GROUPS:
  if a in group and b in group:return 1
 return None
def recommendations(d,items):
 results=[]
 for x in items:
  score=rank(d,x)
  if score is None:continue
  dist=km(d['coord'],x['coord']) if d.get('coord') and x.get('coord') else None
  # The same exact type outranks compatible alternatives; within each level, verified nearby first.
  results.append((score,dist,x))
 results.sort(key=lambda t:(t[0],t[1] is None,t[1] if t[1] is not None else float('inf'),t[2]['name'].casefold()))
 return results[:4]
def render(d,j,items,new,hub):
 selected=recommendations(d,items)
 if not selected:return ''
 nearby=all(dist is not None and dist<=0.75 for _,dist,_ in selected)
 e=lambda x:html.escape(str(x),quote=True)
 rows=[]
 for _,dist,x in selected:
  detail=x['types'][j]
  if d['type']=='shoestore' and x['type']!='shoestore':detail+=' · '+FOOT[j]
  rows.append(f'<li><a href="{e(new(j,x))}">{e(x["name"])}</a><span>{e(detail)}</span></li>')
 return f'<section class="information-section related"><div class="section-head"><h2>{e((NEAR if nearby else HEAD)[j])}</h2><a href="{e(hub(j,d["category"]))}">{e(MORE_BY_CATEGORY.get(d["category"],MORE)[j])}</a></div><ul>{"".join(rows)}</ul></section>'
