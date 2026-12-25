"""Crawlable, locale-specific nightlife intent guide using verified local profiles.
References: Visit Marrakech Hivernage, operators Theatro, Comptoir Darna,
Azar, L'Épicurien, Nobu Rooftop Garden. Existing profile evidence covers
Le 68, Napa Chapter One, L'Auberge Espagnole, LaÔ, MY Kechmara.
No ranking, coverage-of-entire-city, opening or availability claims."""
from html import escape
TITLES=[
 'Sortir à Marrakech : bars, clubs et dîners-spectacles',
 'Marrakech Nightlife: Clubs, Bars & Dinner Shows',
 'أماكن السهر في مراكش: جليز والحي الشتوي',
 'Ocio nocturno en Marrakech: bares, discotecas y espectáculos'
]
HEADINGS=[
 'Sortir le soir à Marrakech : Guéliz et l’Hivernage',
 'Marrakech nightlife in Guéliz and Hivernage',
 'السهر والخروج في جليز والحي الشتوي بمراكش',
 'Ocio nocturno en Guéliz e Hivernage, Marrakech'
]
INTRO=[
 'À Guéliz, les bars à cocktails, les terrasses et les restaurants animés permettent de commencer la soirée à Marrakech. À l’Hivernage, les dîners-spectacles, les lounges et les discothèques prolongent la nuit. Retrouvez les adresses, les ambiances, les horaires publiés et les informations de réservation.',
 'Start the evening with cocktails, a rooftop drink, or dinner in Guéliz, then discover the clubs, lounges, and dinner shows of Hivernage. Explore nightlife venues, live music, DJ sets, and booking information in these two neighborhoods of Marrakech.',
 'تتنوع أماكن الخروج ليلاً بمراكش بين المقاهي والمطاعم الراقية والتراسات في جليز، والنوادي الليلية والعروض الموسيقية والمطاعم التي تقدم عشاءً مع عروض فنية في الحي الشتوي. قارن الأجواء والعناوين ومواعيد العمل المعلنة ومعلومات الحجز.',
 'Empieza la noche en los bares, las terrazas o los restaurantes de Guéliz y descubre las discotecas, los locales de música y las cenas con espectáculo de Hivernage. Consulta ambientes, horarios publicados y opciones de reserva.'
]
DESCS=[
 'Où sortir le soir à Marrakech ? Bars à cocktails, discothèques, rooftops, concerts et dîners-spectacles à Guéliz et à l’Hivernage. Adresses et réservations.',
 'Explore Marrakech nightlife in Guéliz and Hivernage: nightclubs, cocktail bars, rooftop lounges, live music, dinner shows, upcoming events, and reservations.',
 'اكتشف أماكن السهر في مراكش بجليز والحي الشتوي: نوادٍ ليلية وموسيقى حية وتراسات وعروض فنية مع العشاء، والعناوين ومعلومات الحجز.',
 'Dónde salir de noche en Marrakech: discotecas, coctelerías, terrazas, música en directo y cenas con espectáculo en Guéliz e Hivernage.'
]
# Each pair identifies existing exact profile slugs. Links are generated canonically.
GROUPS=[
 (['Discothèques et DJ sets','Nightclubs and DJ sets','النوادي الليلية ومنسقو الأغاني','Discotecas y sesiones de DJ'],
  ['Pour danser, Theatro à l’Hivernage propose des sets de DJ et des spectacles scéniques dans le complexe Es Saadi. Vérifiez le programme de la soirée, les conditions d’entrée et les réservations.',
   'For dancing, Theatro at the Es Saadi resort in Hivernage combines DJ sets and stage performances. Check the event lineup, admission rules, and table reservation options for your date.',
   'للرقص والسهر، يقدم نادي تياترو في منتجع السعدي بالحي الشتوي عروضاً مسرحية ومجموعات موسيقية لمنسقي الأغاني. تحقق من برنامج الليلة وشروط الدخول والحجز.',
   'Para bailar, Theatro, en el complejo Es Saadi de Hivernage, combina sesiones de DJ con actuaciones escénicas. Consulta el programa, las condiciones de entrada y las reservas de mesa.'],
  ['theatro-marrakech','montecristo-marrakech','so-lounge-marrakech','babouchka-marrakech','secret-room-marrakech','le-palace-marrakech']),
 (['Dîner-spectacle à Marrakech','Dinner shows in Marrakech','عشاء مع عروض فنية في مراكش','Cenas con espectáculo en Marrakech'],
  ['Au Comptoir Darna, le dîner associe cuisine marocaine et méditerranéenne à des performances musicales et de danse ; Azar propose aussi une cuisine marocaine et libanaise et des animations. Au Palais Jad Mahal, la restauration accompagne les spectacles. Précisez l’heure du spectacle lors de la réservation.',
   'Comptoir Darna pairs Moroccan and Mediterranean dining with music and dance performances; Azar serves Moroccan and Lebanese cuisine and holds dinner entertainment. Palais Jad Mahal also combines dinner and shows. Ask about the performance schedule when reserving.',
   'يجمع كومبتوار دارنا بين المطبخ المغربي والمتوسطي والموسيقى والرقص، بينما يقدم أزار أطباقاً مغربية ولبنانية مع عروض ترفيهية. ويجمع قصر جاد محل أيضاً بين العشاء والعروض الفنية. اسأل عن توقيت العرض عند الحجز.',
   'Comptoir Darna combina cocina marroquí y mediterránea con música y baile; Azar ofrece cocina marroquí y libanesa y animación. Palais Jad Mahal también une cena y espectáculos. Pregunta por la hora de la actuación al reservar.'],
  ['comptoir-darna','azar','palais-jad-mahal','the-lotus-club','buddha-bar-marrakech']),
 (['Rooftops, bars à cocktails et bars à vin','Rooftop bars, cocktail bars, and wine bars','التراسات والحانات وأماكن الكوكتيل','Terrazas, coctelerías y bares de vinos'],
  ['Pour un verre et une vue panoramique, Rooftop Garden Nobu propose une terrasse avec des DJ sets. À Guéliz, Le 68 est un bar à vin et restaurant, tandis que MY Kechmara dispose d’un rooftop. Vérifiez les horaires et les conditions d’accès.',
   'For a drink with a view, Rooftop Garden Nobu has a panoramic terrace and curated DJ sets. In Guéliz, Le 68 is a wine bar and restaurant, while MY Kechmara has a rooftop. Check current hours and access conditions.',
   'يوفر روفتوب غاردن نوبو تراساً بإطلالة بانورامية مع موسيقى منسقي الأغاني. وفي جليز، يجمع لو 68 بين مطعم وبار للنبيذ، ويضم ماي كيشمارا تراساً على السطح. تحقق من مواعيد العمل وشروط الدخول.',
   'Para tomar algo con vistas, Rooftop Garden Nobu dispone de terraza panorámica y sesiones de DJ. En Guéliz, Le 68 es un bar de vinos y restaurante, mientras que MY Kechmara cuenta con una azotea. Consulta horarios y condiciones de acceso.'],
  ['rooftop-garden-nobu','le-68-bar-a-vin','my-kechmara','barometre-marrakech','pointbar-marrakech']),
 (['Musique live et soirées','Live music and evening entertainment','الموسيقى الحية والأمسيات','Música en directo y noches de ocio'],
  ['L’Épicurien à l’Hivernage combine dîner, cocktails, groupe live et DJ. L’Auberge Espagnole à Guéliz propose aussi des soirées musicales. Consultez le programme de l’établissement ou l’agenda avant de partir.',
   'L’Épicurien in Hivernage combines dinner, cocktails, live bands, and DJs. L’Auberge Espagnole in Guéliz also offers music. Check the venue’s current program and the event calendar before heading out.',
   'يجمع ليبيكوريان في الحي الشتوي بين العشاء والكوكتيلات والفرق الموسيقية الحية ومنسقي الأغاني. ويقدم لوبيرج إسبانيول بجليز أمسيات موسيقية. راجع برنامج المنشأة أو أجندة الفعاليات قبل الخروج.',
   'L’Épicurien en Hivernage combina cena, cócteles, bandas en directo y DJ. L’Auberge Espagnole en Guéliz también ofrece veladas musicales. Consulta la programación del local y la agenda antes de salir.'],
  ['lepicurien','lauberge-espagnole','montecristo-marrakech'])
]
AGENDA=['/agenda/','/en/whats-on/','/ar/faaliyat/','/es/agenda/']
HEAD=['Préparer votre soirée','Plan your night out','خطط لسهرتك','Planifica tu noche']
CAL=['Voir les soirées et événements à venir','Browse upcoming nightlife events','تصفح السهرات والفعاليات القادمة','Ver las próximas fiestas y eventos']
NOTE=['Les spectacles, prix, horaires et conditions d’entrée peuvent évoluer selon la date. Consultez la fiche du lieu et l’annonce de votre soirée avant de réserver.', 'Performers, prices, hours, and entry conditions can vary by date. Check the venue profile and the event listing before booking.', 'قد تختلف العروض والأسعار والمواعيد وشروط الدخول حسب التاريخ. راجع صفحة المكان وإعلان الفعالية قبل الحجز.', 'Los artistas, precios, horarios y condiciones de entrada pueden variar según la fecha. Revisa la ficha del local y el anuncio del evento antes de reservar.']
def section(j,data,new):
 places={x['slug']:x for x in data}
 out=[]
 for titles,copy,slugs in GROUPS:
  links=[]
  for slug in slugs:
   x=places.get(slug)
   assert x,slug
   links.append('<a href="'+escape(new(j,x),quote=True)+'">'+escape(x['name'])+'</a>')
  out.append('<h3>'+escape(titles[j])+'</h3><p>'+escape(copy[j])+'</p><p class="nightlife-example-links">'+ ' · '.join(links)+'</p>')
 return '<section class="editorial-advice nightlife-guide" aria-labelledby="nightlife-guide-title"><h2 id="nightlife-guide-title">'+escape(HEAD[j])+'</h2>'+''.join(out)+'<p>'+escape(NOTE[j])+'</p><p><a href="'+AGENDA[j]+'">'+escape(CAL[j])+'</a></p></section>'

