"""Private owner verification + moderated proposal queue.
No automated outreach, fetched proof, or mutation of the public catalogue.
"""
import secrets
from urllib.parse import urlencode
from flask import abort, request, redirect, render_template_string
from correction import route_path

PUBLIC = 'https://gueliz-marrakech.onrender.com'
PUBLIC_HOSTS={PUBLIC,'https://guelizmarrakech.com','https://www.guelizmarrakech.com'}
SCHEMA = """
CREATE TABLE IF NOT EXISTS owner_claims (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 member_id bigint NOT NULL REFERENCES member ON DELETE CASCADE,
 place text NOT NULL,
 lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),
 role text NOT NULL CHECK(char_length(role) BETWEEN 2 AND 120),
 contact text NOT NULL CHECK(char_length(contact) BETWEEN 5 AND 180),
 proof text NOT NULL CHECK(char_length(proof)<=1500),
 challenge text UNIQUE NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn','revoked')),
 created timestamptz NOT NULL DEFAULT now(),
 updated timestamptz NOT NULL DEFAULT now(),
 decision_note text NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS owner_claim_active_member ON owner_claims(member_id,place) WHERE status IN ('pending','approved');
CREATE UNIQUE INDEX IF NOT EXISTS owner_claim_verified_place ON owner_claims(place) WHERE status='approved';
CREATE INDEX IF NOT EXISTS owner_claim_queue ON owner_claims(status,created);
CREATE TABLE IF NOT EXISTS owner_proposals (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 claim_id bigint NOT NULL REFERENCES owner_claims ON DELETE CASCADE,
 kind text NOT NULL CHECK(kind IN ('hours','contact','services','menu','description','photos','other')),
 body text NOT NULL CHECK(char_length(body) BETWEEN 10 AND 2000),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected','published','withdrawn')),
 created timestamptz NOT NULL DEFAULT now(),
 updated timestamptz NOT NULL DEFAULT now(),
 decision_note text NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS owner_proposal_queue ON owner_proposals(status,created);
CREATE INDEX IF NOT EXISTS owner_proposal_claim ON owner_proposals(claim_id,created);
"""
KINDS = ('hours','contact','services','menu','description','photos','other')
STATUS = ('pending','approved','rejected','withdrawn','revoked','accepted','published')
COPY = {
'fr': {
'title':'Gérer votre établissement','lead':'Vous représentez cet établissement ? Demandez à gérer sa fiche. Votre demande sera vérifiée avant tout accès.','login':'Connectez-vous pour continuer','username':'Identifiant','password':'Mot de passe','signin':'Se connecter','account':'Créer un compte ou récupérer votre accès','afterlogin':'Une fois connecté, revenez sur cette page.','privacy':'Votre demande, vos coordonnées et vos justificatifs restent privés. N’envoyez ni pièce d’identité, ni document confidentiel, ni mot de passe.','role':'Votre fonction dans l’établissement','contact':'Coordonnées professionnelles publiques','contacthelp':'Renseignez le téléphone, l’adresse e-mail professionnelle ou le site déjà publié par l’établissement.','proof':'Éléments publics permettant de confirmer votre rôle','proofhelp':'Indiquez par exemple l’adresse d’une page officielle ou une autre information vérifiable. Aucun lien ne sera consulté automatiquement.','claim':'Demander la gestion de la fiche','confirm':'Je confirme représenter cet établissement et accepte la vérification de mon rôle.','pending':'Votre demande est en cours de vérification. Cela ne vous donne pas encore le droit de gérer la fiche.','challenge':'Code de vérification de l’établissement','challengehelp':'Vous pouvez placer temporairement ce code sur votre site ou compte officiel accessible au public, puis indiquer où il est visible. Vous pouvez aussi convenir d’une vérification manuelle via les coordonnées officielles. La décision appartient à l’équipe Guéliz Marrakech.','saveproof':'Compléter les éléments de vérification','withdraw':'Retirer ma demande','revoke':'Renoncer à la gestion de cette fiche','confirmwithdraw':'Je confirme ce retrait.','approved':'Votre rôle a été vérifié. Vous pouvez proposer des modifications. Elles seront examinées avant publication.','proposal':'Proposer une modification','kind':'Type de modification','body':'Information à ajouter ou à corriger','bodyhelp':'Donnez les détails exacts et, si possible, une référence publique. Pour une photo, indiquez où elle est disponible ainsi que votre autorisation de publication.','submit':'Envoyer pour examen','history':'Mes propositions','empty':'Aucune proposition pour le moment.','previous':'Demandes précédentes','back':'Retour à la fiche','invalid':'Vérifiez les champs demandés.','rate':'Trop de tentatives. Réessayez plus tard.','conflict':'Une demande est déjà active ou la limite de demandes a été atteinte.','signinerr':'Connexion impossible. Vérifiez vos identifiants.','closed':'Les nouvelles demandes sont temporairement indisponibles.','saved':'La demande a été enregistrée.','statuses':['En attente','Vérifiée','Refusée','Retirée','Révoquée','Acceptée pour publication','Publiée'],'kinds':['Horaires','Coordonnées','Produits et services','Menu et tarifs','Présentation','Photos','Autre']},
'en': {
'title':'Manage your establishment','lead':'Do you represent this establishment? Request access to manage its profile. Your request will be verified before access is granted.','login':'Sign in to continue','username':'Username','password':'Password','signin':'Sign in','account':'Create an account or recover access','afterlogin':'After signing in, return to this page.','privacy':'Your request, contact details and evidence remain private. Do not send identity documents, confidential files or passwords.','role':'Your role at the establishment','contact':'Public business contact details','contacthelp':'Enter a phone number, business email address or website already published by the establishment.','proof':'Public information that confirms your role','proofhelp':'For example, provide the address of an official page or another independently verifiable detail. Links are not visited automatically.','claim':'Request to manage this profile','confirm':'I confirm that I represent this establishment and agree to verification of my role.','pending':'Your request is awaiting verification. It does not yet grant access to manage the profile.','challenge':'Business verification code','challengehelp':'You can temporarily place this code on your publicly accessible official website or business account, then tell us where it appears. Alternatively, arrange a manual check through the official business contact. Guéliz Marrakech must independently verify ownership.','saveproof':'Update verification details','withdraw':'Withdraw my request','revoke':'Relinquish management of this profile','confirmwithdraw':'I confirm this withdrawal.','approved':'Your role has been verified. You can propose changes for review before publication.','proposal':'Propose a change','kind':'Type of change','body':'Information to add or correct','bodyhelp':'Provide exact details and, if possible, a public reference. For a photo, identify where it is available and your permission to publish it.','submit':'Submit for review','history':'My proposals','empty':'No proposals yet.','previous':'Previous requests','back':'Back to profile','invalid':'Please check the required details.','rate':'Too many attempts. Try again later.','conflict':'An active request already exists or the submission limit has been reached.','signinerr':'Unable to sign in. Check your account details.','closed':'New requests are temporarily unavailable.','saved':'Your request has been saved.','statuses':['Pending','Verified','Rejected','Withdrawn','Revoked','Accepted for publication','Published'],'kinds':['Opening hours','Contact details','Products and services','Menu and prices','Description','Photos','Other']},
'ar': {
'title':'إدارة صفحة مؤسستك','lead':'هل تمثل هذه المؤسسة؟ اطلب إدارة صفحتها. سنتحقق من طلبك قبل منحك صلاحية الوصول.','login':'سجّل الدخول للمتابعة','username':'اسم المستخدم','password':'كلمة المرور','signin':'تسجيل الدخول','account':'إنشاء حساب أو استعادة الوصول','afterlogin':'بعد تسجيل الدخول، عد إلى هذه الصفحة.','privacy':'يظل طلبك وبيانات الاتصال وأدلة التحقق خاصة. لا ترسل وثائق الهوية أو ملفات سرية أو كلمات مرور.','role':'صفتك داخل المؤسسة','contact':'بيانات الاتصال المهنية المنشورة للعموم','contacthelp':'أدخل رقم هاتف أو بريداً مهنياً أو موقعاً تنشره المؤسسة بالفعل.','proof':'معلومات عامة يمكن من خلالها التحقق من صفتك','proofhelp':'مثلاً عنوان صفحة رسمية أو معلومة أخرى يمكن التحقق منها بشكل مستقل. لا يتم فتح الروابط تلقائياً.','claim':'طلب إدارة الصفحة','confirm':'أؤكد أنني أمثل هذه المؤسسة وأوافق على التحقق من صفتي.','pending':'طلبك قيد التحقق. لم تُمنح بعد صلاحية إدارة الصفحة.','challenge':'رمز التحقق الخاص بالمؤسسة','challengehelp':'يمكنك عرض هذا الرمز مؤقتاً في موقعك الرسمي أو حساب المؤسسة المتاح للعموم ثم إخبارنا بمكان ظهوره. ويمكن أيضاً الاتفاق على تحقق يدوي عبر بيانات الاتصال الرسمية. يتعين على فريق كيليز مراكش التحقق بشكل مستقل.','saveproof':'تحديث معلومات التحقق','withdraw':'سحب طلبي','revoke':'التنازل عن إدارة الصفحة','confirmwithdraw':'أؤكد السحب.','approved':'تم التحقق من صفتك. يمكنك اقتراح تعديلات تُراجع قبل النشر.','proposal':'اقتراح تعديل','kind':'نوع التعديل','body':'المعلومة المراد إضافتها أو تصحيحها','bodyhelp':'أدخل التفاصيل الدقيقة ومرجعاً عاماً إن أمكن. بالنسبة للصور، حدد مكان توفرها وإذنك بنشرها.','submit':'إرسال للمراجعة','history':'اقتراحاتي','empty':'لا توجد اقتراحات بعد.','previous':'الطلبات السابقة','back':'العودة إلى صفحة المؤسسة','invalid':'يرجى مراجعة البيانات المطلوبة.','rate':'محاولات كثيرة. يرجى المحاولة لاحقاً.','conflict':'يوجد طلب نشط بالفعل أو تم بلوغ الحد المسموح به.','signinerr':'تعذر تسجيل الدخول. تحقق من بيانات حسابك.','closed':'الطلبات الجديدة غير متاحة مؤقتاً.','saved':'تم حفظ طلبك.','statuses':['قيد التحقق','تم التحقق','مرفوض','مسحوب','ملغى','مقبول للنشر','منشور'],'kinds':['ساعات العمل','بيانات الاتصال','المنتجات والخدمات','القائمة والأسعار','نبذة عن المؤسسة','الصور','أخرى']},
'es': {
'title':'Gestiona tu establecimiento','lead':'¿Representas a este establecimiento? Solicita acceso para gestionar su ficha. Verificaremos tu solicitud antes de concederte el acceso.','login':'Inicia sesión para continuar','username':'Nombre de usuario','password':'Contraseña','signin':'Iniciar sesión','account':'Crear una cuenta o recuperar el acceso','afterlogin':'Tras iniciar sesión, vuelve a esta página.','privacy':'Tu solicitud, datos de contacto y pruebas son privados. No envíes documentos de identidad, archivos confidenciales ni contraseñas.','role':'Tu cargo en el establecimiento','contact':'Datos públicos de contacto profesional','contacthelp':'Indica el teléfono, correo profesional o sitio web que el establecimiento ya ha publicado.','proof':'Información pública para verificar tu función','proofhelp':'Por ejemplo, la dirección de una página oficial u otro dato que pueda verificarse de forma independiente. Los enlaces no se abren automáticamente.','claim':'Solicitar la gestión de esta ficha','confirm':'Confirmo que represento al establecimiento y acepto la verificación de mi función.','pending':'Tu solicitud está pendiente de verificación. Todavía no te permite gestionar la ficha.','challenge':'Código de verificación del establecimiento','challengehelp':'Puedes mostrar temporalmente este código en tu web oficial o cuenta del establecimiento accesible al público e indicarnos dónde aparece. También puedes acordar una comprobación manual por los contactos oficiales. Guéliz Marrakech debe verificar la representación de forma independiente.','saveproof':'Actualizar los datos de verificación','withdraw':'Retirar mi solicitud','revoke':'Renunciar a la gestión de esta ficha','confirmwithdraw':'Confirmo la retirada.','approved':'Tu función ha sido verificada. Puedes proponer cambios que se revisarán antes de publicarse.','proposal':'Proponer un cambio','kind':'Tipo de cambio','body':'Información para añadir o corregir','bodyhelp':'Indica los detalles exactos y, si es posible, una referencia pública. Para una foto, indica dónde está disponible y tu permiso de publicación.','submit':'Enviar para revisión','history':'Mis propuestas','empty':'Aún no hay propuestas.','previous':'Solicitudes anteriores','back':'Volver a la ficha','invalid':'Revisa los datos solicitados.','rate':'Demasiados intentos. Prueba más tarde.','conflict':'Ya existe una solicitud activa o se ha alcanzado el límite.','signinerr':'No se pudo iniciar sesión. Revisa los datos de tu cuenta.','closed':'Las nuevas solicitudes no están disponibles temporalmente.','saved':'Se ha guardado tu solicitud.','statuses':['Pendiente','Verificada','Rechazada','Retirada','Revocada','Aceptada para publicación','Publicada'],'kinds':['Horario','Contacto','Productos y servicios','Carta y precios','Descripción','Fotos','Otros']}
}
STYLE = """body{margin:0;color:#172321;background:#fff;font:16px/1.6 system-ui,sans-serif}main{max-width:680px;margin:auto;padding:30px 22px 64px}header{font-weight:800;font-size:23px;margin-bottom:32px;letter-spacing:-.7px}h1{font-size:clamp(28px,6vw,42px);line-height:1.13;margin:0 0 12px}h2{font-size:21px;margin:32px 0 12px}.name{font-weight:650;margin-bottom:20px}label{display:block;font-weight:650;margin-top:16px}input:not([type=hidden]):not([type=checkbox]),textarea,select{box-sizing:border-box;width:100%;margin:7px 0 12px;font:inherit;padding:12px;border:1px solid #87938f;border-radius:4px}textarea{resize:vertical;min-height:110px}input[type=checkbox]{margin-inline-end:7px}button{background:#192c28;color:white;border:0;border-radius:3px;padding:12px 25px;font:inherit;font-weight:700;cursor:pointer;margin-top:12px;min-height:44px}button:disabled{opacity:.6}a{color:inherit;text-decoration:underline;text-underline-offset:3px}.notice{font-size:.95rem;color:#475653}.error{color:#9e2920}.back{display:inline-block;margin-top:28px}.row{border-top:1px solid #e4e9e5;padding:16px 0}.row p{overflow-wrap:anywhere;white-space:pre-wrap}.code{display:inline-block;padding:8px 12px;border:1px solid #87938f;font-size:1.05rem;letter-spacing:.08em}form+form{margin-top:24px}:focus-visible{outline:2px solid #d94732;outline-offset:3px}"""
HTML = """<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{{t.title}} · Guéliz Marrakech</title><style>{{style}}</style></head>
<body><main><header>guéliz <small>Marrakech</small></header><h1>{{t.title}}</h1><p class="name">{{name}}</p><p>{{t.lead}}</p>
{% if error %}<p role="alert" class="error">{{error}}</p>{% endif %}
{% if not m %}<h2>{{t.login}}</h2>
{% if enabled and mode=='username' %}<form id="owner-login"><label>{{t.username}}<input name="username" autocomplete="username" maxlength="30" required></label><label>{{t.password}}<input type="password" name="password" autocomplete="current-password" maxlength="128" required></label><button>{{t.signin}}</button><p id="login-error" role="alert" class="error"></p></form>
<script>document.getElementById('owner-login').addEventListener('submit',async e=>{e.preventDefault();const f=e.currentTarget,b=f.querySelector('button');b.disabled=true;document.getElementById('login-error').textContent='';try{const r=await fetch('/api/auth/login',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':{{csrf|tojson}}},body:JSON.stringify(Object.fromEntries(new FormData(f)))});if(!r.ok||!(await r.json()).user)throw Error();location.reload()}catch{document.getElementById('login-error').textContent={{t.signinerr|tojson}};b.disabled=false}})</script>{% else %}<p>{{t.afterlogin}}</p>{% endif %}<p><a href="{{account_path}}">{{t.account}}</a></p>
{% elif not enabled %}<p>{{t.closed}}</p>
{% elif active %}
{% if active.status=='pending' %}<p role="status">{{t.pending}}</p><h2>{{t.challenge}}</h2><code class="code" dir="ltr">{{active.challenge}}</code><p>{{t.challengehelp}}</p>
<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="proof"><input type="hidden" name="claim_id" value="{{active.id}}"><label>{{t.proof}}<textarea name="proof" maxlength="1500">{{active.proof}}</textarea></label><button>{{t.saveproof}}</button></form>
{% elif active.status=='approved' %}<p role="status">{{t.approved}}</p><h2>{{t.proposal}}</h2><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="propose"><input type="hidden" name="claim_id" value="{{active.id}}"><label>{{t.kind}}<select name="kind" required>{% for k in kinds %}<option value="{{k}}">{{kind_labels[k]}}</option>{% endfor %}</select></label><label>{{t.body}}<textarea name="body" minlength="10" maxlength="2000" required></textarea></label><p class="notice">{{t.bodyhelp}}</p><button>{{t.submit}}</button></form>{% endif %}
<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="withdraw"><input type="hidden" name="claim_id" value="{{active.id}}"><label><input type="checkbox" name="confirm" value="yes" required>{{t.confirmwithdraw}}</label><button>{{t.revoke if active.status=='approved' else t.withdraw}}</button></form>
{% else %}<p class="notice">{{t.privacy}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="claim"><label>{{t.role}}<input name="role" minlength="2" maxlength="120" required></label><label>{{t.contact}}<input name="contact" minlength="5" maxlength="180" required></label><p class="notice">{{t.contacthelp}}</p><label>{{t.proof}}<textarea name="proof" maxlength="1500"></textarea></label><p class="notice">{{t.proofhelp}}</p><label><input type="checkbox" name="confirm" value="yes" required>{{t.confirm}}</label><button>{{t.claim}}</button></form>{% endif %}
{% if m %}<h2>{{t.history}}</h2>{% for p in proposals %}<article class="row"><strong>{{kind_labels[p.kind]}} · {{status_labels[p.status]}}</strong><p>{{p.body}}</p></article>{% else %}<p>{{t.empty}}</p>{% endfor %}{% if previous %}<h2>{{t.previous}}</h2>{% for c in previous %}<p>{{status_labels[c.status]}} · {{c.updated}}</p>{% endfor %}{% endif %}{% endif %}
<a class="back" href="{{back}}">{{t.back}}</a></main></body></html>"""
MOD_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Business verification · Guéliz Marrakech</title><style>{{style}}main{max-width:1000px}</style></head><body><main><header>guéliz <small>Marrakech</small></header><h1>Business verification</h1><p><a href="/moderation">Return to moderation</a></p><p>Never grant management access based solely on a username or submission. Independently confirm control of the published business website or account using the challenge, or verify through an independently sourced official business contact. Do not disclose private claim information to other users. Evidence links below are untrusted text, not opened automatically.</p>
<h2>Pending claims ({{pending|length}})</h2>{% for c in pending %}<article class="row"><h3>{{places.get(c.place,c.place)}} · request {{c.id}}</h3><p>Account ID: {{c.member_id}} · Role: {{c.role}}<br>Public business contact: {{c.contact}}<br>Challenge: {{c.challenge}}<br>Proof supplied: {{c.proof}}</p>{% if c.place in taken %}<p class="error">Another owner already holds verified access. Revoke that access only after checking independently.</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="claim"><input type="hidden" name="id" value="{{c.id}}"><label>Verification method (required to approve)<select name="method"><option value="">Select</option><option value="official_web_challenge">Challenge on independently confirmed official website or business account</option><option value="official_contact">Independent verification through published official business contact</option></select></label><label>Private verification record / reason (at least 15 characters to approve)<textarea name="note" maxlength="1000"></textarea></label><label><input type="checkbox" name="verified" value="yes">I independently verified this claimant’s authority using the selected method.</label><button name="status" value="approved" {% if c.place in taken %}disabled{% endif %}>Approve role</button> <button name="status" value="rejected">Reject request</button></form></article>{% else %}<p>No pending claims.</p>{% endfor %}
<h2>Verified access ({{approved|length}})</h2>{% for c in approved %}<article class="row"><strong>{{places.get(c.place,c.place)}} · account ID {{c.member_id}}</strong><p>{{c.decision_note}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="claim"><input type="hidden" name="id" value="{{c.id}}"><label>Revocation reason<input name="note" minlength="10" maxlength="1000" required></label><button name="status" value="revoked">Revoke access</button></form></article>{% else %}<p>No verified owners.</p>{% endfor %}
<h2>Owner proposals ({{proposals|length}})</h2><p>Accepting a proposal makes it ready for manual review and catalogue publication. It does not change the public profile. Mark as published only after the actual source edit is live and checked.</p>{% for p in proposals %}<article class="row"><strong>{{places.get(p.place,p.place)}} · {{p.kind}} · {{p.status}}</strong><p>{{p.body}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="proposal"><input type="hidden" name="id" value="{{p.id}}"><label>Private review note<input name="note" maxlength="1000"></label>{% if p.status=='pending' %}<button name="status" value="accepted">Accept for publication</button>{% elif p.status=='accepted' %}<label><input type="checkbox" name="published" value="yes">I checked this exact update on the live public profile.</label><button name="status" value="published">Mark published</button>{% endif %} <button name="status" value="rejected">Reject proposal</button></form></article>{% else %}<p>No outstanding owner proposals.</p>{% endfor %}</main></body></html>"""

def install(app, db, places, csrf, rate, member, is_moderator, site, enabled, mode):
    def guard():
        if request.headers.get('Origin') not in {site,'https://gueliz-community.onrender.com'}:
            abort(403)
        if not secrets.compare_digest(request.form.get('csrf',''),csrf()):
            abort(403)

    def private(html, code=200):
        return html,code,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'no-referrer'}

    def own_id():
        v=request.form.get('claim_id','')
        if not v.isdecimal() or len(v)>18:abort(400)
        return int(v)

    def lock(c):
        # Serialize this low-volume workflow so moderator decisions, withdrawals
        # and submitted proposals cannot race or outlive revoked privileges.
        c.execute('SELECT pg_advisory_xact_lock(903783)')

    @app.route('/owner/<slug>', methods=['GET','POST'])
    def owner_profile(slug):
        if slug not in places:abort(404)
        lang=request.args.get('lang','fr')
        if lang not in COPY:lang='fr'
        t=COPY[lang]
        path=route_path(slug,lang,request.args.get('return',''))
        public=request.args.get('site','')
        public=public if public in PUBLIC_HOSTS else (site if site in PUBLIC_HOSTS else PUBLIC)
        url='/owner/'+slug+'?'+urlencode({'lang':lang,'return':path,'site':public})
        legacy={'fr':'/etablissement/','en':'/en/place/','ar':'/ar/makan/','es':'/es/establecimiento/'}[lang]+slug+'/'
        m=member()
        if m and not m['verified']:m=None
        def page(error=None,code=200):
            active=None;previous=[];proposals=[]
            if m:
                with db() as c:
                    active=c.execute("SELECT id,status,challenge,proof FROM owner_claims WHERE member_id=%s AND place=%s AND status IN ('pending','approved')",(m['id'],slug)).fetchone()
                    previous=c.execute("SELECT status,updated FROM owner_claims WHERE member_id=%s AND place=%s AND status NOT IN ('pending','approved') ORDER BY updated DESC LIMIT 20",(m['id'],slug)).fetchall()
                    proposals=c.execute("SELECT p.kind,p.body,p.status FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE q.member_id=%s AND q.place=%s ORDER BY p.created DESC LIMIT 100",(m['id'],slug)).fetchall()
            return private(render_template_string(HTML,lang=lang,t=t,style=STYLE,name=places[slug],csrf=csrf(),back=public+path,account_path=legacy+'?community=account',m=m,enabled=enabled,mode=mode,active=active,previous=previous,proposals=proposals,kinds=KINDS,kind_labels=dict(zip(KINDS,t['kinds'])),status_labels=dict(zip(STATUS,t['statuses'])),error=error),code)
        if request.method=='GET':return page()
        guard()
        if not m:abort(401)
        if not enabled:return page(t['closed'],503)
        if not rate('owner-write:'+str(m['id']),20) or not rate('owner-ip:'+request.remote_addr,40) or not rate('owner-global',250):
            return page(t['rate'],429)
        action=request.form.get('action')
        if action=='claim':
            role=request.form.get('role','').strip();contact=request.form.get('contact','').strip();proof=request.form.get('proof','').strip()
            if not (2<=len(role)<=120 and 5<=len(contact)<=180 and len(proof)<=1500 and request.form.get('confirm')=='yes'):
                return page(t['invalid'],400)
            with db() as c:
                lock(c)
                if c.execute("SELECT count(*) n FROM owner_claims WHERE member_id=%s AND status='pending'",(m['id'],)).fetchone()['n']>=5:
                    return page(t['conflict'],409)
                row=c.execute("INSERT INTO owner_claims(member_id,place,lang,role,contact,proof,challenge) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",(m['id'],slug,lang,role,contact,proof,'GZ-'+secrets.token_hex(12).upper())).fetchone()
                if not row:return page(t['conflict'],409)
        elif action in ('proof','withdraw','propose'):
            ident=own_id()
            with db() as c:
                lock(c)
                row=c.execute("SELECT id,status FROM owner_claims WHERE id=%s AND member_id=%s AND place=%s AND status IN ('pending','approved') FOR UPDATE",(ident,m['id'],slug)).fetchone()
                if not row:abort(403)
                if action=='proof':
                    if row['status']!='pending':abort(403)
                    proof=request.form.get('proof','').strip()
                    if not 1<=len(proof)<=1500:return page(t['invalid'],400)
                    c.execute("UPDATE owner_claims SET proof=%s,updated=now() WHERE id=%s",(proof,ident))
                elif action=='withdraw':
                    if request.form.get('confirm')!='yes':abort(400)
                    c.execute("UPDATE owner_claims SET status='withdrawn',updated=now() WHERE id=%s",(ident,))
                    c.execute("UPDATE owner_proposals SET status='withdrawn',updated=now() WHERE claim_id=%s AND status IN ('pending','accepted')",(ident,))
                    c.execute("INSERT INTO moderation_audit(target,kind,status) VALUES(%s,'owner_claim','withdrawn')",(str(ident),))
                else:
                    if row['status']!='approved':abort(403)
                    kind=request.form.get('kind');body=request.form.get('body','').strip()
                    if kind not in KINDS or not 10<=len(body)<=2000:return page(t['invalid'],400)
                    if c.execute("SELECT count(*) n FROM owner_proposals WHERE claim_id=%s AND status IN ('pending','accepted')",(ident,)).fetchone()['n']>=10:return page(t['conflict'],409)
                    c.execute("INSERT INTO owner_proposals(claim_id,kind,body) VALUES(%s,%s,%s)",(ident,kind,body))
        else:abort(400)
        return redirect(url,303)

    @app.route('/moderation/owners',methods=['GET','POST'])
    def owner_moderation():
        if not is_moderator():abort(403)
        if request.method=='GET':
            with db() as c:
                pending=c.execute("SELECT id,place,member_id,role,contact,proof,challenge FROM owner_claims WHERE status='pending' ORDER BY created LIMIT 200").fetchall()
                approved=c.execute("SELECT id,place,member_id,decision_note FROM owner_claims WHERE status='approved' ORDER BY updated DESC LIMIT 500").fetchall()
                taken={r['place'] for r in c.execute("SELECT place FROM owner_claims WHERE status='approved'").fetchall()}
                proposals=c.execute("SELECT p.id,p.kind,p.body,p.status,q.place FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE p.status IN ('pending','accepted') AND q.status='approved' ORDER BY p.created LIMIT 200").fetchall()
            return private(render_template_string(MOD_HTML,style=STYLE,csrf=csrf(),places=places,pending=pending,approved=approved,taken=taken,proposals=proposals))
        guard()
        if not rate('owner-mod:'+request.remote_addr,120):abort(429)
        ident=request.form.get('id','');kind=request.form.get('kind');status=request.form.get('status');note=request.form.get('note','').strip()
        if not ident.isdecimal() or len(ident)>18 or len(note)>1000:abort(400)
        with db() as c:
            lock(c)
            if kind=='claim':
                row=c.execute("SELECT id,place,status FROM owner_claims WHERE id=%s FOR UPDATE",(int(ident),)).fetchone()
                if not row:abort(404)
                if status=='approved':
                    method=request.form.get('method')
                    if row['status']!='pending' or method not in ('official_web_challenge','official_contact') or request.form.get('verified')!='yes' or len(note)<15:abort(400)
                    if row['place'] not in places:abort(409)
                    if c.execute("SELECT id FROM owner_claims WHERE place=%s AND status='approved'",(row['place'],)).fetchone():abort(409)
                    note=method+': '+note
                elif status=='rejected':
                    if row['status']!='pending':abort(409)
                elif status=='revoked':
                    if row['status']!='approved' or len(note)<10:abort(400)
                    c.execute("UPDATE owner_proposals SET status='withdrawn',updated=now() WHERE claim_id=%s AND status IN ('pending','accepted')",(int(ident),))
                else:abort(400)
                c.execute("UPDATE owner_claims SET status=%s,decision_note=%s,updated=now() WHERE id=%s",(status,note,int(ident)))
            elif kind=='proposal':
                row=c.execute("SELECT p.id,p.status,q.status claim_status FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE p.id=%s FOR UPDATE OF p,q",(int(ident),)).fetchone()
                if not row:abort(404)
                if row['claim_status']!='approved':abort(409)
                if status=='accepted' and row['status']=='pending':pass
                elif status=='rejected' and row['status'] in ('pending','accepted'):pass
                elif status=='published' and row['status']=='accepted' and request.form.get('published')=='yes':pass
                else:abort(409)
                c.execute("UPDATE owner_proposals SET status=%s,decision_note=%s,updated=now() WHERE id=%s",(status,note,int(ident)))
            else:abort(400)
            c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(ident,'owner_'+kind,status))
        return redirect('/moderation/owners',303)
