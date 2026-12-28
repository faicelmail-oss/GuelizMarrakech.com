"""Focused hospital and clinic category; no live-capacity or treatment claims."""
import html,re
PATHS=['/sante/hopitaux-cliniques/','/en/health/hospitals-clinics/','/ar/sihha/moustachfayat-wa-massahat/','/es/salud/hospitales-clinicas/']
HEALTH=['/sante/','/en/health/','/ar/sihha/','/es/salud/']
DUTY=['/sante/pharmacies-de-garde/','/en/health/duty-pharmacies/','/ar/sihha/saydaliyat-al-hirasa/','/es/salud/farmacias-de-guardia/']
LANG=['fr','en','ar','es']
LABEL=['Hôpitaux et cliniques','Hospitals and clinics','المستشفيات والمصحات','Hospitales y clínicas']
TITLES=['Hôpitaux et cliniques à Guéliz, Marrakech','Hospitals and clinics in Guéliz, Marrakech','المستشفيات والمصحات في جليز، مراكش','Hospitales y clínicas en Guéliz, Marrakech']
DESC=['Retrouvez les cliniques privées et les informations sur l’hôpital public Ibn Tofail à Guéliz, avec numéros utiles, adresses et accès aux urgences.','Find private clinics and information on the public Ibn Tofail hospital in Guéliz, with phone numbers, addresses and emergency care information.','دليل المصحات الخاصة ومعلومات عن مستشفى ابن طفيل العمومي في جليز، مع أرقام الاتصال والعناوين ومعلومات المستعجلات.','Clínicas privadas e información sobre el hospital público Ibn Tofail en Guéliz, con teléfonos, direcciones y datos de urgencias.']
INTRO=['Pour des soins, une consultation ou une prise en charge médicale, retrouvez les établissements du quartier. Les urgences 24 h/24 correspondent aux horaires habituels vérifiés, pas à une disponibilité en temps réel.','Find healthcare establishments in the neighborhood for consultations or treatment. The 24-hour emergency hours are verified regular schedules, not confirmation of real-time capacity.','تعرف على المنشآت الصحية بالحي للاستشارات والعلاج. ساعات المستعجلات على مدار الساعة هي المواعيد المعتادة التي تم التحقق منها، وليست تأكيداً للتوفر في الوقت الفعلي.','Encuentra centros sanitarios del barrio para consultas o tratamientos. El horario de urgencias de 24 horas corresponde al horario habitual verificado, no a disponibilidad en tiempo real.']
COPY=[
 ['Accueil','Santé','Urgence médicale','En cas d’urgence grave, contactez le SAMU pour être orienté ou obtenir des secours.','Cliniques privées','Urgences 24 h/24','Appeler la clinique','Itinéraire','Voir la fiche','Hôpital public','Hôpital Ibn Tofail (CHU Mohammed VI)','Service des urgences en travaux : réouverture non confirmée. Un marché public de décembre 2026 concerne l’achèvement des travaux. Ne présumez pas que le service accueille les urgences. Ne pas confondre avec la clinique privée du même nom.','Avis officiel des travaux','Pharmacies de garde','Autres professionnels de santé','Horaires des urgences vérifiés le 27 décembre 2026. Pour une consultation, contactez le secrétariat de l’établissement.'],
 ['Home','Healthcare','Medical emergency','For a serious medical emergency, call SAMU for guidance or assistance.','Private clinics','24-hour emergency department','Call clinic','Directions','View profile','Public hospital','Ibn Tofail Hospital (CHU Mohammed VI)','Emergency department under construction: reopening is not confirmed. A December 2026 public tender concerns completion work. Do not assume its emergency department is receiving patients. This hospital is separate from the private clinic of the same name.','Official works notice','On-duty pharmacies','Other healthcare providers','Emergency department hours verified December 27, 2026. Contact the clinic for scheduled consultations.'],
 ['الرئيسية','الصحة','حالة طبية مستعجلة','في حالة طبية خطيرة، اتصل بخدمة المساعدة الطبية المستعجلة للتوجيه أو طلب المساعدة.','المصحات الخاصة','المستعجلات 24 ساعة','اتصل بالمصحة','الاتجاهات','عرض البطاقة','المستشفى العمومي','مستشفى ابن طفيل (المركز الاستشفائي الجامعي محمد السادس)','قسم المستعجلات قيد الأشغال ولم يتم تأكيد إعادة افتتاحه. يتعلق طلب عروض عمومي في دجنبر 2026 بإتمام الأشغال. لا تفترض أن القسم يستقبل حالات مستعجلة. وهو غير المصحة الخاصة التي تحمل الاسم نفسه.','إعلان الأشغال الرسمي','صيدليات الحراسة','باقي مهنيي الصحة','تم التحقق من مواعيد المستعجلات في 27 دجنبر 2026. للاستشارات المبرمجة، تواصل مع سكرتارية المصحة.'],
 ['Inicio','Salud','Urgencia médica','En caso de una urgencia grave, llama al SAMU para recibir orientación o ayuda.','Clínicas privadas','Urgencias 24 horas','Llamar a la clínica','Cómo llegar','Ver ficha','Hospital público','Hospital Ibn Tofail (CHU Mohammed VI)','Servicio de urgencias en obras: reapertura no confirmada. Una licitación pública de diciembre de 2026 corresponde a la finalización de las obras. No des por hecho que el servicio recibe urgencias. Es distinto de la clínica privada del mismo nombre.','Aviso oficial de obras','Farmacias de guardia','Otros profesionales sanitarios','Horarios de urgencias comprobados el 27 de diciembre de 2026. Contacta con la clínica para las consultas programadas.']
]
CHECKED={'clinique-gueliz','clinique-ibn-tofail','polyclinique-les-narcisses','clinique-plaza-marrakech','clinique-averroes-marrakech'}
TENDER='https://www.marchespublics.gov.ma/?orgAcronyme=q9t&page=entreprise.ExtraitPV&refConsultation=1059118'
def e(x):return html.escape(str(x),quote=True)
def build(origin,read,write,meta,lg,setgraph,data,new,indexed,lastmod):
 items=sorted([d for d in data if d['type'] in ('clinic','hospital')],key=lambda d:d['name'].casefold())
 assert len(items)>=5
 for j,u in enumerate(PATHS):
  c=COPY[j];title=TITLES[j];desc=DESC[j]
  s=lg(meta(read(HEALTH[j]),title+' | Guéliz Marrakech',desc,u,PATHS),j,PATHS)
  # Category pages use the normal site shell but no inactive general-health filter or map script.
  s=re.sub(r'<script[^>]+src="/assets/(?:leaflet|category-hubs)\.js[^"]*"[^>]*></script>','',s)
  rows=[]
  for d in items:
   url=new(j,d);phone=d.get('phone','');direct=re.sub(r'[^+0-9]','',phone)
   badge=f'<span class="hospital-hours">{e(c[5])}</span>' if d['slug'] in CHECKED else ''
   services=d.get('profileServices',['','','',''])[j]
   summary=e(services.replace(' • ',' · ')) if services else ''
   call=f'<a class="hospital-call" href="tel:{e(direct)}">{e(c[6])} <bdi>{e(phone)}</bdi></a>' if phone else ''
   details=f'<p class="hospital-services">{summary}</p>' if summary else ''
   rows.append(f'<article class="hospital-row"><div class="hospital-row-main"><div class="hospital-row-title"><h3><a href="{e(url)}">{e(d["name"])}</a></h3>{badge}</div><p class="hospital-address">{e(d["address"])}</p>{details}</div><div class="hospital-actions">{call}<a href="{e(url)}">{e(c[8])}</a><a href="{e(d["mapurl"])}" target="_blank" rel="noopener noreferrer">{e(c[7])}</a></div></article>')
  bread=f'<nav class="crumbs" aria-label="{e(c[1])}"><a href="{e(["/","/en/","/ar/","/es/"][j])}">{e(c[0])}</a> / <a href="{HEALTH[j]}">{e(c[1])}</a> / <span>{e(LABEL[j])}</span></nav>'
  emergency_copy=['En cas d’urgence médicale grave, appelez le SAMU ou les secours.','For a serious medical emergency, call SAMU or emergency services.','في حالة طبية مستعجلة خطيرة اتصل بالمساعدة الطبية المستعجلة أو بالوقاية المدنية.','En caso de urgencia médica grave, llama al SAMU o a los servicios de emergencia.'][j]
  ambulance=['Ambulance / pompiers','Ambulance / fire','الإسعاف والإطفاء','Ambulancia / bomberos'][j]
  body=f'<main class="wrap category-hub hospital-hub" id="main">{bread}<header class="hub-intro hospital-intro"><div class="hub-intro-copy"><h1>{e(title)}</h1><p>{e(INTRO[j])}</p></div></header><aside class="hospital-emergency"><div><strong>{e(c[2])}</strong><p>{e(emergency_copy)}</p></div><div class="hospital-emergency-actions"><a href="tel:141" class="hospital-samu" dir="ltr">SAMU <span>141</span></a><a href="tel:150" class="hospital-samu"><span class="hospital-phone-label">{e(ambulance)}</span><bdi>150</bdi></a></div></aside><section class="hospital-list"><h2>{e(c[4])} <span>{len(items)}</span></h2>{"".join(rows)}<p class="hospital-note">{e(c[15])}</p></section><section class="hospital-public"><h2>{e(c[9])}</h2><h3>{e(c[10])}</h3><p>{e(c[11])}</p><a href="{e(TENDER)}" target="_blank" rel="noopener noreferrer">{e(c[12])}</a></section><section class="hospital-related"><a href="{DUTY[j]}">{e(c[13])}</a><a href="{HEALTH[j]}">{e(c[14])}</a></section></main>'
  s,n=re.subn(r'<main\b[^>]*>.*?</main>',lambda _:body,s,count=1,flags=re.S);assert n==1
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/hospital-hub.css?v=2"></head>',1)
  home=['/','/en/','/ar/','/es/'][j]
  bc={'@type':'BreadcrumbList','@id':origin+u+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':label,'item':origin+path} for i,(label,path) in enumerate([(c[0],home),(c[1],HEALTH[j]),(LABEL[j],u)])]}
  s=setgraph(s,{'@context':'https://schema.org','@graph':[{'@type':'WebSite','@id':origin+'/#website','url':origin+'/','name':'Guéliz Marrakech'},{'@type':'CollectionPage','@id':origin+u+'#webpage','url':origin+u,'name':title,'description':desc,'inLanguage':LANG[j],'isPartOf':{'@id':origin+'/#website'},'breadcrumb':{'@id':origin+u+'#breadcrumb'},'mainEntity':{'@id':origin+u+'#list'}},bc,{'@type':'ItemList','@id':origin+u+'#list','numberOfItems':len(items),'itemListElement':[{'@type':'ListItem','position':i+1,'name':d['name'],'url':origin+new(j,d)} for i,d in enumerate(items)]}]})
  write(u,s);indexed.append(u);lastmod[u]='2026-12-27'
  h=read(HEALTH[j]);link=f'<section class="duty-health-link"><a href="{u}">{e(LABEL[j])}</a><p>{e(desc)}</p></section>'
  h,n=re.subn(r'(<section class="hub-intro hub-intro-health"[^>]*>.*?</section>)',lambda m:m[1]+link,h,count=1,flags=re.S);assert n==1
  write(HEALTH[j],h)
 indexed.sort()