def linked_venue_section(d,j,data,new):
    pairs = {
      'so-lounge-marrakech': ('sofitel-marrakech-palais-imperial-spa',['L’hôtel','The hotel','الفندق','El hotel'],['So Lounge se trouve dans les jardins de cet hôtel.','So Lounge is located in the gardens of this hotel.','يقع سو لاونج في حدائق هذا الفندق.','So Lounge está en los jardines de este hotel.']),
      'sofitel-marrakech-palais-imperial-spa': ('so-lounge-marrakech',['Sortir au Sofitel','Nightlife at Sofitel','السهر في سوفيتيل','Ocio nocturno en el Sofitel'],['So Lounge réunit restaurant asiatique, bar avec musique live et discothèque.','So Lounge combines an Asian restaurant, live music bar, and nightclub.','يجمع سو لاونج بين مطعم آسيوي وبار بموسيقى حية ونادٍ ليلي.','So Lounge combina restaurante asiático, bar con música en directo y discoteca.'])
    }
    if d['slug'] not in pairs:return ''
    target,title,description=pairs[d['slug']]
    x=next((x for x in data if x['slug']==target),None)
    if not x:return ''
    return '<section class="information-section venue-connection"><h2>'+escape(title[j])+'</h2><p>'+escape(description[j])+'</p><p><a href="'+escape(new(j,x),quote=True)+'">'+escape(x['name'])+'</a></p></section>'
