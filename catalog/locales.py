# FR, EN, AR, ES. Native labels, concrete service group and pre-visit checks.
GROUPS={
'food':('Restaurants & cafés','Food & drink','مطاعم ومقاهي','Restaurantes y cafés'),
'night':('Sorties & soirées','Nightlife','السهر والخروج','Ocio nocturno'),
'hotel':('Hôtels & hébergements','Hotels & stays','فنادق وإقامات','Hoteles y alojamiento'),
'culture':('Art & culture','Arts & culture','الفن والثقافة','Arte y cultura'),
'shop':('Commerces & boutiques','Shops & retail','محلات وتسوق','Tiendas y compras'),
'health':('Santé','Healthcare','الصحة','Salud'),
'wellness':('Sport & bien-être','Fitness & wellness','الرياضة والعناية','Deporte y bienestar'),
'property':('Agences immobilières','Real estate agencies','وكالات عقارية','Agencias inmobiliarias'),
'services':('Entreprises & services','Business & services','المقاولات والخدمات','Empresas y servicios'),
'walk':('Jardins & repères','Parks & landmarks','حدائق ومعالم','Jardines y lugares de interés')}
# type: group, schema type, localized type names, localized service facts.
T={
'moroccan':('food','Restaurant','Restaurant marocain|Moroccan restaurant|مطعم مغربي|Restaurante marroquí','Cuisine marocaine|Moroccan cooking|المطبخ المغربي|Cocina marroquí'),
'fusion':('food','Restaurant','Restaurant fusion|Fusion restaurant|مطعم بمطبخ متنوع|Restaurante fusión','Cuisine fusion|Fusion cuisine|أطباق تجمع مطابخ مختلفة|Cocina fusión'),
'international':('food','Restaurant','Restaurant international|International restaurant|مطعم عالمي|Restaurante internacional','Cuisine internationale|International cuisine|مطبخ عالمي|Cocina internacional'),
'brasserie':('food','Restaurant','Brasserie|Brasserie|مطعم بطابع البراسري|Brasserie','Restauration à table|Sit-down dining|وجبات في المطعم|Servicio de mesa'),
'french':('food','Restaurant','Restaurant français|French restaurant|مطعم فرنسي|Restaurante francés','Cuisine française|French cooking|المطبخ الفرنسي|Cocina francesa'),
'cafe':('food','CafeOrCoffeeShop','Café-restaurant|Café & restaurant|مقهى ومطعم|Cafetería y restaurante','Café • restauration|Coffee • meals|قهوة • وجبات|Café • comidas'),
'culturalinstitute':('culture','EducationalOrganization','Institut culturel et linguistique|Cultural and language institute|معهد ثقافي ولغوي|Instituto cultural y de idiomas','Cours • Culture|Courses • Culture|دروس • ثقافة|Cursos • Cultura'),
'winebar':('night','BarOrPub','Bar à vin & restaurant|Wine bar & restaurant|بار نبيذ ومطعم|Bar de vinos y restaurante','Vins • Cuisine française|Wine • French food|نبيذ • مطبخ فرنسي|Vino • Cocina francesa'),
'restaurantbar':('night','Restaurant','Restaurant & bar|Restaurant & bar|مطعم وبار|Restaurante y bar','Restauration • bar|Dining • bar|وجبات • بار|Comidas • bar'),
'dinnershow':('night','Restaurant','Restaurant avec spectacle|Dinner and show|مطعم مع عروض فنية|Restaurante con espectáculo','Dîner • spectacle|Dinner • entertainment|عشاء • عروض|Cena • espectáculo'),
'bakery':('food','Bakery','Pâtisserie|Pâtisserie|محل حلويات|Pastelería','Pâtisseries|Pastries|حلويات ومعجنات|Pastelería'),
'bakerycafe':('food','Bakery','Boulangerie-pâtisserie & café|Bakery, café & restaurant|مخبزة وحلويات ومقهى|Panadería, pastelería y cafetería','Pain • pâtisseries • café|Bread • pastries • café|خبز • حلويات • قهوة|Pan • pasteles • café'),
'socialrestaurant':('food','Restaurant','Restaurant solidaire|Social enterprise restaurant|مطعم بمبادرة اجتماعية|Restaurante de iniciativa social','Cuisine marocaine • formation|Moroccan cooking • training|مطبخ مغربي • تكوين|Cocina marroquí • formación'),
'italian':('food','Restaurant','Restaurant italien|Italian restaurant|مطعم إيطالي|Restaurante italiano','Cuisine italienne|Italian cooking|المطبخ الإيطالي|Cocina italiana'),
'hotel':('hotel','Hotel','Hôtel|Hotel|فندق|Hotel','Hébergement|Guest accommodation|الإقامة الفندقية|Alojamiento'),
'hotelspa':('hotel','Hotel','Hôtel & spa|Hotel & spa|فندق وسبا|Hotel y spa','Hébergement • bien-être|Accommodation • wellness|إقامة • عناية واسترخاء|Alojamiento • bienestar'),
'boutiquehotel':('hotel','Hotel','Boutique-hôtel|Boutique hotel|فندق بوتيك|Hotel boutique','Hébergement|Guest accommodation|الإقامة|Alojamiento'),
'aparthotel':('hotel','Hotel','Appart-hôtel|Apartment hotel|شقق فندقية|Apartahotel','Appartements • hébergement|Serviced apartments • lodging|شقق • إقامة|Apartamentos • alojamiento'),
'guesthouse':('hotel','LodgingBusiness','Maison d’hôtes|Guesthouse|دار ضيافة|Casa de huéspedes','Hébergement|Guest accommodation|الإقامة|Alojamiento'),
'bookshop':('culture','BookStore','Librairie|Bookshop|مكتبة|Librería','Livres • cadeaux|Books • gifts|كتب • هدايا|Libros • regalos'),
'stationery':('shop','BookStore','Librairie-papeterie|Books & stationery|مكتبة وقرطاسية|Librería y papelería','Livres • papeterie • impression|Books • stationery • printing|كتب • لوازم مكتبية • طباعة|Libros • papelería • impresión'),
'gallery':('culture','ArtGallery','Galerie d’art|Art gallery|رواق فني|Galería de arte','Art • expositions|Art • exhibitions|فن • معارض|Arte • exposiciones'),
'museum':('culture','Museum','Musée d’art|Art museum|متحف للفن|Museo de arte','Collections • patrimoine|Collections • heritage|مجموعات فنية • تراث|Colecciones • patrimonio'),
'cowork':('services','LocalBusiness','Espace de coworking|Coworking space|فضاء للعمل المشترك|Espacio de coworking','Travail partagé|Shared workspace|فضاء للعمل|Espacio de trabajo compartido'),
'gym':('wellness','ExerciseGym','Salle de sport|Gym|قاعة رياضية|Gimnasio','Activités sportives|Fitness training|تدريب رياضي|Entrenamiento deportivo'),
'wellnesscowork':('wellness','LocalBusiness','Bien-être & coworking|Wellness & coworking|عناية وعمل مشترك|Bienestar y coworking','Yoga • Pilates • coworking|Yoga • Pilates • coworking|يوغا • بيلاتس • عمل مشترك|Yoga • pilates • coworking'),
'gymspa':('wellness','HealthClub','Club de sport & spa|Fitness club & spa|ناد رياضي وسبا|Club deportivo y spa','Sport • hammam • spa|Fitness • hammam • spa|رياضة • حمام • سبا|Deporte • hammam • spa'),
'agency':('property','RealEstateAgent','Agence immobilière|Real estate agency|وكالة عقارية|Agencia inmobiliaria','Services immobiliers|Property services|خدمات عقارية|Servicios inmobiliarios'),
'agencycommercial':('property','RealEstateAgent','Immobilier & gestion|Real estate & management|عقار وتدبير أملاك|Inmobiliaria y gestión','Immobilier • locaux commerciaux • gestion|Property • commercial premises • management|عقار • محلات تجارية • تدبير|Inmuebles • locales • gestión'),
'supermarket':('shop','GroceryStore','Supermarché|Supermarket|سوق ممتاز|Supermercado','Alimentation • courses|Groceries • essentials|مواد غذائية • احتياجات يومية|Alimentación • compras'),
'mall':('shop','ShoppingCenter','Centre commercial|Shopping centre|مركز تجاري|Centro comercial','Commerces|Retail shops|محلات تجارية|Comercios'),
'market':('shop','Place','Marché couvert|Covered market|سوق مغطى|Mercado cubierto','Commerces de marché|Market shopping|محلات السوق|Compras en el mercado'),
'dentist':('health','Dentist','Cabinet dentaire|Dental clinic|عيادة لطب الأسنان|Clínica dental','Consultations dentaires|Dental appointments|استشارات طب الأسنان|Consultas dentales'),
'pharmacy':('health','Pharmacy','Pharmacie|Pharmacy|صيدلية|Farmacia','Officine|Pharmacy services|خدمات صيدلية|Servicios de farmacia'),
'clinic':('health','MedicalClinic','Clinique|Clinic|مصحة|Clínica','Consultations • soins|Consultations • care|استشارات • رعاية|Consultas • atención'),
'salon':('wellness','BeautySalon','Salon de beauté|Beauty salon|صالون تجميل|Salón de belleza','Soins de beauté|Beauty services|خدمات التجميل|Servicios de belleza'),
'spa':('wellness','DaySpa','Spa & bien-être|Spa & wellness|سبا وعناية|Spa y bienestar','Soins bien-être|Wellness treatments|عناية واسترخاء|Tratamientos de bienestar'),
'salonspa':('wellness','BeautySalon','Salon & spa|Beauty salon & spa|صالون وسبا|Salón de belleza y spa','Beauté • bien-être|Beauty • wellness|تجميل • عناية|Belleza • bienestar'),
'homestore':('shop','HomeGoodsStore','Boutique de décoration|Homewares shop|متجر ديكور|Tienda de decoración','Décoration • objets|Homeware • objects|ديكور • قطع منزلية|Decoración • objetos'),
'furniture':('shop','FurnitureStore','Magasin de meubles|Furniture store|متجر أثاث|Tienda de muebles','Meubles • décoration|Furniture • homeware|أثاث • ديكور|Muebles • decoración'),
'boutique':('shop','Store','Boutique de créateurs|Designer boutique|متجر للمصممين|Tienda de diseño','Créations • accessoires|Design • accessories|تصاميم • إكسسوارات|Diseño • accesorios'),
'giftshop':('shop','Store','Boutique de cadeaux|Gift shop|متجر هدايا|Tienda de regalos','Cadeaux|Gifts|هدايا|Regalos'),
'architecture':('services','ProfessionalService','Agence d’architecture|Architecture studio|مكتب هندسة معمارية|Estudio de arquitectura','Architecture • intérieur • urbanisme|Architecture • interiors • urban design|هندسة معمارية • تصميم داخلي • تهيئة حضرية|Arquitectura • interiores • urbanismo'),
'park':('walk','Park','Jardin public|Public garden|حديقة عمومية|Jardín público','Promenade|Walking|نزهة|Paseo'),
'garden':('walk','TouristAttraction','Jardin botanique|Botanical garden|حديقة نباتية|Jardín botánico','Jardin • visite|Garden • visits|حديقة • زيارة|Jardín • visitas'),
'theatre':('culture','PerformingArtsTheater','Théâtre|Theatre|مسرح|Teatro','Architecture • culture|Architecture • culture|عمارة • ثقافة|Arquitectura • cultura'),
'station':('services','TrainStation','Gare ferroviaire|Railway station|محطة القطار|Estación de tren','Transport ferroviaire|Rail transport|النقل السككي|Transporte ferroviario')}
# Distinct source-verified M Avenue profile types.
T.update({
 'specialtyshop':('shop','Store','Commerce spécialisé|Specialty shop|متجر متخصص|Tienda especializada','Produits spécialisés|Specialty products|منتجات متخصصة|Productos especializados'),
 'residentialcomplex':('property','ApartmentComplex','Résidence privée|Private residences|إقامات خاصة|Residencias privadas','Résidences|Residential property|إقامات سكنية|Residencias'),
 'businesscenter':('services','ProfessionalService','Centre d’affaires|Business center|مركز أعمال|Centro de negocios','Espaces professionnels|Business space|فضاءات مهنية|Espacios profesionales'),
 'visitorinfo':('services','TouristInformationCenter','Accueil et information|Visitor information|استقبال وإرشاد الزوار|Información al visitante','Information visiteurs|Visitor information|إرشاد الزوار|Información al visitante'),
 'moneytransfer':('services','FinancialService','Transfert d’argent|Money transfer|تحويل الأموال|Transferencia de dinero','Services de transfert|Money transfer services|خدمات تحويل الأموال|Servicios de transferencia'),
})
ADVICE={
'food':['Consultez la carte avant de choisir, demandez les options alimentaires et réservez si nécessaire. Les horaires du service peuvent différer de ceux de l’établissement.','Check the menu, ask about dietary requirements and book ahead if needed. Kitchen hours may differ from venue hours.','اطلع على قائمة الأطباق واسأل عن الخيارات المناسبة لك، واحجز عند الحاجة. قد تختلف أوقات المطبخ عن أوقات فتح المطعم.','Consulta la carta, pregunta por opciones alimentarias y reserva si hace falta. El horario de cocina puede ser distinto al del local.'],
'night':['Demandez les horaires de cuisine, le programme de la soirée et les conditions de réservation directement au lieu.','Check kitchen hours, the evening programme and booking conditions with the venue.','تأكد من أوقات المطبخ وبرنامج السهرة وشروط الحجز مباشرة لدى المكان.','Consulta los horarios de cocina, la programación y las condiciones de reserva con el local.'],
'hotel':['Comparez les chambres et conditions d’annulation pour vos dates, puis confirmez l’heure d’arrivée, les équipements et les éventuels frais directement.','Compare room types and cancellation terms for your dates, then confirm arrival times, amenities and any additional costs directly.','قارن أنواع الغرف وشروط الإلغاء في تواريخ إقامتك، وتأكد من وقت الوصول والمرافق وأي رسوم إضافية لدى الفندق.','Compara las habitaciones y condiciones de cancelación para tus fechas; confirma la hora de llegada, servicios y gastos adicionales.'],
'culture':['Consultez la programmation en cours et les modalités d’accès. Les expositions temporaires et vernissages ne suivent pas toujours les horaires habituels.','Check current exhibitions and visitor information. Openings and special events may follow different hours.','اطلع على المعارض الحالية وشروط الزيارة. قد تختلف أوقات الافتتاح والفعاليات الخاصة عن المواعيد المعتادة.','Consulta las exposiciones actuales y las condiciones de acceso. Las inauguraciones pueden tener otro horario.'],
'shop':['Vérifiez la disponibilité des articles, les modalités de livraison et d’échange directement au magasin.','Check stock, delivery and return arrangements with the shop before travelling.','تأكد من توفر المنتجات وشروط التوصيل والاستبدال مباشرة لدى المحل.','Consulta la disponibilidad, entrega y condiciones de devolución directamente en la tienda.'],
'health':['Contactez le cabinet ou la pharmacie pour confirmer les disponibilités et modalités de consultation. Cette fiche ne constitue pas un avis médical.','Contact the clinic or pharmacy directly for availability and appointment information. This profile does not provide medical advice.','اتصل بالعيادة أو الصيدلية للتأكد من المواعيد والخدمات. هذه البطاقة ليست استشارة طبية.','Contacta directamente con la clínica o farmacia para confirmar citas y disponibilidad. Esta ficha no ofrece asesoramiento médico.'],
'wellness':['Demandez les prestations proposées, les créneaux, tarifs et conditions d’accès avant de réserver une séance.','Ask about treatments or classes, available slots, prices and access conditions before booking.','اسأل عن الخدمات والحصص والمواعيد والأسعار وشروط الدخول قبل الحجز.','Pregunta por tratamientos o clases, horarios, precios y condiciones de acceso antes de reservar.'],
'property':['Avant un rendez-vous, précisez votre quartier, budget et critères. Demandez les prestations, honoraires et documents à vérifier auprès d’un professionnel qualifié.','Before meeting, outline your target area, budget and criteria. Ask about services and fees, and have documents reviewed by a qualified professional.','حدد المنطقة والميزانية والمواصفات قبل الموعد. اسأل عن الخدمات والأتعاب واستعن بمهني مؤهل لمراجعة الوثائق.','Antes de una cita, define la zona, presupuesto y criterios. Consulta servicios y honorarios y pide a un profesional cualificado que revise la documentación.'],
'services':['Précisez votre besoin avant de vous déplacer. Demandez les disponibilités, les conditions d’accès et les modalités de rendez-vous.','Explain what you need before visiting. Confirm availability, access arrangements and whether an appointment is required.','وضح احتياجك قبل التوجه إلى المكان، وتأكد من التوفر وشروط الدخول وإمكانية حجز موعد.','Explica qué necesitas antes de ir. Confirma la disponibilidad, condiciones de acceso y si necesitas cita.'],
'walk':['Vérifiez les conditions d’accès et la météo avant votre visite.','Check visitor access and the weather before setting off.','تأكد من إمكانية الدخول وحالة الطقس قبل الزيارة.','Consulta las condiciones de acceso y el tiempo antes de la visita.']}


