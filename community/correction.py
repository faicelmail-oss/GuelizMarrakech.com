"""Private correction intake. No login, public posting, or contact details required."""
from flask import request,render_template_string,redirect,abort,session
import re
from urllib.parse import urlencode
from catalog_records import canonical_mavenue_path
PUBLIC_HOSTS={'https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com','https://www.guelizmarrakech.com'}
LANGS={
'fr':('Signaler une erreur','Quelle information doit être corrigée ?','Précisez le détail à corriger. Ne communiquez pas de données personnelles.','Envoyer','Merci. Votre signalement a été transmis pour vérification.','Retour à la fiche','Veuillez décrire la correction en 10 à 2 000 caractères.','Trop de tentatives. Réessayez plus tard.'),
'en':('Report incorrect information','What information needs correcting?','Describe the detail to correct. Please do not include personal information.','Submit','Thank you. Your report has been received for review.','Back to the profile','Please describe the correction in 10 to 2,000 characters.','Too many attempts. Please try again later.'),
'ar':('الإبلاغ عن معلومة غير صحيحة','ما المعلومة التي تحتاج إلى تصحيح؟','وضح المعلومة التي يجب تصحيحها دون مشاركة بيانات شخصية.','إرسال','شكراً لك. تم استلام بلاغك للمراجعة.','العودة إلى الصفحة','يرجى وصف التصحيح في 10 إلى 2000 حرف.','محاولات كثيرة. يرجى المحاولة لاحقاً.'),
'es':('Comunicar un error','¿Qué información debemos corregir?','Indica qué dato hay que corregir. No incluyas información personal.','Enviar','Gracias. Hemos recibido tu aviso para revisarlo.','Volver a la ficha','Describe la corrección en 10 a 2.000 caracteres.','Demasiados intentos. Inténtalo más tarde.')
}
HTML='''<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{{t[0]}} · Guéliz Marrakech</title><style>body{margin:0;color:#172321;background:#fff;font:16px/1.6 system-ui,sans-serif}main{max-width:620px;margin:0 auto;padding:32px 22px 56px}header{font-weight:800;font-size:23px;margin-bottom:32px;letter-spacing:-.7px}h1{font-size:clamp(28px,6vw,42px);line-height:1.13;margin:0 0 12px}h2{font-size:20px;margin:16px 0}.name{font-weight:650;margin-bottom:30px}label{display:block;font-weight:650}textarea{box-sizing:border-box;width:100%;margin:12px 0 18px;font:inherit;padding:12px;border:1px solid #87938f;border-radius:4px;resize:vertical;min-height:155px}button{background:#192c28;color:white;border:0;border-radius:3px;padding:12px 25px;font:inherit;font-weight:700;cursor:pointer}a{color:inherit;text-decoration:underline;text-underline-offset:3px} .error{color:#9e2920} .help{color:#475653;font-size:.95rem} .back{display:inline-block;margin-top:24px} .honeypot{position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden} :focus-visible{outline:2px solid #d94732;outline-offset:3px}</style></head><body><main><header>guéliz <small>Marrakech</small></header><h1>{{t[0]}}</h1><p class="name">{{name}}</p>{% if success %}<p role="status">{{t[4]}}</p>{% else %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="return" value="{{path}}"><input type="hidden" name="lang" value="{{lang}}"><div class="honeypot" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div><label for="correction">{{t[1]}}</label><p class="help">{{t[2]}}</p><textarea id="correction" name="body" minlength="10" maxlength="2000" rows="5" required>{{body}}</textarea>{% if error %}<p class="error" role="alert">{{error}}</p>{% endif %}<button type="submit">{{t[3]}}</button></form>{% endif %}<a class="back" href="{{back}}">{{t[5]}}</a></main></body></html>'''
def route_path(slug,lang,raw):
    # New nested child slugs differ from stable community identities. Use only
    # the exact source-derived canonical path; ignore untrusted return input.
    nested=canonical_mavenue_path(slug,lang)
    if nested:return nested
    # Return only to the same establishment on the fixed public host.
    if len(raw)<220 and re.fullmatch(r'/(?:[a-z0-9-]+/){1,4}',raw) and raw.endswith('/'+slug+'/'):
        return raw
    prefix={'fr':'/etablissement/','en':'/en/place/','ar':'/ar/makan/','es':'/es/establecimiento/'}[lang]
    return prefix+slug+'/'
def install(app, db, places, csrf, rate, fail, site):
    @app.route('/correction/<slug>',methods=['GET','POST'])
    def correction(slug):
        if slug not in places:abort(404)
        lang=request.form.get('lang') if request.method=='POST' else request.args.get('lang')
        if lang not in LANGS:lang='fr'
        t=LANGS[lang]
        path=route_path(slug,lang,(request.form.get('return','') if request.method=='POST' else request.args.get('return','')))
        public=request.args.get('site','')
        public=public if public in PUBLIC_HOSTS else (site if site in PUBLIC_HOSTS else 'https://guelizmarrakech.com')
        success=request.method=='GET' and request.args.get('sent')=='1' and session.pop('correction_sent',None)==slug
        def page(error=None,body='',code=200):
            return render_template_string(HTML,lang=lang,t=t,name=places[slug],csrf=csrf(),path=path,back=public+path,success=success,error=error,body=body),code,{'Cache-Control':'no-store','X-Robots-Tag':'noindex,nofollow'}
        if request.method=='GET':return page()
        import secrets
        if request.headers.get('Origin') not in {site,'https://gueliz-community.onrender.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
        if not rate('correction:'+request.remote_addr,6):return page(t[7],code=429)
        if request.form.get('website',''):abort(400)
        body=request.form.get('body','').strip()
        if not 10<=len(body)<=2000:return page(t[6],body[:2000],400)
        if not rate('correction:global',200):return page(t[7],code=429)
        with db() as c:
            c.execute('INSERT INTO corrections(place,lang,body) VALUES(%s,%s,%s)',(slug,lang,body))
        session['correction_sent']=slug
        return redirect('/correction/'+slug+'?'+urlencode({'lang':lang,'return':path,'site':public,'sent':'1'}),303)
