"""Approved-business workspace. Strict, private structured proposals share the
existing owner_proposals moderation queue. No live catalogue writes or network
requests to submitted links. Keep owner_claims status authoritative.
"""
import json,re,secrets,ipaddress
from datetime import date
from urllib.parse import urlsplit,urlencode
from flask import abort,request,jsonify,render_template_string,redirect
from owner_notifications import PREF, OPTIONS
from photo_storage import optimize,store_business,PhotoError
from private_business_demo import SLUG as DEMO_SLUG, preview as demo_preview, active as demo_active

SCHEMA="""
CREATE TABLE IF NOT EXISTS owner_structured_proposals (
 proposal_id bigint PRIMARY KEY REFERENCES owner_proposals ON DELETE CASCADE,
 kind text NOT NULL CHECK(kind IN ('contact','hours','description','services','links','post')),
 payload text NOT NULL CHECK(char_length(payload) BETWEEN 2 AND 6000)
);
"""
LANGS=('fr','en','ar','es')
DAYS=('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')
KINDS=('contact','hours','description','services','links','post')
LEGACY_KIND={'contact':'contact','hours':'hours','description':'description','services':'services','links':'other','post':'other'}
PUBLIC='https://guelizmarrakech.com'
PUBLIC_HOSTS={PUBLIC,'https://www.guelizmarrakech.com','https://gueliz-marrakech.onrender.com'}
BACKEND='https://gueliz-community.onrender.com'
from catalog_records import mavenue_path
LEGACY={'fr':'/etablissement/','en':'/en/place/','ar':'/ar/makan/','es':'/es/establecimiento/'}
HOME={'fr':'/','en':'/en/','ar':'/ar/','es':'/es/'}
ACCOUNT={'fr':'/compte/','en':'/en/account/','ar':'/ar/hisabi/','es':'/es/cuenta/'}
BUSINESS_ACCOUNT={'fr':'/compte/entreprises/','en':'/en/account/businesses/','ar':'/ar/hisabi/moassasati/','es':'/es/cuenta/negocios/'}
STATUS=('pending','approved','rejected','withdrawn','revoked','accepted','published')

class Invalid(ValueError):pass

def approved_owner(c,member_id,slug,lock=False):
    """Call under pg advisory lock 903783 before writes; never trust a claim ID supplied by the browser."""
    sql="SELECT id FROM owner_claims WHERE member_id=%s AND place=%s AND status='approved'"
    if lock:sql+=" FOR UPDATE"
    return c.execute(sql,(member_id,slug)).fetchone()

def exact(data, required, optional=()):
    if not isinstance(data,dict) or not set(required)<=set(data)<=set(required)|set(optional):raise Invalid('fields')
def plain(value,minimum,maximum,multiline=False):
    if not isinstance(value,str):raise Invalid('text')
    value=value.strip()
    if not minimum<=len(value)<=maximum or any((ord(ch)<32 and not(multiline and ch in '\n\t')) or ord(ch)==127 for ch in value) or '<' in value or '>' in value:raise Invalid('text')
    return value
def lang_ok(s):
    if not isinstance(s,str) or s not in LANGS:raise Invalid('language')
    return s
def public_url(v):
    v=plain(v,9,500)
    try:
        p=urlsplit(v); host=p.hostname
        if p.scheme!='https' or not host or p.username or p.password or p.port not in (443,None) or '\\' in v or any(ch.isspace() for ch in v):raise Invalid('url')
        host=host.rstrip('.').lower().encode('idna').decode('ascii')
        if '.' not in host or host.endswith(('.local','.localhost','.internal','.test','.invalid','.onion')) or not re.fullmatch(r'[a-z0-9.-]+',host) or '..' in host:raise Invalid('url')
        # Never fetch these URLs. Reject literal IPs rather than guessing domain ownership.
        try:ipaddress.ip_address(host)
        except ValueError:pass
        else:raise Invalid('url')
        if re.fullmatch(r'[0-9.]+',host):raise Invalid('url')
    except (ValueError,UnicodeError):raise Invalid('url')
    return v,host
