"""Transactional business approval emails. The outbox contains only the
verified account's address and localized transactional content; no evidence."""
import json, re, threading, time, urllib.request, urllib.error
from email.utils import parseaddr
from html import escape
from urllib.parse import urlencode
from private_business_demo import SLUG as DEMO_SLUG, EXPIRES as DEMO_EXPIRES
def demo_active():return time.time()<DEMO_EXPIRES

LANGS=('fr','ar','en','es')
OPTIONS=tuple(zip(LANGS,('Français','العربية','English','Español')))
PREF={
'fr':('Langue de communication','Les e-mails relatifs à votre établissement seront envoyés dans cette langue, à l’adresse vérifiée de votre compte.','Enregistrer','Préférence enregistrée.','Paramètres de communication'),
'ar':('لغة التواصل','ستصلك رسائل مؤسستك بهذه اللغة على عنوان البريد الإلكتروني الموثّق لحسابك.','حفظ','تم حفظ التفضيل.','إعدادات التواصل'),
'en':('Preferred communication language','Emails about your establishment will be sent in this language to your verified account email address.','Save preference','Preference saved.','Communication settings'),
'es':('Idioma de comunicación','Los correos sobre tu establecimiento se enviarán en este idioma a la dirección verificada de tu cuenta.','Guardar preferencia','Preferencia guardada.','Configuración de comunicación')}
COPY={
'fr':('Votre demande de gestion a été approuvée','Félicitations !','Votre demande de gestion de la fiche de {name} a été approuvée. Votre accès professionnel est désormais actif.','Vous pouvez consulter votre espace professionnel, proposer des modifications, ajouter des photos et répondre aux avis et aux questions. Les contenus soumis restent soumis à modération.','Accéder à mon espace professionnel','Besoin d’aide ? Contactez support@guelizmarrakech.com.','Ce message automatique ne reçoit pas de réponses.','TEST PRIVÉ — simulation de validation','Cette notification de test concerne uniquement un établissement fictif. Elle ne confirme aucune entreprise réelle.'),
'ar':('تمت الموافقة على طلب إدارة صفحة مؤسستك','تهانينا!','تمت الموافقة على طلبك لإدارة صفحة {name}. أصبح بإمكانك الآن استخدام فضائك المهني.','يمكنك الاطلاع على فضائك المهني واقتراح التعديلات وإضافة الصور والرد على التقييمات والأسئلة. تخضع المحتويات المقدمة للمراجعة قبل نشرها.','الدخول إلى الفضاء المهني','هل تحتاج إلى المساعدة؟ راسل support@guelizmarrakech.com.','هذه رسالة آلية لا تستقبل الردود.','اختبار خاص — محاكاة الموافقة','تخص هذه الرسالة التجريبية مؤسسة وهمية فقط ولا تؤكد اعتماد أي مؤسسة حقيقية.'),
'en':('Your business management request has been approved','Congratulations!','Your request to manage the listing for {name} has been approved. Your business workspace access is now active.','You can access your workspace, propose changes, submit photos, and respond to reviews and questions. Submitted content remains subject to moderation.','Open my business workspace','Need help? Contact support@guelizmarrakech.com.','This is an automated email. Please do not reply.','PRIVATE TEST — simulated approval','This test notification concerns a fictional establishment only. It does not verify a real business.'),
'es':('Se ha aprobado tu solicitud de gestión','¡Enhorabuena!','Se ha aprobado tu solicitud para gestionar la ficha de {name}. Ya tienes acceso a tu espacio profesional.','Puedes acceder a tu espacio, proponer cambios, enviar fotos y responder a reseñas y preguntas. El contenido enviado está sujeto a moderación.','Acceder a mi espacio profesional','¿Necesitas ayuda? Escribe a support@guelizmarrakech.com.','Este mensaje es automático. No respondas a este correo.','PRUEBA PRIVADA — aprobación simulada','Esta notificación de prueba corresponde únicamente a un establecimiento ficticio. No acredita ninguna empresa real.')}
SCHEMA="""
ALTER TABLE owner_claims ADD COLUMN IF NOT EXISTS communication_lang text CHECK(communication_lang IN ('fr','ar','en','es'));
CREATE TABLE IF NOT EXISTS owner_approval_email (
 claim_id bigint PRIMARY KEY REFERENCES owner_claims ON DELETE CASCADE,
 recipient text NOT NULL,
 lang text NOT NULL CHECK(lang IN ('fr','ar','en','es')),
 payload text NOT NULL,
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','accepted','failed','cancelled')),
 attempts integer NOT NULL DEFAULT 0,
 created timestamptz NOT NULL DEFAULT now(),
 next_try timestamptz NOT NULL DEFAULT now(),
 provider_id text NOT NULL DEFAULT '',
 diagnostic text NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS owner_approval_email_due ON owner_approval_email(next_try) WHERE state='queued';
"""
def payload(email,lang,name,slug,demo,sender):
    lang=lang if lang in LANGS else 'fr'
    subject,greeting,body,benefits,cta,helptext,foot,demotitle,demobody=COPY[lang]
    if demo:
        subject=demotitle
    body=body.format(name=name)
    link='https://guelizmarrakech.com/owner/workspace?'+urlencode({'lang':lang,'place':slug})
    lines=[greeting,demobody if demo else '',body,benefits,cta+': '+link,helptext,foot]
    paras=''.join('<p style="font-size:15px;line-height:1.6;margin:14px 0">'+escape(x)+'</p>' for x in [greeting,demobody if demo else '',body,benefits] if x)
    direction='rtl' if lang=='ar' else 'ltr'
    html=f'<!doctype html><html lang="{lang}" dir="{direction}"><body style="margin:0;background:#f4f4f4;font:15px Arial,sans-serif;color:#202524"><table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center" style="padding:24px 12px"><table role="presentation" width="100%" style="max-width:560px;background:#fff;border:1px solid #ddd;border-top:4px solid #ed4e38"><tr><td style="padding:28px"><p style="font-size:28px;font-weight:bold;margin:0">guéliz<span style="color:#ed4e38">.</span></p><p style="font-size:11px;letter-spacing:2px;margin:4px 0 25px">MARRAKECH</p><h1 style="font-size:24px;line-height:1.25">{escape(subject)}</h1>{paras}<p><a href="{escape(link,quote=True)}" style="display:inline-block;background:#202524;color:#fff;text-decoration:none;padding:14px 20px;border-radius:4px;font-weight:bold">{escape(cta)}</a></p><hr style="border:0;border-top:1px solid #ddd;margin:26px 0"><p style="font-size:13px;line-height:1.5">{escape(helptext)}</p><p style="font-size:12px;color:#666">{escape(foot)}</p></td></tr></table></td></tr></table></body></html>'
    return {'from':sender,'to':[email],'subject':'Guéliz Marrakech | '+subject,'text':'\n\n'.join(x for x in lines if x),'html':html}
