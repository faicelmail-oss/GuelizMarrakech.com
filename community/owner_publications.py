"""Public business publications, independently moderated, revocable and date-aware."""
import json,re,secrets
from datetime import datetime,date,timedelta,timezone
from decimal import Decimal,InvalidOperation
from urllib.parse import urlencode
from flask import abort,request,render_template_string,redirect,jsonify
from owner_workspace import approved_owner,plain,public_url,Invalid,LANGS,HOME,LEGACY
SCHEMA="""
CREATE TABLE IF NOT EXISTS owner_publications (
 id text PRIMARY KEY, claim_id bigint NOT NULL REFERENCES owner_claims(id) ON DELETE CASCADE,
 place text NOT NULL, kind text NOT NULL CHECK(kind IN ('menu','event','offer','announcement')),
 lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')), payload text NOT NULL,
 photo_id text REFERENCES photos(id) ON DELETE SET NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn')),
 revision text NOT NULL, start_day text NOT NULL, end_day text NOT NULL,
 created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS owner_publications_live ON owner_publications(place,status,end_day);
"""
KINDS=('menu','event','offer','announcement')
# Morocco's current legal offset; keep this consistent with the site's event clock and official pharmacy roster.
def local_today():return datetime.now(timezone.utc).date()
def clock(v):
 if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',v):raise Invalid('time')
 return v
def iso(v):
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise Invalid('date')
 try:return date.fromisoformat(v)
 except ValueError:raise Invalid('date')
def amount(v):
 if not re.fullmatch(r'[0-9]{1,6}(?:[.,][0-9]{1,2})?',v):raise Invalid('price')
 try:d=Decimal(v.replace(',','.'))
 except InvalidOperation:raise Invalid('price')
 if not d.is_finite() or d<0:raise Invalid('price')
 return format(d.normalize(),'f')
def normalize(form,today=None,existing=None):
 today=today or local_today()
 k=form.get('kind',''); lang=form.get('lang','')
 if k not in KINDS or lang not in LANGS:raise Invalid('type')
 a=iso(form.get('start_day','')); b=iso(form.get('end_day',''))
 if (a<today and (not existing or a.isoformat()!=existing['start_day'])) or b<max(a,today) or b>today+timedelta(days=366):raise Invalid('date')
 if k=='event' and b>a+timedelta(days=30):raise Invalid('date')
 if k=='offer' and b>a+timedelta(days=90):raise Invalid('date')
 p={'title':plain(form.get('title',''),4,100),'body':plain(form.get('body',''),15,1800,True)}
 if form.get('url'):p['url']=public_url(form['url'])[0]
 if form.get('price'):
  if k not in ('event','offer'):raise Invalid('price')
  mode=form.get('price_mode','')
  if mode not in ('fixed','from'):raise Invalid('price')
  p['price']=amount(form['price']);p['price_mode']=mode
 if k=='event':
  if form.get('start_time'):p['start_time']=clock(form['start_time'])
  if form.get('end_time'):
   if 'start_time' not in p:raise Invalid('time')
   p['end_time']=clock(form['end_time'])
   if a==b and p['end_time']<=p['start_time']:raise Invalid('time')
 elif form.get('start_time') or form.get('end_time'):raise Invalid('time')
 if k=='menu':
  items=[]
  for line in form.get('items','').strip().splitlines():
   if not line.strip():continue
   n,sep,s=line.rpartition('|')
   if not sep:raise Invalid('menu')
   items.append({'name':plain(n,1,100),'price':amount(s.strip())})
  if len(items)>25 or (not items and not p.get('url')):raise Invalid('menu')
  p['items']=items
 elif form.get('items','').strip():raise Invalid('menu')
 return k,lang,a.isoformat(),b.isoformat(),json.dumps(p,ensure_ascii=False,separators=(',',':'))
