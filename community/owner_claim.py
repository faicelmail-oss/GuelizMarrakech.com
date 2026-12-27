"""Private owner verification + moderated proposal queue.
No automated outreach, fetched proof, or mutation of the public catalogue.
"""
import secrets,re,ipaddress,time
from private_business_demo import SLUG as DEMO_SLUG, EXPIRES as DEMO_EXPIRES
from urllib.parse import urlencode,urlsplit
from flask import abort, request, redirect, render_template_string, session
from correction import route_path
from owner_notifications import PREF, OPTIONS, LANGS, enqueue

PUBLIC = 'https://guelizmarrakech.com'
PUBLIC_HOSTS={PUBLIC,'https://www.guelizmarrakech.com','https://gueliz-marrakech.onrender.com'}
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
CREATE TABLE IF NOT EXISTS owner_claim_details (
 claim_id bigint PRIMARY KEY REFERENCES owner_claims ON DELETE CASCADE,
 first_name text NOT NULL CHECK(char_length(first_name) BETWEEN 1 AND 80),
 last_name text NOT NULL CHECK(char_length(last_name) BETWEEN 1 AND 80),
 role_code text NOT NULL CHECK(role_code IN ('owner','co_owner','director','manager','authorized_representative','other')),
 role_detail text NOT NULL DEFAULT '' CHECK(char_length(role_detail)<=120),
 email text NOT NULL CHECK(char_length(email) BETWEEN 6 AND 254),
 phone text NOT NULL CHECK(char_length(phone) BETWEEN 7 AND 40),
 website text NOT NULL DEFAULT '' CHECK(char_length(website)<=500),
 business_page text NOT NULL DEFAULT '' CHECK(char_length(business_page)<=500)
);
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
'title':'إدارة صفحة مؤسستك','lead':'هل تمثل هذه المؤسسة؟ اطلب إدارة صفحتها. سنتحقق من طلبك قبل منحك صلاحية الوصول.','login':'سجّل الدخول للمتابعة','username':'اسم المستخدم','password':'كلمة المرور','signin':'تسجيل الدخول','account':'إنشاء حساب أو استعادة الوصول','afterlogin':'بعد تسجيل الدخول، عد إلى هذه الصفحة.','privacy':'يظل طلبك وبيانات الاتصال وأدلة التحقق خاصة. لا ترسل وثائق الهوية أو ملفات سرية أو كلمات مرور.','role':'صفتك داخل المؤسسة','contact':'بيانات الاتصال المهنية المنشورة للعموم','contacthelp':'أدخل رقم هاتف أو بريداً مهنياً أو موقعاً تنشره المؤسسة بالفعل.','proof':'معلومات عامة يمكن من خلالها التحقق من صفتك','proofhelp':'مثلاً عنوان صفحة رسمية أو معلومة أخرى يمكن التحقق منها بشكل مستقل. لا يتم فتح الروابط تلقائياً.','claim':'طلب إدارة الصفحة','confirm':'أؤكد أنني أمثل هذه المؤسسة وأوافق على التحقق من صفتي.','pending':'طلبك قيد التحقق. لم تُمنح بعد صلاحية إدارة الصفحة.','challenge':'رمز التحقق الخاص بالمؤسسة','challengehelp':'يمكنك عرض هذا الرمز مؤقتاً في موقعك الرسمي أو حساب المؤسسة المتاح للعموم ثم إخبارنا بمكان ظهوره. ويمكن أيضاً الاتفاق على تحقق يدوي عبر بيانات الاتصال الرسمية. يتعين على فريق جليز مراكش التحقق بشكل مستقل.','saveproof':'تحديث معلومات التحقق','withdraw':'سحب طلبي','revoke':'التنازل عن إدارة الصفحة','confirmwithdraw':'أؤكد السحب.','approved':'تم التحقق من صفتك. يمكنك اقتراح تعديلات تُراجع قبل النشر.','proposal':'اقتراح تعديل','kind':'نوع التعديل','body':'المعلومة المراد إضافتها أو تصحيحها','bodyhelp':'أدخل التفاصيل الدقيقة ومرجعاً عاماً إن أمكن. بالنسبة للصور، حدد مكان توفرها وإذنك بنشرها.','submit':'إرسال للمراجعة','history':'اقتراحاتي','empty':'لا توجد اقتراحات بعد.','previous':'الطلبات السابقة','back':'العودة إلى صفحة المؤسسة','invalid':'يرجى مراجعة البيانات المطلوبة.','rate':'محاولات كثيرة. يرجى المحاولة لاحقاً.','conflict':'يوجد طلب نشط بالفعل أو تم بلوغ الحد المسموح به.','signinerr':'تعذر تسجيل الدخول. تحقق من بيانات حسابك.','closed':'الطلبات الجديدة غير متاحة مؤقتاً.','saved':'تم حفظ طلبك.','statuses':['قيد التحقق','تم التحقق','مرفوض','مسحوب','ملغى','مقبول للنشر','منشور'],'kinds':['ساعات العمل','بيانات الاتصال','المنتجات والخدمات','القائمة والأسعار','نبذة عن المؤسسة','الصور','أخرى']},
'es': {
'title':'Gestiona tu establecimiento','lead':'¿Representas a este establecimiento? Solicita acceso para gestionar su ficha. Verificaremos tu solicitud antes de concederte el acceso.','login':'Inicia sesión para continuar','username':'Nombre de usuario','password':'Contraseña','signin':'Iniciar sesión','account':'Crear una cuenta o recuperar el acceso','afterlogin':'Tras iniciar sesión, vuelve a esta página.','privacy':'Tu solicitud, datos de contacto y pruebas son privados. No envíes documentos de identidad, archivos confidenciales ni contraseñas.','role':'Tu cargo en el establecimiento','contact':'Datos públicos de contacto profesional','contacthelp':'Indica el teléfono, correo profesional o sitio web que el establecimiento ya ha publicado.','proof':'Información pública para verificar tu función','proofhelp':'Por ejemplo, la dirección de una página oficial u otro dato que pueda verificarse de forma independiente. Los enlaces no se abren automáticamente.','claim':'Solicitar la gestión de esta ficha','confirm':'Confirmo que represento al establecimiento y acepto la verificación de mi función.','pending':'Tu solicitud está pendiente de verificación. Todavía no te permite gestionar la ficha.','challenge':'Código de verificación del establecimiento','challengehelp':'Puedes mostrar temporalmente este código en tu web oficial o cuenta del establecimiento accesible al público e indicarnos dónde aparece. También puedes acordar una comprobación manual por los contactos oficiales. Guéliz Marrakech debe verificar la representación de forma independiente.','saveproof':'Actualizar los datos de verificación','withdraw':'Retirar mi solicitud','revoke':'Renunciar a la gestión de esta ficha','confirmwithdraw':'Confirmo la retirada.','approved':'Tu función ha sido verificada. Puedes proponer cambios que se revisarán antes de publicarse.','proposal':'Proponer un cambio','kind':'Tipo de cambio','body':'Información para añadir o corregir','bodyhelp':'Indica los detalles exactos y, si es posible, una referencia pública. Para una foto, indica dónde está disponible y tu permiso de publicación.','submit':'Enviar para revisión','history':'Mis propuestas','empty':'Aún no hay propuestas.','previous':'Solicitudes anteriores','back':'Volver a la ficha','invalid':'Revisa los datos solicitados.','rate':'Demasiados intentos. Prueba más tarde.','conflict':'Ya existe una solicitud activa o se ha alcanzado el límite.','signinerr':'No se pudo iniciar sesión. Revisa los datos de tu cuenta.','closed':'Las nuevas solicitudes no están disponibles temporalmente.','saved':'Se ha guardado tu solicitud.','statuses':['Pendiente','Verificada','Rechazada','Retirada','Revocada','Aceptada para publicación','Publicada'],'kinds':['Horario','Contacto','Productos y servicios','Carta y precios','Descripción','Fotos','Otros']}
}
STYLE = """.owner-workspace-link{display:inline-flex;min-height:44px;align-items:center;padding:11px 20px;background:#17201f;color:#fff;text-decoration:none!important;font-weight:700;border-radius:4px}body{margin:0;color:#172321;background:#fff;font:16px/1.6 system-ui,sans-serif}main{max-width:680px;margin:auto;padding:30px 22px 64px}header{font-weight:800;font-size:23px;margin-bottom:32px;letter-spacing:-.7px}h1{font-size:clamp(28px,6vw,42px);line-height:1.13;margin:0 0 12px}h2{font-size:21px;margin:32px 0 12px}.name{font-weight:650;margin-bottom:20px}label{display:block;font-weight:650;margin-top:16px}input:not([type=hidden]):not([type=checkbox]),textarea,select{box-sizing:border-box;width:100%;margin:7px 0 12px;font:inherit;padding:12px;border:1px solid #87938f;border-radius:4px}textarea{resize:vertical;min-height:110px}input[type=checkbox]{margin-inline-end:7px}button{background:#192c28;color:white;border:0;border-radius:3px;padding:12px 25px;font:inherit;font-weight:700;cursor:pointer;margin-top:12px;min-height:44px}button:disabled{opacity:.6}a{color:inherit;text-decoration:underline;text-underline-offset:3px}.notice{font-size:.95rem;color:#475653}.error{color:#9e2920}.back{display:inline-block;margin-top:28px}.row{border-top:1px solid #e4e9e5;padding:16px 0}.row p{overflow-wrap:anywhere;white-space:pre-wrap}.code{display:inline-block;padding:8px 12px;border:1px solid #87938f;font-size:1.05rem;letter-spacing:.08em}form+form{margin-top:24px}:focus-visible{outline:2px solid #d94732;outline-offset:3px}"""
# Structured contact information is stored separately so existing claims,
# approval statuses, audit records and references remain unchanged.
ROLE_CODES=('owner','co_owner','director','manager','authorized_representative','other')
ROLE_NAMES={'owner':'Owner / founder','co_owner':'Co-owner','director':'Director / legal representative','manager':'Manager','authorized_representative':'Authorized staff representative','other':'Other authorized representative'}
FORM_COPY={
'fr':dict(title='Demander la gestion de cette fiche',lead='Votre demande concerne cet établissement. Notre équipe vérifie votre rôle avant de vous donner accès à son espace professionnel.',identity='Vos coordonnées professionnelles',verification='Vérification de l’établissement',required='* Champs obligatoires',first='Prénom',last='Nom',role='Fonction dans l’établissement',choose='Sélectionnez votre fonction',roles=['Propriétaire / fondateur','Copropriétaire','Directeur / représentant légal','Responsable / gérant','Membre du personnel autorisé','Autre représentant autorisé'],role_detail='Précisions sur votre fonction (obligatoires si « Autre »)',email='Adresse e-mail professionnelle',phone='Téléphone professionnel',contact_note='Ces coordonnées servent à votre demande de vérification. Elles ne seront pas ajoutées à la fiche publique.',website='Site internet officiel (facultatif)',business_page='Page officielle ou fiche publique (facultatif)',links_help='Indiquez les liens publics exacts de votre établissement. Si vous n’avez pas de site, vous pouvez indiquer son compte professionnel ou une fiche publique fiable.',evidence='Informations complémentaires (facultatif)',evidence_help='Expliquez comment nous pouvons vérifier votre autorisation à partir de coordonnées ou d’informations professionnelles publiques. Aucun lien n’est ouvert automatiquement.',privacy='Votre demande et les coordonnées fournies restent privées. N’envoyez aucun mot de passe, document d’identité ou fichier confidentiel. Le compte utilisateur et l’envoi de ce formulaire ne constituent pas une preuve de votre rôle.',confirm='Je confirme être autorisé à représenter cet établissement et accepte la vérification manuelle de ma demande.',submit='Envoyer ma demande',review='Examen de votre demande',pending='Demande en cours de vérification',approved='Accès professionnel vérifié',account='Mon compte',details='Coordonnées soumises',legacy='Demande existante',legacy_note='Cette demande a été déposée avec l’ancien formulaire. Ses informations sont conservées et pourront être vérifiées.',empty_note='Aucune proposition',invalid='Vérifiez les champs obligatoires, les coordonnées et les liens publics.',phone_hint='Par exemple : +212 6 12 34 56 78',error_title='Veuillez vérifier votre demande.',back='Retour à la fiche'),
'en':dict(title='Request to manage this listing',lead='You are requesting access to this establishment. Our team verifies your role before granting access to its business workspace.',identity='Your professional details',verification='Business verification',required='* Required fields',first='First name',last='Last name',role='Your role at the establishment',choose='Select your professional role',roles=['Owner / founder','Co-owner','Director / legal representative','Manager','Authorized staff representative','Other authorized representative'],role_detail='Role details (required if “Other”)',email='Work email address',phone='Work phone number',contact_note='These details are used for your verification request. They will not be added to the public listing.',website='Official website (optional)',business_page='Official business page or public listing (optional)',links_help='Provide the exact public links for your establishment. If it has no website, you can provide its professional social account or a reliable public listing.',evidence='Additional information (optional)',evidence_help='Explain how your authority can be independently verified using public business contact details or official information. Links are not visited automatically.',privacy='Your request and submitted contact details remain private. Do not send passwords, identity documents or confidential files. A user account or form submission does not prove your authority.',confirm='I confirm that I am authorized to represent this establishment and agree to manual review of this request.',submit='Submit my request',review='Review of your request',pending='Request awaiting verification',approved='Verified business access',account='My account',details='Submitted professional details',legacy='Existing request',legacy_note='This request was submitted using the previous form. Its information remains available and can be verified.',empty_note='No proposals yet',invalid='Check all required fields, contact details and public links.',phone_hint='For example: +212 6 12 34 56 78',error_title='Please check your request.',back='Back to listing'),
'ar':dict(title='طلب إدارة صفحة المؤسسة',lead='تطلب صلاحية إدارة صفحة هذه المؤسسة. يتحقق فريقنا من صفتك قبل منحك إمكانية الوصول إلى فضاء المهنيين.',identity='بياناتك المهنية',verification='التحقق من المؤسسة',required='* حقول إلزامية',first='الاسم الشخصي',last='الاسم العائلي',role='صفتك داخل المؤسسة',choose='اختر صفتك المهنية',roles=['المالك أو المؤسس','شريك في الملكية','مدير أو ممثل قانوني','مسؤول أو مسير','موظف مخول بتمثيل المؤسسة','ممثل مخول آخر'],role_detail='تفاصيل الصفة المهنية (إلزامي إذا اخترت «أخرى»)',email='البريد الإلكتروني المهني',phone='رقم الهاتف المهني',contact_note='تستخدم هذه البيانات في طلب التحقق ولن تُضاف إلى صفحة المؤسسة العامة.',website='الموقع الإلكتروني الرسمي (اختياري)',business_page='الصفحة الرسمية أو دليل عام للمؤسسة (اختياري)',links_help='أدخل الروابط العامة الدقيقة لمؤسستك. إذا لم يكن لها موقع إلكتروني، يمكنك تقديم رابط حسابها المهني أو دليل عام موثوق.',evidence='معلومات إضافية (اختياري)',evidence_help='وضح كيف يمكن التحقق بشكل مستقل من صلاحية تمثيلك عبر بيانات الاتصال المهنية المنشورة أو المعلومات الرسمية. لا يتم فتح الروابط تلقائياً.',privacy='يظل طلبك وبيانات الاتصال المقدمة خاصة. لا ترسل كلمات مرور أو وثائق هوية أو ملفات سرية. لا يثبت حساب المستخدم أو إرسال هذا الطلب صفتك داخل المؤسسة.',confirm='أؤكد أنني مخول بتمثيل المؤسسة وأوافق على مراجعة طلبي يدوياً.',submit='إرسال طلبي',review='مراجعة الطلب',pending='الطلب قيد التحقق',approved='تم التحقق من صلاحية الإدارة',account='حسابي',details='البيانات المهنية المقدمة',legacy='الطلب السابق',legacy_note='تم تقديم هذا الطلب عبر النموذج السابق. تظل معلوماته محفوظة ومتاحة للتحقق.',empty_note='لا توجد اقتراحات بعد',invalid='راجع الحقول الإلزامية وبيانات الاتصال والروابط العامة.',phone_hint='مثال: ‎+212 6 12 34 56 78',error_title='يرجى مراجعة طلبك.',back='العودة إلى صفحة المؤسسة'),
'es':dict(title='Solicitar la gestión de esta ficha',lead='Solicitas acceso a este establecimiento. Nuestro equipo verifica tu función antes de darte acceso a su espacio profesional.',identity='Tus datos profesionales',verification='Verificación del establecimiento',required='* Campos obligatorios',first='Nombre',last='Apellidos',role='Tu cargo en el establecimiento',choose='Selecciona tu cargo profesional',roles=['Propietario o fundador','Copropietario','Director o representante legal','Responsable o gerente','Empleado autorizado','Otro representante autorizado'],role_detail='Detalles de tu cargo (obligatorio si eliges «Otro»)',email='Correo electrónico profesional',phone='Teléfono profesional',contact_note='Estos datos se utilizan para la verificación. No se añadirán a la ficha pública.',website='Web oficial (opcional)',business_page='Página oficial o ficha pública (opcional)',links_help='Indica los enlaces públicos exactos del establecimiento. Si no tiene web, puedes indicar su perfil profesional o una ficha pública fiable.',evidence='Información adicional (opcional)',evidence_help='Explica cómo podemos verificar de forma independiente tu autorización mediante contactos profesionales públicos o información oficial. No se abren los enlaces automáticamente.',privacy='Tu solicitud y los datos de contacto facilitados son privados. No envíes contraseñas, documentos de identidad ni archivos confidenciales. Tener una cuenta o enviar este formulario no demuestra tu autorización.',confirm='Confirmo que estoy autorizado para representar este establecimiento y acepto la revisión manual de mi solicitud.',submit='Enviar mi solicitud',review='Revisión de tu solicitud',pending='Solicitud pendiente de verificación',approved='Acceso profesional verificado',account='Mi cuenta',details='Datos profesionales facilitados',legacy='Solicitud existente',legacy_note='Esta solicitud se presentó con el formulario anterior. Sus datos se conservan para la verificación.',empty_note='Aún no hay propuestas',invalid='Revisa los campos obligatorios, los datos de contacto y los enlaces públicos.',phone_hint='Por ejemplo: +212 6 12 34 56 78',error_title='Revisa tu solicitud.',back='Volver a la ficha')
}
ACCOUNT={'fr':'/compte/','en':'/en/account/','ar':'/ar/hisabi/','es':'/es/cuenta/'}
HOME={'fr':'/','en':'/en/','ar':'/ar/','es':'/es/'}
FORM_FIELDS=('first_name','last_name','role','role_detail','email','phone','website','business_page','proof')
class InvalidClaim(ValueError):pass