T['rotisserie']=('food', 'Restaurant', 'Rôtisserie|Rotisserie restaurant|مطعم مشاوي|Asador', 'Grillades|Grilled dishes|مشاوي|Parrilla')

T['bistrot']=('food', 'Restaurant', 'Bistrot français|French bistro|بيسترو فرنسي|Bistró francés', 'Cuisine française|French cooking|المطبخ الفرنسي|Cocina francesa')

T['perfumery']=('shop', 'Store', 'Parfumerie & institut de beauté|Perfumery & beauty institute|متجر عطور ومعهد تجميل|Perfumería e instituto de belleza', 'Parfums • cosmétiques • soins|Fragrance • cosmetics • treatments|عطور • مستحضرات تجميل • عناية|Perfumes • cosmética • tratamientos')

T['workwear']=('shop', 'ClothingStore', 'Vêtements professionnels|Workwear showroom|متجر الملابس المهنية|Ropa profesional', 'Uniformes • vêtements professionnels|Uniforms • workwear|أزياء مهنية • زي موحد|Uniformes • ropa de trabajo')

T['chocolatier']=('shop', 'Store', 'Chocolatier|Chocolate shop|متجر شوكولاتة|Chocolatería', 'Chocolats et confiseries|Chocolate and confectionery|شوكولاتة وحلويات|Chocolate y confitería')