COPY={
 'en':['Business publications','Menus','Events','Offers','Announcements','Create a publication','Title','Description','Language of content','Starts on','Ends on','Start time','End time','Price (MAD, optional)','Fixed price','From','Official menu or booking link (optional)','Menu items: one per line, name | price (MAD)','Submit for review','Your publications','No publications yet.','Edit','Withdraw','Awaiting review','Published','Rejected','Withdrawn','Changes require moderation before appearing on the public profile.','Back to workspace','Official business publication','View business profile','Published by a verified representative','This publication has expired.','Open official link','Invalid details. Check the fields and dates.','Business updates','Original language','No longer available.','Event time is local Marrakech time.','Only public business information. Do not enter private details.'],
 'fr':['Publications professionnelles','Menus','Événements','Offres','Annonces','Créer une publication','Titre','Description','Langue du contenu','Date de début','Date de fin','Heure de début','Heure de fin','Prix (MAD, facultatif)','Prix fixe','À partir de','Lien officiel du menu ou de réservation (facultatif)','Un plat par ligne : nom | prix (MAD)','Envoyer pour validation','Vos publications','Aucune publication pour le moment.','Modifier','Retirer','En attente','Publiée','Refusée','Retirée','Les modifications sont vérifiées avant de paraître sur la fiche publique.','Retour à l’espace professionnel','Publication de l’établissement','Voir la fiche','Publication d’un représentant vérifié','Cette publication est terminée.','Consulter le lien officiel','Vérifiez les informations et les dates.','Actualités de l’établissement','Langue d’origine','Publication indisponible.','Les heures correspondent à l’heure de Marrakech.','Informations professionnelles publiques uniquement. Ne saisissez aucune donnée privée.'],
 'es':['Publicaciones profesionales','Cartas','Eventos','Ofertas','Anuncios','Crear una publicación','Título','Descripción','Idioma del contenido','Fecha de inicio','Fecha de fin','Hora de inicio','Hora de fin','Precio (MAD, opcional)','Precio fijo','Desde','Enlace oficial a la carta o reserva (opcional)','Un plato por línea: nombre | precio (MAD)','Enviar para revisión','Tus publicaciones','Aún no hay publicaciones.','Editar','Retirar','Pendiente','Publicada','Rechazada','Retirada','Los cambios se revisan antes de aparecer en la ficha pública.','Volver al espacio profesional','Publicación del establecimiento','Ver el establecimiento','Publicado por un representante verificado','Esta publicación ha finalizado.','Consultar el enlace oficial','Comprueba la información y las fechas.','Novedades del establecimiento','Idioma original','Publicación no disponible.','Las horas corresponden a Marrakech.','Solo información profesional pública. No incluyas datos privados.'],
 'ar':['منشورات المؤسسة','القوائم','الفعاليات','العروض','الإعلانات','إنشاء منشور','العنوان','الوصف','لغة المحتوى','تاريخ البداية','تاريخ النهاية','وقت البداية','وقت النهاية','السعر (درهم، اختياري)','سعر ثابت','ابتداء من','رابط القائمة أو الحجز الرسمي (اختياري)','طبق واحد في كل سطر: الاسم | السعر (درهم)','إرسال للمراجعة','منشوراتك','لا توجد منشورات بعد.','تعديل','سحب','قيد المراجعة','منشور','مرفوض','مسحوب','تراجع التعديلات قبل ظهورها على صفحة المؤسسة.','العودة إلى فضاء المهنيين','منشور المؤسسة','عرض صفحة المؤسسة','منشور من ممثل تم التحقق منه','انتهت مدة هذا المنشور.','فتح الرابط الرسمي','تحقق من المعلومات والتواريخ.','مستجدات المؤسسة','اللغة الأصلية','المنشور غير متاح.','الأوقات بتوقيت مراكش.','معلومات مهنية عامة فقط. لا تدخل بيانات خاصة.']}