def minute(v):
    if not isinstance(v,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',v):raise Invalid('hours')
    h,m=v.split(':');return int(h)*60+int(m)

def normalize(kind,d):
    if kind=='contact':
        exact(d,('field','value'));field=d['field']
        if field=='address':value=plain(d['value'],5,280)
        elif field=='phone':
            value=plain(d['value'],7,40)
            if not re.fullmatch(r'[+0-9(). -]+',value) or not 7<=len(re.sub(r'[^0-9]','',value))<=16:raise Invalid('phone')
        elif field=='email':
            value=plain(d['value'],6,254)
            if not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',value) or ',' in value or ';' in value:raise Invalid('email')
        else:raise Invalid('field')
        return {'field':field,'value':value}
    if kind=='hours':
        exact(d,('day','mode','intervals'))
        day,mode,intervals=d['day'],d['mode'],d['intervals']
        if day not in DAYS or mode not in ('open','closed','unknown','24h') or not isinstance(intervals,list):raise Invalid('hours')
        if mode!='open':
            if intervals:raise Invalid('hours')
            return {'day':day,'mode':mode,'intervals':[]}
        if not 1<=len(intervals)<=3:raise Invalid('hours')
        slots=[]
        for i in intervals:
            exact(i,('open','close'));a,b=minute(i['open']),minute(i['close'])
            if a==b:raise Invalid('hours')
            slots.append((a,b+(1440 if b<a else 0),i))
        slots.sort(key=lambda i:i[0])
        if any(slots[i][1]>slots[i+1][0] for i in range(len(slots)-1)):raise Invalid('hours')
        return {'day':day,'mode':mode,'intervals':[{'open':x[2]['open'],'close':x[2]['close']} for x in slots]}
    if kind=='description':
        exact(d,('lang','value'));return {'lang':lang_ok(d['lang']),'value':plain(d['value'],20,1200,True)}
    if kind=='services':
        exact(d,('lang','items'));items=d['items']
        if not isinstance(items,list) or not 1<=len(items)<=12:raise Invalid('services')
        items=[plain(x,2,100) for x in items]
        if len(set(x.casefold() for x in items))!=len(items):raise Invalid('services')
        return {'lang':lang_ok(d['lang']),'items':items}
    if kind=='links':
        exact(d,('field','url'));field=d['field']
        if field not in ('website','menu','instagram','whatsapp','booking'):raise Invalid('field')
        v,host=public_url(d['url'])
        if field=='instagram' and host not in ('instagram.com','www.instagram.com'):raise Invalid('url')
        if field=='whatsapp' and (host!='wa.me' or not re.fullmatch(r'/[0-9]{7,16}/?',urlsplit(v).path) or urlsplit(v).query or urlsplit(v).fragment):raise Invalid('url')
        return {'field':field,'url':v}
    if kind=='post':
        exact(d,('lang','title','body'),('date','url'))
        p={'lang':lang_ok(d['lang']),'title':plain(d['title'],5,100),'body':plain(d['body'],10,900,True)}
        if d.get('date'):
            v=d['date']
            if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise Invalid('date')
            try:date.fromisoformat(v)
            except ValueError:raise Invalid('date')
            p['date']=v
        if d.get('url'):p['url']=public_url(d['url'])[0]
        return p
    raise Invalid('kind')

def summary(kind,d):
    if kind=='contact':s=f"Public business contact: {d['field']}\n{d['value']}"
    elif kind=='hours':
        intervals='; '.join(x['open']+'–'+x['close'] for x in d['intervals'])
        s=f"Opening hours (Marrakech local time): {d['day']} · {d['mode']}"+('\n'+intervals if intervals else '')
    elif kind=='description':s=f"Description ({d['lang']})\n{d['value']}"
    elif kind=='services':s=f"Services ({d['lang']})\n"+'\n'.join('• '+x for x in d['items'])
    elif kind=='links':s=f"Official link: {d['field']}\n{d['url']}"
    else:s=f"Business post ({d['lang']})\n{d['title']}\n{d['body']}"+('\nDate: '+d['date'] if d.get('date') else '')+('\nURL: '+d['url'] if d.get('url') else '')
    if not 10<=len(s)<=2000:raise Invalid('body')
    return s

def safe_public_record(r,lang):
    # Explicit allowlist of public-facing fields, never research evidence, notes, proof, or claim information.
    out={}
    for k in ('address','phone','email','website','menu','instagram','whatsapp','hours'):
        v=r.get(k)
        if isinstance(v,str) and v.strip():out[k]=v
    services=r.get('profileServices')
    if isinstance(services,list) and len(services)>LANGS.index(lang) and isinstance(services[LANGS.index(lang)],str):out['services']=services[LANGS.index(lang)]
    return out

COPY={
'fr':dict(title='Espace professionnel',lead='Gérez les fiches de vos établissements vérifiés.',businesses='Mes établissements',requests='Demandes de gestion',no_business='Aucun établissement vérifié pour ce compte.',sign_in='Connectez-vous pour accéder à votre espace professionnel.',account='Mon compte',browse='Consulter les établissements',view='Voir la fiche publique',manage='Suivre la demande',current='Informations actuellement publiées',none='Aucune information disponible.',proposal='Proposer une modification',review='Les modifications sont soumises à vérification. Elles ne sont pas publiées automatiquement.',privacy='Indiquez uniquement des informations professionnelles destinées au public. N’envoyez aucun mot de passe, document d’identité ou renseignement privé.',kind='Type de modification',field='Champ',value='Nouvelle information',day='Jour',mode='État',slots='Créneaux d’ouverture (heure de Marrakech)',open='Ouverture',close='Fermeture',lang='Langue du contenu',desc='Nouvelle description',items='Un service par ligne (12 maximum)',url='Lien HTTPS public',post_title='Titre',post_body='Texte de l’annonce',event_date='Date (facultative)',event_url='Lien officiel (facultatif)',send='Envoyer pour vérification',history='Mes propositions',no_proposals='Aucune proposition pour le moment.',saved='Votre proposition a été enregistrée. Elle est en attente de vérification.',invalid='Vérifiez les données saisies.',error='Impossible d’enregistrer la proposition.',rate='Trop de tentatives. Réessayez plus tard.',forbidden='Vous ne disposez plus de cet accès.',quota='Vous avez atteint la limite de propositions en cours.',duplicate='Cette modification est déjà proposée.',closed='Les nouvelles propositions sont momentanément indisponibles.',status=['En attente','Vérifiée','Refusée','Retirée','Révoquée','Acceptée pour publication','Publiée'],kinds=['Coordonnées','Horaires','Description','Services','Liens officiels','Annonce ou actualité'],days=['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'],modes=['Ouvert','Fermé','Horaires à confirmer','24h/24'],contact=['Adresse','Téléphone','E-mail'],links=['Site internet','Menu','Instagram','WhatsApp','Réservation'],back='Retour au site'),
'en':dict(title='Business workspace',lead='Manage the profiles of your verified establishments.',businesses='My businesses',requests='Management requests',no_business='No verified business for this account.',sign_in='Sign in to access your business workspace.',account='My account',browse='Browse establishments',view='View public profile',manage='Check request status',current='Currently published information',none='No information available.',proposal='Propose a change',review='Changes are reviewed before publication. They are never published automatically.',privacy='Provide public business information only. Do not send passwords, identity documents or private details.',kind='Type of change',field='Field',value='New information',day='Day',mode='Status',slots='Opening periods (Marrakech local time)',open='Opens',close='Closes',lang='Content language',desc='Updated description',items='One service per line (maximum 12)',url='Public HTTPS link',post_title='Title',post_body='Announcement text',event_date='Date (optional)',event_url='Official link (optional)',send='Submit for review',history='My proposals',no_proposals='No proposals yet.',saved='Your proposal has been saved and is awaiting review.',invalid='Check the information you entered.',error='Unable to save the proposal.',rate='Too many attempts. Try again later.',forbidden='You no longer have this access.',quota='You have reached the limit of outstanding proposals.',duplicate='You have already proposed this change.',closed='New proposals are temporarily unavailable.',status=['Pending','Verified','Rejected','Withdrawn','Revoked','Accepted for publication','Published'],kinds=['Contact details','Opening hours','Description','Services','Official links','Business post or update'],days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],modes=['Open','Closed','Hours to confirm','Open 24 hours'],contact=['Address','Phone','Email'],links=['Website','Menu','Instagram','WhatsApp','Booking'],back='Back to site'),
'ar':dict(title='فضاء المهنيين',lead='أدر صفحات مؤسساتك التي تم التحقق منها.',businesses='مؤسساتي',requests='طلبات الإدارة',no_business='لا توجد مؤسسة متحقق منها لهذا الحساب.',sign_in='سجّل الدخول للوصول إلى فضاء المهنيين.',account='حسابي',browse='تصفح المؤسسات',view='عرض الصفحة العامة',manage='متابعة الطلب',current='المعلومات المنشورة حالياً',none='لا توجد معلومات متاحة.',proposal='اقتراح تعديل',review='تخضع التعديلات للمراجعة قبل النشر ولا تُنشر تلقائياً.',privacy='أدخل المعلومات المهنية الموجهة للعموم فقط. لا ترسل كلمات المرور أو وثائق الهوية أو معلومات خاصة.',kind='نوع التعديل',field='الحقل',value='المعلومة الجديدة',day='اليوم',mode='الحالة',slots='فترات العمل بتوقيت مراكش',open='وقت الفتح',close='وقت الإغلاق',lang='لغة المحتوى',desc='نبذة جديدة',items='خدمة واحدة في كل سطر (12 على الأكثر)',url='رابط HTTPS عام',post_title='العنوان',post_body='نص الإعلان',event_date='التاريخ (اختياري)',event_url='رابط رسمي (اختياري)',send='إرسال للمراجعة',history='اقتراحاتي',no_proposals='لا توجد اقتراحات بعد.',saved='تم حفظ اقتراحك وهو في انتظار المراجعة.',invalid='يرجى التحقق من المعلومات المدخلة.',error='تعذر حفظ الاقتراح.',rate='محاولات كثيرة. يرجى المحاولة لاحقاً.',forbidden='لم تعد لديك صلاحية الوصول.',quota='بلغت الحد الأقصى للاقتراحات قيد المعالجة.',duplicate='سبق أن اقترحت هذا التعديل.',closed='الاقتراحات الجديدة غير متاحة مؤقتاً.',status=['قيد التحقق','تم التحقق','مرفوض','مسحوب','ملغى','مقبول للنشر','منشور'],kinds=['بيانات الاتصال','ساعات العمل','نبذة','الخدمات','الروابط الرسمية','إعلان أو مستجد'],days=['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد'],modes=['مفتوح','مغلق','ساعات قيد التأكيد','مفتوح 24 ساعة'],contact=['العنوان','الهاتف','البريد الإلكتروني'],links=['الموقع','القائمة','إنستغرام','واتساب','الحجز'],back='العودة إلى الموقع'),
'es':dict(title='Espacio profesional',lead='Gestiona las fichas de tus establecimientos verificados.',businesses='Mis establecimientos',requests='Solicitudes de gestión',no_business='Esta cuenta no tiene establecimientos verificados.',sign_in='Inicia sesión para acceder a tu espacio profesional.',account='Mi cuenta',browse='Explorar establecimientos',view='Ver ficha pública',manage='Consultar solicitud',current='Información publicada actualmente',none='No hay información disponible.',proposal='Proponer un cambio',review='Revisamos los cambios antes de publicarlos. Nunca se publican automáticamente.',privacy='Indica únicamente información profesional destinada al público. No envíes contraseñas, documentos de identidad ni datos privados.',kind='Tipo de cambio',field='Campo',value='Nueva información',day='Día',mode='Estado',slots='Franja horaria (hora de Marrakech)',open='Apertura',close='Cierre',lang='Idioma del contenido',desc='Nueva descripción',items='Un servicio por línea (máximo 12)',url='Enlace HTTPS público',post_title='Título',post_body='Texto del anuncio',event_date='Fecha (opcional)',event_url='Enlace oficial (opcional)',send='Enviar para revisión',history='Mis propuestas',no_proposals='Aún no tienes propuestas.',saved='Tu propuesta se ha guardado y está pendiente de revisión.',invalid='Revisa la información introducida.',error='No se pudo guardar la propuesta.',rate='Demasiados intentos. Prueba más tarde.',forbidden='Ya no tienes acceso.',quota='Has alcanzado el límite de propuestas pendientes.',duplicate='Ya has propuesto este cambio.',closed='Las nuevas propuestas están temporalmente desactivadas.',status=['Pendiente','Verificada','Rechazada','Retirada','Revocada','Aceptada para publicación','Publicada'],kinds=['Datos de contacto','Horario','Descripción','Servicios','Enlaces oficiales','Anuncio o novedad'],days=['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo'],modes=['Abierto','Cerrado','Horario por confirmar','Abierto 24 horas'],contact=['Dirección','Teléfono','Correo electrónico'],links=['Web','Carta','Instagram','WhatsApp','Reservas'],back='Volver al sitio')
}