T['finegrocery']=('shop', 'GroceryStore', 'Épicerie fine|Gourmet grocery|متجر مواد غذائية مختارة|Tienda gourmet', 'Produits fins|Speciality food|منتجات غذائية مختارة|Productos gourmet')

T['mediterranean']=('food', 'Restaurant', 'Restaurant méditerranéen|Mediterranean restaurant|مطعم متوسطي|Restaurante mediterráneo', 'Cuisine méditerranéenne|Mediterranean cooking|المطبخ المتوسطي|Cocina mediterránea')

T['cinema']=('culture', 'MovieTheater', 'Cinéma|Cinema|سينما|Cine', 'Séances et festivals|Screenings and festivals|عروض ومهرجانات|Proyecciones y festivales')

T['artdecor']=('shop', 'HomeGoodsStore', 'Tableaux & décoration murale|Wall art & décor|لوحات وديكور جداري|Arte mural y decoración', 'Tableaux et décoration|Wall art and décor|لوحات وديكور|Cuadros y decoración')

T['tourismboard']=('services', 'Organization', 'Organisme de promotion touristique|Tourism promotion body|هيئة للترويج السياحي|Organismo de promoción turística', 'Information et promotion touristique|Tourism information and promotion|معلومات وترويج سياحي|Información y promoción turística')