PHOTO_COPY={'en':['Cover photo (optional)','Choose from your approved business photos. Upload new posters in your business workspace first.','No photo'],'fr':['Image (facultative)','Choisissez une photo professionnelle validée. Pour ajouter une affiche, utilisez d’abord votre espace professionnel.','Sans image'],'ar':['صورة الغلاف (اختيارية)','اختر صورة مؤسستك معتمدة. أضف الملصقات أولاً من فضاء المهنيين.','بدون صورة'],'es':['Foto de portada (opcional)','Elige una foto aprobada del negocio. Sube nuevos carteles desde el espacio profesional.','Sin foto']}
STATUS={'pending':23,'approved':24,'rejected':25,'withdrawn':26}
JOIN=" FROM owner_publications p JOIN owner_claims c ON c.id=p.claim_id AND c.place=p.place AND c.status='approved' JOIN member m ON m.id=c.member_id AND m.verified=true "
COLS="p.id,p.place,p.kind,p.lang,p.payload,p.status,p.revision,p.start_day,p.end_day, CASE WHEN EXISTS (SELECT 1 FROM photos ph JOIN photo_attribution pa ON pa.photo_id=ph.id WHERE ph.id=p.photo_id AND pa.claim_id=p.claim_id AND ph.place=p.place AND ph.status='approved') THEN p.photo_id ELSE NULL END photo_id"
def materialize(r,places,lang,include_private=False):
 t={k:r[k] for k in ('id','place','kind','lang','start_day','end_day')}
 t.update(json.loads(r['payload']));t['business']=places[r['place']];t['url_detail']='/owner/publication/'+r['id']+'?lang='+lang
 if r.get('photo_id'):t['photo_id']=r['photo_id'];t['photo_url']='/api/photos/'+r['photo_id']
 if include_private:t.update(status=r['status'],revision=r['revision'])
 return t

