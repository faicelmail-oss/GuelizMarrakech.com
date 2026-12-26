import html,json,re
from section_routes import AGENDA
PATHS=['/sante/pharmacies-de-garde/','/en/health/duty-pharmacies/','/ar/sihha/saydaliyat-al-hirasa/','/es/salud/farmacias-de-guardia/']
LANG=['fr','en','ar','es']
HEALTH=['/sante/','/en/health/','/ar/sihha/','/es/salud/']
TITLES=['Pharmacies de garde à Guéliz, Marrakech','On-duty pharmacies in Guéliz, Marrakech','صيدليات الحراسة في جليز، مراكش','Farmacias de guardia en Guéliz, Marrakech']
DESC=['Consultez les pharmacies de garde de jour et de nuit du secteur Grand Guéliz : horaires du planning, adresses, téléphones et itinéraires.','See the day and night duty rota for the Grand Guéliz sector: scheduled shifts, addresses, phone numbers and directions.','اطلع على صيدليات الحراسة النهارية والليلية في قطاع جليز الكبرى: مواعيد الحراسة والعناوين وأرقام الاتصال والاتجاهات.','Consulta las farmacias de guardia de día y noche del sector Grand Guéliz: turnos, direcciones, teléfonos y rutas.']
COPY=[
 ['Programme de garde officiel','Vérification en cours…','Garde actuelle','Garde de jour','Garde de nuit','Planning du','au','Vérifié le','Appeler','Itinéraire','Secteur de garde Grand Guéliz, qui inclut des quartiers voisins. Appelez la pharmacie avant de vous déplacer : le planning ne confirme pas une ouverture effective.','Aucune garde actuelle ne peut être confirmée à partir du planning reçu.','Le planning officiel est momentanément indisponible. Réessayez dans quelques minutes.','Dernière vérification disponible','Réessayer','Source : Syndicat des Pharmaciens de Marrakech','Retour à la santé','Programmée','En cours selon le planning','Données vérifiées auprès du syndicat'],
 ['Official duty schedule','Checking the current roster…','Current duty shift','Day duty','Night duty','Schedule from','to','Checked','Call','Directions','The Grand Guéliz duty sector includes neighboring areas. Call before traveling: the scheduled rota does not confirm actual opening.','No current duty shift can be verified from the received schedule.','The official schedule is temporarily unavailable. Try again in a few minutes.','Last available verification','Try again','Source: Syndicat des Pharmaciens de Marrakech','Back to healthcare','Scheduled','Current scheduled shift','Checked against the syndicate roster'],
 ['برنامج الحراسة الرسمي','جارٍ التحقق من جدول الحراسة…','الحراسة الحالية','الحراسة النهارية','الحراسة الليلية','البرنامج من','إلى','آخر تحقق','اتصل','الاتجاهات','يشمل قطاع الحراسة جليز الكبرى أحياء مجاورة. اتصل بالصيدلية قبل الذهاب؛ جدول الحراسة لا يضمن أنها مفتوحة فعلياً.','لم نتمكن من تأكيد الحراسة الحالية من الجدول المتوصل به.','الجدول الرسمي غير متاح مؤقتاً. حاول مرة أخرى بعد دقائق.','آخر تحقق متاح','أعد المحاولة','المصدر: نقابة صيادلة مراكش','العودة إلى الصحة','حراسة مبرمجة','الحراسة الحالية حسب الجدول','تم التحقق من جدول النقابة'],
 ['Turno de guardia oficial','Comprobando el turno actual…','Turno actual','Guardia diurna','Guardia nocturna','Turno del','al','Verificado','Llamar','Cómo llegar','El sector de guardia Grand Guéliz incluye barrios vecinos. Llama a la farmacia antes de ir: el turno publicado no garantiza que esté abierta.','No se puede confirmar el turno actual con el calendario recibido.','El calendario oficial no está disponible temporalmente. Vuelve a intentar en unos minutos.','Última verificación disponible','Reintentar','Fuente: Syndicat des Pharmaciens de Marrakech','Volver a salud','Programado','Turno actual según el calendario','Comprobado con el calendario del sindicato']]
def e(x):return html.escape(str(x),quote=True)
def widget(j,compact=False):
 c=COPY[j];data=json.dumps({'labels':c,'lang':LANG[j],'compact':compact},ensure_ascii=False).replace('<','\\u003c')
 return f'<section class="duty-roster{" duty-compact" if compact else ""}" data-duty-roster><script type="application/json" class="duty-copy">{data}</script><p class="duty-state" role="status">{e(c[1])}</p><p class="duty-note">{e(c[10])}</p><div class="duty-list"></div><button type="button" class="duty-retry" hidden>{e(c[14])}</button><p class="duty-source">{e(c[15])}</p></section>'
def build(root,origin,read,write,meta,lg,setgraph,indexed,lastmod):
 for j,p in enumerate(PATHS):
  template=read(AGENDA[j]);title=TITLES[j];desc=DESC[j]
  s=lg(meta(template,title+' | Guéliz Marrakech',desc,p,PATHS),j,PATHS)
  # No copied agenda scripts/content on the dedicated health tool.
  s=re.sub(r'<script[^>]+src="/assets/(?:whats-on|gueliz-live)\.js[^"]*"[^>]*></script>','',s)
  c=COPY[j]
  body=f'<main id="main" class="wrap duty-page"><nav class="breadcrumb"><a href="{HEALTH[j]}">{e(c[16])}</a><span aria-hidden="true">/</span><span>{e(title)}</span></nav><header><h1>{e(title)}</h1><p>{e(desc)}</p></header>{widget(j)}<p class="duty-note"><a href="{HEALTH[j]}">{e(c[16])}</a> · <a href="tel:141">SAMU 141</a></p></main>'
  s,n=re.subn(r'<main id="main"[^>]*>.*?</main>',lambda _:body,s,count=1,flags=re.S);assert n==1
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/pharmacy-duty.css?v=1"></head>',1).replace('</body>','<script defer src="/assets/pharmacy-duty.js?v=1"></script></body>',1)
  s=setgraph(s,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech'},{'@type':'WebPage','@id':origin+p+'#webpage','url':origin+p,'name':title,'description':desc,'inLanguage':LANG[j],'isPartOf':{'@id':origin+'/#website'}}]})
  write(p,s);indexed.append(p);lastmod[p]='2026-12-26'
  h=read(HEALTH[j]);link=f'<section class="duty-health-link"><a href="{p}">{e(title)}</a><p>{e(desc)}</p></section>'
  h,n=re.subn(r'(<section class="hub-intro hub-intro-health"[^>]*>.*?</section>)',lambda m:m[1]+link,h,count=1,flags=re.S);assert n==1, HEALTH[j]
  h=h.replace('</head>','<link rel="stylesheet" href="/assets/pharmacy-duty.css?v=1"></head>',1);write(HEALTH[j],h)
 indexed.sort()
