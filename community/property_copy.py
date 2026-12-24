"""Shared localized real-estate vocabulary. No agency directory."""
LANGS=('fr','en','ar','es')
PATHS=('/immobilier/','/en/property/','/ar/aqarat/','/es/inmobiliaria/')
PRIVACY=('/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/')
TERMS=('/conditions-utilisation/','/en/terms/','/ar/chourout-istikhdam/','/es/condiciones-de-uso/')
TYPES={
'apartment':('Appartement','Apartment','شقة','Apartamento'),
'studio':('Studio','Studio','استوديو','Estudio'),
'house':('Maison','House','منزل','Casa'),
'villa':('Villa','Villa','فيلا','Villa'),
'riad':('Riad','Riad','رياض','Riad'),
'duplex':('Duplex / penthouse','Duplex / penthouse','دوبلكس / بنتهاوس','Dúplex / ático'),
'building':('Immeuble','Building','عمارة','Edificio'),
'land':('Terrain','Land','أرض','Terreno'),
'shop':('Local commercial / boutique','Retail premises / shop','محل تجاري','Local comercial / tienda'),
'office':('Bureau','Office','مكتب','Oficina'),
'showroom':('Showroom','Showroom','قاعة عرض','Sala de exposición'),
'warehouse':('Entrepôt / dépôt','Warehouse / storage','مستودع','Almacén'),
'workshop':('Atelier','Workshop','ورشة','Taller'),
'garage':('Garage / stationnement','Garage / parking','مرآب / موقف سيارات','Garaje / aparcamiento'),
'hospitality':('Hôtel / maison d’hôtes','Hotel / guesthouse','فندق / دار ضيافة','Hotel / casa de huéspedes'),
'restaurant':('Restaurant / café','Restaurant / cafe','مطعم / مقهى','Restaurante / cafetería'),
'business':('Fonds de commerce / droit au bail','Business premises / lease transfer','أصل تجاري / حق الكراء','Negocio / traspaso de local'),
'other':('Autre bien immobilier','Other property','عقار آخر','Otro inmueble'),
}
DEALS={'sale':('Vente','Sale','بيع','Venta'),'rent':('Location','Rental','كراء','Alquiler')}
TITLE=('Immobilier à Guéliz, Marrakech : vente et location','Real estate in Guéliz, Marrakech: property for sale and rent','عقارات جليز مراكش للبيع والكراء','Inmuebles en Guéliz, Marrakech: venta y alquiler')
DESC=('Vendez, louez ou recherchez un bien à Guéliz et à l’Hivernage : appartements, villas, bureaux, commerces, terrains, garages et autres biens.','Buy, rent, sell, or let property in Guéliz and Hivernage, from apartments and villas to shops, offices, garages, and land.','بيع وكراء العقارات في جليز والحي الشتوي بمراكش: شقق وفيلات ومكاتب ومحلات تجارية وأراضٍ ومرائب.','Compra, vende o alquila inmuebles en Guéliz e Hivernage: pisos, villas, oficinas, locales, garajes y terrenos.')
LAND=[
('Immobilier à Guéliz','Un bien à vendre, à louer ou à trouver ?','Résidentiel, commercial et professionnel. Confiez-nous votre projet immobilier à Guéliz et à l’Hivernage.','Proposer un bien','Je recherche un bien','Votre projet immobilier','Vente ou location','Type de bien','Tous les biens','Tous les types','Biens disponibles','Aucun bien publié pour le moment. Indiquez-nous ce que vous recherchez.','Être contacté','Prix sur demande','Bien proposé','Une démarche simple','1. Décrivez votre bien ou votre recherche.','2. Nous étudions votre demande et les informations fournies.','3. Nous vous contactons pour organiser la mise en relation et convenir des conditions.','Aucun frais ni engagement au dépôt de votre demande. Toute rémunération fait l’objet d’un accord distinct.','Impossible de charger les annonces. Vous pouvez nous envoyer votre recherche.'),
('Real estate in Guéliz','A property to sell, rent out, or find?','Residential, commercial, and professional property. Tell us about your property project in Guéliz and Hivernage.','Submit a property','I’m looking for property','Your property project','Sale or rental','Property type','All properties','All types','Available properties','No properties are published yet. Tell us what you are looking for.','Request information','Price on request','Property listing','How it works','1. Describe your property or search.','2. We review your request and the information provided.','3. We contact you to arrange an introduction and agree on the terms.','Submitting a request is free and does not commit you. Any compensation is agreed separately.','Listings could not be loaded. You can still send us your search.'),
('عقارات جليز','عندك عقار للبيع أو الكراء؟ أم تبحث عن عقار؟','عقارات سكنية وتجارية ومهنية في جليز والحي الشتوي بمراكش. أخبرنا بمشروعك العقاري.','اقترح عقاراً','أبحث عن عقار','مشروعك العقاري','بيع أو كراء','نوع العقار','جميع العقارات','جميع الأنواع','العقارات المتاحة','لا توجد إعلانات منشورة حالياً. أخبرنا بالعقار الذي تبحث عنه.','طلب المعلومات','الثمن عند الطلب','إعلان عقاري','كيف تتم العملية؟','1. صف العقار أو ما تبحث عنه.','2. نراجع طلبك والمعلومات المقدمة.','3. نتواصل معك لتنظيم الربط بين الأطراف والاتفاق على الشروط.','إرسال الطلب مجاني ولا يلزمك بأي التزام. يتم الاتفاق على أي أتعاب بشكل منفصل.','تعذر تحميل الإعلانات. يمكنك إرسال طلب البحث.'),
('Inmuebles en Guéliz','¿Quieres vender, alquilar o encontrar un inmueble?','Viviendas, locales comerciales y espacios profesionales en Guéliz e Hivernage. Cuéntanos tu proyecto inmobiliario.','Ofrecer un inmueble','Busco un inmueble','Tu proyecto inmobiliario','Venta o alquiler','Tipo de inmueble','Todos los inmuebles','Todos los tipos','Inmuebles disponibles','Todavía no hay anuncios publicados. Cuéntanos qué estás buscando.','Solicitar información','Precio a consultar','Anuncio inmobiliario','Cómo funciona','1. Describe el inmueble o tu búsqueda.','2. Revisamos tu solicitud y los datos facilitados.','3. Te contactamos para organizar la puesta en relación y acordar las condiciones.','Enviar la solicitud es gratuito y no implica compromiso. Cualquier remuneración se acuerda por separado.','No se han podido cargar los anuncios. Puedes enviarnos tu búsqueda.')
]
FORM=[
('Proposer un bien','Rechercher un bien','Vos coordonnées','Nom','Adresse e-mail','Téléphone / WhatsApp','Votre qualité','Propriétaire','Représentant autorisé','Votre projet','Vente ou location','Type de bien','Quartier / secteur','Adresse exacte (privée, facultative)','Surface (m²)','Prix demandé (MAD)','Budget maximal (MAD)','Ne pas afficher le prix','Description et caractéristiques','Photos du bien (facultatif, 3 maximum)','Je suis autorisé à proposer ce bien et à transmettre ces photos. J’autorise la publication des caractéristiques et photos après vérification, sans mes coordonnées ni l’adresse exacte.','J’ai lu la politique de confidentialité et j’accepte d’être contacté pour ce projet.','Envoyer ma demande','Votre demande a bien été reçue. Nous l’étudierons avant toute publication ou mise en relation.','Vérifiez les informations et les fichiers, puis réessayez.','Retour à l’immobilier','Ne transmettez ni document d’identité, ni titre de propriété, ni donnée bancaire.','Votre demande ne constitue pas un mandat ni un accord de commission.','Politique de confidentialité','Conditions d’utilisation','Facultatif','Référence du bien','Disponibilité et précisions'),
('Submit a property','Search for property','Contact details','Name','Email address','Phone / WhatsApp','Your role','Owner','Authorized representative','Your project','Sale or rental','Property type','Neighborhood / area','Exact address (private, optional)','Floor or land area (m²)','Asking price (MAD)','Maximum budget (MAD)','Keep the price private','Description and features','Property photos (optional, up to 3)','I am authorized to offer this property and provide these photos. I allow reviewed property details and photos to be published without my contact details or exact address.','I have read the privacy policy and agree to be contacted about this project.','Submit request','We received your request. We will review it before any publication or introduction.','Check your information and files, then try again.','Back to real estate','Do not submit identification, title deeds, or bank details.','Submitting this form is not a mandate or commission agreement.','Privacy policy','Terms of use','Optional','Property reference','Availability and details'),
('اقتراح عقار','البحث عن عقار','معلومات التواصل','الاسم','البريد الإلكتروني','الهاتف / واتساب','صفتك','مالك','ممثل مفوض','مشروعك','بيع أو كراء','نوع العقار','الحي / المنطقة','العنوان الدقيق (خاص واختياري)','المساحة (م²)','الثمن المطلوب (درهم)','الميزانية القصوى (درهم)','عدم نشر الثمن','الوصف والمواصفات','صور العقار (اختياري، 3 على الأكثر)','لدي صلاحية عرض هذا العقار وتقديم صوره. أسمح بنشر مواصفاته وصوره بعد المراجعة دون معلومات التواصل أو العنوان الدقيق.','قرأت سياسة الخصوصية وأوافق على التواصل معي بخصوص هذا المشروع.','إرسال الطلب','تم استلام طلبك. سنراجعه قبل أي نشر أو ربط بين الأطراف.','تحقق من المعلومات والملفات وحاول مرة أخرى.','العودة إلى قسم العقارات','لا ترسل وثائق الهوية أو الملكية أو البيانات البنكية.','هذا الطلب ليس تفويضاً ولا اتفاقاً على عمولة.','سياسة الخصوصية','شروط الاستخدام','اختياري','مرجع العقار','التوفر والتفاصيل'),
('Ofrecer un inmueble','Buscar un inmueble','Datos de contacto','Nombre','Correo electrónico','Teléfono / WhatsApp','Tu condición','Propietario','Representante autorizado','Tu proyecto','Venta o alquiler','Tipo de inmueble','Barrio / zona','Dirección exacta (privada, opcional)','Superficie (m²)','Precio solicitado (MAD)','Presupuesto máximo (MAD)','Ocultar el precio','Descripción y características','Fotos del inmueble (opcional, máximo 3)','Estoy autorizado para ofrecer este inmueble y facilitar sus fotos. Autorizo publicar los datos y fotos revisados sin mis datos de contacto ni dirección exacta.','He leído la política de privacidad y acepto que me contacten sobre este proyecto.','Enviar solicitud','Hemos recibido tu solicitud. La revisaremos antes de publicar o poner en contacto a las partes.','Comprueba tus datos y archivos e inténtalo de nuevo.','Volver a inmuebles','No envíes documentos de identidad, títulos de propiedad ni datos bancarios.','Enviar este formulario no constituye un mandato ni un acuerdo de comisión.','Política de privacidad','Condiciones de uso','Opcional','Referencia del inmueble','Disponibilidad y detalles')
]
PERIODS={'day':('Par jour','Per day','في اليوم','Por día'),'week':('Par semaine','Per week','في الأسبوع','Por semana'),'month':('Par mois','Per month','في الشهر','Por mes'),'year':('Par an','Per year','في السنة','Por año')}
EXTRA=[
('Période de location','Chambres','Salles de bain','Budget maximum (MAD)','Surface minimale (m²)','Réinitialiser','Aucun bien ne correspond à ces critères.','m²'),
('Rental period','Bedrooms','Bathrooms','Maximum budget (MAD)','Minimum area (m²)','Reset filters','No properties match these filters.','m²'),
('مدة الكراء','غرف النوم','الحمامات','الميزانية القصوى (درهم)','المساحة الدنيا (م²)','مسح الفلاتر','لا توجد عقارات بهذه المواصفات.','م²'),
('Periodo de alquiler','Dormitorios','Baños','Presupuesto máximo (MAD)','Superficie mínima (m²)','Restablecer','Ningún inmueble coincide con estos filtros.','m²')
]
# Optional, type-specific factual fields; no document uploads or invented property claims.
QUICK=[
 ('L’essentiel suffit. Vous pouvez ajouter des précisions si vous le souhaitez.','Ajouter plus de détails (facultatif)','Un e-mail OU un numéro de téléphone suffit.','Choisir le type de bien','Choisir','Précisez le quartier si vous le connaissez','Ajoutez quelques mots ou une photo.','Indiquez vos critères, même brièvement.','Informations complémentaires','Non précisé'),
 ('Just the essentials are enough. Add more details if you like.','Add more details (optional)','An email OR a phone number is enough.','Choose a property type','Choose','Neighborhood, if you know it','Add a few words or a photo.','Tell us your requirements, even briefly.','Additional details','Not specified'),
 ('يكفي تقديم المعلومات الأساسية، ويمكنك إضافة تفاصيل أخرى إذا أردت.','إضافة تفاصيل أخرى (اختياري)','يكفي البريد الإلكتروني أو رقم الهاتف.','اختر نوع العقار','اختر','الحي إن كنت تعرفه','أضف وصفاً مختصراً أو صورة.','اذكر ما تبحث عنه ولو باختصار.','تفاصيل إضافية','غير محدد'),
 ('Solo necesitamos lo esencial. Añade más detalles si lo deseas.','Añadir más detalles (opcional)','Basta con un correo electrónico O un teléfono.','Elige el tipo de inmueble','Elegir','Barrio, si lo conoces','Añade unas palabras o una foto.','Indica lo que buscas, aunque sea brevemente.','Información adicional','Sin especificar')
]
YES_NO={'yes':('Oui','Yes','نعم','Sí'),'no':('Non','No','لا','No')}
FIELDS={
 'furnished':(('Meublé','Furnished','مفروش','Amueblado'),YES_NO),
 'floor':(('Étage','Floor','الطابق','Planta'),{'ground':('Rez-de-chaussée','Ground floor','الطابق الأرضي','Planta baja'),'1':('1er','1st','الأول','1ª'),'2':('2e','2nd','الثاني','2ª'),'3':('3e','3rd','الثالث','3ª'),'4':('4e','4th','الرابع','4ª'),'5plus':('5e ou plus','5th or above','الخامس أو أعلى','5ª o superior')}),
 'elevator':(('Ascenseur','Elevator','مصعد','Ascensor'),YES_NO),
 'outdoor':(('Balcon / terrasse','Balcony / terrace','شرفة / تراس','Balcón / terraza'),YES_NO),
 'parking':(('Stationnement','Parking','موقف سيارات','Aparcamiento'),YES_NO),
 'pool':(('Piscine','Pool','مسبح','Piscina'),YES_NO),
 'condition':(('État du bien','Condition','حالة العقار','Estado'),{'new':('Neuf','New','جديد','Nuevo'),'good':('Bon état','Good condition','حالة جيدة','Buen estado'),'renovate':('À rénover','Needs renovation','يحتاج إلى تجديد','A reformar')}),
 'frontage':(('Largeur de façade (m)','Frontage width (m)','عرض الواجهة (م)','Ancho de fachada (m)'),300),
 'ceiling':(('Hauteur sous plafond (m)','Ceiling height (m)','ارتفاع السقف (م)','Altura libre (m)'),100),
 'loading':(('Accès utilitaire / livraison','Delivery / vehicle access','ولوج مركبات التوصيل','Acceso de carga / reparto'),YES_NO),
 'electricity':(('Électricité','Electricity','الكهرباء','Electricidad'),YES_NO),
 'water':(('Eau','Water','الماء','Agua'),YES_NO),
 'road':(('Accès à la route','Road access','الولوج إلى الطريق','Acceso por carretera'),YES_NO),
 'land_use':(('Usage annoncé','Intended land use','الاستعمال المعلن','Uso previsto'),{'residential':('Résidentiel','Residential','سكني','Residencial'),'commercial':('Commercial','Commercial','تجاري','Comercial'),'mixed':('Mixte','Mixed-use','مختلط','Mixto'),'other':('Autre','Other','آخر','Otro')}),
 'rooms':(('Nombre de chambres / unités','Rooms / units','عدد الغرف أو الوحدات','Habitaciones / unidades'),1000),
 'vehicle':(('Type de stationnement','Parking type','نوع المرآب','Tipo de aparcamiento'),{'garage':('Garage fermé','Enclosed garage','مرآب مغلق','Garaje cerrado'),'covered':('Place couverte','Covered space','موقف مغطى','Plaza cubierta'),'open':('Place extérieure','Outdoor space','موقف خارجي','Plaza exterior')}),
 'private_access':(('Accès indépendant','Independent access','مدخل مستقل','Acceso independiente'),YES_NO),
 'business_equipment':(('Équipement inclus','Equipment included','معدات مشمولة','Equipamiento incluido'),YES_NO)
}
RESIDENTIAL={'apartment','studio','house','villa','riad','duplex'}
FIELD_TYPES={
 **{k:['furnished','floor','elevator','outdoor','parking','condition'] for k in ('apartment','studio','duplex')},
 **{k:['furnished','outdoor','parking','pool','condition','private_access'] for k in ('house','villa','riad')},
 'building':['rooms','elevator','parking','condition','private_access'],
 'land':['land_use','road','electricity','water'],
 'shop':['frontage','floor','ceiling','loading','water','electricity','condition','private_access'],
 'office':['floor','elevator','parking','furnished','condition','private_access'],
 'showroom':['frontage','ceiling','loading','parking','electricity','condition'],
 'warehouse':['ceiling','loading','electricity','water','road','condition','private_access'],
 'workshop':['ceiling','loading','electricity','water','condition','private_access'],
 'garage':['vehicle','private_access','electricity','ceiling'],
 'hospitality':['rooms','pool','parking','elevator','condition','business_equipment'],
 'restaurant':['frontage','outdoor','business_equipment','water','electricity','condition'],
 'business':['business_equipment','frontage','condition','private_access'],
 'other':['condition','private_access'],
}