def install(app,db,places,csrf,rate,member,is_moderator,site,enabled):
 def locale():
  l=request.args.get('lang','fr');return l if l in LANGS else 'fr'
 def guard():
  if request.headers.get('Origin') not in {site,request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
 def headers(html,status=200,private=True):
  return html,status,{'Cache-Control':'no-store, private' if private else 'no-store','X-Robots-Tag':'noindex,nofollow' if private else 'noindex,follow','Referrer-Policy':'no-referrer'}
 def target(id):
  if not re.fullmatch(r'[A-Za-z0-9_-]{20,80}',id):abort(404)
  return id
 def public_rows(place=None):
  lang=locale();today=local_today().isoformat()
  with db() as c:
   args=[today];sql='SELECT '+COLS+JOIN+"WHERE p.status='approved' AND p.end_day>=%s"
   if place:sql+=' AND p.place=%s';args.append(place)
   else:sql+=" AND p.start_day<=%s AND p.kind IN ('event','offer','announcement')";args.append(today)
   rows=c.execute(sql+' ORDER BY p.start_day DESC,p.updated DESC LIMIT 50',tuple(args)).fetchall()
  return [materialize(r,places,lang) for r in rows if r['place'] in places]
 @app.get('/api/publications')
 def public_business_updates():return jsonify(publications=public_rows())
 @app.get('/api/places/<slug>/publications')
 def public_place_publications(slug):
  if slug not in places:abort(404)
  return jsonify(publications=public_rows(slug))
 @app.get('/owner/publication/<ident>')
 def publication_detail(ident):
  lang=locale();today=local_today().isoformat();target(ident)
  with db() as c:r=c.execute('SELECT '+COLS+JOIN+"WHERE p.id=%s AND p.status='approved'",(ident,)).fetchone()
  if not r or r['place'] not in places:abort(404)
  p=materialize(r,places,lang)
  return headers(render_template_string(DETAIL,t=COPY[lang],lang=lang,p=p,kind=KINDS.index(p['kind'])+1,expired=p['end_day']<today,profile=LEGACY[lang]+p['place']+'/',home=HOME[lang]),private=False)
 @app.route('/owner/publications',methods=['GET','POST'])
 def owner_publications():
  slug=request.args.get('place','');lang=locale();t=COPY[lang]
  if slug not in places:abort(404)
  m=member()
  if not m or not m.get('verified'):abort(403)
  base='/owner/publications?'+urlencode({'place':slug,'lang':lang})
  kind=request.args.get('kind','event');kind=kind if kind in KINDS else 'event'
  error='';edit=None
  with db() as c:
   c.execute('SELECT pg_advisory_xact_lock(903783)')
   claim=approved_owner(c,m['id'],slug)
   if not claim:abort(403)
   photos=c.execute("SELECT ph.id FROM photos ph JOIN photo_attribution pa ON pa.photo_id=ph.id WHERE ph.status='approved' AND ph.place=%s AND ph.member_id=%s AND pa.claim_id=%s ORDER BY ph.created DESC LIMIT 40",(slug,m['id'],claim['id'])).fetchall()
   photo_ids={x['id'] for x in photos}
   if request.method=='POST':
    guard()
    if not enabled:abort(503)
    if not rate('owner-publication:'+str(m['id']),40):abort(429)
    action=request.form.get('action','save');ident=request.form.get('id','')
    current=None
    if ident:
     target(ident)
     current=c.execute('SELECT '+COLS+' FROM owner_publications p WHERE p.id=%s AND p.claim_id=%s AND p.place=%s FOR UPDATE',(ident,claim['id'],slug)).fetchone()
     if not current:abort(404)
     if not secrets.compare_digest(request.form.get('revision',''),current['revision']) or current['status']=='withdrawn':abort(409)
    if action=='withdraw' and current:
     c.execute("UPDATE owner_publications SET status='withdrawn',revision=%s,updated=now() WHERE id=%s",(secrets.token_urlsafe(24),ident))
     return redirect(base,303)
    if action!='save':abort(400)
    try:
     k,l,a,b,p=normalize(request.form,existing=current)
     ph=request.form.get('photo_id') or None
     if ph and ph not in photo_ids:raise Invalid('photo')
    except Invalid:
     error=t[34];kind=request.form.get('kind','event');kind=kind if kind in KINDS else 'event'
     edit=dict(request.form);edit['lang']=request.form.get('lang',lang);edit['id']=ident
    else:
     revision=secrets.token_urlsafe(24)
     if current:
      c.execute("UPDATE owner_publications SET kind=%s,lang=%s,start_day=%s,end_day=%s,payload=%s,photo_id=%s,status='pending',revision=%s,updated=now() WHERE id=%s",(k,l,a,b,p,ph,revision,ident))
     else:
      n=c.execute("SELECT COUNT(*) n FROM owner_publications WHERE claim_id=%s AND status IN ('pending','approved') AND end_day>=%s",(claim['id'],local_today().isoformat())).fetchone()['n']
      if n>=30:abort(429)
      c.execute("INSERT INTO owner_publications(id,claim_id,place,kind,lang,start_day,end_day,payload,photo_id,revision) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(secrets.token_urlsafe(24),claim['id'],slug,k,l,a,b,p,ph,revision))
     return redirect(base,303)
   rows=c.execute('SELECT '+COLS+' FROM owner_publications p WHERE p.claim_id=%s AND p.place=%s ORDER BY p.updated DESC LIMIT 100',(claim['id'],slug)).fetchall()
  entries=[materialize(r,places,lang,True) for r in rows]
  if request.method=='GET' and request.args.get('edit'):
   edit=next((x for x in entries if x['id']==request.args['edit'] and x['status']!='withdrawn'),None)
   if not edit:abort(404)
   kind=edit['kind'];edit['items']='\n'.join(x['name']+' | '+x['price'] for x in edit.get('items',[]))
  form=edit or {'lang':lang,'start_day':local_today().isoformat(),'end_day':local_today().isoformat()}
  return headers(render_template_string(OWNER,t=t,lang=lang,place=slug,name=places[slug],base=base,kind=kind,kinds=KINDS,form=form,entries=entries,csrf=csrf(),error=error,status=STATUS,enabled=enabled,home=HOME[lang],photos=photos,photo_label=PHOTO_COPY[lang]),400 if error else 200)
 @app.route('/moderation/publications',methods=['GET','POST'])
 def moderate_publications():
  if not is_moderator():abort(403)
  if request.method=='POST':
   guard()
   if not rate('mod-publications:'+str(request.remote_addr),120):abort(429)
   ident=target(request.form.get('id',''));decision=request.form.get('status','')
   if decision not in ('approved','rejected'):abort(400)
   with db() as c:
    c.execute('SELECT pg_advisory_xact_lock(903783)')
    r=c.execute('SELECT '+COLS+JOIN+'WHERE p.id=%s FOR UPDATE',(ident,)).fetchone()
    if not r:abort(404)
    if not secrets.compare_digest(request.form.get('revision',''),r['revision']):abort(409)
    if r['status']!='pending' and not (r['status']=='approved' and decision=='rejected'):abort(409)
    if decision=='approved' and r['end_day']<local_today().isoformat():abort(409)
    c.execute('UPDATE owner_publications SET status=%s,revision=%s,updated=now() WHERE id=%s',(decision,secrets.token_urlsafe(24),ident))
    c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(ident,'owner_publication',decision))
   return redirect('/moderation/publications',303)
  with db() as c:rows=c.execute('SELECT '+COLS+JOIN+"WHERE p.status IN ('pending','approved') ORDER BY CASE WHEN p.status='pending' THEN 0 ELSE 1 END,p.updated DESC LIMIT 200").fetchall()
  return headers(render_template_string(MOD,rows=[materialize(r,places,'en',True) for r in rows if r['place'] in places],csrf=csrf()))

SHELL='''<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><meta name="robots" content="{{robots}}"><title>{{p.title if p else t[0]}} · Guéliz Marrakech</title><link rel="icon" href="/assets/gueliz-icon.svg"><link rel="stylesheet" href="/assets/editorial.css"><style>
*{box-sizing:border-box}body{margin:0;color:#192725;background:white;font:16px/1.6 Manrope,Arial,sans-serif}main{max-width:970px;margin:auto;padding:20px clamp(18px,4vw,48px) 65px}.mast{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #dfe5df;padding:0 0 16px;gap:12px}.brand{display:flex;align-items:center;gap:8px;font-size:26px;font-weight:900;color:#192725;letter-spacing:-.06em;text-decoration:none}.brand img{width:30px;height:30px}.back{color:#315d4d;font-size:.88rem;font-weight:750;text-decoration:underline}h1{font-size:clamp(2rem,4vw,3rem);line-height:1.13;letter-spacing:-.045em;margin:28px 0 10px}h2{font-size:1.4rem;margin:10px 0}p{white-space:pre-wrap;overflow-wrap:anywhere}.place{font-weight:bold;color:#315d4d}.tabs{display:flex;flex-wrap:wrap;border-bottom:1px solid #dfe4df;margin:22px 0 25px}.tabs a{padding:10px 18px;font-weight:750;text-decoration:none;color:#36453e}.tabs a[aria-current=page]{border-bottom:3px solid #e34d3a;color:#192725}.layout{display:grid;grid-template-columns:1.4fr 1fr;gap:35px}.form label{display:block;font-weight:700;font-size:.88rem;margin:0 0 13px}.form input,.form select,.form textarea{display:block;width:100%;margin-top:5px;border:1px solid #b8c5bd;border-radius:4px;padding:10px;min-height:44px;background:white;color:#192725;font:inherit}.form textarea{min-height:110px;resize:vertical}.pair{display:grid;grid-template-columns:1fr 1fr;gap:13px}.btn{display:inline-flex;min-height:44px;align-items:center;padding:11px 20px;border:1px solid #192725;border-radius:4px;background:#192725;color:white;font:inherit;font-weight:700;cursor:pointer;text-decoration:none}.btn.secondary{background:white;color:#192725}.notice{font-size:.87rem;color:#59675f}.entry{padding:15px 0;border-bottom:1px solid #dfe5df}.entry h3{margin:0;line-height:1.35}.entry small{color:#566a61}.entry-actions{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:8px}.entry-actions a,.entry-actions button{background:transparent;color:#315d4d;border:0;text-decoration:underline;font:inherit;font-weight:700;cursor:pointer;padding:7px 0}.entry-actions form{margin:0}.tag{font-weight:750;color:#315d4d;font-size:.8rem;text-transform:uppercase;letter-spacing:.04em}.detail{max-width:680px;margin:26px auto}.rows{border-top:1px solid #dfe5df;margin:20px 0}.line{display:flex;justify-content:space-between;gap:18px;border-bottom:1px solid #dfe5df;padding:12px 0}.line span:last-child{white-space:nowrap;font-weight:700}.error{color:#a73527;font-weight:750}.verified{display:inline-block;color:#315d4d;border:1px solid #c9d9cc;padding:5px 10px;font-size:.8rem;font-weight:750}a:focus-visible,button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{outline:2px solid #da4e36;outline-offset:3px}@media(max-width:720px){.layout{grid-template-columns:1fr;gap:24px}.tabs a{padding:10px 12px}.pair{grid-template-columns:1fr}main{padding-top:15px}}
</style></head><body><main><header class="mast"><a class="brand" href="{{home}}"><img src="/assets/gueliz-icon.svg" alt="">guéliz.</a>''';
OWNER=SHELL.replace('{{robots}}','noindex,nofollow')+'''<a class="back" href="/owner/workspace?lang={{lang}}&amp;place={{place}}">{{t[28]}}</a></header><h1>{{t[0]}}</h1><p class="place">{{name}}</p><p class="notice">{{t[27]}}</p>
<nav class="tabs">{% for k in kinds %}<a href="{{base}}&amp;kind={{k}}" {% if kind==k %}aria-current="page"{% endif %}>{{t[loop.index]}}</a>{% endfor %}</nav>
<div class="layout"><section><h2>{{t[21] if form.id else t[5]}}</h2>{% if error %}<p role="alert" class="error">{{error}}</p>{% endif %}{% if enabled %}<form method="post" class="form" action="{{base}}">
<input name="csrf" type="hidden" value="{{csrf}}"><input name="kind" type="hidden" value="{{kind}}"><input name="id" type="hidden" value="{{form.id or ''}}"><input name="revision" type="hidden" value="{{form.revision or ''}}">
<label>{{t[6]}}<input name="title" value="{{form.title or ''}}" maxlength="100" minlength="4" required></label>
<label>{{t[7]}}<textarea name="body" maxlength="1800" minlength="15" required>{{form.body or ''}}</textarea></label>
<label>{{t[8]}}<select name="lang">{% for l,n in [('fr','Français'),('en','English'),('ar','العربية'),('es','Español')] %}<option value="{{l}}" {% if l==form.lang %}selected{% endif %}>{{n}}</option>{% endfor %}</select></label>
<div class="pair"><label>{{t[9]}}<input type="date" name="start_day" value="{{form.start_day or ''}}" required></label><label>{{t[10]}}<input type="date" name="end_day" value="{{form.end_day or ''}}" required></label></div>
{% if kind=='event' %}<div class="pair"><label>{{t[11]}}<input type="time" name="start_time" value="{{form.start_time or ''}}"></label><label>{{t[12]}}<input type="time" name="end_time" value="{{form.end_time or ''}}"></label></div><p class="notice">{{t[38]}}</p>{% endif %}
{% if kind in ('offer','event') %}<div class="pair"><label>{{t[13]}}<input name="price" inputmode="decimal" maxlength="9" value="{{form.price or ''}}"></label><label>{{t[14]}} / {{t[15]}}<select name="price_mode"><option value="fixed">{{t[14]}}</option><option value="from" {% if form.price_mode=='from' %}selected{% endif %}>{{t[15]}}</option></select></label></div>{% endif %}
{% if kind=='menu' %}<label>{{t[17]}}<textarea name="items" maxlength="3000">{{form.get('items','')}}</textarea></label>{% endif %}
<fieldset style="border:0;padding:0;margin:0 0 15px"><legend style="font-weight:750">{{photo_label[0]}}</legend><p class="notice">{{photo_label[1]}}</p><div style="display:flex;flex-wrap:wrap;gap:12px"><label style="display:flex;align-items:center;gap:4px"><input style="width:auto;min-height:0;margin:0" type="radio" name="photo_id" value="" {% if not form.photo_id %}checked{% endif %}>{{photo_label[2]}}</label>{% for ph in photos %}<label><input style="width:auto;min-height:0" type="radio" name="photo_id" value="{{ph.id}}" {% if form.photo_id==ph.id %}checked{% endif %}><img src="/api/photos/{{ph.id}}" alt="{{photo_label[0]}} {{loop.index}}" loading="lazy" style="width:92px;height:72px;object-fit:contain;display:block"></label>{% endfor %}</div></fieldset><label>{{t[16]}}<input type="url" name="url" maxlength="500" value="{{form.url or ''}}"></label><p class="notice">{{t[39]}}</p><button class="btn">{{t[18]}}</button></form>{% endif %}</section>
<aside><h2>{{t[19]}}</h2>{% for e in entries %}<article class="entry"><h3>{{e.title}}</h3><small>{{t[kinds.index(e.kind)+1]}} · {{t[status[e.status]]}} · {{e.start_day}} – {{e.end_day}}</small><div class="entry-actions">{% if e.status!='withdrawn' %}<a href="{{base}}&amp;edit={{e.id}}">{{t[21]}}</a><form method="post" action="{{base}}"><input name="csrf" type="hidden" value="{{csrf}}"><input name="action" type="hidden" value="withdraw"><input name="id" type="hidden" value="{{e.id}}"><input name="revision" type="hidden" value="{{e.revision}}"><button>{{t[22]}}</button></form>{% endif %}{% if e.status=='approved' %}<a href="{{e.url_detail}}">{{t[29]}}</a>{% endif %}</div></article>{% else %}<p class="notice">{{t[20]}}</p>{% endfor %}</aside></div></main></body></html>'''
DETAIL=SHELL.replace('{{robots}}','noindex,follow')+'''<a class="back" href="{{profile}}">{{t[30]}}</a></header><article class="detail"><span class="tag">{{t[kind]}}</span><h1 lang="{{p.lang}}" dir="auto">{{p.title}}</h1><p class="place">{{p.business}}</p><span class="verified">{{t[31]}}</span><p class="notice">{{p.start_day}} – {{p.end_day}}{% if p.start_time %} · {{p.start_time}}{% endif %}{% if p.end_time %} – {{p.end_time}}{% endif %}</p>{% if expired %}<p role="status">{{t[32]}}</p>{% endif %}{% if p.lang!=lang %}<small>{{t[36]}} : {{p.lang|upper}}</small>{% endif %}{% if p.photo_url %}<img src="{{p.photo_url}}" alt="{{p.title}}" style="display:block;width:100%;max-height:620px;object-fit:contain;margin:18px 0">{% endif %}<p lang="{{p.lang}}" dir="auto">{{p.body}}</p>{% if p.price %}<p><strong>{% if p.price_mode=='from' %}{{t[15]}} {% endif %}{{p.price}} MAD</strong></p>{% endif %}{% if p.get('items',[]) %}<div class="rows">{% for item in p.get('items',[]) %}<div class="line"><span dir="auto">{{item.name}}</span><span>{{item.price}} MAD</span></div>{% endfor %}</div>{% endif %}{% if p.url and not expired %}<a class="btn secondary" href="{{p.url}}" target="_blank" rel="noopener noreferrer nofollow">{{t[33]}}</a>{% endif %}</article></main></body></html>'''
MOD='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Business publication moderation</title><style>body{font:16px system-ui;max-width:850px;margin:30px auto;padding:15px;color:#192725}article{border-bottom:1px solid #c9d3cd;padding:20px 0}p{white-space:pre-wrap;overflow-wrap:anywhere}button{padding:12px;font:inherit}</style><a href="/moderation">Moderation home</a><h1>Business publications</h1>{% for r in rows %}<article data-state="{{r.status}}"><strong>{{r.business}} · {{r.kind}} · {{r.lang}} · {{r.status}}</strong><h2>{{r.title}}</h2>{% if r.photo_url %}<img src="{{r.photo_url}}" alt="{{r.title}}" style="max-width:100%;max-height:300px;object-fit:contain">{% endif %}<p>{{r.body}}</p><p>{{r.start_day}} – {{r.end_day}} {{r.start_time or ''}} {{r.end_time or ''}}</p>{% if r.price %}<p>{{r.price_mode}} {{r.price}} MAD</p>{% endif %}{% for item in r.get('items',[]) %}<p>{{item.name}} · {{item.price}} MAD</p>{% endfor %}{% if r.url %}<p><a href="{{r.url}}" rel="noopener noreferrer nofollow">{{r.url}}</a></p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="id" value="{{r.id}}"><input type="hidden" name="revision" value="{{r.revision}}">{% if r.status=='pending' %}<button name="status" value="approved">Approve and publish</button>{% endif %}<button name="status" value="rejected">Reject / remove</button></form></article>{% else %}<p>No publications awaiting review or currently approved.</p>{% endfor %}</html>'''

