"""Illustrated food families derived from existing localized restaurant menu evidence.

The classifier uses explicit food words in the reviewed English menu names; no
new dishes are generated. Mixed menu groups split by those food terms. Unmatched
dishes remain in their exact source menu group instead of being assigned a guess.
"""
from collections import OrderedDict
import re
FAMILIES={
 'lebanese':('Cuisine libanaise','Lebanese cuisine','مطبخ لبناني','Cocina libanesa','mezze'),
 'appetizers':('Entrées','Starters','مقبلات','Entrantes','dining'),
 'salads':('Salades','Salads','سلطات','Ensaladas','salads'),
 'pizza':('Pizzas','Pizza','بيتزا','Pizzas','pizza'),
 'pasta':('Pâtes','Pasta','معكرونة','Pasta','pasta'),
 'gratin':('Gratins et plats au four','Gratins & oven-baked dishes','غراتان وأطباق الفرن','Gratinados y platos al horno','gratin'),
 'seafood':('Poissons et fruits de mer','Fish & seafood','الأسماك والمأكولات البحرية','Pescados y mariscos','seafood'),
 'steak':('Viandes et grillades','Meat & grills','اللحوم والمشويات','Carnes y parrilladas','steak'),
 'poultry':('Volailles','Poultry','الدواجن','Aves','poultry'),
 'dessert':('Desserts et douceurs','Desserts & sweets','الحلويات','Postres y dulces','dessert'),
 'breakfast':('Petits déjeuners et brunchs','Breakfast & brunch','الفطور والبرانش','Desayunos y brunch','breakfast'),
 'sandwich':('Sandwichs et toasts','Sandwiches & toast','سندويشات وتوست','Bocadillos y tostadas','sandwich'),
 'burger':('Burgers','Burgers','برغر','Hamburguesas','burger'),
 'flatbread':('Pains plats','Flatbreads','خبز مسطح','Panes planos','flatbread'),
 'tagine':('Tajines','Tagines','طواجن','Tajines','tagine'),
 'tanjia':('Tanjiya et cuisson lente','Tanjia & slow cooking','طنجية وطهي بطيء','Tangia y cocción lenta','tagine'),
 'couscous':('Couscous','Couscous','كسكس','Cuscús','couscous'),
 'moroccan':('Spécialités marocaines','Moroccan specialties','أطباق مغربية','Especialidades marroquíes','tagine'),
 'pastilla':('Pastillas et briouates','Pastillas & briouats','بسطيلات وبريوات','Pastelas y briuats','pastilla'),
 'rice':('Plats de riz','Rice dishes','أطباق الأرز','Platos de arroz','rice'),
 'soup':('Soupes','Soups','شوربات','Sopas','soup'),
 'sushi':('Sushis et sashimis','Sushi & sashimi','سوشي وساشيمي','Sushi y sashimi','sushi'),
 'noodles':('Nouilles et woks','Noodles & wok dishes','نودلز وأطباق الووك','Fideos y platos al wok','pasta'),
 'curry':('Currys','Curries','أطباق الكاري','Curris','bowls'),
 'dumpling':('Dim sum et raviolis asiatiques','Dim sum & Asian dumplings','ديم سام ودمبلنغ','Dim sum y dumplings asiáticos','dumpling'),
 'mezze':('Mezzés et entrées','Mezze & starters','مزة ومقبلات','Mezze y entrantes','mezze'),
 'tapas':('Tapas et plats à partager','Tapas & sharing plates','تاباس وأطباق للمشاركة','Tapas y platos para compartir','sharing'),
 'bowls':('Bowls et pokés','Bowls & poke','أطباق الباول والبوكي','Boles y poke','bowls'),
 'tacos':('Tacos et wraps','Tacos & wraps','تاكو ولفائف','Tacos y wraps','tacos'),
 'kebab':('Kebabs et shawarmas','Kebabs & shawarma','كباب وشاورما','Kebabs y shawarma','kebab'),
 'vegetables':('Légumes et accompagnements','Vegetables & sides','خضروات وأطباق جانبية','Verduras y guarniciones','salads'),
 'pastries':('Pâtisseries et viennoiseries','Pastries & bakery','حلويات ومخبوزات','Pastelería y bollería','dessert'),
 'coffee':('Cafés et thés','Coffee & tea','قهوة وشاي','Café y té','coffee'),
 'drinks':('Boissons et jus','Drinks & juices','مشروبات وعصائر','Bebidas y zumos','drink'),
 'mocktail':('Cocktails sans alcool','Alcohol-free cocktails','كوكتيلات دون كحول','Cócteles sin alcohol','drink'),
 'cocktail':('Cocktails','Cocktails','كوكتيلات','Cócteles','drink'),
 'wine':('Vins','Wines','نبيذ','Vinos','wine'),
 'beer':('Bières','Beer','بيرة','Cervezas','drink'),
 'children':('Menu enfant','Children’s menu','قائمة الأطفال','Menú infantil','dining'),
 'cheese':('Fromages et spécialités au fromage','Cheese & cheese specialties','أجبان وأطباق الجبن','Quesos y especialidades de queso','sharing'),
 'waffles':('Gaufres','Waffles','وافل','Gofres','dessert'),
 'crepes':('Crêpes et pancakes','Crêpes & pancakes','كريب وبانكيك','Crepes y tortitas','crepes'),
 'eggs':('Œufs et omelettes','Eggs & omelets','بيض وأومليت','Huevos y tortillas','breakfast'),
 'moussaka':('Moussaka','Moussaka','مسقعة','Musaca','gratin'),
}
# Ordered from distinct preparations to ingredients; avoid classifying a
# seafood pizza, chicken tagine or salmon salad by the protein alone.
PATTERNS=[
 ('mocktail',r'\b(virgin|alcohol.free|nonalcoholic|mocktail)\b'),
 ('wine',r'\b(wines?|sangria|kir royal)\b'),
 ('beer',r'\bbeers?\b'),
 ('cocktail',r'\b(cocktails?|martini|negroni|mojito|margarita|amaretto sour|spritz|fizz|paloma|sling)\b'),
 ('coffee',r'\b(coffee|espresso|cappuccino|latte|matcha latte|tea|noss noss|ness ness|macchiato|cortado|frappuccino|hot chocolate|affogato)\b'),
 ('drinks',r'\b(juice|smoothie|milkshake|lemonade|kombucha|shake)\b(?! bowl)'),
 ('children',r'children.?s (meal|menu)'),
 ('dessert',r'\b(tiramisu|panna cotta|cheesecake|fondant|souffl[eé]|ice cream|gelato|sorbet|cr[eè]me br[uû]l[eé]e|mousse|dessert|sweet|pavlova|profiteroles|flan|caramel custard|rice pudding|mochi|banoffee|tarte tatin|cake|chocolate|cookie|tart|pastry|raib|mhancha|baklava|mhencha|jawhara|kunefe|knafeh|mah[al]+abia|mahlabia)\b'),
 ('waffles',r'\b(waffles?|waffines?)\b'),
 ('crepes',r'\b(crepes?|cr[eê]pes?|pancakes?|baghrir)\b'),
 ('breakfast',r'\b(breakfast|brunch|french toast|granola|muesli|a[cç]a[ií]|smoothie bowl|shakshuka|eggs benedict)\b'),
 ('eggs',r'^(?:[a-z]+ )?(?:omelet|omelette|scrambled eggs|eggs Benedict|eggs with mayonnaise)\b'),
 ('sushi',r'\b(sushi|sashimi|nigiri|maki|california roll|chirashi|temaki|gunkan|futomaki|aromaki|bento)\b'),
 ('gratin',r'\b(gratin|lasagna|lasagne|parmentier|parmigiana|eggplant parmesan|dauphinoise|pasta bake|baked penne|gnocchi alla sorrentina|baked ravioli|baked lasagna|casserole)\b'),
 ('pizza',r'\b(pizza|pizzetta|margherita|pescatore|mammagerita|del mercato|napoletana)\b'),
 ('moussaka',r'\bmoussaka\b'),
 ('pasta',r'\b(pasta|penne|spaghetti|ravioli|linguine|tagliatelle|gnocchi|rigatoni|tortellini|tortelloni|cavatelli|fettuccine|fusilli|pappardelle|cannelloni|macaroni|tonarelli|malfatti|arrabbiata|carbonara)\b'),
 ('couscous',r'\bcouscous\b'),
 ('tagine',r'\b(tagine|tajine)\b'),
 ('tanjia',r'\b(tanjia|tangia|tanjiya|mechoui|m[eé]choui)\b'),
 ('pastilla',r'\b(pastilla|briouat|briouats|briouate|briouates|briouat[e]?s|briwat)\b'),
 ('moroccan',r'\b(rfissa|seffa|tqalia|mhammer|makfoul|khlii)\b'),
 ('kebab',r'\b(kebabs?|shawarma|arayess)\b'),
 ('burger',r'\b(burger|hamburger|cheeseburger|burgers)\b'),
 ('tacos',r'\b(tacos?|wraps?|taquitos|fajitas)\b'),
 ('flatbread',r'\b(pita|pide|lahmacun|naan|tafernout|batbout|focaccia|msemen|flatbread)\b'),
 ('sandwich',r'\b(sandwich|sandwiches|bagel|baguette|croque|toast|bruschetta|sando|panuozzo|banh mi|tartine)\b'),
 ('salads',r'\b(salad|salads|tabbouleh|fattoush|caesar|ni[cç]oise)\b'),
 ('soup',r'\b(soup|harira|gazpacho|velout[eé]|ph[oở]|tom yum|tom kha|minestrone)\b'),
 ('bowls',r'\b(bowl|poke|pok[eé])\b'),
 ('dumpling',r'\b(dim sum|dumplings?|gyoza|har gow|manti|bao)\b'),
 ('mezze',r'\b(hummus|houmous|moutabal|mouttabal|baba ghanoush|falafel|dolma|warak enab|muhammara|mezze|acili|girit ezmesi)\b'),
 ('rice',r'\b(rice|risotto|paella|kabsa|mandi|pilaf|m.?hamssa)\b'),
 ('noodles',r'\b(noodles|wok|pad thai|vermicelli|chow mein|b[oò] b[uú]n)\b'),
 ('curry',r'\b(curry|curries)\b'),
 ('cheese',r'\b(raclette|fondue|cheese platter|cheese board|brie de meaux)\b'),
 ('tapas',r'\b(tapas|sharing boards?|sharing platter|patatas bravas|padr[oó]n peppers|croquettes|spanish tortilla|torrijas)\b'),
 ('seafood',r'\b(fish|seafood|salmon|tuna|sea bass|seabass|sea bream|meagre|monkfish|prawns?|shrimps?|octopus|squid|calamari|lobster|crab|oysters?|mussels?|clams?|scallops?|trout|sole|skate|cod|turbot|sardines?|john dory|yellowtail|ceviche|smoked fish)\b'),
 ('poultry',r'\b(chicken|duck|poultry|turkey|pigeon|quail)\b'),
 ('steak',r'\b(beef|steak|lamb|veal|meats?|grills?|kefta|osso buco|tournedos|ribeye|t.bone|tomahawk|sausage|liver|skewers?|entrec[oô]te|tartare)\b'),
 ('vegetables',r'\b(vegetables?|potatoes|fries|lentils|broccoli|cauliflower|squash|ratatouille|olives)\b'),
 ('pastries',r'\b(croissant|viennoiserie|brioche|bread|pastries|bakery|pastry|choux|mille.feuille|fekkas|ghriba|chebakia)\b'),
]
RULES=[(k,re.compile(p,re.I)) for k,p in PATTERNS]
GROUP_RULES=[
 ('dessert','dessert|sweet|pastries|sweets'),('breakfast','breakfast|brunch'),
 ('pizza','pizza'),('sushi','sushi|maki|nigiri|sashimi'),('salads','^salads?$'),
 ('soup','soup'),('gratin','gratin|baked dishes'),('pasta','pasta'),('tagine','tagine'),
 ('couscous','couscous'),('mezze','mezze'),('tapas','tapas|sharing'),('seafood','seafood|fish'),
 ('steak','meat|grills|steaks'),('rice','rice|risotto|paella'),('sandwich','sandwich|croque'),
 ('coffee','coffee|hot drinks'),('drinks','drinks|beverages'),('dumpling','dim sum|steamed'),
 ('noodles','noodles|wok'),('appetizers','starters|antipasti|cold dishes|small plates|salads'),
 ('vegetables','vegetable|sides|side dishes'),('moroccan','moroccan'),('waffles','waffle'),
]
def family(name,group):
 if re.match(r'^Gratins and baked dishes$',group,re.I):return 'gratin'
 if re.match(r'^(Sweet waffles|Savoury waffles)$',group,re.I):return 'waffles'
 if re.match(r'^(Pizza|Pizzas|Wood-fired pizza|Wood-fired pizzas)$',group,re.I):return 'pizza'
 if re.match(r'^(Sushi|Sushi, sashimi and maki|Maki, nigiri and rolls|Classic sushi|Rolls and assortments)$',group,re.I):return 'sushi'
 if re.match(r'^Desserts$',group,re.I):return 'dessert'
 if re.search(r'dessert|sweet',group,re.I) and re.search(r'french toast|choux|pastr|mango sticky rice|waffle|pancake|brioche|cr[eê]pe|torrijas',name,re.I):return 'dessert'
 if re.match(r'^Side dishes$|^Sides$',group,re.I):return 'vegetables'
 if re.search(r'colada',name,re.I) and not re.search(r'dessert|cake',name,re.I):return 'drinks'
 if re.search(r'^(?:Burrata|Arancini|Truffle arancini|Zaalouk|Beef carpaccio|Duck foie gras|Foie gras)\b',name,re.I) and re.search(r'starters|antipasti|salads|cold dishes',group,re.I):return 'appetizers'
 
 for key,p in RULES:
  if p.search(name):return key
 # Exact category from source if the dish name is brand-specific or opaque.
 for key,p in GROUP_RULES:
  if re.search(p,group,re.I):return key
 return None
