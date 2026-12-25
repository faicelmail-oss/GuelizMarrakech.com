"""Private public contact and rights-request inbox, protected by existing moderation login."""
import re,secrets
from flask import request,render_template_string,abort,redirect
from urllib.parse import urlencode
SCHEMA="""CREATE TABLE IF NOT EXISTS site_contact (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')), email text NOT NULL, topic text NOT NULL CHECK(topic IN ('general','privacy','rights','content','business')), body text NOT NULL,created timestamptz NOT NULL DEFAULT now(), resolved timestamptz);"""
COPY={
'fr':['Contact','Adresse e-mail','Objet','Votre message','Envoyer','Votre message a bien été reçu.','Retour au site','Message général','Confidentialité et questions juridiques','Exercice de mes droits','Actualisation des informations','Professionnels','N’indiquez pas de mot de passe, de code de récupération ni de document d’identité.','Vérifiez les champs et réessayez.'],
'en':['Contact','Email address','Subject','Your message','Send','Your message has been received.','Back to the website','General question','Privacy and legal inquiries','Exercise my privacy rights','Listing updates and corrections','Business inquiries','Do not include passwords, recovery codes, or identity documents.','Check the fields and try again.'],
'ar':['اتصل بنا','البريد الإلكتروني','الموضوع','رسالتك','إرسال','تم استلام رسالتك.','العودة إلى الموقع','استفسار عام','الخصوصية والاستفسارات القانونية','ممارسة حقوقي','تحديث المعلومات وتصحيحها','استفسارات مهنية','لا ترسل كلمات المرور أو رموز الاسترداد أو وثائق الهوية.','تحقق من الحقول وحاول مرة أخرى.'],
'es':['Contacto','Correo electrónico','Asunto','Tu mensaje','Enviar','Hemos recibido tu mensaje.','Volver al sitio','Consulta general','Privacidad y consultas legales','Ejercicio de mis derechos','Actualizaciones y correcciones','Consultas profesionales','No incluyas contraseñas, códigos de recuperación ni documentos de identidad.','Revisa los campos e inténtalo de nuevo.']}
TOPICS=['general','privacy','rights','content','business']
HTML="""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{{t[0]}} | Guéliz Marrakech</title><style>body{font:16px/1.6 system-ui,sans-serif;color:#172321;max-width:620px;margin:40px auto;padding:0 20px}label{display:block;font-weight:650;margin-top:12px}input,select,textarea{box-sizing:border-box;font:inherit;width:100%;border:1px solid #87938f;padding:10px;border-radius:4px}button{background:#23584e;color:white;font:inherit;padding:12px 24px;border:0;border-radius:3px;margin:16px 0;cursor:pointer}a{color:#23584e}textarea{min-height:180px}h1{font-size:clamp(28px,6vw,42px);line-height:1.15}</style></head><body><main><strong>Guéliz Marrakech</strong><h1>{{t[0]}}</h1>{% if ok %}<p role="status">{{t[5]}}</p>{% else %}{% if error %}<p role="alert">{{t[13]}}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><label>{{t[1]}}<input type="email" name="email" required maxlength="254"></label><label>{{t[2]}}<select name="topic">{% for k in topics %}<option value="{{k}}" {% if k==topic %}selected{% endif %}>{{t[7+loop.index0]}}</option>{% endfor %}</select></label><label>{{t[3]}}<textarea name="body" minlength="10" maxlength="4000" required></textarea></label><p>{{t[12]}}</p><p><a href="{{privacy}}">{{privacy_label}}</a></p><button>{{t[4]}}</button></form>{% endif %}<p><a href="{{back}}">{{t[6]}}</a></p></main></body></html>"""
MOD="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><title>Site contact inbox</title><style>body{font:16px system-ui;max-width:900px;margin:30px auto;padding:20px}article{border-bottom:1px solid #ccc;padding:15px 0}p{white-space:pre-wrap;overflow-wrap:anywhere}button{padding:9px}</style><a href="/moderation">Return to moderation</a><h1>Private contact inbox</h1>{% for r in rows %}<article><strong>{{r.topic}} · {{r.lang}} · {{r.created}}</strong><p>{{r.email}}</p><p>{{r.body}}</p>{% if not r.resolved %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="id" value="{{r.id}}"><button>Mark resolved</button></form>{% else %}<small>Resolved {{r.resolved}}</small>{% endif %}</article>{% else %}<p>No contact messages.</p>{% endfor %}</html>"""
HOSTS={'https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com','https://www.guelizmarrakech.com'}
PATHS={'fr':('/','/confidentialite/','Politique de confidentialité'),'en':('/en/','/en/privacy/','Privacy policy'),'ar':('/ar/','/ar/khususiyya/','سياسة الخصوصية'),'es':('/es/','/es/privacidad/','Política de privacidad')}
def install(app,db,csrf,rate,is_moderator):
    def cleanup(c):c.execute("DELETE FROM site_contact WHERE resolved < now()-interval '180 days'")
    @app.route('/site-contact',methods=['GET','POST'])
    def public_contact():
        lang=request.args.get('lang','fr');lang=lang if lang in COPY else 'fr';t=COPY[lang]
        host=request.args.get('site','');host=host if host in HOSTS else 'https://guelizmarrakech.com'
        back,privacy,label=PATHS[lang];topic=request.args.get('topic','general');topic=topic if topic in TOPICS else 'general'
        def page(ok=False,error=False,status=200):return render_template_string(HTML,lang=lang,t=t,csrf=csrf(),ok=ok,error=error,topic=topic,topics=TOPICS,privacy=host+privacy,privacy_label=label,back=host+back),status,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'no-referrer'}
        if request.method=='GET':return page()
        if request.headers.get('Origin') not in {'https://guelizmarrakech.com','https://www.guelizmarrakech.com','https://gueliz-community.onrender.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
        if not rate('contact:'+request.remote_addr,5):return page(error=True,status=429)
        email=request.form.get('email','').strip();body=request.form.get('body','').strip();topic=request.form.get('topic','')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>254 or not 10<=len(body)<=4000 or topic not in TOPICS:return page(error=True,status=400)
        with db() as c:
            cleanup(c);c.execute('INSERT INTO site_contact(lang,email,topic,body) VALUES(%s,%s,%s,%s)',(lang,email,topic,body))
        return page(ok=True)
    @app.route('/moderation/contact',methods=['GET','POST'])
    def contact_inbox():
        if not is_moderator():return redirect('/moderation',303)
        if request.method=='POST':
            if request.headers.get('Origin') not in {'https://guelizmarrakech.com','https://www.guelizmarrakech.com','https://gueliz-community.onrender.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
            i=request.form.get('id','')
            if not i.isdecimal() or len(i)>18:abort(400)
            with db() as c:c.execute('UPDATE site_contact SET resolved=now() WHERE id=%s AND resolved IS NULL',(int(i),))
            return redirect('/moderation/contact',303)
        with db() as c:
            cleanup(c);rows=c.execute('SELECT id,lang,email,topic,body,created,resolved FROM site_contact ORDER BY (resolved IS NOT NULL),created DESC LIMIT 200').fetchall()
        return render_template_string(MOD,rows=rows,csrf=csrf()),200,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'no-referrer'}