T['optician']=('health', 'Optician', 'Opticien|Optician|اختصاصي بصريات|Óptica', 'Lunettes et lentilles|Glasses and contact lenses|نظارات وعدسات لاصقة|Gafas y lentillas')

T['currencyexchange']=('services', 'FinancialService', 'Bureau de change|Currency exchange|مكتب صرف العملات|Cambio de divisas', 'Change de devises et services de proximité|Foreign exchange and local services|صرف العملات وخدمات محلية|Cambio de divisas y servicios de proximidad')

T['restaurantlounge']=('night', 'Restaurant', 'Restaurant-lounge|Restaurant lounge|مطعم ولاونج|Restaurante-lounge', 'Restauration et soirées|Dining and nightlife|مطعم وسهرات|Restauración y vida nocturna')
T['farmtotable']=('food','Restaurant','Restaurant de saison|Farm-to-table restaurant|مطعم بمكونات موسمية|Restaurante de temporada','Cuisine de saison et produits de ferme|Seasonal cooking and farm produce|مطبخ موسمي ومنتجات المزرعة|Cocina de temporada y productos de granja')
T['australian']=('food','Restaurant','Restaurant australien contemporain|Modern Australian restaurant|مطعم أسترالي معاصر|Restaurante australiano contemporáneo','Cuisine australienne contemporaine|Contemporary Australian cooking|مطبخ أسترالي معاصر|Cocina australiana contemporánea')
T['clothingstore']=('shop','ClothingStore','Magasin de vêtements|Clothing store|متجر ملابس|Tienda de ropa','Prêt-à-porter • accessoires|Clothing • accessories|ملابس • إكسسوارات|Ropa • accesorios')
T['coffeeboutique']=('shop','Store','Boutique de café|Coffee retail shop|متجر القهوة|Tienda de café','Café • machines • accessoires|Coffee • machines • accessories|قهوة • آلات • ملحقات|Café • máquinas • accesorios')
T['cocktailbar']=('night','BarOrPub','Bar à cocktails et à vins|Cocktail and wine bar|بار كوكتيلات ونبيذ|Bar de cócteles y vinos','Cocktails • vins • petites assiettes|Cocktails • wine • small plates|كوكتيلات • نبيذ • أطباق صغيرة|Cócteles • vinos • pequeños platos')
T['electronics']=('shop','ElectronicsStore','Magasin d’électronique|Electronics store|متجر إلكترونيات|Tienda de electrónica','Électronique • accessoires|Electronics • accessories|إلكترونيات • ملحقات|Electrónica • accesorios')
T['telecom']=('services','LocalBusiness','Agence de télécommunications|Telecom service branch|وكالة اتصالات|Oficina de telecomunicaciones','Téléphonie • internet • services|Mobile • internet • customer service|هاتف • إنترنت • خدمات|Telefonía • internet • atención')
T['rugshop']=('shop','HomeGoodsStore','Galerie de tapis et textiles|Rug and textile gallery|رواق زرابي ومنسوجات|Galería de alfombras y textiles','Tapis • textiles|Rugs • textiles|زرابي • منسوجات|Alfombras • textiles')
T['moroccanfashion']=('shop','ClothingStore','Mode marocaine|Moroccan fashion boutique|متجر الأزياء المغربية|Moda marroquí','Caftans • djellabas • jabadors|Caftans • djellabas • jabadors|قفاطين • جلابيب • جبادورات|Caftanes • chilabas • jabadors')
T['shoestore']=('shop','ShoeStore','Magasin de chaussures|Shoe shop|متجر أحذية|Zapatería','Chaussures et maroquinerie|Footwear and leather goods|أحذية ومنتجات جلدية|Calzado y marroquinería')
T['leatherstore']=('shop','Store','Maroquinerie et vêtements en cuir|Leather goods and clothing|متجر الجلود والملابس الجلدية|Marroquinería y ropa de piel','Maroquinerie • vêtements • sur mesure|Leather goods • clothing • made to measure|منتجات جلدية • ملابس • حسب المقاس|Marroquinería • ropa • a medida')
T['medicallab']=('health','MedicalLaboratory','Laboratoire d’analyses médicales|Medical testing laboratory|مختبر التحاليل الطبية|Laboratorio de análisis clínicos','Analyses médicales • prélèvements|Medical tests • sample collection|تحاليل طبية • أخذ عينات|Análisis clínicos • toma de muestras')
T['printshop']=('services','LocalBusiness','Imprimerie et signalétique|Printing and signage|مطبعة ولافتات إعلانية|Imprenta y rotulación','Impression • signalétique • supports de communication|Printing • signage • promotional materials|طباعة • لافتات • مواد تواصل وإشهار|Impresión • rotulación • material publicitario')
T['photostudio']=('services','LocalBusiness','Studio photo et impression|Photo studio and printing|استوديو تصوير وطباعة|Estudio fotográfico e impresión','Photographie • tirages • impression|Photography • photo prints • documents|تصوير • طباعة الصور • الوثائق|Fotografía • copias • documentos')

