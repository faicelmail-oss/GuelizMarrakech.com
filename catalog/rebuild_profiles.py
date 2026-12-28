"""Rebuild existing profile/directory pages without disturbing editorial homepage."""
from pathlib import Path
import re,json,html,sys
from profile_hotel_info import decorate
exec((Path(__file__).parent/'build_catalog.py').read_text().split('# Existing source pages are preserved')[0])
C=[
['Suivre','J’aime','Partager','Donner un avis','Ajouter des photos','Compte','Recommandations','Avis de la communauté','Photos de la communauté','Pas encore d’avis.','Aucune photo publiée pour le moment.','Suivre cet établissement','Connexion','Créer un compte','Les contributions seront disponibles dès l’ouverture des comptes.','Activité','Coordonnées','Voir le site','Vous recommandez ce lieu ?','Oui','Non','Votre expérience','Publier','Nom public','Adresse e-mail','Mot de passe','Se déconnecter','Enregistré','Copier le lien','Photos soumises à modération','Vos lieux suivis','Supprimer mon compte','Recommandé','sur','avis','Envoyé pour modération','Établissement indépendant de notre plateforme','Rechercher un établissement','Les avis doivent refléter votre propre expérience.','Connexion impossible. Réessayez.'],
['Follow','Like','Share','Write a review','Add photos','Account','Recommendations','Community reviews','Community photos','No reviews yet.','No community photos yet.','Follow this place','Sign in','Create an account','Contributions will open when accounts are available.','Business activity','Contact details','Visit website','Would you recommend this place?','Yes','No','Your experience','Submit','Public name','Email address','Password','Sign out','Saved','Copy link','Photos are moderated before publication','Places you follow','Delete my account','Recommended','of','reviews','Submitted for moderation','Independent establishment listed on our platform','Find a place','Reviews must reflect your own experience.','Unable to sign in. Please try again.'],
['متابعة','إعجاب','مشاركة','كتابة تقييم','إضافة صور','حسابي','التوصيات','آراء الزوار','صور الزوار','لا توجد آراء بعد.','لا توجد صور منشورة بعد.','متابعة هذا المكان','تسجيل الدخول','إنشاء حساب','ستتاح المشاركات عند تفعيل الحسابات.','النشاط','بيانات الاتصال','زيارة الموقع','هل تنصح بهذا المكان؟','نعم','لا','تجربتك','إرسال','الاسم الظاهر','البريد الإلكتروني','كلمة المرور','تسجيل الخروج','تم الحفظ','نسخ الرابط','تُراجع الصور قبل نشرها','الأماكن التي تتابعها','حذف حسابي','ينصحون به','من أصل','تقييمات','تم الإرسال للمراجعة','مؤسسة مستقلة مدرجة على منصتنا','البحث عن مؤسسة','يرجى مشاركة تجربتك الشخصية فقط.','تعذر تسجيل الدخول. حاول مرة أخرى.'],
['Seguir','Me gusta','Compartir','Escribir una reseña','Añadir fotos','Cuenta','Recomendaciones','Opiniones de la comunidad','Fotos de la comunidad','Todavía no hay reseñas.','Todavía no hay fotos publicadas.','Seguir este lugar','Iniciar sesión','Crear una cuenta','Las contribuciones se abrirán cuando estén disponibles las cuentas.','Actividad','Datos de contacto','Visitar web','¿Recomendarías este lugar?','Sí','No','Tu experiencia','Enviar','Nombre público','Correo electrónico','Contraseña','Cerrar sesión','Guardado','Copiar enlace','Las fotos se moderan antes de publicarse','Lugares que sigues','Eliminar mi cuenta','Lo recomiendan','de','reseñas','Enviado para moderación','Establecimiento independiente incluido en nuestra plataforma','Buscar un establecimiento','Las reseñas deben reflejar tu propia experiencia.','No se ha podido iniciar sesión. Inténtalo de nuevo.']]
def act(key,txt):return f'<button type="button" class="community-action" data-action="{key}">{e(txt)}</button>'
def newprofile(d,l):
 j=L.index(l);u=U[j];c=C[j];p=OUT/route(l,d).lstrip('/')/'index.html';old=p.read_text()
 phone=d.get('phone');website=d.get('website');email=d.get('email');insta=d.get('instagram')
 hrs=hours(d);address=d['address']; name=d['name'];ty=d['types'][j];group=d['group']
 title=f'{name} – {ty} | Guéliz Marrakech'
 def row(label,val):return f'<div class="detail-row"><dt>{e(label)}</dt><dd>{val}</dd></div>'
 def ext(url,label):return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
 ct=row(u[10],e(address))
 if phone:ct+=row(u[11],f'<a dir="ltr" href="tel:{re.sub(r"[^+0-9]","",phone)}">{e(phone)}</a>')
 if website:ct+=row(u[12],ext(website,urllib.parse.urlparse(website).netloc.removeprefix('www.')))
 if email:ct+=row('Email',f'<a href="mailto:{e(email)}" dir="ltr">{e(email)}</a>')
 if insta:ct+=row('Instagram',ext(insta,'Instagram'))
 if d.get('whatsapp'):ct+=row('WhatsApp',ext(d['whatsapp'],'WhatsApp'))
 map_label=['Voir la rue','View street','عرض الشارع','Ver la calle'][j] if d.get('mapUnverified') else u[13]
 ct+=row(map_label,ext(d['maps'],map_label))
 closed_label=['Fermé','Closed','مغلق','Cerrado'][j]
 hours_label=['Horaires publiés par l’établissement','Hours published by the establishment','ساعات العمل المنشورة من المؤسسة','Horario publicado por el establecimiento'][j]
 hours_heading=d.get('hoursLabel',[u[14]]*4)[j]
 htm='<dl class="hours-list">'+''.join(row(DAYS[j][i],f'<span dir="ltr">{e(" / ".join(hrs.get(dy,[]))) if dy in hrs else (closed_label if dy in d.get("closedDays",[]) else u[16])}</span>') for i,dy in enumerate(DAYS[1]) if dy in hrs or dy in d.get('closedDays',[]))+'</dl>' if hrs else ''
 refs=' · '.join([ext(website,u[18])] if website else [])+(' · '+ext(d['reference'],u[34]) if d.get('reference') else '')
 refs=(refs+' · ' if refs else '')+ext(d['maps'],u[19])
 nearby=f' · {u[29]}' if d['nearby'] else ''
 has_hours=bool(hrs or d.get('hoursNote'))
 nav=[('about',u[7]),('contact',c[16])]+([('hours',hours_heading)] if has_hours else [])+[('reviews',c[7])]
 more=sorted([x for x in D if x['group']==group and x!=d],key=lambda x:x['name'])[:4]
 rel=''.join(f'<li><a href="{route(l,x)}">{e(x["name"])}</a><span>{e(x["types"][j])}</span></li>' for x in more)
 description=info(d,j)
 meta_description=d.get('profileMeta',[description[:170]]*4)[j]
 menu=d.get('menu')
 menu_link=ext(menu,['Carte du restaurant','Restaurant menu','قائمة الطعام','Carta del restaurante'][j]) if menu else ''
 practical=''
 if d.get('decisionFacts'):
  practical=f'<section class="information-section" id="practical"><h2>{u[9]}</h2><ul class="practical-facts">'+''.join(f'<li>{e(fact)}</li>' for fact in d['decisionFacts'][j])+'</ul></section>'
 if d['type']=='pharmacy':
  # Authoritative current duty rosters, not predicted overnight availability.
  day='https://www.syndicat-pharmaciens-marrakech.com/pharmacies-de-garde-marrakech/grand-gueliz'
  night='https://www.syndicat-pharmaciens-marrakech.com/pharmacies-de-garde-marrakech-nuit/grand-gueliz'
  city='https://www.syndicat-pharmaciens-marrakech.com/pharmacies-de-garde-marrakech-nuit'
  title=['Pharmacie de garde','On-duty pharmacy','صيدلية الحراسة','Farmacia de guardia'][j]
  explanation=['Les gardes changent. Vérifiez le calendrier daté et appelez avant de vous déplacer.','Duty rotations change. Check the dated roster and call before going.','تتغير مواعيد الحراسة؛ تحقق من الجدول المؤرخ واتصل قبل التنقل.','Las guardias cambian. Consulta el calendario fechado y llama antes de desplazarte.'][j]
  labels=[['Gardes de jour à Guéliz','Gardes de nuit à Guéliz','Gardes de nuit à Marrakech'],['Day-duty pharmacies in Guéliz','Night-duty pharmacies in Guéliz','Night-duty pharmacies in Marrakech'],['صيدليات حراسة النهار بجليز','صيدليات حراسة الليل بجليز','صيدليات حراسة الليل بمراكش'],['Guardias diurnas de Guéliz','Guardias nocturnas de Guéliz','Guardias nocturnas de Marrakech']][j]
  practical+='<section class="information-section" id="pharmacy-duty"><h2>'+e(title)+'</h2><p>'+e(explanation)+'</p><ul class="practical-facts">'+''.join('<li>'+ext(url,label)+'</li>' for url,label in zip((day,night,city),labels))+'</ul></section>'
 if d.get('visitorLinks'):
  title=['Contacts et informations utiles','Useful contacts and information','اتصالات ومعلومات مفيدة','Contactos e información útil'][j]
  practical+='<section class="information-section" id="visitor-contacts"><h2>'+e(title)+'</h2><ul class="practical-facts">'+''.join('<li>'+ext(item['url'],item['labels'][j])+'</li>' for item in d['visitorLinks'])+'</ul></section>'
 if d.get('newsLink'):
  link=['/actualites/','/en/whats-new/','/ar/akhbar/','/es/actualidad/'][j]; label=['Expositions et rendez-vous à Guéliz','Exhibitions and events in Guéliz','المعارض والفعاليات في كيليز','Exposiciones y eventos de Guéliz'][j]
  practical+=f'<p><a href="{link}">{e(label)}</a></p>'
 if d.get('workspaceGuide'):
  link=['/coworking/','/en/coworking/','/ar/amal-moshtarak/','/es/coworking/'][j]; label=['Comparer les espaces de coworking à Guéliz','Compare Guéliz coworking spaces','مقارنة فضاءات العمل المشترك في كيليز','Comparar espacios de coworking de Guéliz'][j]
  practical+=f'<p><a href="{link}">{e(label)}</a></p>'
 if d.get('hoursNote'):htm=f'<p>{e(d["hoursNote"][j])}</p>'
 hours_section=f'<section id="hours" class="information-section"><h2>{hours_heading}</h2>{htm}'+(f'<p class="quiet">{hours_label if d.get("officialHours") else u[15]}</p>' if hrs else '')+'</section>' if has_hours else ''
 body=f'''<nav class="crumbs" aria-label="{u[24]}"><a href="{H[l]}">{u[23]}</a> / <a href="{route(l)}">{u[24]}</a> / <span>{e(name)}</span></nav>
 <div class="place-heading" data-place="{d['slug']}"><div><p class="place-type">{e(ty)}{nearby}</p><h1>{e(name)}</h1><p class="place-address">{e(address)}</p><div class="community-stat" id="community-stat" hidden></div></div><div class="contact-actions"><a class="action-main" href="{e(d['maps'])}" target="_blank" rel="noopener">{map_label}</a>{f'<a class="action-secondary" href="tel:{re.sub(r"[^+0-9]","",phone)}">{u[11]}</a>' if phone else ''}{f'<a class="action-secondary" href="{e(website)}" target="_blank" rel="noopener">{c[17]}</a>' if website else ''}</div></div>
 <div class="community-bar">{act('like',c[1])}{act('share',c[2])}{act('review',c[3])}<span class="live-status" id="community-status" role="status"></span></div>
 <section id="photos" class="contributed-photos" hidden aria-label="{c[8]}"><h2>{c[8]}</h2><div id="community-gallery"></div></section>
 <nav class="section-nav" aria-label="{u[24]}">{''.join(f'<a href="#{i}">{e(t)}</a>' for i,t in nav)}</nav>
 <div class="info-columns"><div class="main-info">
 <section id="about" class="information-section"><h2>{u[7]}</h2><p class="description">{e(description)}</p><dl class="detail-list">{row(c[15],e(ty))}{row(u[8],e(d['services'][j].replace('•',' · ')))}</dl>{f'<p>{menu_link}</p>' if menu_link else ('' if practical else f'<p class="quiet">{e(ADVICE[group][j])}</p>')}</section>{practical}
 <section id="reviews" class="information-section"><div class="section-head"><h2>{c[7]}</h2>{act('review',c[3])}</div><div id="review-list"><p class="quiet">{c[9]}</p></div></section>
 <section class="information-section"><div class="section-head"><h2>{c[8]}</h2>{act('photo',c[4])}</div><p id="photo-status" class="quiet">{c[10]}</p></section>
 <section class="information-section source-section"><h2>{u[17]}</h2><p>{refs}</p><p class="quiet">{u[20]}</p></section></div>
 <aside class="side-info"><section id="contact" class="information-section"><h2>{c[16]}</h2><dl class="detail-list">{ct}</dl></section>{hours_section}</aside></div>
 <section class="information-section related"><div class="section-head"><h2>{u[21]}</h2><a href="{route(l)}">{u[0]}</a></div><ul>{rel}</ul></section>'''
 def update_ld(m):
  ld=json.loads(m[1]);entity=next(x for x in ld['@graph'] if x.get('@id','').endswith('#place'));entity['description']=description;entity['address']['streetAddress']=address.split(', Marrakech')[0].split(', Marrakesh')[0]
  if website or insta:entity['sameAs']=[x for x in [website,insta] if x]
  if phone:entity['telephone']=phone
  else:entity.pop('telephone',None)
  if d.get('mapUnverified'):
   entity.pop('hasMap',None);entity.pop('geo',None)
  else:entity['hasMap']=d['maps']
  entity.pop('openingHoursSpecification',None)
  if d.get('officialHours') and not d.get('hoursLabel'):
   entity['openingHoursSpecification']=[{'@type':'OpeningHoursSpecification','dayOfWeek':'https://schema.org/'+day,'opens':span.split('-')[0],'closes':span.split('-')[1]} for day,spans in hrs.items() for span in spans]
   if not entity['openingHoursSpecification']:entity.pop('openingHoursSpecification')
  if not menu:entity.pop('hasMenu',None)
  if menu:entity['hasMenu']=menu
  if email:entity['email']=email
  next(x for x in ld['@graph'] if x['@type']=='WebPage')['description']=meta_description
  return '<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>'
 old=re.sub(r'<script type="application/ld\+json">(.*?)</script>',update_ld,old,flags=re.S)
 old=re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*(")',lambda m:m[1]+e(meta_description)+m[2],old)
 old=re.sub(r'<main class="wrap(?: conventional)?" id="main">.*?</main>',lambda m:'<main class="wrap conventional" id="main">'+body+'</main>',old,flags=re.S)
 # Do not advertise a stock district photo as the business on link previews.
 old=re.sub(r'<meta property="og:image"[^>]+>','',old).replace('summary_large_image','summary')
 old=re.sub(r'<script type="application/json" id="community-copy">.*?</script>|<script src="/assets/community.js" defer></script>','',old,flags=re.S)
 old=old.replace('<script src="/assets/catalog.js" defer></script>',f'<script type="application/json" id="community-copy">{json.dumps(c,ensure_ascii=False)}</script><script src="/assets/catalog.js" defer></script><script src="/assets/community.js" defer></script>')
 old=old.replace('<body class="catalog">','<body class="catalog conventional-page">')
 old=old.replace('<button class="menubtn"',f'<button class="account-trigger" data-action="account">{c[5]}</button><button class="menubtn"',1) if 'class="account-trigger"' not in old else old
 p.write_text(decorate(old.replace(' ↗</a>','</a>').replace(' →</a>','</a>'),d['slug'],j))
selected=set(sys.argv[1:])
for l in L:
 j=L.index(l);u=U[j];c=C[j]
 for d in D:
  if not selected or d['slug'] in selected:newprofile(d,l)
 if selected:continue
 p=OUT/route(l).lstrip('/')/'index.html';s=p.read_text()
 s=re.sub(r'<section class="directory-hero">.*?</section>',lambda m:f'<section class="directory-heading"><h1>{u[0]}</h1><p>{u[2]}</p><strong>{len(D)} {u[5]}</strong></section>',s,flags=re.S)
 s=s.replace('<body class="catalog">','<body class="catalog conventional-page">')
 s=re.sub(r'<script type="application/json" id="community-copy">.*?</script>|<script src="/assets/community.js" defer></script>','',s,flags=re.S)
 s=s.replace('<script src="/assets/catalog.js" defer></script>',f'<script type="application/json" id="community-copy">{json.dumps(c,ensure_ascii=False)}</script><script src="/assets/catalog.js" defer></script><script src="/assets/community.js" defer></script>')
 s=s.replace('<button class="menubtn"',f'<button class="account-trigger" data-action="account">{c[5]}</button><button class="menubtn"',1) if 'class="account-trigger"' not in s else s
 p.write_text(s)
 print(l,len(D))