def grouped(record,sections,allow_names=None):
 out=OrderedDict()
 for group in sections(record):
  for dish in group['dishes']:
   name=dish['name'];en=name[1]
   if allow_names is not None and en not in allow_names:continue
   key=family(en,group['name'][1])
   if key is None:
    key='source:'+group['name'][1]
    row=out.setdefault(key,{'labels':group['name'],'icon':'dining','examples':[]})
   else:
    fam=FAMILIES[key];row=out.setdefault(key,{'labels':fam[:4],'icon':fam[4],'examples':[]})
   row['examples'].append(name)
 return out

def display_labels(key, row):
 labels=row['labels']; names=' '.join(x[1] for x in row['examples']).lower()
 if key=='breakfast' and 'brunch' not in names:return ('Petits déjeuners','Breakfast','فطور','Desayunos')
 if key=='steak' and not re.search(r'grill|skewer|steak|ribeye|t.bone|tomahawk',names):return ('Viandes','Meat','لحوم','Carnes')
 if key=='tacos' and not re.search(r'wrap|fajita',names):return ('Tacos','Tacos','تاكو','Tacos')
 if key=='tacos' and not re.search(r'taco|taquito',names):return ('Wraps et fajitas','Wraps & fajitas','لفائف وفاهيتا','Wraps y fajitas')
 if key=='kebab' and 'shawarma' not in names:return ('Kebabs','Kebabs','كباب','Kebabs')
 if key=='kebab' and 'kebab' not in names and 'shawarma' in names:return ('Shawarmas','Shawarma','شاورما','Shawarmas')
 if key=='crepes' and 'pancake' not in names:return ('Crêpes','Crêpes','كريب','Crepes')
 if key=='crepes' and not re.search(r'cr[eê]pe',names):return ('Pancakes','Pancakes','بانكيك','Tortitas')
 return labels