T['tailor']=('shop','ClothingStore','Tailleur pour homme|Menswear tailor|خياط للأزياء الرجالية|Sastrería masculina','Costumes et confection sur mesure|Suits and made-to-measure tailoring|بدل وتفصيل حسب القياس|Trajes y confección a medida')
T['bank']=('services','BankOrCreditUnion','Agence bancaire|Bank branch|وكالة بنكية|Sucursal bancaria','Services bancaires de proximité|Local banking services|خدمات بنكية محلية|Servicios bancarios de proximidad')
T['parcelservice']=('services','LocalBusiness','Point de dépôt et retrait de colis|Parcel pickup and drop-off point|نقطة إيداع واستلام الطرود|Punto de recogida y entrega de paquetes','Retrait et dépôt de colis|Parcel pickup and drop-off|استلام وإيداع الطرود|Recogida y entrega de paquetes')
T['japanese']=('food','Restaurant','Restaurant japonais|Japanese restaurant|مطعم ياباني|Restaurante japonés','Cuisine japonaise|Japanese cuisine|مطبخ ياباني|Cocina japonesa')
T['turkish']=('food','Restaurant','Restaurant turc|Turkish restaurant|مطعم تركي|Restaurante turco','Cuisine turque|Turkish cuisine|مطبخ تركي|Cocina turca')
T['vietnamese']=('food','Restaurant','Restaurant vietnamien|Vietnamese restaurant|مطعم فيتنامي|Restaurante vietnamita','Cuisine vietnamienne|Vietnamese cuisine|مطبخ فيتنامي|Cocina vietnamita')