def claim_text(value,minimum,maximum,multiline=False):
    if not isinstance(value,str):raise InvalidClaim
    value=value.strip()
    if not minimum<=len(value)<=maximum or any((ord(ch)<32 and not(multiline and ch in '\n\t')) or ord(ch)==127 for ch in value) or '<' in value or '>' in value:raise InvalidClaim
    return value

def claim_link(value):
    value=claim_text(value,0,500)
    if not value:return ''
    try:
        p=urlsplit(value);host=p.hostname
        if p.scheme not in ('https','http') or not host or p.username or p.password or '\\' in value or any(ch.isspace() for ch in value) or p.port not in (443,80,None):raise InvalidClaim
        host=host.rstrip('.').lower().encode('idna').decode('ascii')
        if '.' not in host or host.endswith(('.local','.localhost','.internal','.test','.invalid','.onion')) or not re.fullmatch(r'[a-z0-9.-]+',host) or '..' in host:raise InvalidClaim
        try:ipaddress.ip_address(host)
        except ValueError:pass
        else:raise InvalidClaim
        if re.fullmatch(r'[0-9.]+',host):raise InvalidClaim
    except (ValueError,UnicodeError):raise InvalidClaim
    return value

def parse_claim(form):
    first=claim_text(form.get('first_name',''),1,80);last=claim_text(form.get('last_name',''),1,80)
    if not any(ch.isalpha() for ch in first) or not any(ch.isalpha() for ch in last):raise InvalidClaim
    role=form.get('role','')
    if role not in ROLE_CODES:raise InvalidClaim
    detail=claim_text(form.get('role_detail',''),2 if role=='other' else 0,120)
    email=claim_text(form.get('email',''),6,254)
    if not re.fullmatch(r'[^\s@<>(),;:]+@[^\s@<>(),;:]+\.[^\s@<>(),;:]+',email):raise InvalidClaim
    phone=claim_text(form.get('phone',''),7,40)
    if not re.fullmatch(r'[+0-9(). -]+',phone) or not 7<=len(re.sub(r'[^0-9]','',phone))<=16:raise InvalidClaim
    proof=claim_text(form.get('proof',''),0,1500,True)
    website=claim_link(form.get('website',''))
    business_page=claim_link(form.get('business_page',''))
    if form.get('confirm')!='yes':raise InvalidClaim
    return {'first_name':first,'last_name':last,'role_code':role,'role_detail':detail,'email':email,'phone':phone,'website':website,'business_page':business_page,'proof':proof}