PHOTO_COPY={
'fr':['Photos de votre établissement','Ajoutez jusqu’à quatre images dont vous détenez les droits. Chaque photo sera vérifiée avant publication.','Je confirme disposer des droits de publication.','Envoyer les photos','Photos de l’établissement','Photo envoyée pour vérification.','Impossible d’envoyer les photos. Réessayez.'],
'en':['Photos of your business','Add up to four images that you have the right to publish. Each photo is moderated individually.','I confirm I have the rights to publish these photos.','Submit photos','Business photos','Photos submitted for review.','Unable to upload the photos. Try again.'],
'ar':['صور مؤسستك','أضف ما يصل إلى أربع صور تملك حقوق نشرها. تُراجع كل صورة على حدة.','أؤكد أنني أملك حقوق نشر هذه الصور.','أرسل الصور','صور المؤسسة','أُرسلت الصور للمراجعة.','تعذّر إرسال الصور. حاول مرة أخرى.'],
'es':['Fotos de tu establecimiento','Añade hasta cuatro fotos que tienes derecho a publicar. Revisamos cada foto de forma individual.','Confirmo que tengo los derechos de publicación.','Enviar fotos','Fotos del establecimiento','Fotos enviadas para revisión.','No se pudieron enviar las fotos. Inténtalo de nuevo.']}
PUB_LABEL={"fr":["Publications","Menus, événements, offres et annonces"],"en":["Publications","Menus, events, offers and announcements"],"ar":["المنشورات","القوائم والفعاليات والعروض والإعلانات"],"es":["Publicaciones","Cartas, eventos, ofertas y anuncios"]}
ENGAGEMENT={'fr':['Avis des clients','Questions des visiteurs','Répondre aux avis publiés','Répondre aux questions de la communauté'],'en':['Customer reviews','Visitor questions','Respond to published reviews','Answer questions from the community'],'ar':['تقييمات الزبائن','أسئلة الزوار','الرد على التقييمات المنشورة','الإجابة عن أسئلة الزوار'],'es':['Reseñas de clientes','Preguntas de visitantes','Responder a las reseñas publicadas','Responder a las preguntas de la comunidad']}
def install(app, db, places, records, csrf, rate, member, site, enabled):
    def locale():
        lang=request.args.get('lang','fr')
        return lang if lang in LANGS else 'fr'
    public=PUBLIC
    def profile_path(slug,lang):
        return demo_preview(lang) if slug==DEMO_SLUG else (mavenue_path(records.get(slug,{}),lang) or LEGACY[lang]+slug+'/')
    def profile_url(slug,lang):
        return public+profile_path(slug,lang)
    def claim_url(slug,lang):
        return '/owner/'+slug+'?'+urlencode({'lang':lang,'return':profile_path(slug,lang),'site':public})
    def workspace_url(slug,lang):
        return '/owner/workspace?'+urlencode({'lang':lang,'place':slug})
    def business(slug,lang):
        return {'slug':slug,'name':places[slug],'profile_url':profile_url(slug,lang),'workspace_url':workspace_url(slug,lang)}
    def current_member():
        m=member()
        return m if m and m.get('verified') else None
    def private_json(obj,code=200):
        return jsonify(obj),code,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'same-origin'}
    def fail(code,status):
        return private_json({'error':code},status)
    def list_for(m,lang):
        with db() as c:
            own=c.execute("SELECT place FROM owner_claims WHERE member_id=%s AND status='approved' ORDER BY place",(m['id'],)).fetchall()
            claims=c.execute("SELECT place,status FROM owner_claims WHERE member_id=%s ORDER BY updated DESC LIMIT 50",(m['id'],)).fetchall()
        return [business(x['place'],lang) for x in own if x['place'] in places and (x['place']!=DEMO_SLUG or demo_active())],[{'slug':x['place'],'name':places[x['place']],'status':x['status'],'manage_url':claim_url(x['place'],lang),'profile_url':profile_url(x['place'],lang)} for x in claims if x['place'] in places and (x['place']!=DEMO_SLUG or demo_active())]
    def detail_for(c,claim,slug,lang):
        rows=c.execute("SELECT p.id,p.kind,p.body,p.status,p.created,p.updated,s.kind structured_kind,s.payload FROM owner_proposals p LEFT JOIN owner_structured_proposals s ON s.proposal_id=p.id WHERE p.claim_id=%s ORDER BY p.created DESC,p.id DESC LIMIT 100",(claim['id'],)).fetchall()
        proposals=[]
        for r in rows:
            # No moderator notes, challenges, role, owner contact, or owner identifiers.
            p={k:r[k] for k in ('id','kind','body','status','structured_kind')}
            for k in ('created','updated'):
                v=r[k];p[k]=v.isoformat() if hasattr(v,'isoformat') else str(v)
            try:p['payload']=json.loads(r['payload']) if r['payload'] else None
            except (TypeError,ValueError):p['payload']=None
            proposals.append(p)
        photos=c.execute("SELECT ph.id,ph.status,to_char(ph.created,'YYYY-MM-DD') date FROM photos ph JOIN photo_attribution a ON a.photo_id=ph.id WHERE a.claim_id=%s AND ph.place=%s ORDER BY ph.created DESC LIMIT 40",(claim['id'],slug)).fetchall()
        return {'business':dict(business(slug,lang),current=safe_public_record(records.get(slug,{}),lang)),'proposals':proposals,'photos':photos,'csrf':csrf()}

    @app.get('/api/places/<slug>/ownership')
    def public_business_ownership(slug):
        if slug not in places:return fail('not_found',404)
        with db() as c:
            row=c.execute("SELECT 1 AS verified FROM owner_claims q JOIN member m ON m.id=q.member_id WHERE q.place=%s AND q.status='approved' AND m.verified=true LIMIT 1",(slug,)).fetchone()
        return private_json({'verified':bool(row)})

    @app.get('/api/owner/businesses')
    def owner_businesses():
        m=current_member()
        if not m:return fail('sign_in',401)
        own,claims=list_for(m,locale())
        return private_json({'businesses':own,'requests':claims,'csrf':csrf()})

    @app.get('/api/owner/businesses/<slug>')
    def owner_business_detail(slug):
        m=current_member()
        if not m:return fail('sign_in',401)
        if slug not in places:return fail('not_found',404)
        with db() as c:
            # Auth and read are serialized with a concurrent revocation.
            c.execute('SELECT pg_advisory_xact_lock(903783)')
            claim=approved_owner(c,m['id'],slug)
            if not claim:return fail('forbidden',403)
            detail=detail_for(c,claim,slug,locale())
        return private_json(detail)

    @app.post('/api/owner/businesses/<slug>/proposals')
    def owner_submit_proposal(slug):
        m=current_member()
        if not m:return fail('sign_in',401)
        if not enabled:return fail('closed',503)
        if slug not in places:return fail('not_found',404)
        # Exact community origin and existing session CSRF, even if app global guard changes.
        if request.headers.get('Origin') not in {BACKEND,site} or not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),csrf()):return fail('forbidden',403)
        if request.content_length is not None and request.content_length>16000:return fail('invalid',400)
        if not rate('owner-write:'+str(m['id']),20) or not rate('owner-ip:'+request.remote_addr,40) or not rate('owner-global',250):return fail('rate',429)
        with db() as c:
            c.execute('SELECT pg_advisory_xact_lock(903783)')
            claim=approved_owner(c,m['id'],slug,lock=True)
            if not claim:return fail('forbidden',403)
            try:
                d=request.get_json(silent=True);exact(d,('kind','data'))
                kind=d['kind']
                if not isinstance(kind,str) or kind not in KINDS:raise Invalid('kind')
                payload=normalize(kind,d['data']);body=summary(kind,payload)
            except (Invalid,TypeError,ValueError):return fail('invalid',400)
            if c.execute("SELECT count(*) n FROM owner_proposals WHERE claim_id=%s AND status IN ('pending','accepted')",(claim['id'],)).fetchone()['n']>=10:return fail('quota',409)
            raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'))
            if c.execute("SELECT p.id FROM owner_proposals p JOIN owner_structured_proposals s ON s.proposal_id=p.id WHERE p.claim_id=%s AND p.status IN ('pending','accepted') AND s.kind=%s AND s.payload=%s",(claim['id'],kind,raw)).fetchone():return fail('duplicate',409)
            row=c.execute("INSERT INTO owner_proposals(claim_id,kind,body) VALUES(%s,%s,%s) RETURNING id",(claim['id'],LEGACY_KIND[kind],body)).fetchone()
            c.execute("INSERT INTO owner_structured_proposals(proposal_id,kind,payload) VALUES(%s,%s,%s)",(row['id'],kind,raw))
        return private_json({'proposal':{'id':row['id'],'kind':kind,'status':'pending'},'csrf':csrf()},201)

    @app.post('/api/owner/businesses/<slug>/photos')
    def owner_submit_photos(slug):
        m=current_member()
        if not m:return fail('sign_in',401)
        if not enabled:return fail('closed',503)
        if slug not in places:return fail('not_found',404)
        if request.headers.get('Origin') not in {BACKEND,site} or not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),csrf()):return fail('forbidden',403)
        if not rate('owner-photo:'+str(m['id']),12):return fail('rate',429)
        with db() as c:
            if not approved_owner(c,m['id'],slug):return fail('forbidden',403)
        files=request.files.getlist('photos')
        if request.form.get('rights')!='yes' or not 1<=len(files)<=4:return fail('invalid',400)
        try:
            images=[optimize(f.stream) for f in files]
            with db() as c:
                c.execute('SELECT pg_advisory_xact_lock(903783)')
                claim=approved_owner(c,m['id'],slug,lock=True)
                if not claim:return fail('forbidden',403)
                store_business(c,slug,images,member=m['id'],claim=claim['id'])
        except PhotoError as e:return fail(e.code,e.status)
        return private_json({'ok':True,'status':'pending','count':len(images)},201)

    @app.route('/owner/workspace',methods=['GET','POST'])
    def owner_workspace_page():
        lang=locale();t=COPY[lang];m=current_member()
        own,claims=list_for(m,lang) if m else ([],[])
        selected=request.args.get('place','')
        if request.method=='POST':
            if not m or not selected or selected not in {x['slug'] for x in own}:abort(403)
            if request.headers.get('Origin') not in {BACKEND,site} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
            choice=request.form.get('communication_lang')
            if choice not in LANGS:abort(400)
            if not rate('owner-write:'+str(m['id']),20):abort(429)
            with db() as c:
                c.execute('SELECT pg_advisory_xact_lock(903783)')
                claim=approved_owner(c,m['id'],selected,lock=True)
                if not claim:abort(403)
                c.execute('UPDATE owner_claims SET communication_lang=%s WHERE id=%s',(choice,claim['id']))
            return redirect(workspace_url(selected,lang)+'&pref=saved',303)
        detail=None
        preferred=lang
        if own:
            if selected and selected not in {x['slug'] for x in own}:abort(403)
            selected=selected or own[0]['slug']
            with db() as c:
                c.execute('SELECT pg_advisory_xact_lock(903783)')
                claim=approved_owner(c,m['id'],selected)
                if not claim:abort(403)
                detail=detail_for(c,claim,selected,lang)
                preferred=c.execute("SELECT COALESCE(communication_lang,lang) lang FROM owner_claims WHERE id=%s",(claim['id'],)).fetchone()['lang']
        elif selected and m and selected not in {x['slug'] for x in claims}:abort(403)
        contact=dict(zip(('address','phone','email'),t['contact']))
        links=dict(zip(('website','menu','instagram','whatsapp','booking'),t['links']))
        labels=dict(zip(KINDS,t['kinds']))
        fields={**contact,**links,'hours':labels['hours'],'services':labels['services']}
        page=render_template_string(HTML,lang=lang,t=t,pref=PREF[lang],language_options=OPTIONS,preferred=preferred,pref_saved=request.args.get("pref")=="saved",engagement=ENGAGEMENT[lang],pub_label=PUB_LABEL[lang],photocopy=PHOTO_COPY[lang],public=public,home=HOME[lang],account=ACCOUNT[lang],business_account=BUSINESS_ACCOUNT[lang],csrf=csrf(),m=m,own=own,claims=claims,selected=selected,detail=detail,fields=fields,kind_labels=labels,status_labels=dict(zip(STATUS,t['status'])),contact=contact,links=links,kinds=KINDS,days=DAYS,lang_options=zip(LANGS,('Français','English','العربية','Español')),day_labels=dict(zip(DAYS,t['days'])),modes=dict(zip(('open','closed','unknown','24h'),t['modes'])),enabled=enabled)
        return page,200,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'same-origin'}