T['nightclub']=('night','NightClub','Discothèque|Nightclub|نادٍ ليلي|Discoteca','DJ sets et spectacles|DJ sets and live performances|عروض دي جي وعروض حية|Sesiones de DJ y actuaciones en directo')

T['sportstore']=('shop','SportingGoodsStore','Magasin de sport|Sporting goods store|متجر معدات وملابس رياضية|Tienda de deporte','Chaussures, vêtements et équipements sportifs|Athletic footwear, apparel and equipment|أحذية وملابس ومعدات رياضية|Calzado, ropa y material deportivo')

T['florist']=('shop','Florist','Fleuriste|Florist|محل زهور|Floristería','Bouquets • composition florale|Bouquets • floral arrangements|باقات • تنسيقات الزهور|Ramos • arreglos florales')
T['floristcafe']=('shop','Florist','Fleuriste & café|Florist & coffee shop|محل زهور ومقهى|Floristería y cafetería','Fleurs • café • décoration|Flowers • coffee • decor|زهور • مقهى • ديكور|Flores • café • decoración')
T['barber']=('wellness','HairSalon','Barbier|Barbershop|حلاق رجالي|Barbería','Coiffure homme • barbe|Men’s haircuts • beard grooming|حلاقة الرجال • العناية باللحية|Corte masculino • barba')
T['laundry']=('services','DryCleaningOrLaundry','Laverie automatique|Self-service laundromat|مغسلة ذاتية|Lavandería autoservicio','Lavage • séchage|Washing • drying|غسيل • تجفيف|Lavado • secado')

