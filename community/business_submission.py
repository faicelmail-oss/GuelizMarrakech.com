"""Private business-introduction inbox. Requests never create or claim a public profile."""
import hashlib,json,re,secrets,unicodedata,uuid
from urllib.parse import urlencode
from flask import abort,redirect,render_template_string,request,session
from owner_claim import claim_text,claim_link,InvalidClaim
SCHEMA="""CREATE TABLE IF NOT EXISTS business_submissions (
 id text PRIMARY KEY, lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),
 fingerprint text NOT NULL UNIQUE, payload jsonb NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','reviewed','rejected','duplicate')),
 created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now());
 CREATE INDEX IF NOT EXISTS business_submissions_queue ON business_submissions(status,created);"""
LANGS=('fr','en','ar','es')
HOME=dict(zip(LANGS,('/','/en/','/ar/','/es/')))
PRIVACY=dict(zip(LANGS,('/confidentialite/','/en/privacy/','/ar/khususiyya/','/es/privacidad/')))
CATEGORIES={
'hotel':('Hébergement','Accommodation','الإقامة والفنادق','Alojamiento'),
'restaurant':('Restaurant','Restaurant','مطعم','Restaurante'),
'cafe':('Café, boulangerie ou pâtisserie','Cafe, bakery or pastry shop','مقهى أو مخبزة أو محل حلويات','Café, panadería o pastelería'),
'night':('Bar et sorties','Bar and nightlife','السهر والملاهي','Bar y ocio nocturno'),
'culture':('Art et culture','Art and culture','الفن والثقافة','Arte y cultura'),
'shop':('Commerce et boutique','Retail and shopping','متاجر وتسوق','Comercio y tiendas'),
'health':('Santé','Healthcare','الصحة','Salud'),
'wellness':('Sport et bien-être','Fitness and wellness','الرياضة والعناية','Deporte y bienestar'),
'cowork':('Coworking','Coworking','العمل المشترك','Coworking'),
'property':('Immobilier','Real estate','العقارات','Inmobiliaria'),
'services':('Entreprise et services','Business and services','المقاولات والخدمات','Empresas y servicios'),
'other':('Autre activité','Other business','نشاط آخر','Otra actividad')}
LABELS={
'fr':dict(title='Présentez votre établissement',lead='Faites découvrir votre activité aux habitants et aux visiteurs de Guéliz. Notre équipe examine chaque demande avant la création éventuelle d’une fiche.',existing='Votre établissement est déjà présent ?',find='Rechercher son nom',search='Rechercher',manage='Gérer cette fiche',noresults='Aucune fiche correspondante trouvée.',intro='Nouvel établissement',business='Votre activité',name='Nom de l’établissement',category='Catégorie',choose='Choisir une catégorie',specialty='Spécialité ou type d’activité',specialty_hint='Ex. : restaurant italien, hôtel-boutique, cabinet dentaire',address='Adresse à Guéliz ou à l’Hivernage',public_phone='Téléphone public de l’établissement',website='Site internet',social='Page professionnelle sur les réseaux sociaux',description='Produits, services et particularités',desc_hint='Décrivez votre activité et ce qui est proposé aux clients.',contact='Vos coordonnées professionnelles',representative='Nom et prénom',role='Fonction',role_hint='Ex. : propriétaire, gérant, représentant autorisé',email='Adresse e-mail de contact',phone='Téléphone de contact (privé)',private='Ces coordonnées servent uniquement à examiner votre demande. Elles ne seront pas publiées.',consent='Je représente cette activité et j’accepte que mes coordonnées soient utilisées pour examiner cette demande.',privacy='Politique de confidentialité',submit='Envoyer ma demande',required='* Champs obligatoires',success='Votre demande a bien été reçue.',success_body='Nous vérifierons les informations transmises avant toute création de fiche. Aucun établissement n’est publié automatiquement.',back='Retour à Guéliz',error='Vérifiez les champs signalés et réessayez.',limit='Trop de demandes. Réessayez plus tard.',duplicate='Une fiche portant ce nom existe déjà. Vous pouvez demander à la gérer ci-dessous.',optional='facultatif'),
'en':dict(title='Introduce your business',lead='Help residents and visitors discover your business in Guéliz. Our team reviews each submission before deciding whether to create a listing.',existing='Is your business already listed?',find='Search its name',search='Search',manage='Manage this listing',noresults='No matching listings found.',intro='New business',business='Your business',name='Business name',category='Category',choose='Choose a category',specialty='Specialty or business type',specialty_hint='E.g., Italian restaurant, boutique hotel, dental practice',address='Address in Guéliz or Hivernage',public_phone='Public business phone',website='Website',social='Business social media page',description='Products, services and features',desc_hint='Tell us about your business and what customers can find there.',contact='Your professional contact details',representative='Full name',role='Role',role_hint='E.g., owner, manager, authorized representative',email='Contact email',phone='Contact phone (private)',private='These details are only used to review your submission. They will not be published.',consent='I represent this business and agree to the use of my contact details to review this request.',privacy='Privacy policy',submit='Submit my request',required='* Required fields',success='Your request has been received.',success_body='We will verify the information before creating a listing. No business is published automatically.',back='Back to Guéliz',error='Check the highlighted fields and try again.',limit='Too many requests. Please try again later.',duplicate='A listing with this name already exists. You can request to manage it below.',optional='optional'),
'ar':dict(title='عرّف بمؤسستك',lead='عرّف سكان جليز وزواره بنشاطك. يراجع فريقنا كل طلب قبل اتخاذ القرار بإنشاء صفحة للمؤسسة.',existing='هل مؤسستك مدرجة بالفعل؟',find='ابحث عن اسمها',search='بحث',manage='إدارة هذه الصفحة',noresults='لم نجد أي صفحة مطابقة.',intro='مؤسسة جديدة',business='معلومات المؤسسة',name='اسم المؤسسة',category='الفئة',choose='اختر الفئة',specialty='التخصص أو نوع النشاط',specialty_hint='مثلاً: مطعم إيطالي، فندق بوتيك، عيادة أسنان',address='العنوان في جليز أو الحي الشتوي',public_phone='هاتف المؤسسة المخصص للعموم',website='الموقع الإلكتروني',social='الصفحة المهنية على شبكات التواصل',description='المنتجات والخدمات والمميزات',desc_hint='صف نشاطك والخدمات أو المنتجات المتاحة للزبائن.',contact='بيانات التواصل المهنية',representative='الاسم الكامل',role='الصفة المهنية',role_hint='مثلاً: مالك، مسير، ممثل مفوض',email='البريد الإلكتروني للتواصل',phone='هاتف التواصل (خاص)',private='تستخدم هذه البيانات لمراجعة الطلب فقط ولن تُنشر.',consent='أمثل هذه المؤسسة وأوافق على استخدام بيانات التواصل الخاصة بي لمراجعة هذا الطلب.',privacy='سياسة الخصوصية',submit='إرسال طلبي',required='* خانات إلزامية',success='تم استلام طلبك بنجاح.',success_body='سنتحقق من المعلومات قبل إنشاء أي صفحة. لا يتم نشر أي مؤسسة تلقائياً.',back='العودة إلى جليز',error='تحقق من الخانات المحددة وأعد المحاولة.',limit='تم إرسال طلبات كثيرة. حاول لاحقاً.',duplicate='توجد صفحة بهذا الاسم بالفعل. يمكنك طلب إدارتها أدناه.',optional='اختياري'),
'es':dict(title='Presenta tu establecimiento',lead='Da a conocer tu actividad a los residentes y visitantes de Guéliz. Nuestro equipo revisa cada solicitud antes de decidir si crea una ficha.',existing='¿Tu establecimiento ya está publicado?',find='Busca su nombre',search='Buscar',manage='Gestionar esta ficha',noresults='No se encontraron fichas coincidentes.',intro='Nuevo establecimiento',business='Tu actividad',name='Nombre del establecimiento',category='Categoría',choose='Elige una categoría',specialty='Especialidad o tipo de actividad',specialty_hint='Ej.: restaurante italiano, hotel boutique, clínica dental',address='Dirección en Guéliz o Hivernage',public_phone='Teléfono público del establecimiento',website='Página web',social='Página profesional en redes sociales',description='Productos, servicios y características',desc_hint='Describe tu actividad y lo que ofreces a tus clientes.',contact='Tus datos profesionales',representative='Nombre y apellidos',role='Cargo',role_hint='Ej.: propietario, gerente, representante autorizado',email='Correo electrónico de contacto',phone='Teléfono de contacto (privado)',private='Estos datos solo se utilizarán para revisar tu solicitud. No se publicarán.',consent='Represento a este establecimiento y acepto que mis datos de contacto se utilicen para revisar esta solicitud.',privacy='Política de privacidad',submit='Enviar mi solicitud',required='* Campos obligatorios',success='Hemos recibido tu solicitud.',success_body='Verificaremos los datos antes de crear una ficha. Ningún establecimiento se publica automáticamente.',back='Volver a Guéliz',error='Comprueba los campos indicados y vuelve a intentarlo.',limit='Demasiadas solicitudes. Inténtalo más tarde.',duplicate='Ya existe una ficha con ese nombre. Puedes solicitar gestionarla a continuación.',optional='opcional')}
FIELDS={'name':(2,180),'specialty':(2,140),'address':(5,260),'public_phone':(0,40),'website':(0,500),'social':(0,500),'description':(20,2500),'representative':(2,120),'role':(2,100),'email':(6,254),'phone':(7,40)}
PHONE=re.compile(r'[+0-9() .-]{7,40}')
EMAIL=re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+')
def norm(v):return ''.join(ch for ch in unicodedata.normalize('NFKD',v.casefold()) if ch.isalnum())
def matching(places,q,exact=False):
    key=norm(q)
    if len(key)<2:return []
    matches=[(slug,name) for slug,name in places.items() if norm(name)==key or (not exact and (key in norm(name) or norm(name) in key))]
    return sorted(matches,key=lambda item:(norm(item[1])!=key,item[1].casefold()))[:12]