def enqueue(c,claim_id,places,sender):
    row=c.execute("SELECT q.id,q.place,COALESCE(q.communication_lang,q.lang) lang,q.status,m.email,m.verified FROM owner_claims q JOIN member m ON m.id=q.member_id WHERE q.id=%s",(claim_id,)).fetchone()
    if not row or row['status']!='approved' or not row['verified'] or not row['email'] or row['place'] not in places:return False
    if row['place']==DEMO_SLUG and not demo_active():return False
    lang=row['lang'] if row['lang'] in LANGS else 'fr'
    data=payload(row['email'],lang,places[row['place']],row['place'],row['place']==DEMO_SLUG,sender)
    c.execute("INSERT INTO owner_approval_email(claim_id,recipient,lang,payload) VALUES(%s,%s,%s,%s) ON CONFLICT(claim_id) DO NOTHING",(claim_id,row['email'],lang,json.dumps(data,ensure_ascii=False)))
    return True
def send_one(db,key,sender,logger,send=urllib.request.urlopen):
    # Hold the row lock across the bounded call. If interrupted after provider
    # acceptance, its idempotency key protects the identical stored request.
    with db() as c:
        row=c.execute("""SELECT n.*,q.status claim_status,q.place,m.email current_email,m.verified
          FROM owner_approval_email n JOIN owner_claims q ON q.id=n.claim_id JOIN member m ON m.id=q.member_id
          WHERE n.state='queued' AND n.next_try<=now() ORDER BY n.next_try LIMIT 1 FOR UPDATE OF n SKIP LOCKED""").fetchone()
        if not row:return False
        ident=row['claim_id']
        if row['claim_status']!='approved' or not row['verified'] or row['recipient']!=row['current_email'] or (row['place']==DEMO_SLUG and not demo_active()):
            c.execute("UPDATE owner_approval_email SET state='cancelled',diagnostic='access_or_recipient_changed' WHERE claim_id=%s",(ident,));return True
        if not key or parseaddr(sender)[1].lower()!='noreply@guelizmarrakech.com':
            c.execute("UPDATE owner_approval_email SET state='failed',diagnostic='sender_not_configured' WHERE claim_id=%s",(ident,));logger.warning('Owner approval email %s: sender_not_configured',ident);return True
        age=c.execute("SELECT EXTRACT(EPOCH FROM (now()-created)) age FROM owner_approval_email WHERE claim_id=%s",(ident,)).fetchone()['age']
        if age>=20*3600:
            c.execute("UPDATE owner_approval_email SET state='failed',diagnostic='retry_window_elapsed' WHERE claim_id=%s",(ident,));return True
        # Immutable request body across retries. If sender configuration
        # changed, do not send a different payload under the same key.
        data=json.loads(row['payload'])
        if parseaddr(data['from'])[1].lower()!='noreply@guelizmarrakech.com':
            c.execute("UPDATE owner_approval_email SET state='failed',diagnostic='sender_not_configured' WHERE claim_id=%s",(ident,));return True
        req=urllib.request.Request('https://api.resend.com/emails',data=row['payload'].encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':'GuelizMarrakech/1.0','Idempotency-Key':'owner-approved/'+str(ident)},method='POST')
        try:
            with send(req,timeout=12) as res: result=json.loads(res.read(4096))
            provider_id=result.get('id')
            if not isinstance(provider_id,str) or not re.fullmatch(r'[a-zA-Z0-9-]{10,100}',provider_id):raise ValueError('invalid_response')
            c.execute("UPDATE owner_approval_email SET state='accepted',attempts=attempts+1,provider_id=%s,diagnostic='' WHERE claim_id=%s",(provider_id,ident))
            logger.info('Owner approval email accepted by provider for request %s',ident)
        except (urllib.error.URLError,TimeoutError,ValueError,OSError) as exc:
            code=getattr(exc,'code',0)
            retry=code in (0,409,429) or code>=500
            attempts=row['attempts']+1
            state='queued' if retry and attempts<5 else 'failed'
            reason='provider_http_'+str(code) if code else 'network_or_response'
            c.execute("UPDATE owner_approval_email SET state=%s,attempts=attempts+1,next_try=now()+(%s * interval '1 minute'),diagnostic=%s WHERE claim_id=%s",(state,min(60,2**attempts),reason,ident))
            logger.warning('Owner approval email %s: %s (%s)',ident,reason,state)
        return True
def install_worker(app,db,places,key,sender):
    # Existing private demo was approved before the email feature existed;
    # queue it once if the owner is still verified and the fixture is active.
    if demo_active():
        with db() as c:
            for r in c.execute("SELECT id FROM owner_claims WHERE place=%s AND status='approved'",(DEMO_SLUG,)).fetchall():
                enqueue(c,r['id'],places,sender)
    def loop():
        while True:
            try:
                for _ in range(10):
                    if not send_one(db,key,sender,app.logger):break
            except Exception:
                app.logger.warning('Owner approval email queue temporarily unavailable')
            time.sleep(20)
    # Start once per serving process, including preloaded Gunicorn workers.
    started=set()
    lock=threading.Lock()
    @app.before_request
    def start_worker():
        import os
        pid=os.getpid()
        if pid not in started:
            with lock:
                if pid not in started:
                    threading.Thread(target=loop,name='owner-approval-email',daemon=True).start()
                    started.add(pid)