T['postoffice']=('services','PostOffice','Bureau de poste|Post office|مكتب بريد|Oficina de correos','Courrier • services postaux|Mail • postal services|المراسلات • الخدمات البريدية|Correspondencia • servicios postales')
T['carrental']=('services','AutoRental','Location de voitures|Car rental agency|وكالة كراء السيارات|Alquiler de coches','Location de véhicules • retrait et retour|Vehicle rentals • pickup and return|كراء السيارات • الاستلام والإرجاع|Alquiler de vehículos • recogida y devolución')
T['icecream']=('food','IceCreamShop','Glacier|Ice cream shop|محل آيس كريم|Heladería','Glaces • sorbets • desserts|Ice creams • sorbets • desserts|آيس كريم • سوربيه • حلويات|Helados • sorbetes • postres')

T['toyshop']=('shop','Store','Magasin de jeux et jouets|Toy and game store|متجر ألعاب|Juguetería','Jouets • jeux de société • éveil|Toys • board games • early learning|ألعاب • ألعاب جماعية • تنمية المهارات|Juguetes • juegos de mesa • estimulación')
T['familyentertainment']=('culture','AmusementPark','Loisirs en famille|Family entertainment center|فضاء ترفيه عائلي|Centro de ocio familiar','Jeux et attractions • activités en famille|Games and attractions • family activities|ألعاب وأنشطة عائلية|Juegos y atracciones • actividades familiares')
T['culturalcenter']=('culture','CivicStructure','Centre culturel|Cultural center|مركز ثقافي|Centro cultural','Parcours • théâtre • expositions|Experiences • theater • exhibitions|مسارات • مسرح • معارض|Recorridos • teatro • exposiciones')