CLAIM_STYLE="""
@font-face{font-family:ClaimCairo;src:url('/assets/cairo-display.ttf') format('truetype');font-display:swap}
:root{--ink:#17201f;--red:#f7482c;--line:#deded3}
body{margin:0;background:#fff;color:var(--ink);font:16px/1.6 Manrope,Arial,sans-serif}
html[lang=ar] body,html[lang=ar] h1,html[lang=ar] h2,html[lang=ar] h3{font-family:ClaimCairo,Arial,sans-serif;letter-spacing:0}
.claim-shell{max-width:1280px;margin:auto;padding:0 clamp(20px,4vw,48px)}
.claim-mast{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-top:22px;padding-bottom:22px}
.claim-brand{display:flex;align-items:center;gap:9px;color:var(--ink);text-decoration:none}.claim-brand img{width:37px;height:37px;object-fit:contain}
.claim-brand strong{font-family:'Space Grotesk',Arial,sans-serif;font-size:31px;letter-spacing:-.09em;line-height:.95}.claim-brand small{display:block;font:800 9px/1.1 Arial,sans-serif;text-transform:uppercase;letter-spacing:.23em;margin-top:6px}
.claim-account{font-size:.92rem;font-weight:750}.claim-account:hover,.claim-back:hover{color:var(--red)}
.claim-main{max-width:800px;margin:auto;padding:34px clamp(20px,4vw,48px) 65px}
.claim-back{display:inline-block;font-size:.88rem;text-decoration:underline;text-underline-offset:3px;font-weight:700;margin-bottom:24px}
.claim-main h1{font-size:clamp(2rem,4vw,3.55rem);line-height:1.04;letter-spacing:-.055em;font-weight:750;margin:0 0 15px;overflow-wrap:anywhere}
.claim-name{font-size:1.16rem;font-weight:800;margin-bottom:10px}
.claim-lead{font-size:1rem;color:#59635b;margin-bottom:25px;line-height:1.55}
.claim-intro{border-bottom:1px solid var(--line);padding-bottom:8px;margin-bottom:23px}
.claim-main h2{font-size:1.36rem;letter-spacing:-.025em;line-height:1.25;margin:0 0 10px}
.claim-section{padding:21px 0;border-bottom:1px solid var(--line)}
.claim-section:last-child{border-bottom:0}
.claim-section legend{font-family:'Space Grotesk',Arial,sans-serif;color:var(--ink);font-weight:750;font-size:1.36rem;margin-bottom:3px}
html[lang=ar] .claim-section legend{font-family:ClaimCairo,Arial,sans-serif}
fieldset.claim-section{border:0;border-bottom:1px solid var(--line);margin:0;padding:20px 0;min-width:0}
.claim-note{color:#59635b;font-size:.9rem;line-height:1.55;margin:5px 0 10px}
.claim-required{font-size:.82rem;color:#59635b;margin:0 0 3px}
.claim-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px;row-gap:16px}
.claim-field{display:block;min-width:0;line-height:1.45;font-weight:700;font-size:.9rem;margin:0}
.claim-field.span{grid-column:1/-1}
.claim-field input,.claim-field select,.claim-field textarea{display:block;width:100%;margin-top:7px;min-height:44px;background:white;color:var(--ink);border:1px solid #aeb8b3;border-radius:4px;padding:10px 12px;font:inherit;font-weight:500;box-sizing:border-box}
.claim-field select{cursor:pointer;min-width:0}.claim-field textarea{resize:vertical;min-height:112px}
.claim-field input[dir=ltr]{text-align:left}
.claim-consent{display:flex;align-items:flex-start;gap:10px;font-weight:700;font-size:.92rem;line-height:1.5;margin:16px 0}
.claim-consent input{margin-top:4px;width:18px;height:18px;flex:none;accent-color:var(--ink)}
.claim-primary,.claim-secondary{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:11px 22px;font:inherit;font-weight:750;border:1px solid var(--ink);border-radius:4px;cursor:pointer;text-decoration:none!important}
.claim-primary{color:#fff;background:var(--ink)}.claim-primary:hover{background:#34413e}.claim-secondary{background:#fff;color:var(--ink)}.claim-secondary:hover{background:#f2f4f3}
.claim-status{font-weight:750;font-size:.88rem;display:inline-block;background:#fff4d0;border:1px solid #e6d494;padding:6px 11px;margin:0 0 8px;border-radius:3px}
.claim-status.approved{background:#e8f4e3;border-color:#bad1b4}
.claim-code{display:inline-block;padding:8px 13px;border:1px solid #aeb8b3;letter-spacing:.08em;font-size:1.02rem;max-width:100%;overflow-wrap:anywhere;margin:8px 0}
.claim-data{margin:10px 0 0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 15px}.claim-data div{border-top:1px solid var(--line);padding:10px 0;min-width:0}.claim-data dt{font-size:.79rem;font-weight:750;color:#59635b}.claim-data dd{margin:4px 0 0;overflow-wrap:anywhere;font-size:.94rem}
.claim-error{color:#a12720;border-inline-start:3px solid #a12720;padding:8px 12px;margin:12px 0;font-weight:700;font-size:.92rem}
.claim-history article{border-top:1px solid var(--line);padding:12px 0}.claim-history article p{font-size:.9rem;white-space:pre-wrap;overflow-wrap:anywhere}
:focus-visible{outline:2px solid var(--red);outline-offset:3px}
@media(max-width:600px){.claim-mast{padding-top:16px;padding-bottom:16px}.claim-brand strong{font-size:28px}.claim-brand img{width:31px;height:31px}.claim-main{padding-top:22px}.claim-back{margin-bottom:20px}.claim-grid,.claim-data{grid-template-columns:1fr;row-gap:14px}.claim-section{padding:18px 0}.claim-primary{width:100%}.claim-secondary{width:100%}}

/* A restrained, accessible receipt using the existing Guéliz typography. */
.claim-receipt{color:var(--ink);background:#fff;border:1px solid #e1e4e0;border-radius:12px;padding:0;width:min(560px,calc(100vw - 32px));max-height:calc(100dvh - 32px);overflow:auto;box-shadow:0 20px 70px #172a2430;box-sizing:border-box}
.claim-receipt::backdrop{background:rgba(22,33,30,.58);backdrop-filter:blur(3px)}
.claim-receipt-inner{padding:30px 34px 28px;border-top:4px solid #253c37}
.claim-receipt-label{font-size:.77rem;letter-spacing:.035em;font-weight:720;color:#52605b;margin:0 0 15px}
.claim-receipt-mark{display:grid;place-items:center;width:44px;height:44px;border:1.5px solid #34413e;border-radius:50%;margin-bottom:14px;color:#253c37}
.claim-receipt-mark svg{width:24px;height:24px}
.claim-receipt h2{font-size:clamp(1.5rem,4vw,1.9rem);line-height:1.2;letter-spacing:-.025em;margin:0 0 10px}
.claim-receipt-lead{font-size:.96rem;line-height:1.6;margin:0 0 18px;color:#4e5854}
.claim-receipt-summary{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;padding:14px 0;border-block:1px solid #e0e3de;margin:0 0 19px}
.claim-receipt-summary strong{display:block;font-size:.98rem;line-height:1.3}
.claim-receipt-summary small{display:block;font-size:.75rem;color:#59635b;margin-top:5px}
.claim-receipt-pill{font-weight:700;font-size:.75rem;color:#72531b;background:#fbf4e4;border:1px solid #ebd8b1;padding:5px 8px;border-radius:4px;text-align:center;flex:none}
.claim-receipt h3{font-size:1rem;margin:0 0 12px}
.claim-receipt-steps{counter-reset:step;list-style:none;margin:0;padding:0}
.claim-receipt-steps li{counter-increment:step;display:grid;grid-template-columns:24px 1fr;gap:11px;margin:0 0 14px;align-items:start}
.claim-receipt-steps li:before{content:counter(step);width:24px;height:24px;border:1px solid #cbd1cb;border-radius:50%;display:grid;place-items:center;font-size:.76rem;font-weight:700}
.claim-receipt-steps li strong{font-size:.91rem;display:block;margin:1px 0 3px}
.claim-receipt-steps li p{font-size:.86rem;color:#59635b;margin:0;line-height:1.5}
.claim-receipt-track{font-size:.84rem;line-height:1.55;border-top:1px solid #e0e3de;padding-top:13px;margin:6px 0 16px;color:#59635b}
.claim-receipt .claim-primary{width:100%;box-sizing:border-box}
.claim-receipt-view{border:0;background:none;color:var(--ink);padding:0;font:inherit;font-weight:700;text-decoration:underline;text-underline-offset:3px;cursor:pointer;margin:8px 0}
.claim-optional-proof summary{cursor:pointer;font-weight:700;font-size:.95rem;padding:10px 0}
@media(max-width:600px){.claim-receipt-inner{padding:19px 20px 20px}.claim-receipt-summary{flex-wrap:wrap}.claim-receipt{max-height:calc(100dvh - 24px);width:calc(100vw - 24px)}}


.faq-main{max-width:880px;margin:auto;padding:40px clamp(20px,4vw,48px) 65px}
.faq-main h1{font-size:clamp(2rem,4vw,3rem);line-height:1.15;letter-spacing:-.04em;margin:0 0 15px}
.faq-intro{font-size:1.03rem;color:#59635b;max-width:650px;margin:0 0 32px}
.faq-section{margin:28px 0}
.faq-section h2{font-size:1.25rem;margin:0 0 12px;color:#17201f}
.faq-section details{border-bottom:1px solid #dfe1dc;padding:0}
.faq-section details:first-of-type{border-top:1px solid #dfe1dc}
.faq-section summary{cursor:pointer;list-style:none;padding:17px 30px 17px 0;position:relative;font-size:1rem;font-weight:720;line-height:1.45}
html[dir=rtl] .faq-section summary{padding:17px 0 17px 30px}
.faq-section summary::-webkit-details-marker{display:none}
.faq-section summary::after{content:'+';position:absolute;inset-inline-end:7px;top:15px;font-size:1.3rem;font-weight:500}
.faq-section details[open] summary::after{content:'−'}
.faq-section details p{padding:0 0 17px;margin:0;color:#46514e;white-space:normal;line-height:1.7}
.faq-langs{display:flex;gap:12px;flex-wrap:wrap;font-size:.86rem}
.faq-langs a{color:#17201f;text-decoration:underline;text-underline-offset:3px}
.faq-langs a[aria-current=page]{font-weight:750;text-decoration:none}
.faq-actions{display:flex;gap:14px;align-items:center;flex-wrap:wrap;border-top:1px solid #dfe1dc;padding-top:24px;margin-top:35px}
.faq-actions a:not(.claim-primary){color:#17201f;text-decoration:underline;text-underline-offset:3px}
.claim-faq-link{font-size:.92rem;font-weight:650;text-decoration:underline;text-underline-offset:3px;margin:12px 0 0;display:inline-block}
.claim-info-required{border-inline-start:3px solid #ae761a;background:#fff8e9;padding:14px 18px;margin:12px 0;white-space:pre-wrap;overflow-wrap:anywhere}

"""
FAQ_COPY={
  "fr": {
    "title": "Aide aux professionnels",
    "intro": "Tout savoir sur la demande de gestion d’une fiche, la vérification de votre rôle et les possibilités de votre espace professionnel.",
    "link": "Questions fréquentes sur la gestion d’une fiche",
    "browse": "Accéder à mon espace professionnel",
    "privacy": "Politique de confidentialité",
    "support": "Besoin d’aide ? Écrivez-nous",
    "sections": [
      [
        "Demander la gestion d’une fiche",
        [
          [
            "Comment demander la gestion de mon établissement ?",
            "Ouvrez la fiche de votre établissement et sélectionnez l’option permettant de demander sa gestion. Connectez-vous ou créez un compte, puis indiquez votre nom, votre fonction et vos coordonnées professionnelles. Envoyez votre demande et suivez son état dans votre espace professionnel."
          ],
          [
            "Qui peut demander la gestion d’une fiche ?",
            "Les propriétaires, copropriétaires, représentants légaux, gérants et personnes expressément autorisées par l’établissement. Un client, un ancien employé ou un prestataire non mandaté ne peut pas obtenir cet accès."
          ],
          [
            "La demande est-elle gratuite ?",
            "Oui. La demande, la vérification et les fonctionnalités de gestion actuellement disponibles sont gratuites. Aucun paiement ne peut garantir une approbation."
          ],
          [
            "Puis-je gérer plusieurs établissements ?",
            "Oui, si vous êtes habilité à représenter chacun d’eux. Une demande distincte est nécessaire pour chaque fiche. Une seule personne dispose de l’accès de gestion vérifié par établissement à la fois."
          ]
        ]
      ],
      [
        "Vérification et sécurité",
        [
          [
            "Comment vérifiez-vous mon droit de représenter l’établissement ?",
            "Nous vérifions votre lien avec l’établissement en utilisant un canal professionnel identifié de manière indépendante : téléphone, e-mail, site officiel ou compte professionnel public. Il ne suffit pas de connaître son adresse ou d’avoir un compte utilisateur vérifié. Notre équipe doit obtenir une confirmation de votre rôle par une source fiable."
          ],
          [
            "Quels justificatifs dois-je envoyer ?",
            "Aucun document n’est demandé au dépôt de la demande. Les liens officiels et les renseignements permettant de vous identifier professionnellement sont utiles. Si le premier contrôle ne suffit pas, nous pourrons vous demander une confirmation complémentaire de votre autorisation. Ne transmettez pas de CIN, passeport, coordonnées bancaires, mots de passe ni documents confidentiels. Il n’existe pas de dépôt de pièces d’identité dans ce parcours."
          ],
          [
            "Mon établissement n’a pas de site internet ni d’adresse e-mail professionnelle. Que faire ?",
            "Un site ou une adresse e-mail de domaine professionnel n’est pas obligatoire. Indiquez un téléphone professionnel public, un compte social officiel ou un autre moyen de vérifier votre autorisation. Si aucun canal indépendant ne permet de confirmer votre rôle, la demande reste en attente ou peut être refusée."
          ],
          [
            "La vérification peut-elle être effectuée en personne ?",
            "Non. Les demandes de gestion sont traitées entièrement à distance. Aucun rendez-vous sur place ni déplacement dans votre établissement n’est nécessaire. Un éventuel échange commercial ou partenariat est distinct de la vérification et ne permet pas de contourner celle-ci."
          ],
          [
            "Combien de temps faut-il et comment suivre la demande ?",
            "Nous examinons les demandes individuellement. Le délai dépend des vérifications et des informations disponibles ; aucun délai fixe n’est garanti. Consultez le statut dans votre espace professionnel. Vous pouvez ajouter des informations ou retirer une demande en attente."
          ],
          [
            "La fiche est déjà gérée par quelqu’un d’autre. Que faire ?",
            "Soumettez votre demande ou contactez le support pour signaler le conflit. Nous ne transférons pas automatiquement un accès existant. Le droit de représentation doit être vérifié avant toute décision, et un accès obtenu de manière abusive peut être retiré."
          ],
          [
            "Que faire si ma demande est refusée ?",
            "Contactez le support en précisant la fiche et la référence de votre demande. Nous pourrons examiner les éléments complémentaires. Une demande n’est pas approuvée tant que votre habilitation n’est pas suffisamment établie."
          ]
        ]
      ],
      [
        "Une fois votre rôle vérifié",
        [
          [
            "Quels sont les avantages de l’espace professionnel ?",
            "Vous pouvez proposer des modifications des coordonnées, horaires, description, services et autres informations de votre fiche, soumettre des photos que vous avez le droit de publier, préparer des publications et répondre aux avis et questions de la communauté lorsque ces fonctions sont disponibles. Les contributions et changements publics font l’objet d’une modération."
          ],
          [
            "Puis-je supprimer des avis négatifs ou modifier les contributions des clients ?",
            "Non. Vous pouvez répondre aux avis et signaler un contenu si vous estimez qu’il enfreint les règles. Un avis défavorable ne constitue pas à lui seul un motif de suppression."
          ],
          [
            "Qui voit mes données professionnelles ?",
            "Les coordonnées et informations fournies pour la vérification restent accessibles à l’équipe habilitée, et ne sont pas ajoutées automatiquement à la fiche publique. Vous pouvez demander l’accès à vos données, leur rectification ou exercer vos droits en écrivant à legal@guelizmarrakech.com. Consultez la politique de confidentialité."
          ],
          [
            "Je ne représente plus l’établissement. Que dois-je faire ?",
            "Renoncez à la gestion de la fiche depuis votre espace professionnel. Pour une contestation ou un accès non autorisé, contactez support@guelizmarrakech.com. L’accès peut être retiré lorsque l’autorisation n’est plus valable."
          ]
        ]
      ]
    ]
  },
  "en": {
    "title": "Business owner help",
    "intro": "Everything you need to know about requesting profile management, verifying your role and using your business workspace.",
    "link": "Frequently asked questions about managing a profile",
    "browse": "Go to my business workspace",
    "privacy": "Privacy policy",
    "support": "Need help? Email us",
    "sections": [
      [
        "Requesting profile management",
        [
          [
            "How do I request access to my business profile?",
            "Open your establishment’s profile and select the option to request management access. Sign in or create an account, enter your name, role and business contact details, and submit your request. Track its status in your business workspace."
          ],
          [
            "Who can request access?",
            "Owners, co-owners, legal representatives, managers and people expressly authorized by the business. Customers, former employees and unauthorized service providers cannot obtain management access."
          ],
          [
            "Is claiming a profile free?",
            "Yes. Requesting and verifying access, and the management features currently available, are free. Payment cannot guarantee approval."
          ],
          [
            "Can I manage more than one establishment?",
            "Yes, if you are authorized to represent each one. Submit a separate request for each profile. Only one verified management account can hold access to an establishment at a time."
          ]
        ]
      ],
      [
        "Verification and security",
        [
          [
            "How do you verify my authority to represent a business?",
            "We verify your relationship using an independently identified business channel, such as a published phone number, email, official website or public professional account. Knowing the business address or having a verified user account is not enough. Our team must obtain reliable confirmation of your role."
          ],
          [
            "What documents do I need to upload?",
            "No documents are required when submitting a request. Official links and professional details that help verify your role are useful. If the first check is insufficient, we may request additional confirmation of your authorization. Do not send an ID card, passport, bank details, passwords or confidential documents. This process has no identity-document upload."
          ],
          [
            "What if my business has no website or company-domain email?",
            "A website or company-domain email is not required. Provide a published business phone number, official social account or another route to confirm your authority. If we cannot independently verify your role, the request remains pending or may be declined."
          ],
          [
            "Can verification be done in person?",
            "No. Profile management requests are handled entirely remotely. No visit to your establishment or in-person meeting is required. Any separate commercial or partnership discussion does not replace verification."
          ],
          [
            "How long does verification take, and how can I track it?",
            "Requests are reviewed individually. Timing depends on available evidence and the checks required; there is no guaranteed fixed turnaround. Check the status in your business workspace. You can add information or withdraw a pending request."
          ],
          [
            "Someone else already manages the profile. What can I do?",
            "Submit your request or contact support to report the conflict. We do not automatically transfer existing access. Authority must be independently verified before a decision, and improperly obtained access may be revoked."
          ],
          [
            "What if my request is declined?",
            "Contact support with the establishment and your request reference. We can review additional information. Access is not granted until your authority is sufficiently established."
          ]
        ]
      ],
      [
        "After your role is verified",
        [
          [
            "What can I do in the business workspace?",
            "Propose changes to contact information, opening hours, descriptions, services and other listing information; submit photos you have rights to publish; prepare business updates; and respond to reviews and community questions where these features are available. Public changes and contributions are moderated."
          ],
          [
            "Can I delete negative reviews or edit customer contributions?",
            "No. You can reply to reviews and report content you believe breaks the rules. A negative review alone is not grounds for removal."
          ],
          [
            "Who can see my business verification details?",
            "The contact details and information you submit for verification are accessible to authorized staff and are not automatically added to the public profile. For access, correction or other privacy rights, email legal@guelizmarrakech.com. See our privacy policy."
          ],
          [
            "I no longer represent the business. What should I do?",
            "Relinquish management access from your business workspace. To report disputed or unauthorized access, contact support@guelizmarrakech.com. Access may be revoked when your authorization is no longer valid."
          ]
        ]
      ]
    ]
  },
  "ar": {
    "title": "مساعدة المهنيين",
    "intro": "كل ما تحتاج إلى معرفته عن طلب إدارة صفحة المؤسسة والتحقق من صفتك واستخدام فضاء المهنيين.",
    "link": "الأسئلة الشائعة حول إدارة صفحة المؤسسة",
    "browse": "الدخول إلى فضاء المهنيين",
    "privacy": "سياسة الخصوصية",
    "support": "هل تحتاج إلى المساعدة؟ راسلنا",
    "sections": [
      [
        "طلب إدارة الصفحة",
        [
          [
            "كيف أطلب إدارة صفحة مؤسستي؟",
            "افتح صفحة المؤسسة واختر طلب إدارتها. سجّل الدخول أو أنشئ حساباً، ثم أدخل اسمك وصفتك وبيانات الاتصال المهنية وأرسل الطلب. يمكنك متابعة حالته من فضاء المهنيين."
          ],
          [
            "من يحق له طلب إدارة الصفحة؟",
            "المالكون والشركاء والممثلون القانونيون والمسيرون والأشخاص الذين فوضتهم المؤسسة صراحة. لا يمكن للزبائن أو الموظفين السابقين أو مقدمي الخدمات غير المفوضين الحصول على صلاحية الإدارة."
          ],
          [
            "هل طلب الإدارة مجاني؟",
            "نعم. طلب الإدارة والتحقق والخصائص المتاحة حالياً في فضاء المهنيين مجانية. لا يضمن دفع أي مبلغ قبول الطلب."
          ],
          [
            "هل يمكنني إدارة عدة مؤسسات؟",
            "نعم، إذا كنت مخولاً بتمثيل كل مؤسسة. يجب تقديم طلب مستقل لكل صفحة، ولا يتاح الوصول الإداري المتحقق منه إلا لحساب واحد لكل مؤسسة في الوقت نفسه."
          ]
        ]
      ],
      [
        "التحقق والحماية",
        [
          [
            "كيف تتحققون من صلاحية تمثيلي للمؤسسة؟",
            "نتحقق من علاقتك بالمؤسسة عبر وسيلة اتصال مهنية نحددها بصورة مستقلة، مثل رقم هاتف منشور أو بريد إلكتروني أو موقع رسمي أو حساب مهني عام. معرفة عنوان المؤسسة أو امتلاك حساب مؤكد لا يكفيان. يجب أن يتأكد فريقنا من صفتك من مصدر موثوق."
          ],
          [
            "ما الوثائق التي يجب علي رفعها؟",
            "لا نطلب أي وثائق عند تقديم الطلب. تساعد الروابط الرسمية والبيانات المهنية على التحقق من صفتك. إذا لم يكن التحقق الأول كافياً، قد نطلب تأكيداً إضافياً لتفويضك. لا ترسل بطاقة التعريف الوطنية أو جواز السفر أو المعلومات البنكية أو كلمات المرور أو وثائق سرية. لا توجد خاصية لرفع وثائق الهوية في هذا المسار."
          ],
          [
            "ماذا لو لم يكن للمؤسسة موقع إلكتروني أو بريد مهني خاص؟",
            "لا يشترط توفر موقع أو بريد إلكتروني بنطاق خاص بالمؤسسة. قدم رقم هاتف مهني منشوراً أو حساباً اجتماعياً رسمياً أو وسيلة أخرى يمكن من خلالها التحقق من تفويضك. إذا تعذر التحقق المستقل، يبقى الطلب معلقاً أو قد يُرفض."
          ],
          [
            "هل يمكن إجراء التحقق حضورياً؟",
            "لا. تعالج طلبات إدارة الصفحات عن بعد بالكامل، ولا تتطلب زيارة المؤسسة أو لقاء حضورياً. أي نقاش تجاري أو شراكة محتملة منفصل عن التحقق ولا يحل محله."
          ],
          [
            "كم يستغرق التحقق وكيف أتابع طلبي؟",
            "يدرس كل طلب على حدة. تختلف المدة باختلاف المعلومات المتاحة والتحقق المطلوب، ولا نضمن أجلاً ثابتاً. تابع حالة طلبك من فضاء المهنيين، حيث يمكنك إضافة معلومات أو سحب الطلب قيد الانتظار."
          ],
          [
            "ماذا أفعل إذا كانت الصفحة تحت إدارة شخص آخر؟",
            "قدم طلبك أو تواصل مع الدعم للإبلاغ عن النزاع. لا ننقل صلاحية الإدارة تلقائياً؛ يجب التحقق بشكل مستقل من الحق في التمثيل قبل اتخاذ القرار. يمكن إلغاء الصلاحية التي تم الحصول عليها دون تفويض."
          ],
          [
            "ماذا لو رُفض طلبي؟",
            "راسل الدعم مع تحديد المؤسسة ومرجع الطلب. يمكن مراجعة معلومات إضافية، ولا تُمنح صلاحية الإدارة قبل التحقق الكافي من تفويضك."
          ]
        ]
      ],
      [
        "بعد التحقق من صفتك",
        [
          [
            "ما الذي يمكنني القيام به في فضاء المهنيين؟",
            "يمكنك اقتراح تحديث بيانات الاتصال ومواعيد العمل والوصف والخدمات وغيرها من معلومات الصفحة، واقتراح نشر صور تملك حقوق استخدامها وإعداد منشورات المؤسسة والرد على تقييمات وأسئلة الأعضاء حيث تتوفر هذه الخصائص. تخضع التعديلات والمساهمات العامة للمراجعة."
          ],
          [
            "هل يمكنني حذف التقييمات السلبية أو تعديل مساهمات الزبائن؟",
            "لا. يمكنك الرد على التقييمات والإبلاغ عن محتوى ترى أنه يخالف القواعد. التقييم السلبي وحده ليس سبباً لحذفه."
          ],
          [
            "من يمكنه الاطلاع على بيانات التحقق؟",
            "تتاح بيانات الاتصال والمعلومات المقدمة للتحقق للفريق المخول ولا تضاف تلقائياً إلى الصفحة العامة. لطلب الاطلاع على بياناتك أو تصحيحها أو ممارسة حقوقك، راسل legal@guelizmarrakech.com واطلع على سياسة الخصوصية."
          ],
          [
            "لم أعد أمثل المؤسسة، ماذا أفعل؟",
            "تنازل عن صلاحية إدارة الصفحة من فضاء المهنيين. للإبلاغ عن نزاع أو وصول غير مصرح به، راسل support@guelizmarrakech.com. يمكن إلغاء الصلاحية عند انتهاء التفويض."
          ]
        ]
      ]
    ]
  },
  "es": {
    "title": "Ayuda para profesionales",
    "intro": "Todo lo que necesitas saber sobre la solicitud de gestión de una ficha, la verificación de tu función y tu espacio profesional.",
    "link": "Preguntas frecuentes sobre la gestión de fichas",
    "browse": "Acceder a mi espacio profesional",
    "privacy": "Política de privacidad",
    "support": "¿Necesitas ayuda? Escríbenos",
    "sections": [
      [
        "Solicitar la gestión de una ficha",
        [
          [
            "¿Cómo solicito acceso a la ficha de mi establecimiento?",
            "Abre la ficha de tu establecimiento y selecciona la opción para solicitar su gestión. Inicia sesión o crea una cuenta, indica tu nombre, función y datos de contacto profesionales y envía la solicitud. Puedes consultar su estado en el espacio profesional."
          ],
          [
            "¿Quién puede solicitar acceso?",
            "Los propietarios, copropietarios, representantes legales, gerentes y personas expresamente autorizadas por el establecimiento. Los clientes, antiguos empleados y proveedores sin autorización no pueden obtener acceso de gestión."
          ],
          [
            "¿Es gratuito solicitar la gestión de una ficha?",
            "Sí. La solicitud, la verificación y las funciones de gestión disponibles actualmente son gratuitas. Ningún pago garantiza la aprobación."
          ],
          [
            "¿Puedo gestionar varios establecimientos?",
            "Sí, si tienes autorización para representar a cada uno. Presenta una solicitud independiente para cada ficha. Solo una cuenta de gestión verificada puede tener acceso a cada establecimiento a la vez."
          ]
        ]
      ],
      [
        "Verificación y seguridad",
        [
          [
            "¿Cómo verificáis mi autorización para representar al establecimiento?",
            "Comprobamos tu vínculo mediante un canal profesional identificado de forma independiente, como un teléfono publicado, correo electrónico, sitio oficial o cuenta profesional pública. Conocer la dirección o disponer de una cuenta de usuario verificada no es suficiente. Nuestro equipo debe obtener una confirmación fiable de tu función."
          ],
          [
            "¿Qué documentos debo subir?",
            "No se exigen documentos al presentar la solicitud. Los enlaces oficiales y los datos para comprobar tu función son útiles. Si la primera comprobación no basta, podremos solicitar una confirmación adicional de tu autorización. No envíes documentos de identidad, pasaportes, datos bancarios, contraseñas ni documentos confidenciales. Este proceso no dispone de carga de documentos de identidad."
          ],
          [
            "¿Y si mi establecimiento no tiene sitio web o correo con dominio propio?",
            "No es obligatorio tener sitio web ni correo de dominio propio. Indica un teléfono profesional publicado, una cuenta social oficial u otra vía para confirmar tu autorización. Si no podemos verificar tu función de manera independiente, la solicitud seguirá pendiente o podrá ser rechazada."
          ],
          [
            "¿Se puede realizar la verificación en persona?",
            "No. Las solicitudes se tramitan íntegramente a distancia. No es necesario visitar el establecimiento ni concertar una reunión presencial. Una eventual conversación comercial o colaboración es independiente y no sustituye la verificación."
          ],
          [
            "¿Cuánto tarda y cómo consulto el estado?",
            "Las solicitudes se revisan individualmente. El plazo depende de la información disponible y las comprobaciones necesarias; no garantizamos un plazo fijo. Consulta el estado en tu espacio profesional, donde puedes añadir información o retirar una solicitud pendiente."
          ],
          [
            "Otra persona ya gestiona la ficha. ¿Qué hago?",
            "Presenta tu solicitud o contacta con soporte para informar del conflicto. No transferimos automáticamente el acceso existente. La autorización debe verificarse de forma independiente antes de decidir y se puede revocar un acceso obtenido indebidamente."
          ],
          [
            "¿Qué hago si rechazan mi solicitud?",
            "Contacta con soporte indicando el establecimiento y tu referencia. Podemos revisar información adicional. No se concede acceso hasta que tu autorización quede suficientemente acreditada."
          ]
        ]
      ],
      [
        "Una vez verificada tu función",
        [
          [
            "¿Qué puedo hacer en el espacio profesional?",
            "Proponer cambios en los datos de contacto, horarios, descripción, servicios y otra información de la ficha; enviar fotos que tengas derecho a publicar; preparar publicaciones del establecimiento y responder a opiniones y preguntas de la comunidad cuando estas funciones estén disponibles. Los cambios y aportaciones públicas se someten a moderación."
          ],
          [
            "¿Puedo eliminar opiniones negativas o editar aportaciones de clientes?",
            "No. Puedes responder a opiniones y denunciar contenido que consideres contrario a las reglas. Una opinión negativa por sí sola no justifica su eliminación."
          ],
          [
            "¿Quién puede ver mis datos de verificación?",
            "Los datos de contacto y la información aportada para verificar tu función son accesibles al equipo autorizado y no se añaden automáticamente a la ficha pública. Para acceder a tus datos, rectificarlos o ejercer tus derechos, escribe a legal@guelizmarrakech.com. Consulta la política de privacidad."
          ],
          [
            "Ya no represento al establecimiento. ¿Qué debo hacer?",
            "Renuncia al acceso de gestión desde tu espacio profesional. Si existe un conflicto o acceso no autorizado, contacta con support@guelizmarrakech.com. El acceso puede revocarse cuando la autorización ya no sea válida."
          ]
        ]
      ]
    ]
  }
}
FAQ_PRIVACY={'fr':'/confidentialite/','en':'/en/privacy/','ar':'/ar/khususiyya/','es':'/es/privacidad/'}
FAQ_BUSINESS={'fr':'/compte/entreprises/','en':'/en/account/businesses/','ar':'/ar/hisabi/moassasati/','es':'/es/cuenta/negocios/'}
FAQ_HTML=r"""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="same-origin"><title>{{f.title}} | Guéliz Marrakech</title><link rel="icon" type="image/svg+xml" href="/assets/gueliz-icon.svg"><link rel="stylesheet" href="/assets/editorial.css"><style>{{style|safe}}</style></head>
<body><header class="claim-mast claim-shell"><a class="claim-brand" href="{{home}}" aria-label="Guéliz Marrakech"><img src="/assets/gueliz-icon.svg" alt=""><span><strong>guéliz</strong><small>Marrakech</small></span></a><nav class="faq-langs" aria-label="Languages">{% for k,name in languages %}<a href="/owner/help?lang={{k}}" lang="{{k}}" {% if k==lang %}aria-current="page"{% endif %}>{{name}}</a>{% endfor %}</nav></header>
<main class="faq-main" id="main"><h1>{{f.title}}</h1><p class="faq-intro">{{f.intro}}</p>
{% for title,items in f.sections %}<section class="faq-section"><h2>{{title}}</h2>{% for question,answer in items %}<details><summary>{{question}}</summary><p>{{answer}}</p></details>{% endfor %}</section>{% endfor %}
<div class="faq-actions"><a class="claim-primary" href="{{business}}">{{f.browse}}</a><a href="{{privacy}}">{{f.privacy}}</a><a href="mailto:support@guelizmarrakech.com">{{f.support}}</a></div></main></body></html>"""