HTML=r"""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="same-origin">
<title>{{t.title}} | Guéliz Marrakech</title><link rel="icon" type="image/svg+xml" href="/assets/gueliz-icon.svg"><link rel="stylesheet" href="/assets/editorial.css">
<style>
@font-face{font-family:OwnerCairo;src:url('/assets/cairo-display.ttf') format('truetype');font-display:swap}
:root{--ink:#17201f;--red:#f7482c;--line:#deded3}
body{background:#fff;font-family:Manrope,Arial,sans-serif}
html[lang=ar] body,html[lang=ar] h1,html[lang=ar] h2,html[lang=ar] h3{font-family:OwnerCairo,Arial,sans-serif;letter-spacing:0}
.ow-wrap{max-width:1280px;margin:auto;padding:0 clamp(20px,4vw,48px)}
.ow-mast{display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap;padding-top:22px;padding-bottom:22px;border-bottom:1px solid var(--line)}
.ow-brand{display:flex;align-items:center;gap:9px;color:var(--ink)}.ow-brand img{width:37px;height:37px;object-fit:contain}
.ow-brand strong{font-family:'Space Grotesk',Arial,sans-serif;font-size:31px;letter-spacing:-.09em;line-height:.95}.ow-brand small{display:block;font:800 9px/1.1 Arial,sans-serif;text-transform:uppercase;letter-spacing:.23em;margin-top:6px}
.ow-back{font-weight:750;font-size:.9rem}.ow-back:hover{color:var(--red)}
.ow-main{padding-top:48px;padding-bottom:70px;min-height:75vh}
.ow-intro{max-width:720px;margin-bottom:35px}.ow-intro h1{font-size:clamp(2.4rem,5vw,4.75rem);letter-spacing:-.06em;line-height:1.04;margin-bottom:14px}.ow-intro p{font-size:1.08rem;color:#59635b}
.ow-grid{display:grid;grid-template-columns:minmax(230px,300px) minmax(0,1fr);gap:clamp(24px,5vw,60px);align-items:start}
.ow-sidebar{border-top:2px solid var(--ink);padding-top:15px}.ow-sidebar h2,.ow-content h2{font-size:1.35rem;line-height:1.2;letter-spacing:-.035em;margin:0 0 15px}
.ow-sidebar h2:not(:first-child){margin-top:30px}
.ow-business{display:block;border-bottom:1px solid var(--line);padding:11px 9px;font-weight:700;overflow-wrap:anywhere;line-height:1.3}
.ow-business[aria-current=page]{border-inline-start:3px solid var(--red);background:#faf9f7}.ow-business:hover,.ow-textlink:hover{color:var(--red)}
.ow-block{border-top:1px solid var(--line);padding:23px 0;margin-top:24px}.ow-block:first-child{margin-top:0}
.ow-content header{padding-bottom:18px;border-bottom:1px solid var(--line)}.ow-content header h2{font-size:clamp(1.7rem,3vw,2.6rem);overflow-wrap:anywhere;margin:0 0 8px}
.ow-textlink{text-decoration:underline;text-underline-offset:3px;font-weight:700;font-size:.9rem}.ow-status{font-size:.77rem;line-height:1.35;display:inline-block;font-weight:750;border:1px solid var(--line);padding:3px 8px;white-space:normal}.ow-status.pending{background:#fff5cb;border-color:#e7d48e}.ow-status.approved,.ow-status.accepted,.ow-status.published{background:#e8f4e3;border-color:#bad1b4}
.ow-claim{border-bottom:1px solid var(--line);padding:11px 0}.ow-claim>a{display:block;font-weight:700;font-size:.88rem;line-height:1.35;margin-bottom:5px}.ow-claim>a:hover{color:var(--red)}
.ow-data{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px}.ow-data div{border-top:1px solid var(--line);padding:10px 0;min-width:0}.ow-data dt{font-size:.75rem;font-weight:750;color:#59635b}.ow-data dd{margin:5px 0 0;overflow-wrap:anywhere;font-size:.91rem;white-space:pre-wrap}
.ow-engagement{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px;margin-top:20px}.ow-engagement a{display:flex;align-items:center;gap:12px;padding:13px;border:1px solid var(--line);border-radius:8px;color:var(--ink)}.ow-engagement a:hover{border-color:var(--red)}.ow-engagement svg{flex:0 0 28px;width:28px;height:28px;color:#24594c}.ow-engagement strong,.ow-engagement small{display:block;line-height:1.35}.ow-engagement small{color:#59635b;font-size:.81rem;margin-top:4px}@media(max-width:480px){.ow-engagement{grid-template-columns:1fr;gap:8px}}.ow-note{color:#59635b;font-size:.91rem;line-height:1.5;margin:8px 0}
.ow-form label{display:block;font-weight:700;font-size:.92rem;margin:14px 0 0}.ow-form input,.ow-form select,.ow-form textarea{display:block;width:100%;border:1px solid #aeb8b3;border-radius:4px;padding:11px 12px;color:var(--ink);background:#fff;font:inherit;min-height:44px;margin-top:6px}
.ow-form textarea{min-height:116px;resize:vertical;line-height:1.5}.ow-form fieldset{border:0;padding:0;margin:0;min-width:0}.ow-form select{cursor:pointer}.ow-form .ow-inline{display:grid;grid-template-columns:1fr 1fr;gap:14px}.ow-form .ow-slot label{margin:7px 0}.ow-form .ow-slot input{direction:ltr}
.ow-button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;color:#fff;background:var(--ink);border:1px solid var(--ink);font-weight:750;padding:11px 22px;cursor:pointer;margin-top:16px;border-radius:4px}.ow-button:hover{background:#34413e}.ow-button:disabled{opacity:.55;cursor:not-allowed}
.ow-proposal{padding:14px 0;border-top:1px solid var(--line)}.ow-proposal header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;border:0;padding:0}.ow-proposal header strong{font-size:.95rem;overflow-wrap:anywhere}.ow-proposal p{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.88rem;margin-top:8px;line-height:1.55}.ow-proposal time{color:#59635b;font-size:.75rem;margin-top:5px;display:block}
#ow-message{margin-top:15px;color:#1b703d;font-weight:700;font-size:.92rem}#ow-message[data-error=true]{color:#a12720}
.ow-empty{border-top:1px solid var(--line);padding:18px 0}.ow-empty p{margin-bottom:10px}
@media(max-width:700px){.ow-grid{grid-template-columns:1fr;gap:25px}.ow-main{padding-top:28px}.ow-intro{margin-bottom:24px}.ow-data{grid-template-columns:1fr}.ow-sidebar{padding-top:12px}.ow-mast{gap:10px}.ow-brand strong{font-size:28px}.ow-brand img{width:30px;height:30px}.ow-content header h2{font-size:1.75rem}.ow-content .ow-block{padding:18px 0;margin-top:18px}}
:focus-visible{outline:2px solid var(--red);outline-offset:3px}[hidden]{display:none!important}
</style></head>
<body><header class="ow-mast ow-wrap"><a class="ow-brand" href="{{public}}{{home}}" aria-label="Guéliz Marrakech"><img src="/assets/gueliz-icon.svg" alt=""><span><strong>guéliz</strong><small>Marrakech</small></span></a><a class="ow-back" href="{{public}}{{home}}">{{t.back}}</a></header>
<main class="ow-main ow-wrap"><div class="ow-intro"><h1>{{t.title}}</h1><p>{{t.lead}}</p><a href="/owner/help?lang={{lang}}">{{ {"fr":"Questions fréquentes sur la gestion d’une fiche","en":"Business owner FAQ","ar":"الأسئلة الشائعة للمهنيين","es":"Preguntas frecuentes para profesionales"}[lang] }}</a></div>
{% if not m %}<div class="ow-empty"><p>{{t.sign_in}}</p><a class="ow-button" href="{{public}}{{business_account}}?action=signin">{{t.title}}</a></div>
{% else %}<div class="ow-grid"><aside class="ow-sidebar" aria-label="{{t.businesses}}"><h2>{{t.businesses}}</h2>
{% for b in own %}<a class="ow-business" href="{{b.workspace_url}}" {% if b.slug==selected %}aria-current="page"{% endif %}>{{b.name}}</a>{% else %}<p class="ow-note">{{t.no_business}}</p>{% endfor %}
{% if claims %}<h2>{{t.requests}}</h2>{% for c in claims %}<div class="ow-claim"><a href="{{c.manage_url}}">{{c.name}}</a><span class="ow-status {{c.status}}">{{status_labels[c.status]}}</span></div>{% endfor %}{% endif %}
<p class="ow-note"><a class="ow-textlink" href="{{public}}{{business_account}}">{{t.businesses}}</a></p></aside>
<div class="ow-content">{% if detail %}<header><h2>{{detail.business.name}}</h2><a class="ow-textlink" href="{{detail.business.profile_url}}">{{t.view}}</a></header>
<section class="ow-block"><h2>{{pref[4]}}</h2><form method="post" class="ow-form"><input type="hidden" name="csrf" value="{{csrf}}"><label>{{pref[0]}}<select name="communication_lang" required>{% for k,label in language_options %}<option value="{{k}}" {% if k==preferred %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label><p class="ow-note">{{pref[1]}}</p>{% if pref_saved %}<p role="status">{{pref[3]}}</p>{% endif %}<button class="ow-button" type="submit">{{pref[2]}}</button></form></section>
<nav class="ow-engagement" aria-label="{{engagement[0]}} / {{engagement[1]}}"><a href="/owner/engagement?lang={{lang}}&amp;place={{selected}}&amp;tab=reviews"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M4 5h16v12H9l-5 4V5ZM8 9h8M8 13h5"/></svg><span><strong>{{engagement[0]}}</strong><small>{{engagement[2]}}</small></span></a><a href="/owner/engagement?lang={{lang}}&amp;place={{selected}}&amp;tab=questions"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 2.8c-1 .4-1 1-1 2.2M12 17v.1"/></svg><span><strong>{{engagement[1]}}</strong><small>{{engagement[3]}}</small></span></a></nav>
<section class="ow-block"><h2>{{pub_label[0]}}</h2><p class="ow-note">{{pub_label[1]}}</p><a class="ow-button" href="/owner/publications?lang={{lang}}&amp;place={{selected}}">{{pub_label[0]}}</a></section><section class="ow-block"><h2>{{photocopy[0]}}</h2><p class="ow-note">{{photocopy[1]}}</p>
{% if enabled %}<form id="ow-photos" class="ow-form" data-photo-upload data-token="{{csrf}}" data-success="{{photocopy[5]}}" data-error="{{photocopy[6]}}" action="/api/owner/businesses/{{selected}}/photos" method="post" enctype="multipart/form-data"><label>{{photocopy[0]}}<input type="file" name="photos" accept="image/*" multiple required></label><label><input type="checkbox" name="rights" value="yes" required>{{photocopy[2]}}</label><button class="ow-button" type="submit">{{photocopy[3]}}</button><p class="photo-upload-message" role="status"></p></form>{% endif %}
{% if detail.photos %}<div class="ow-photo-list" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:10px">{% for p in detail.photos %}<figure style="margin:0"><img style="width:100%;height:100px;object-fit:cover" loading="lazy" src="/api/me/photos/{{p.id}}" alt="{{photocopy[4]}}"><figcaption>{{status_labels[p.status]}} · {{p.date}}</figcaption></figure>{% endfor %}</div>{% endif %}</section>
<section class="ow-block"><h2>{{t.current}}</h2>{% if detail.business.current %}<dl class="ow-data">{% for k,v in detail.business.current.items() %}<div><dt>{{fields.get(k,k)}}</dt><dd>{{v}}</dd></div>{% endfor %}</dl>{% else %}<p class="ow-note">{{t.none}}</p>{% endif %}</section>
<section class="ow-block"><h2>{{t.proposal}}</h2><p class="ow-note">{{t.review}}</p><p class="ow-note">{{t.privacy}}</p>{% if enabled %}
<form id="ow-form" class="ow-form">
<label>{{t.kind}}<select name="kind" id="ow-kind">{% for k in kinds %}<option value="{{k}}">{{kind_labels[k]}}</option>{% endfor %}</select></label>
<fieldset data-kind="contact"><label>{{t.field}}<select name="contact_field">{% for k,v in contact.items() %}<option value="{{k}}">{{v}}</option>{% endfor %}</select></label><label>{{t.value}}<input name="contact_value" maxlength="280" required></label></fieldset>
<fieldset data-kind="hours" hidden disabled><div class="ow-inline"><label>{{t.day}}<select name="day">{% for d in days %}<option value="{{d}}">{{day_labels[d]}}</option>{% endfor %}</select></label><label>{{t.mode}}<select name="hours_mode" id="ow-hours-mode">{% for k,v in modes.items() %}<option value="{{k}}">{{v}}</option>{% endfor %}</select></label></div><div id="ow-intervals"><p class="ow-note">{{t.slots}}</p>{% for j in range(3) %}<div class="ow-inline ow-slot"><label>{{t.open}}<input type="time" name="open{{j}}"></label><label>{{t.close}}<input type="time" name="close{{j}}"></label></div>{% endfor %}</div></fieldset>
<fieldset data-kind="description" hidden disabled><label>{{t.lang}}<select name="description_lang">{% for l,n in [('fr','Français'),('en','English'),('ar','العربية'),('es','Español')] %}<option value="{{l}}" {% if l==lang %}selected{% endif %}>{{n}}</option>{% endfor %}</select></label><label>{{t.desc}}<textarea name="description_value" minlength="20" maxlength="1200" required></textarea></label></fieldset>
<fieldset data-kind="services" hidden disabled><label>{{t.lang}}<select name="services_lang">{% for l,n in [('fr','Français'),('en','English'),('ar','العربية'),('es','Español')] %}<option value="{{l}}" {% if l==lang %}selected{% endif %}>{{n}}</option>{% endfor %}</select></label><label>{{t.items}}<textarea name="services_value" maxlength="1200" required></textarea></label></fieldset>
<fieldset data-kind="links" hidden disabled><label>{{t.field}}<select name="link_field">{% for k,v in links.items() %}<option value="{{k}}">{{v}}</option>{% endfor %}</select></label><label>{{t.url}}<input type="url" name="link_url" maxlength="500" required></label></fieldset>
<fieldset data-kind="post" hidden disabled><label>{{t.lang}}<select name="post_lang">{% for l,n in [('fr','Français'),('en','English'),('ar','العربية'),('es','Español')] %}<option value="{{l}}" {% if l==lang %}selected{% endif %}>{{n}}</option>{% endfor %}</select></label><label>{{t.post_title}}<input name="post_title" minlength="5" maxlength="100" required></label><label>{{t.post_body}}<textarea name="post_body" minlength="10" maxlength="900" required></textarea></label><label>{{t.event_date}}<input type="date" name="post_date"></label><label>{{t.event_url}}<input type="url" name="post_url" maxlength="500"></label></fieldset>
<button class="ow-button" type="submit">{{t.send}}</button><p id="ow-message" aria-live="polite"></p>
</form>
{% else %}<p class="ow-note">{{t.closed}}</p>{% endif %}</section>
<section class="ow-block" id="ow-history"><h2>{{t.history}}</h2>{% for p in detail.proposals %}<article class="ow-proposal"><header><strong>{{kind_labels.get(p.structured_kind,p.kind)}}</strong><span class="ow-status {{p.status}}">{{status_labels[p.status]}}</span></header><time>{{p.created[:10]}}</time><p>{{p.body}}</p></article>{% else %}<p class="ow-note" id="ow-no-proposals">{{t.no_proposals}}</p>{% endfor %}</section>
{% else %}<div class="ow-empty"><p>{{t.no_business}}</p><a class="ow-textlink" href="{{public}}{{home}}">{{t.browse}}</a></div>{% endif %}</div></div>{% endif %}
</main>
{% if detail and enabled %}<script>
(()=>{'use strict';const f=document.getElementById('ow-form'),kind=document.getElementById('ow-kind'),msg=document.getElementById('ow-message'),history=document.getElementById('ow-history');
const copy={{t|tojson}},labels={{kind_labels|tojson}},statuses={{status_labels|tojson}},slug={{selected|tojson}},lang={{lang|tojson}},token={{csrf|tojson}};
function sync(){for(const fs of f.querySelectorAll('fieldset[data-kind]')){fs.hidden=fs.disabled=fs.dataset.kind!==kind.value}document.getElementById('ow-intervals').hidden=document.getElementById('ow-hours-mode').value!=='open'}
kind.addEventListener('change',sync);document.getElementById('ow-hours-mode').addEventListener('change',sync);sync();
function data(){let v=Object.fromEntries(new FormData(f)),k=kind.value;if(k==='contact')return{field:v.contact_field,value:v.contact_value};if(k==='description')return{lang:v.description_lang,value:v.description_value};if(k==='services')return{lang:v.services_lang,items:v.services_value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)};if(k==='links')return{field:v.link_field,url:v.link_url};if(k==='post'){let p={lang:v.post_lang,title:v.post_title,body:v.post_body};if(v.post_date)p.date=v.post_date;if(v.post_url)p.url=v.post_url;return p}let intervals=[];if(v.hours_mode==='open')for(let i=0;i<3;i++){let a=v['open'+i],b=v['close'+i];if(a||b)intervals.push({open:a,close:b})}return{day:v.day,mode:v.hours_mode,intervals}}
function show(value,error=false){msg.textContent=value;msg.dataset.error=String(error)}
function render(p){document.getElementById('ow-no-proposals')?.remove();const a=document.createElement('article');a.className='ow-proposal';let h=document.createElement('header'),strong=document.createElement('strong'),status=document.createElement('span'),time=document.createElement('time'),body=document.createElement('p');strong.textContent=labels[p.structured_kind]||p.kind;status.className='ow-status '+p.status;status.textContent=statuses[p.status]||p.status;time.textContent=p.created.slice(0,10);body.textContent=p.body;h.append(strong,status);a.append(h,time,body);return a}
f.addEventListener('submit',async e=>{e.preventDefault();const button=f.querySelector('button');button.disabled=true;show('');try{const r=await fetch('/api/owner/businesses/'+encodeURIComponent(slug)+'/proposals?lang='+encodeURIComponent(lang),{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:JSON.stringify({kind:kind.value,data:data()})});const j=await r.json();if(!r.ok){const err=j.error||'error';show(copy[err]||copy.error,true);return}show(copy.saved);f.reset();sync();try{const fresh=await fetch('/api/owner/businesses/'+encodeURIComponent(slug)+'?lang='+encodeURIComponent(lang),{credentials:'same-origin',cache:'no-store'});if(fresh.ok){const latest=await fresh.json();for(const element of history.querySelectorAll('.ow-proposal'))element.remove();for(const p of latest.proposals)history.append(render(p))}}catch{}}catch{show(copy.error,true)}finally{button.disabled=false}});
})();
</script>{% endif %}
<script defer src="/assets/photo-upload.js?v=1"></script></body></html>"""