T['spanish']=('food','Restaurant','Restaurant espagnol|Spanish restaurant|مطعم إسباني|Restaurante español','Cuisine espagnole|Spanish cuisine|المطبخ الإسباني|Cocina española')

T['lebanese']=('food','Restaurant','Restaurant libanais|Lebanese restaurant|مطعم لبناني|Restaurante libanés','Cuisine libanaise|Lebanese cuisine|المطبخ اللبناني|Cocina libanesa')
T['tennisclub']=('wellness','SportsActivityLocation','Club de tennis|Tennis club|نادي تنس|Club de tenis','Tennis • activités sportives|Tennis • sports activities|تنس • أنشطة رياضية|Tenis • actividades deportivas')
T['conferencecenter']=('culture','EventVenue','Palais des congrès|Convention center|قصر المؤتمرات|Palacio de congresos','Congrès • expositions • concerts • galas|Conferences • exhibitions • concerts • galas|مؤتمرات ومعارض وحفلات|Congresos • exposiciones • conciertos • galas')

T['portuguese']=('food','Restaurant','Restaurant portugais|Portuguese restaurant|مطعم برتغالي|Restaurante portugués','Cuisine portugaise|Portuguese cuisine|المطبخ البرتغالي|Cocina portuguesa')

T['luggage_storage']=('services','LocalBusiness','Consigne à bagages|Luggage storage|حفظ الأمتعة|Consigna de equipaje','Garde de bagages • modalités de dépôt|Luggage storage • drop-off arrangements|حفظ الأمتعة • شروط الإيداع|Consigna • condiciones de depósito')

T['babystore']=('shop','Store','Magasin de puériculture|Baby products store|متجر مستلزمات الرضع|Tienda de puericultura','Puériculture • vêtements • jouets|Baby essentials • clothing • toys|مستلزمات الرضع • الملابس • الألعاب|Puericultura • ropa • juguetes')

T['billiards']=('culture','SportsActivityLocation','Salle de billard|Billiards hall|قاعة بلياردو|Sala de billar','Billard • snooker • café|Billiards • snooker • café|بلياردو • سنوكر • مقهى|Billar • snooker • café')
T['perfumerystudio']=('shop','Store','Atelier de parfumerie|Perfume studio|ورشة صناعة العطور|Taller de perfumería','Création de parfums • ateliers|Perfume creation • workshops|صناعة العطور • ورشات|Creación de perfumes • talleres')

T['audiovisualstudio']=('services','LocalBusiness','Studio audiovisuel|Audiovisual production studio|استوديو إنتاج سمعي بصري|Estudio de producción audiovisual','Podcasts • photo • vidéo|Podcasts • photography • video|بودكاست • تصوير • فيديو|Pódcast • fotografía • vídeo')

# Distinct source-backed categories for movement studios and organic grocery shops.
T['yogastudio']=('wellness','SportsActivityLocation','Studio de yoga et danse|Yoga and dance studio|استوديو يوغا ورقص|Estudio de yoga y danza','Yoga • danse|Yoga • dance|يوغا • رقص|Yoga • danza')
T['organicgrocery']=('shop','GroceryStore','Épicerie biologique|Organic grocery|متجر أغذية عضوية|Tienda de alimentación ecológica','Produits biologiques • alimentation|Organic groceries • food|أغذية عضوية • بقالة|Productos ecológicos • alimentación')