def validate(f):
    errors=[];data={}
    for key,(mi,ma) in FIELDS.items():
        try:
            v=claim_text(f.get(key,''),mi,ma,key=='description')
            if key in ('website','social'):v=claim_link(v)
            if key in ('public_phone','phone') and v and (not PHONE.fullmatch(v) or len(re.sub(r'\D','',v))<7):raise InvalidClaim
            if key=='email' and not EMAIL.fullmatch(v):raise InvalidClaim
            data[key]=v
        except InvalidClaim:errors.append(key)
    cat=f.get('category','')
    if cat not in CATEGORIES:errors.append('category')
    else:data['category']=cat
    if f.get('consent')!='yes':errors.append('consent')
    return data,errors
CSS="""*{box-sizing:border-box}html{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#172321;background:#fff}body{margin:0}a{color:#23584e;text-underline-offset:3px}header{border-bottom:1px solid #dfe6e2;padding:22px max(5vw,16px)}header a{font-size:28px;letter-spacing:-.08em;font-weight:850;text-decoration:none;color:#172321}header .brand{display:inline-flex;align-items:center;gap:8px;direction:ltr;unicode-bidi:isolate;font:750 31px/.82 Arial,sans-serif;letter-spacing:-.08em}header .brand svg{width:33px;height:33px;color:#f7482c;flex:none}header .brand small{display:block;font:800 9px/1.1 Arial,sans-serif;letter-spacing:.23em;text-transform:uppercase;margin:6px 0 0 2px}main{max-width:950px;margin:auto;padding:40px 24px 70px}.eyebrow{font-size:12px;font-weight:750;letter-spacing:.08em;text-transform:uppercase;color:#23584e;margin:0 0 12px}h1{font-size:clamp(34px,5vw,56px);line-height:1.04;letter-spacing:-.04em;margin:0 0 15px;overflow-wrap:anywhere}p{line-height:1.55}.lead{font-size:18px;max-width:710px;color:#52635d;margin-bottom:32px}.lookup{padding:20px 24px;border-inline-start:4px solid #23584e;background:#f2f6f4;margin:0 0 36px}.lookup h2{margin:0 0 12px;font-size:19px}.lookupform{display:flex;align-items:end;gap:12px}.lookupform label{flex:1;min-width:0}.lookup ul{list-style:none;padding:0;margin:15px 0 0}.lookup li{display:flex;align-items:center;justify-content:space-between;gap:12px;border-top:1px solid #d8e2dd;padding:10px 0}.lookup li a{font-weight:650;flex:none}.heading{display:flex;align-items:center;gap:12px;border-bottom:1px solid #dce5e0;padding-bottom:18px;margin-top:30px}.heading span{width:37px;height:37px;display:grid;place-items:center;background:#e6eeea;border-radius:50%;font-weight:750;color:#23584e;flex:none}h2{font-size:24px;margin:0;line-height:1.2}.required{font-size:13px;color:#50605a}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 24px;margin:24px 0 32px}.full{grid-column:1/-1}label{display:block;font-weight:650;line-height:1.4;min-width:0}.hint{display:block;color:#50605a;font-size:13px;font-weight:400;margin:6px 0}input:not([type=checkbox]),select,textarea{width:100%;margin-top:7px;min-height:48px;padding:12px 13px;font:inherit;font-weight:400;border:1px solid #aeb9b5;border-radius:5px;background:#fff;color:#172321}textarea{min-height:130px;resize:vertical}input:focus,select:focus,textarea:focus,a:focus-visible,button:focus-visible{outline:2px solid #246f5c;outline-offset:3px}.invalid input,.invalid select,.invalid textarea{border:2px solid #b64236}.note{font-size:14px;color:#50605a;margin:5px 0 18px}.consent{border-top:1px solid #dfe6e2;padding:20px 0;display:flex;align-items:flex-start;gap:10px;font-weight:500;line-height:1.5}.consent input{width:20px;height:20px;flex:none;accent-color:#23584e}button,.button{background:#23584e;color:#fff;display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:12px 22px;font:inherit;font-weight:700;border:0;border-radius:5px;text-decoration:none;cursor:pointer}.submit{min-width:210px}.alert{background:#fff3ef;border-inline-start:4px solid #b64236;padding:13px 15px;color:#7e3026}.confirmation{padding:35px;border:1px solid #dce5e0;background:#f5f8f6}.confirmation .check{font-size:36px;color:#23584e}.back{display:inline-block;margin-top:24px}.trap{position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden}html[dir=rtl] h1,html[dir=rtl] .eyebrow{letter-spacing:normal}@media(max-width:600px){main{padding:27px 19px 55px}.grid{grid-template-columns:minmax(0,1fr);gap:18px}.lookup{padding:17px 14px}.lookupform{gap:7px}.lookupform button{padding:12px}.lookup li{display:block}.lookup li a{display:block;margin-top:5px}.submit{width:100%}.confirmation{padding:22px}header{padding:15px 19px}}"""
HTML="""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>{{t.title}} | Guéliz Marrakech</title><style>{{css|safe}}</style></head><body><header><a class="brand" href="{{home}}" aria-label="Guéliz Marrakech"><svg viewBox="0 0 48 48" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="square" d="M24 3v42M3 24h42M9 9l30 30M39 9L9 39"/></svg><span>guéliz<small>Marrakech</small></span></a></header><main><p class="eyebrow">{{t.intro}}</p><h1>{{t.title}}</h1><p class="lead">{{t.lead}}</p>
{% if sent %}<section class="confirmation" role="status"><div class="check" aria-hidden="true">✓</div><h2>{{t.success}}</h2><p>{{t.success_body}}</p><a class="button" href="{{home}}">{{t.back}}</a></section>{% else %}
<section class="lookup"><h2>{{t.existing}}</h2><form class="lookupform" method="get" action="/owner/business-submission"><input type="hidden" name="lang" value="{{lang}}"><label>{{t.find}}<input type="search" name="q" value="{{q}}" maxlength="180" required></label><button>{{t.search}}</button></form>
{% if matches %}<ul>{% for slug,name in matches %}<li><strong>{{name}}</strong><a href="/owner/{{slug}}?lang={{lang}}">{{t.manage}}</a></li>{% endfor %}</ul>{% elif q %}<p>{{t.noresults}}</p>{% endif %}</section>
{% if message %}<p class="alert" role="alert">{{message}}</p>{% endif %}
<form method="post" action="/owner/business-submission?lang={{lang}}" id="business-submission-form"><input type="hidden" name="csrf" value="{{csrf}}"><p class="required">{{t.required}}</p><div class="heading"><span>1</span><h2>{{t.business}}</h2></div><div class="grid">
{% macro field(key,typ='text',full=false,placeholder='') %}<label class="{% if full %}full {% endif %}{% if key in errors %}invalid{% endif %}">{{t[key]}}{% if fields[key][0] %} *{% endif %}<input name="{{key}}" type="{{typ}}" {% if fields[key][0] %}required minlength="{{fields[key][0]}}"{% endif %} maxlength="{{fields[key][1]}}" value="{{values.get(key,'')}}" {% if key in errors %}aria-invalid="true"{% endif %} {% if placeholder %}placeholder="{{placeholder}}"{% endif %} {% if key=='email' %}autocomplete="email"{% elif key=='phone' %}autocomplete="tel"{% elif key=='representative' %}autocomplete="name"{% endif %}></label>{% endmacro %}
{{field('name',full=true)}}<label class="{% if 'category' in errors %}invalid{% endif %}">{{t.category}} *<select name="category" required {% if 'category' in errors %}aria-invalid="true"{% endif %}><option value="">{{t.choose}}</option>{% for code,label in cats %}<option value="{{code}}" {% if values.get('category')==code %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label>{{field('specialty',placeholder=t.specialty_hint)}}{{field('address',full=true)}}{{field('public_phone','tel')}}{{field('website','url',placeholder='https://')}}{{field('social','url',full=true,placeholder='https://')}}
<label class="full {% if 'description' in errors %}invalid{% endif %}">{{t.description}} *<span class="hint">{{t.desc_hint}}</span><textarea name="description" rows="5" required minlength="20" maxlength="2500" {% if 'description' in errors %}aria-invalid="true"{% endif %}>{{values.get('description','')}}</textarea></label>
</div><div class="heading"><span>2</span><h2>{{t.contact}}</h2></div><p class="note">{{t.private}}</p><div class="grid">{{field('representative')}}{{field('role',placeholder=t.role_hint)}}{{field('email','email')}}{{field('phone','tel')}}</div>
<label class="trap" aria-hidden="true">Leave blank<input name="fax" tabindex="-1" autocomplete="off"></label>
<label class="consent"><input type="checkbox" name="consent" value="yes" required {% if values.get('consent')=='yes' %}checked{% endif %} {% if 'consent' in errors %}aria-invalid="true"{% endif %}> <span>{{t.consent}} <a href="{{privacy}}">{{t.privacy}}</a></span></label><button class="submit" type="submit">{{t.submit}}</button></form><a class="back" href="{{home}}">{{t.back}}</a>{% endif %}<p class="note">{{ {'fr':'Pour vos demandes professionnelles :','en':'For business inquiries:','ar':'للاستفسارات المهنية:','es':'Para consultas profesionales:'}[lang] }} <a href="mailto:commercial@guelizmarrakech.com"><bdi>commercial@guelizmarrakech.com</bdi></a></p></main></body></html>"""
MOD="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>Business submissions | Guéliz</title><style>{{css|safe}} article{border:1px solid #dce5e0;padding:24px;margin:17px 0;overflow-wrap:anywhere}dl{display:grid;grid-template-columns:minmax(90px,1fr) 3fr;gap:8px 18px}dt{font-weight:650}dd{margin:0;white-space:pre-wrap}article form{display:flex;gap:10px;flex-wrap:wrap}</style><main><a href="/owner/moderation">Return to moderation</a><h1>Business submissions</h1><p>Private requests. Reviewing or rejecting a request does not publish or verify a business. Independently validate the address, business identity, information and representative before creating a listing. Contact details remain private.</p>{% for r in rows %}<article data-state="{{r.status}}"><h2>{{r.payload.name}}</h2><p><strong>{{r.status}}</strong> · {{r.created}} · {{r.lang}} · {{r.id}}</p><dl>{% for key in fields %}<dt>{{labels[key]}}</dt><dd>{{r.payload.get(key,'')}}</dd>{% endfor %}<dt>Category</dt><dd>{{r.payload.category}}</dd></dl>{% if r.status=='pending' %}<form method="post" action="/owner/moderation/business-submissions"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="id" value="{{r.id}}"><button name="status" value="reviewed">Mark reviewed</button><button name="status" value="duplicate">Mark duplicate</button><button name="status" value="rejected">Reject</button></form>{% endif %}</article>{% else %}<p>No business submissions.</p>{% endfor %}</main></html>"""
PRIVATE={'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow,noarchive','Referrer-Policy':'no-referrer'}
def install(app,db,places,csrf,rate,is_moderator,site):
    def guard():
        if request.headers.get('Origin') not in {site,'https://guelizmarrakech.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
    def cleanup(c):c.execute("DELETE FROM business_submissions WHERE updated < now()-interval '365 days'")
    @app.route('/owner/business-submission',methods=['GET','POST'])
    def business_submission():
        lang=request.args.get('lang','fr')
        if lang not in LABELS:lang='fr'
        t=LABELS[lang];j=LANGS.index(lang)
        q=request.args.get('q','').strip()[:180]
        values={'name':q} if q else {}
        if request.method=='POST':values={key:request.form.get(key,'')[:max(FIELDS.get(key,(0,180))[1],3)] for key in (*FIELDS,'category','consent')}
        matches=matching(places,q)
        def page(message=None,errors=(),status=200,sent=False):
            return render_template_string(HTML,lang=lang,t=t,home=HOME[lang],privacy=PRIVACY[lang],css=CSS,csrf=csrf(),cats=[(code,label[j]) for code,label in CATEGORIES.items()],fields=FIELDS,values=values,matches=matches,q=q,message=message,errors=errors,sent=sent),status,PRIVATE
        if request.method=='GET':
            sent=request.args.get('sent')=='1' and bool(session.pop('business_submission_sent',False))
            return page(sent=sent)
        guard()
        if request.form.get('fax'):abort(400)
        if not rate('business-submission:'+str(request.remote_addr),8) or not rate('business-submission:global',200):return page(t['limit'],status=429)
        payload,errors=validate(request.form)
        if errors:return page(t['error'],errors,400)
        exact=matching(places,payload['name'],True)
        if exact:
            matches=exact;q=payload['name']
            return page(t['duplicate'],status=409)
        # One pending submission per normalized business/address and contact email.
        fingerprint=hashlib.sha256(json.dumps([norm(payload['name']),norm(payload['address']),payload['email'].casefold()],ensure_ascii=False).encode()).hexdigest()
        payload['consent']=True
        with db() as c:
            cleanup(c)
            c.execute("INSERT INTO business_submissions(id,lang,fingerprint,payload) VALUES(%s,%s,%s,%s::jsonb) ON CONFLICT(fingerprint) DO NOTHING",(uuid.uuid4().hex,lang,fingerprint,json.dumps(payload,ensure_ascii=False)))
        session['business_submission_sent']=True
        return redirect('/owner/business-submission?'+urlencode({'lang':lang,'sent':'1'}),303)
    @app.route('/moderation/business-submissions',methods=['GET','POST'])
    def moderate_business_submissions():
        if not is_moderator():return redirect('/owner/moderation',303)
        if request.method=='POST':
            guard();i=request.form.get('id','');status=request.form.get('status','')
            if not re.fullmatch(r'[a-f0-9]{32}',i) or status not in ('reviewed','duplicate','rejected'):abort(400)
            with db() as c:
                c.execute("UPDATE business_submissions SET status=%s,updated=now() WHERE id=%s AND status='pending'",(status,i))
            return redirect('/owner/moderation/business-submissions',303)
        with db() as c:
            cleanup(c);rows=c.execute("SELECT id,lang,payload,status,created FROM business_submissions ORDER BY (status!='pending'),created DESC LIMIT 200").fetchall()
        return render_template_string(MOD,css=CSS,rows=rows,csrf=csrf(),fields=FIELDS,labels=LABELS['en']),200,PRIVATE