RECEIPT_COPY={
  "fr": {
    "label": "Demande de gestion de fiche",
    "title": "Votre demande a bien été reçue",
    "lead": "Votre demande pour gérer la fiche de cet établissement a été enregistrée par Guéliz Marrakech. Notre équipe va examiner votre dossier.",
    "status": "En cours de vérification",
    "ref": "Référence de la demande",
    "next": "Que se passe-t-il maintenant ?",
    "steps": [
      [
        "Examen de votre demande",
        "Notre équipe vérifie votre lien avec l’établissement et votre habilitation à le représenter."
      ],
      [
        "Informations complémentaires, si nécessaire",
        "Nous pourrons vous contacter à l’aide de vos coordonnées professionnelles ou vous demander un justificatif complémentaire."
      ],
      [
        "Accès à votre espace professionnel",
        "Une fois votre rôle confirmé, vous pourrez gérer votre fiche et répondre aux contributions de la communauté."
      ]
    ],
    "track": "Vous pouvez suivre l’avancement de votre demande dans votre espace professionnel. Aucune autre démarche n’est nécessaire pour le moment.",
    "close": "Suivre ma demande",
    "view": "Voir la confirmation de réception",
    "extra": "Ajouter des informations à ma demande",
    "pending": "Notre équipe examine votre demande et vérifie votre habilitation à représenter cet établissement. Vous n’avez aucune autre démarche à effectuer pour le moment. Vous pourrez suivre son avancement ici."
  },
  "en": {
    "label": "Business profile management request",
    "title": "We’ve received your request",
    "lead": "Guéliz Marrakech has registered your request to manage this establishment’s profile. Our team will review it.",
    "status": "Under review",
    "ref": "Request reference",
    "next": "What happens next?",
    "steps": [
      [
        "Request review",
        "Our team will check your relationship to the establishment and your authority to represent it."
      ],
      [
        "Additional information, if needed",
        "We may contact you using your business contact information or ask for additional evidence."
      ],
      [
        "Access to your business workspace",
        "Once your role is verified, you’ll be able to manage your profile and respond to community contributions."
      ]
    ],
    "track": "You can track your request in your business workspace. There is nothing else you need to do for now.",
    "close": "View my request",
    "view": "View receipt confirmation",
    "extra": "Add information to my request",
    "pending": "Our team is reviewing your request and verifying your authority to represent this establishment. No further action is required at this time. You can track its progress here."
  },
  "ar": {
    "label": "طلب إدارة صفحة المؤسسة",
    "title": "تم استلام طلبك بنجاح",
    "lead": "سجّل فريق جليز مراكش طلبك لإدارة صفحة هذه المؤسسة. سيقوم فريقنا بمراجعته.",
    "status": "قيد المراجعة والتحقق",
    "ref": "مرجع الطلب",
    "next": "ماذا سيحدث بعد ذلك؟",
    "steps": [
      [
        "مراجعة الطلب",
        "سيتحقق فريقنا من علاقتك بالمؤسسة وصلاحيتك لتمثيلها."
      ],
      [
        "معلومات إضافية عند الحاجة",
        "قد نتواصل معك عبر بيانات الاتصال المهنية أو نطلب منك تقديم معلومات إضافية."
      ],
      [
        "الدخول إلى فضاء المهنيين",
        "بعد التحقق من صفتك، ستتمكن من إدارة الصفحة والرد على مساهمات أعضاء الموقع."
      ]
    ],
    "track": "يمكنك متابعة حالة طلبك من فضاء المهنيين. لا يلزمك اتخاذ أي إجراء آخر حالياً.",
    "close": "متابعة طلبي",
    "view": "عرض تأكيد استلام الطلب",
    "extra": "إضافة معلومات إلى طلبي",
    "pending": "يراجع فريقنا طلبك ويتحقق من صلاحيتك لتمثيل المؤسسة. لا يلزمك اتخاذ أي إجراء آخر حالياً. يمكنك متابعة حالة الطلب هنا."
  },
  "es": {
    "label": "Solicitud de gestión de ficha",
    "title": "Hemos recibido tu solicitud",
    "lead": "Guéliz Marrakech ha registrado tu solicitud para gestionar la ficha de este establecimiento. Nuestro equipo la revisará.",
    "status": "En revisión",
    "ref": "Referencia de la solicitud",
    "next": "¿Qué sucede a continuación?",
    "steps": [
      [
        "Revisión de la solicitud",
        "Nuestro equipo comprobará tu vínculo con el establecimiento y tu autorización para representarlo."
      ],
      [
        "Información adicional, si es necesario",
        "Podremos ponernos en contacto contigo a través de tus datos profesionales o solicitarte información adicional."
      ],
      [
        "Acceso al espacio profesional",
        "Una vez verificada tu función, podrás gestionar la ficha y responder a las aportaciones de la comunidad."
      ]
    ],
    "track": "Puedes consultar el estado de tu solicitud en el espacio profesional. No tienes que hacer nada más por el momento.",
    "close": "Consultar mi solicitud",
    "view": "Ver confirmación de recepción",
    "extra": "Añadir información a mi solicitud",
    "pending": "Nuestro equipo está revisando tu solicitud y comprobando tu autorización para representar al establecimiento. No necesitas realizar ningún otro trámite por ahora. Puedes consultar el estado aquí."
  }
}
HTML=r"""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="same-origin"><title>{{f.title}} | Guéliz Marrakech</title><link rel="icon" type="image/svg+xml" href="/assets/gueliz-icon.svg"><link rel="stylesheet" href="/assets/editorial.css"><style>{{style|safe}}</style></head>
<body><header class="claim-mast claim-shell"><a class="claim-brand" href="{{public}}{{home}}" aria-label="Guéliz Marrakech"><img src="/assets/gueliz-icon.svg" alt=""><span><strong>guéliz</strong><small>Marrakech</small></span></a><a class="claim-account" href="{{account_path}}">{{workspace_label}}</a></header>
<main class="claim-main" id="main"><a class="claim-back" href="{{back}}">{{f.back}}</a>
<div class="claim-intro"><h1>{{f.title}}</h1><p class="claim-name">{{name}}</p><p class="claim-lead">{{f.lead}}</p><a class="claim-faq-link" href="/owner/help?lang={{lang}}">{{faq.link}}</a></div>
{% if error %}<p role="alert" class="claim-error">{{error}}</p>{% endif %}
{% if not m %}<section class="claim-section"><h2>{{t.login}}</h2><p class="claim-note">{{account_help}}</p><p><a class="claim-primary owner-account-link" href="{{account_path}}">{{account_label}}</a></p></section>
{% elif not enabled %}<p>{{t.closed}}</p>
{% elif active %}
{% if active.status=='pending' %}<section class="claim-section"><span class="claim-status">{{receipt.status}}</span>{% if info_request %}<div class="claim-info-required"><strong>{{info_label}}</strong><p>{{info_request}}</p></div>{% else %}<p class="claim-note">{{receipt.pending}}</p>{% endif %}{% if not info_request %}<button class="claim-receipt-view" type="button" id="claim-receipt-view">{{receipt.view}}</button>{% endif %}</section>
{% if not info_request %}<dialog id="claim-receipt" class="claim-receipt" aria-labelledby="claim-receipt-title" aria-describedby="claim-receipt-lead" data-auto="{{ 'yes' if show_receipt else 'no' }}">
<div class="claim-receipt-inner">
<p class="claim-receipt-label">GUÉLIZ MARRAKECH · {{receipt.label}}</p>
<div class="claim-receipt-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 4 4L19 6"/></svg></div>
<h2 id="claim-receipt-title">{{receipt.title}}</h2>
<p id="claim-receipt-lead" class="claim-receipt-lead">{{receipt.lead}}</p>
<div class="claim-receipt-summary"><div><strong>{{name}}</strong><small>{{receipt.ref}} <b dir="ltr">#{{active.id}}</b></small></div><span class="claim-receipt-pill">{{receipt.status}}</span></div>
<h3>{{receipt.next}}</h3>
<ol class="claim-receipt-steps">{% for heading,body in receipt.steps %}<li><div><strong>{{heading}}</strong><p>{{body}}</p></div></li>{% endfor %}</ol>
<p class="claim-receipt-track">{{receipt.track}}</p>
<button type="button" id="claim-receipt-close" class="claim-primary" autofocus>{{receipt.close}}</button>
</div></dialog>
<script>(function(){const d=document.getElementById('claim-receipt'),v=document.getElementById('claim-receipt-view'),c=document.getElementById('claim-receipt-close');if(!d||!v||!c)return;function open(){if(d.open)return;if(typeof d.showModal==='function')d.showModal();else d.setAttribute('open','');}function close(){if(typeof d.close==='function')d.close();else d.removeAttribute('open');v.focus();}v.addEventListener('click',open);c.addEventListener('click',close);if(d.dataset.auto==='yes')open();})();</script>{% endif %}
{% if active.first_name %}<section class="claim-section"><h2>{{f.details}}</h2><p class="claim-note">{{f.contact_note}}</p><dl class="claim-data"><div><dt>{{f.first}}</dt><dd>{{active.first_name}}</dd></div><div><dt>{{f.last}}</dt><dd>{{active.last_name}}</dd></div><div><dt>{{f.role}}</dt><dd>{{role_labels.get(active.role_code,active.role)}}{% if active.role_detail %} · {{active.role_detail}}{% endif %}</dd></div><div><dt>{{f.email}}</dt><dd dir="auto">{{active.email}}</dd></div><div><dt>{{f.phone}}</dt><dd dir="ltr">{{active.phone}}</dd></div></dl></section>
{% else %}<section class="claim-section"><h2>{{f.legacy}}</h2><p class="claim-note">{{f.legacy_note}}</p></section>{% endif %}
<details class="claim-optional-proof"{% if error or info_request %} open{% endif %}><summary>{{receipt.extra}}</summary><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="proof"><input type="hidden" name="claim_id" value="{{active.id}}"><section class="claim-section"><h2>{{f.verification}}</h2><div class="claim-grid">{% if active.first_name %}<label class="claim-field">{{f.website}}<input type="url" name="website" dir="ltr" maxlength="500" value="{{draft.get('website',active.website)}}"></label><label class="claim-field">{{f.business_page}}<input type="url" name="business_page" dir="ltr" maxlength="500" value="{{draft.get('business_page',active.business_page)}}"></label>{% endif %}<label class="claim-field span">{{f.evidence}}<textarea name="proof" maxlength="1500">{{draft.get('proof',active.proof)}}</textarea></label></div><p class="claim-note">{{f.evidence_help}}</p><button class="claim-primary">{{t.saveproof}}</button></section></form></details>
{% elif active.status=='approved' %}<section class="claim-section"><span class="claim-status approved">{{f.approved}}</span><p class="claim-note">{{t.approved}}</p><p><a class="claim-primary owner-workspace-link" href="/owner/workspace?lang={{lang}}&amp;place={{slug}}">{{workspace_label}}</a></p></section>{% endif %}
<form method="post" class="claim-section"><h2>{{pref[4]}}</h2><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="communication_language"><input type="hidden" name="claim_id" value="{{active.id}}"><label class="claim-field">{{pref[0]}}<select name="communication_lang" required>{% for k,label in language_options %}<option value="{{k}}" {% if k==active.communication_lang %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label><p class="claim-note">{{pref[1]}}</p>{% if pref_saved %}<p role="status">{{pref[3]}}</p>{% endif %}<button class="claim-primary">{{pref[2]}}</button></form><form method="post" class="claim-section"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="withdraw"><input type="hidden" name="claim_id" value="{{active.id}}"><label class="claim-consent"><input type="checkbox" name="confirm" value="yes" required>{{t.confirmwithdraw}}</label><button class="claim-secondary">{{t.revoke if active.status=='approved' else t.withdraw}}</button></form>
{% else %}
<p class="claim-required">{{f.required}}</p>
<form method="post" id="business-claim-form"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="claim">
<fieldset class="claim-section"><legend>{{f.identity}}</legend><div class="claim-grid">
<label class="claim-field">{{f.first}} *<input name="first_name" autocomplete="given-name" maxlength="80" required value="{{draft.get('first_name','')}}"></label>
<label class="claim-field">{{f.last}} *<input name="last_name" autocomplete="family-name" maxlength="80" required value="{{draft.get('last_name','')}}"></label>
<label class="claim-field span">{{f.role}} *<select name="role" required><option value="">{{f.choose}}</option>{% for key,label in role_labels.items() %}<option value="{{key}}" {% if draft.get('role')==key %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label>
<label class="claim-field span">{{f.role_detail}}<input name="role_detail" autocomplete="organization-title" maxlength="120" value="{{draft.get('role_detail','')}}"></label>
<label class="claim-field">{{f.email}} *<input name="email" type="email" autocomplete="email" dir="ltr" maxlength="254" inputmode="email" required value="{{draft.get('email','')}}"></label>
<label class="claim-field">{{f.phone}} *<input name="phone" type="tel" autocomplete="tel" dir="ltr" maxlength="40" inputmode="tel" required placeholder="{{f.phone_hint}}" value="{{draft.get('phone','')}}"></label>
<label class="claim-field span">{{pref[0]}} *<select name="communication_lang" required>{% for k,label in language_options %}<option value="{{k}}" {% if k==draft.get('communication_lang',lang) %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label></div><p class="claim-note">{{pref[1]}}</p><p class="claim-note">{{f.contact_note}}</p></fieldset>
<fieldset class="claim-section"><legend>{{f.verification}}</legend><div class="claim-grid">
<label class="claim-field">{{f.website}}<input name="website" type="url" autocomplete="url" dir="ltr" maxlength="500" placeholder="https://" value="{{draft.get('website','')}}"></label>
<label class="claim-field">{{f.business_page}}<input name="business_page" type="url" dir="ltr" maxlength="500" placeholder="https://" value="{{draft.get('business_page','')}}"></label>
</div><p class="claim-note">{{f.links_help}}</p><label class="claim-field">{{f.evidence}}<textarea name="proof" maxlength="1500">{{draft.get('proof','')}}</textarea></label><p class="claim-note">{{f.evidence_help}}</p></fieldset>
<section class="claim-section"><p class="claim-note">{{f.privacy}}</p><label class="claim-consent"><input type="checkbox" name="confirm" value="yes" required {% if draft.get('confirm')=='yes' %}checked{% endif %}>{{f.confirm}}</label><button class="claim-primary" type="submit">{{f.submit}}</button></section>
</form>
{% endif %}
{% if m and (active or previous or proposals) %}<section class="claim-section claim-history"><h2>{{t.history}}</h2>{% for p in proposals %}<article><strong>{{kind_labels[p.kind]}} · {{status_labels[p.status]}}</strong><p>{{p.body}}</p></article>{% else %}<p class="claim-note">{{f.empty_note}}</p>{% endfor %}{% if previous %}<h2>{{t.previous}}</h2>{% for c in previous %}<p class="claim-note">{{status_labels[c.status]}} · {{c.updated}}</p>{% endfor %}{% endif %}</section>{% endif %}
</main></body></html>"""

MOD_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="owner-console-page" content="yes"><title>Business verification · Guéliz Marrakech</title><style>{{style}}main{max-width:1000px}</style></head><body><main><header>guéliz <small>Marrakech</small></header><h1>Business verification</h1><p><a href="/moderation">Return to moderation</a></p>{% if mod_error %}<p role="alert" class="error">{{mod_error}}</p>{% endif %}<p>Never grant management access based solely on a username or submission. Independently confirm control of the published business website or account using the challenge, or verify through an independently sourced official business contact. Do not disclose private claim information to other users. Evidence links below are untrusted text, not opened automatically.</p>
<h2>Pending claims ({{pending|length}})</h2>{% for c in pending %}<article id="request-{{c.id}}" class="row claim-card" data-state="{{'waiting' if c.decision_note.startswith('INFO_REQUEST: ') else 'pending'}}">
<div class="claim-summary"><div>{% if c.place=='bistrot-azurial-test-f4427cd1' %}<span class="demo-test">PRIVATE FICTIONAL TEST</span>{% endif %}<h3>{{places.get(c.place,c.place)}}</h3><small>Request #{{c.id}} · {{c.role}}{% if c.created %} · {{c.created.strftime('%d %b %Y') }}{% endif %}</small></div></div>
<dl><dt>Claimant</dt><dd>{% if c.first_name %}{{c.first_name}} {{c.last_name}}{% else %}Legacy claim{% endif %}</dd><dt>Professional role</dt><dd>{{c.role}}{% if c.role_detail %} · {{c.role_detail}}{% endif %}</dd><dt>Work email</dt><dd>{{c.email or 'Not supplied'}}</dd><dt>Work phone</dt><dd>{{c.phone or c.contact or 'Not supplied'}}</dd><dt>Account ID</dt><dd>{{c.member_id}}</dd><dt>Communication language</dt><dd>{{c.communication_lang|upper}}</dd></dl>
{% if c.decision_note.startswith("INFO_REQUEST: ") %}<p class="status"><strong>Awaiting additional information:</strong> {{c.decision_note[14:]}}</p>{% endif %}
{% if c.place in taken %}<p class="error">Another verified representative holds management access. Resolve the ownership conflict before approving this request.</p>{% endif %}
<details class="claim-evidence"><summary>Submitted evidence & verification reference</summary><dl><dt>Website supplied</dt><dd>{{c.website or 'Not supplied'}}</dd><dt>Business page</dt><dd>{{c.business_page or 'Not supplied'}}</dd><dt>Additional evidence</dt><dd>{{c.proof or 'Not supplied'}}</dd><dt>Challenge (private)</dt><dd>{{c.challenge}}</dd></dl><p>Submitted details are not independently verified. Do not approve on the basis of the application alone.</p></details>
<details class="claim-evidence"{% if mod_error_id == c.id|string %} open{% endif %}><summary>Review &amp; decide</summary><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="claim"><input type="hidden" name="id" value="{{c.id}}">{% if c.place==demo_slug %}<p class="status"><strong>Fictional test only.</strong> Simulate approval to examine the owner workspace. This does not verify a real establishment or grant access to any real listing.</p><button name="status" value="approve_demo" {% if c.place in taken or not demo_available %}disabled{% endif %}>Simulate test approval</button>{% else %}<label>Verification method (required to approve)<select name="method"><option value="">Select</option><option value="official_web_challenge" {% if mod_error_id == c.id|string and mod_draft.get("method")=="official_web_challenge" %}selected{% endif %}>Challenge on independently confirmed official website or business account</option><option value="official_contact" {% if mod_error_id == c.id|string and mod_draft.get("method")=="official_contact" %}selected{% endif %}>Independent verification through published official business contact</option></select></label><fieldset style="border:1px solid #dfe3dd;padding:12px;margin:14px 0"><legend>Approval evidence — required only to approve</legend><p>First identify an authoritative business source independently, then verify the claimant’s role through that channel. An email address, screenshot, submitted website link, selfie or mere knowledge of the business does not establish authority.</p><label>Independently confirmed public source URL<input type="url" name="verification_source" maxlength="400" placeholder="https://..." value="{{mod_draft.get('verification_source','') if mod_error_id==c.id|string else ''}}"></label><label>Private verification record (min. 40 characters; no ID numbers, passwords or sensitive documents)<textarea name="note" maxlength="500" placeholder="Which official channel was checked? Who confirmed the claimant’s authority and how?">{{mod_draft.get("note","") if mod_error_id==c.id|string else ""}}</textarea></label><label><input type="checkbox" name="source_checked" value="yes" {% if mod_error_id==c.id|string and mod_draft.get("source_checked")=="yes" %}checked{% endif %}>I located the source independently and confirmed that it represents this exact establishment.</label><label><input type="checkbox" name="authority_checked" value="yes" {% if mod_error_id==c.id|string and mod_draft.get("authority_checked")=="yes" %}checked{% endif %}>I verified the claimant’s current role and authorization, not merely their access to a communication channel.</label><label><input type="checkbox" name="verified" value="yes" {% if mod_error_id==c.id|string and mod_draft.get("verified")=="yes" %}checked{% endif %}>The evidence supports approval and no ownership conflict remains unresolved.</label></fieldset><label>Message to applicant — only if more details are required (visible in their private request)<textarea name="applicant_message" maxlength="800" placeholder="Please confirm how we can verify your authorization. Do not request confidential documents.">{{mod_draft.get("applicant_message","") if mod_error_id==c.id|string else ""}}</textarea></label><button name="status" value="approved" {% if c.place in taken %}disabled{% endif %}>Approve role</button> <button name="status" value="request_info">Request more information</button> <button name="status" value="rejected">Reject request</button>{% endif %}<p class="approval-validation" role="alert" hidden></p></form></details></article>{% else %}<p>No pending claims.</p>{% endfor %}
<h2>Verified access ({{approved|length}})</h2>{% for c in approved %}<article class="row" data-state="approved">{% if c.place==demo_slug %}<span class="demo-test">PRIVATE FICTIONAL TEST</span>{% endif %}<strong>{{places.get(c.place,c.place)}} · account ID {{c.member_id}}</strong><p>{{c.decision_note}}</p><p>Communication language: {{c.communication_lang|upper}} · Approval email: {{ {"accepted":"Accepted by email provider","queued":"Queued for delivery","failed":"Delivery failed — check provider configuration","cancelled":"Cancelled","None":"Not queued"}.get(c.email_state,"Not queued") }}{% if c.email_diagnostic %} ({{c.email_diagnostic}}){% endif %}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="claim"><input type="hidden" name="id" value="{{c.id}}"><label>Revocation reason<input name="note" minlength="10" maxlength="1000" required></label><button name="status" value="revoked">Revoke access</button></form></article>{% else %}<p>No verified owners.</p>{% endfor %}
<h2>Owner proposals ({{proposals|length}})</h2><p>Accepting a proposal makes it ready for manual review and catalogue publication. It does not change the public profile. Mark as published only after the actual source edit is live and checked.</p>{% for p in proposals %}<article class="row" data-state="{{p.status}}"><strong>{{places.get(p.place,p.place)}} · {{p.kind}} · {{p.status}}</strong><p>{{p.body}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="proposal"><input type="hidden" name="id" value="{{p.id}}"><label>Private review note<input name="note" maxlength="1000"></label>{% if p.status=='pending' %}<button name="status" value="accepted">Accept for publication</button>{% elif p.status=='accepted' %}<label><input type="checkbox" name="published" value="yes">I checked this exact update on the live public profile.</label><button name="status" value="published">Mark published</button>{% endif %} <button name="status" value="rejected">Reject proposal</button></form></article>{% else %}<p>No outstanding owner proposals.</p>{% endfor %}</main></body></html>"""

def install(app, db, places, csrf, rate, member, is_moderator, site, enabled, mode, email_sender=""):
    def guard():
        if request.headers.get('Origin') not in {site,'https://gueliz-community.onrender.com'}:
            abort(403)
        if not secrets.compare_digest(request.form.get('csrf',''),csrf()):
            abort(403)

    def private(html, code=200):
        return html,code,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'same-origin'}

    def own_id():
        v=request.form.get('claim_id','')
        if not v.isdecimal() or len(v)>18:abort(400)
        return int(v)

    def lock(c):
        # Serialize this low-volume workflow so moderator decisions, withdrawals
        # and submitted proposals cannot race or outlive revoked privileges.
        c.execute('SELECT pg_advisory_xact_lock(903783)')

    @app.get('/owner/help')
    def owner_help():
        lang=request.args.get('lang','fr')
        if lang not in FAQ_COPY:lang='fr'
        return private(render_template_string(FAQ_HTML,lang=lang,f=FAQ_COPY[lang],style=CLAIM_STYLE,home=HOME[lang],business=FAQ_BUSINESS[lang],privacy=FAQ_PRIVACY[lang],languages=[('fr','Français'),('en','English'),('ar','العربية'),('es','Español')]))

    @app.route('/owner/<slug>', methods=['GET','POST'])
    def owner_profile(slug):
        if slug not in places:abort(404)
        lang=request.args.get('lang','fr')
        if lang not in COPY:lang='fr'
        t=COPY[lang]
        path=route_path(slug,lang,request.args.get('return',''))
        public=request.args.get('site','')
        public=PUBLIC
        url='/owner/'+slug+'?'+urlencode({'lang':lang,'return':path,'site':public})
        legacy={'fr':'/etablissement/','en':'/en/place/','ar':'/ar/makan/','es':'/es/establecimiento/'}[lang]+slug+'/'
        m=member()
        if m and not m['verified']:m=None
        def page(error=None,code=200,draft=None):
            active=None;previous=[];proposals=[]
            if m:
                with db() as c:
                    active=c.execute("SELECT q.id,q.status,q.challenge,q.proof,q.role,q.decision_note,COALESCE(q.communication_lang,q.lang) communication_lang,d.first_name,d.last_name,d.role_code,d.role_detail,d.email,d.phone,d.website,d.business_page FROM owner_claims q LEFT JOIN owner_claim_details d ON d.claim_id=q.id WHERE q.member_id=%s AND q.place=%s AND q.status IN ('pending','approved')",(m['id'],slug)).fetchone()
                    previous=c.execute("SELECT status,updated FROM owner_claims WHERE member_id=%s AND place=%s AND status NOT IN ('pending','approved') ORDER BY updated DESC LIMIT 20",(m['id'],slug)).fetchall()
                    proposals=c.execute("SELECT p.kind,p.body,p.status FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE q.member_id=%s AND q.place=%s ORDER BY p.created DESC LIMIT 100",(m['id'],slug)).fetchall()
            info_request=''
            if active and active['status']=='pending' and str(active.get('decision_note','')).startswith('INFO_REQUEST: '):
                info_request=active['decision_note'][len('INFO_REQUEST: '):]
            show_receipt=False
            if m and active and active['status']=='pending' and request.method=='GET' and not error and not info_request:
                receipt_id=str(active['id'])
                seen=session.get('owner_receipts_seen',[])
                if not isinstance(seen,list):seen=[]
                if receipt_id not in seen:
                    session['owner_receipts_seen']=(seen+[receipt_id])[-20:]
                    show_receipt=True
            return private(render_template_string(HTML,receipt=RECEIPT_COPY[lang],faq=FAQ_COPY[lang],info_request=info_request,info_label={'fr':'Informations complémentaires requises','en':'Additional information required','ar':'معلومات إضافية مطلوبة','es':'Información adicional requerida'}[lang],show_receipt=show_receipt,lang=lang,t=t,f=FORM_COPY[lang],pref=PREF[lang],language_options=OPTIONS,pref_saved=request.args.get("pref")=="saved",role_labels=dict(zip(ROLE_CODES,FORM_COPY[lang]['roles'])),draft=draft or {},public=PUBLIC,home=HOME[lang],slug=slug,workspace_label={"fr":"Ouvrir mon espace professionnel","en":"Open my business workspace","ar":"فتح فضاء المهنيين","es":"Abrir mi espacio profesional"}[lang],style=CLAIM_STYLE,name=places[slug],csrf=csrf(),back=public+path,account_path=PUBLIC+{"fr":"/compte/entreprises/","en":"/en/account/businesses/","ar":"/ar/hisabi/moassasati/","es":"/es/cuenta/negocios/"}[lang]+("?"+urlencode({"claim":slug,"return":path}) if not m else ""),account_help={"fr":"Accédez à votre espace professionnel pour déposer et suivre votre demande.","en":"Sign in to your business workspace to submit and track your request.","ar":"سجّل الدخول إلى فضاء المهنيين لتقديم طلبك ومتابعته.","es":"Accede a tu espacio profesional para presentar y consultar tu solicitud."}[lang],account_label={"fr":"Se connecter ou créer un compte","en":"Sign in or create an account","ar":"تسجيل الدخول أو إنشاء حساب","es":"Iniciar sesión o crear una cuenta"}[lang],m=m,enabled=enabled,mode=mode,active=active,previous=previous,proposals=proposals,kinds=KINDS,kind_labels=dict(zip(KINDS,t['kinds'])),status_labels=dict(zip(STATUS,t['statuses'])),error=error),code)
        if request.method=='GET':return page()
        guard()
        if not m:abort(401)
        if not enabled:return page(t['closed'],503)
        if not rate('owner-write:'+str(m['id']),20) or not rate('owner-ip:'+request.remote_addr,40) or not rate('owner-global',250):
            return page(t['rate'],429)
        action=request.form.get('action')
        if action=='claim':
            draft={key:request.form.get(key,'')[:2000] for key in (*FORM_FIELDS,'confirm','communication_lang')}
            try:details=parse_claim(request.form)
            except InvalidClaim:return page(FORM_COPY[lang]['invalid'],400,draft)
            communication_lang=request.form.get('communication_lang',lang)
            if communication_lang not in LANGS:return page(FORM_COPY[lang]['invalid'],400,draft)
            role=ROLE_NAMES[details['role_code']]
            with db() as c:
                lock(c)
                if c.execute("SELECT count(*) n FROM owner_claims WHERE member_id=%s AND status='pending'",(m['id'],)).fetchone()['n']>=5:
                    return page(t['conflict'],409,draft)
                row=c.execute("INSERT INTO owner_claims(member_id,place,lang,role,contact,proof,challenge,communication_lang) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",(m['id'],slug,lang,role,details['phone'],details['proof'],'GZ-'+secrets.token_hex(12).upper(),communication_lang)).fetchone()
                if not row:return page(t['conflict'],409,draft)
                c.execute("INSERT INTO owner_claim_details(claim_id,first_name,last_name,role_code,role_detail,email,phone,website,business_page) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",(row['id'],details['first_name'],details['last_name'],details['role_code'],details['role_detail'],details['email'],details['phone'],details['website'],details['business_page']))
        elif action=='communication_language':
            ident=own_id(); choice=request.form.get('communication_lang')
            if choice not in LANGS:return page(t['invalid'],400)
            with db() as c:
                lock(c)
                row=c.execute("UPDATE owner_claims SET communication_lang=%s WHERE id=%s AND member_id=%s AND place=%s AND status IN ('pending','approved') RETURNING id",(choice,ident,m['id'],slug)).fetchone()
                if not row:abort(403)
            return redirect(url+'&pref=saved',303)
        elif action in ('proof','withdraw','propose'):
            ident=own_id()
            with db() as c:
                lock(c)
                row=c.execute("SELECT id,status FROM owner_claims WHERE id=%s AND member_id=%s AND place=%s AND status IN ('pending','approved') FOR UPDATE",(ident,m['id'],slug)).fetchone()
                if not row:abort(403)
                if action=='proof':
                    if row['status']!='pending':abort(403)
                    draft={key:request.form.get(key,'')[:2000] for key in ('proof','website','business_page')}
                    try:
                        proof=claim_text(request.form.get('proof',''),0,1500,True)
                        links=c.execute("SELECT website,business_page FROM owner_claim_details WHERE claim_id=%s",(ident,)).fetchone()
                        if links:
                            website=claim_link(request.form.get('website',links['website']))
                            business_page=claim_link(request.form.get('business_page',links['business_page']))
                    except InvalidClaim:return page(FORM_COPY[lang]['invalid'],400,draft)
                    c.execute("UPDATE owner_claims SET proof=%s,decision_note=CASE WHEN decision_note LIKE 'INFO_REQUEST: %%' THEN '' ELSE decision_note END,updated=now() WHERE id=%s",(proof,ident))
                    if links:c.execute("UPDATE owner_claim_details SET website=%s,business_page=%s WHERE claim_id=%s",(website,business_page,ident))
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
        def queue_page(message=None,code=200,ident='',draft=None):
            with db() as c:
                pending=c.execute("SELECT q.id,q.place,q.member_id,q.role,q.contact,q.proof,q.challenge,q.decision_note,q.created,COALESCE(q.communication_lang,q.lang) communication_lang,d.first_name,d.last_name,d.role_code,d.role_detail,d.email,d.phone,d.website,d.business_page FROM owner_claims q LEFT JOIN owner_claim_details d ON d.claim_id=q.id WHERE q.status='pending' ORDER BY q.created LIMIT 200").fetchall()
                approved=c.execute("SELECT q.id,q.place,q.member_id,q.decision_note,COALESCE(q.communication_lang,q.lang) communication_lang,n.state email_state,n.diagnostic email_diagnostic FROM owner_claims q LEFT JOIN owner_approval_email n ON n.claim_id=q.id WHERE q.status='approved' ORDER BY q.updated DESC LIMIT 500").fetchall()
                taken={r['place'] for r in c.execute("SELECT place FROM owner_claims WHERE status='approved'").fetchall()}
                proposals=c.execute("SELECT p.id,p.kind,p.body,p.status,q.place FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE p.status IN ('pending','accepted') AND q.status='approved' ORDER BY p.created LIMIT 200").fetchall()
            return private(render_template_string(MOD_HTML,style=STYLE,csrf=csrf(),places=places,pending=pending,approved=approved,taken=taken,proposals=proposals,mod_error=message,mod_error_id=str(ident),mod_draft=draft or {},demo_slug=DEMO_SLUG,demo_available=time.time()<DEMO_EXPIRES),code)
        if request.method=='GET':return queue_page()
        guard()
        if not rate('owner-mod:'+request.remote_addr,120):abort(429)
        ident=request.form.get('id','');kind=request.form.get('kind');status=request.form.get('status');note=request.form.get('note','').strip()
        if not ident.isdecimal() or len(ident)>18 or len(note)>1000: return queue_page('The request could not be processed. Check the information and try again.',400)
        def invalid(message,code=400):
            return queue_page(message,code,ident,{k:request.form.get(k,'')[:1000] for k in ('method','verification_source','note','source_checked','authority_checked','verified','applicant_message')})
        with db() as c:
            lock(c)
            if kind=='claim':
                row=c.execute("SELECT id,place,status,member_id FROM owner_claims WHERE id=%s FOR UPDATE",(int(ident),)).fetchone()
                if not row:abort(404)
                if status=='approve_demo':
                    # Explicit moderator-only simulation, strictly confined to
                    # the expiring fictional fixture. Never grants real access.
                    if row['place']!=DEMO_SLUG:abort(403)
                    if time.time()>=DEMO_EXPIRES:return invalid('This private test has expired.',409)
                    if row['status']!='pending':return invalid('The test request is no longer pending.',409)
                    claimant=c.execute('SELECT verified FROM member WHERE id=%s',(row['member_id'],)).fetchone()
                    if not claimant or not claimant['verified']:return invalid('The test account must have a verified email first.',409)
                    active=c.execute("SELECT id,status FROM owner_claims WHERE place=%s AND status IN ('pending','approved')",(DEMO_SLUG,)).fetchall()
                    if len(active)!=1 or active[0]['id']!=row['id'] or active[0]['status']!='pending':return invalid('The fictional test has no unique pending request.',409)
                    c.execute("UPDATE owner_claims SET status='approved',decision_note=%s,updated=now() WHERE id=%s AND place=%s AND status='pending'",('PRIVATE DEMONSTRATION ONLY — simulated owner verification',int(ident),DEMO_SLUG))
                    enqueue(c,int(ident),places,email_sender)
                    c.execute("INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)",(ident,'owner_demo_claim','approved'))
                    return redirect('/moderation/owners',303)
                elif status=='approved':
                    if row['place']==DEMO_SLUG:return invalid('This is a fictional test. Use the Simulate test approval button; real-business verification is not required.')
                    method=request.form.get('method')
                    if row['status']!='pending':return invalid('The request is no longer pending. Refresh and review its status.',409)
                    if method not in ('official_web_challenge','official_contact'):return invalid('Select the verification method before approving.')
                    if request.form.get('verified')!='yes' or request.form.get('source_checked')!='yes' or request.form.get('authority_checked')!='yes':return invalid('Confirm all three verification checks before granting access.')
                    if not 40<=len(note)<=500:return invalid('Enter a verification record of 40 to 500 characters explaining how you verified the claimant’s authority.')
                    try:source=claim_link(request.form.get('verification_source',''))
                    except InvalidClaim:return invalid('Enter a valid independent public business source URL.')
                    if not source or len(source)>400:return invalid('Enter the independently confirmed public business source URL.')
                    if row['place'] not in places:return invalid('The establishment is no longer available.',409)
                    claimant=c.execute('SELECT verified FROM member WHERE id=%s',(row['member_id'],)).fetchone()
                    if not claimant or not claimant['verified']:return invalid('The claimant must have a verified account before approval.',409)
                    if c.execute("SELECT id FROM owner_claims WHERE place=%s AND status='approved'",(row['place'],)).fetchone():return invalid('Another verified representative holds management access. Resolve the ownership conflict first.',409)
                    note=method+' | Independently identified source: '+source+' | '+note
                elif status=='request_info':
                    if row['status']!='pending':abort(409)
                    try:message=claim_text(request.form.get('applicant_message',''),15,800,True)
                    except InvalidClaim:return invalid('Enter a message of at least 15 characters explaining what additional information is needed.')
                    c.execute("UPDATE owner_claims SET decision_note=%s,updated=now() WHERE id=%s",('INFO_REQUEST: '+message,int(ident)))
                    c.execute("INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)",(ident,'owner_claim_info_requested','pending'))
                    return redirect('/moderation/owners',303)
                elif status=='rejected':
                    if row['status']!='pending':abort(409)
                    if len(note)<15:return invalid('Enter a short private reason for rejecting this request (at least 15 characters).')
                elif status=='revoked':
                    if row['status']!='approved' or len(note)<10:abort(400)
                    c.execute("UPDATE owner_proposals SET status='withdrawn',updated=now() WHERE claim_id=%s AND status IN ('pending','accepted')",(int(ident),))
                else:abort(400)
                c.execute("UPDATE owner_claims SET status=%s,decision_note=%s,updated=now() WHERE id=%s",(status,note,int(ident)))
                if status=='approved':enqueue(c,int(ident),places,email_sender)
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


