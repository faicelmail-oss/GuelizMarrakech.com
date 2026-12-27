"""Private verified-business inbox, moderated public review responses."""
import secrets,re,hmac,hashlib
from flask import request,render_template_string,redirect,abort
from itsdangerous import URLSafeSerializer,BadData
from business_qa import valid as valid_reply, CLAIM
from review_details import decode
from urllib.parse import urlencode

SCHEMA="""
CREATE TABLE IF NOT EXISTS owner_review_replies (
 id text PRIMARY KEY,
 reviewer_id bigint NOT NULL,place text NOT NULL,
 claim_id bigint NOT NULL REFERENCES owner_claims(id) ON DELETE CASCADE,
 review_revision text NOT NULL,
 revision text NOT NULL,
 lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),
 body text NOT NULL CHECK(char_length(body) BETWEEN 10 AND 1500),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
 created timestamptz NOT NULL DEFAULT now(),updated timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(reviewer_id,place) REFERENCES reviews(member_id,place) ON DELETE CASCADE,
 UNIQUE(reviewer_id,place,claim_id)
);
CREATE INDEX IF NOT EXISTS owner_review_reply_queue ON owner_review_replies(status,updated);
"""
# Only approved responses to the exact approved review revision, from current verified businesses.
VALID_JOIN="""JOIN reviews r ON r.member_id=a.reviewer_id AND r.place=a.place AND r.revision=a.review_revision
 JOIN owner_claims o ON o.id=a.claim_id AND o.place=a.place
 JOIN member m ON m.id=o.member_id
 WHERE r.status='approved' AND o.status='approved' AND m.verified=true"""
def public_replies(c,p):
 rows=c.execute("SELECT a.reviewer_id,a.body,a.lang,to_char(a.updated,'YYYY-MM-DD') date FROM owner_review_replies a "+VALID_JOIN+" AND a.place=%s AND a.status='approved'",(p,)).fetchall()
 return {x['reviewer_id']:{'body':x['body'],'lang':x['lang'],'date':x['date'],'attribution':'verified_business'} for x in rows}
def member_replies(c,mid):
 rows=c.execute("SELECT a.place,a.body,a.lang,to_char(a.updated,'YYYY-MM-DD') date FROM owner_review_replies a "+VALID_JOIN+" AND a.reviewer_id=%s AND a.status='approved'",(mid,)).fetchall()
 return {x['place']:{'body':x['body'],'lang':x['lang'],'date':x['date'],'attribution':'verified_business'} for x in rows}
COPY={
'fr':['Avis et questions','Gérez les échanges avec vos clients.','Avis','Questions','Votre réponse','Envoyer pour modération','Votre réponse sera revue avant publication.','Aucun avis publié pour le moment.','Aucune question publiée pour le moment.','Espace professionnel','Répondre','Modifier la réponse','En attente','Publiée','Refusée','Réponse enregistrée.','Vérifiez votre réponse (10 à 1 500 caractères, sans données personnelles).','Avis du client','Réponse de l’établissement','Précédent','Suivant','Supprimer ma réponse','Réponse retirée.'],
'en':['Reviews and questions','Manage conversations with your customers.','Reviews','Questions','Your response','Submit for moderation','Your response will be reviewed before publication.','No published reviews yet.','No published questions yet.','Business workspace','Respond','Edit response','Pending','Published','Rejected','Response saved.','Check your response (10–1,500 characters, no personal information).','Customer review','Business response','Previous','Next','Remove my response','Response removed.'],
'ar':['التقييمات والأسئلة','تواصل مع زبائن مؤسستك.','التقييمات','الأسئلة','ردّك','إرسال للمراجعة','سيتم مراجعة ردّك قبل النشر.','لا توجد تقييمات منشورة بعد.','لا توجد أسئلة منشورة بعد.','فضاء المهنيين','الرد','تعديل الرد','قيد المراجعة','منشور','مرفوض','تم حفظ الرد.','تحقق من الرد (10 إلى 1500 حرف، دون معلومات شخصية).','تقييم الزائر','رد المؤسسة','السابق','التالي','حذف ردي','تم حذف الرد.'],
'es':['Reseñas y preguntas','Gestiona las conversaciones con tus clientes.','Reseñas','Preguntas','Tu respuesta','Enviar para revisión','Revisaremos tu respuesta antes de publicarla.','Aún no hay reseñas publicadas.','Aún no hay preguntas publicadas.','Espacio profesional','Responder','Editar respuesta','Pendiente','Publicada','Rechazada','Respuesta guardada.','Revisa tu respuesta (10 a 1500 caracteres, sin datos personales).','Reseña del cliente','Respuesta del establecimiento','Anterior','Siguiente','Eliminar mi respuesta','Respuesta eliminada.']}
VERDICTS={'fr':['Recommande','Avis partagé','Ne recommande pas'],'en':['Recommends','Mixed experience','Does not recommend'],'ar':['ينصح به','تجربة متفاوتة','لا ينصح به'],'es':['Recomienda','Experiencia desigual','No recomienda']}
STATUS={'pending':12,'approved':13,'rejected':14}

def install(app,db,places,csrf,rate,member,is_moderator,site):
 serializer=URLSafeSerializer(app.secret_key,salt='gueliz-review-reply-v1')
 def private(html,status=200):return html,status,{'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'no-referrer'}
 def guard():
  if request.headers.get('Origin') not in {site,request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
 def ref(mid,p,rev):return serializer.dumps([mid,p,rev])
 def mod_token(row):
  # Stale edits, review revision changes and decisions cannot reuse an old approval.
  token='|'.join(str(row[k]) for k in ('id','revision','review_revision','status'))
  return hmac.new(app.secret_key.encode() if isinstance(app.secret_key,str) else app.secret_key,token.encode(),hashlib.sha256).hexdigest()
 @app.route('/owner/engagement',methods=['GET','POST'])
 def owner_engagement():
  p=request.args.get('place','');lang=request.args.get('lang','fr')
  if lang not in COPY:lang='fr'
  tab=request.args.get('tab','reviews')
  if tab not in ('reviews','questions'):tab='reviews'
  if p not in places:abort(404)
  m=member()
  if not m or not m.get('verified'):abort(403)
  try:page=max(1,min(1000,int(request.args.get('page','1'))))
  except ValueError:page=1
  t=COPY[lang];url='/owner/engagement?'+urlencode({'place':p,'lang':lang,'tab':tab,'page':page});msg=''
  with db() as c:
   c.execute('SELECT pg_advisory_xact_lock(903783)')
   claim=c.execute(CLAIM,(m['id'],p)).fetchone()
   if not claim:abort(403)
   if request.method=='POST':
    guard()
    if tab!='reviews':abort(400)
    if not rate('owner-review-reply:'+str(m['id']),30):abort(429)
    try:rid,target,revision=serializer.loads(request.form.get('ref',''))
    except (BadData,ValueError,TypeError):abort(400)
    if target!=p or not isinstance(rid,int) or not isinstance(revision,str):abort(400)
    row=c.execute("SELECT member_id,revision FROM reviews WHERE member_id=%s AND place=%s AND status='approved' FOR UPDATE",(rid,p)).fetchone()
    if not row or row['revision']!=revision:abort(409)
    if request.form.get('action')=='delete':
     c.execute('DELETE FROM owner_review_replies WHERE reviewer_id=%s AND place=%s AND claim_id=%s',(rid,p,claim['id']))
     return redirect(url+'&saved=removed',303)
    val=valid_reply({'body':request.form.get('body'),'lang':lang},1500)
    if not val:msg=t[16]
    else:
     c.execute("""INSERT INTO owner_review_replies(id,reviewer_id,place,claim_id,review_revision,revision,body,lang) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
     ON CONFLICT(reviewer_id,place,claim_id) DO UPDATE SET review_revision=EXCLUDED.review_revision,revision=EXCLUDED.revision,body=EXCLUDED.body,lang=EXCLUDED.lang,status='pending',updated=now()""",(secrets.token_urlsafe(24),rid,p,claim['id'],revision,secrets.token_urlsafe(24),*val))
     return redirect(url+'&saved=yes',303)
   if tab=='reviews':
    rows=c.execute("""SELECT r.member_id,r.revision,r.recommend,r.details,r.body,m.name,to_char(r.created,'YYYY-MM-DD') date,a.body reply_body,a.status reply_status
     FROM reviews r JOIN member m ON m.id=r.member_id LEFT JOIN owner_review_replies a ON a.reviewer_id=r.member_id AND a.place=r.place AND a.claim_id=%s AND a.review_revision=r.revision
     WHERE r.place=%s AND r.status='approved' ORDER BY r.created DESC,r.member_id DESC LIMIT 31 OFFSET %s""",(claim['id'],p,(page-1)*30)).fetchall()
    for r in rows:
     r['ref']=ref(r.pop('member_id'),p,r.pop('revision'));d=decode(r,p)['details'];v=d.get('verdict','recommend' if r['recommend'] else 'not_recommend');r['verdict']=VERDICTS[lang][{'recommend':0,'mixed':1,'not_recommend':2}.get(v,1)];r['headline']=d.get('headline')
   else:
    rows=c.execute("""SELECT q.id,q.body,to_char(q.created,'YYYY-MM-DD') date,a.body reply_body,a.status reply_status FROM business_questions q LEFT JOIN business_answers a ON a.question_id=q.id AND a.claim_id=%s WHERE q.place=%s AND q.status='approved' ORDER BY q.created DESC,q.id DESC LIMIT 31 OFFSET %s""",(claim['id'],p,(page-1)*30)).fetchall()
  if request.args.get('saved')=='yes':msg=t[15]
  if request.args.get('saved')=='removed':msg=t[22]
  return private(render_template_string(HTML,t=t,lang=lang,place=p,name=places[p],tab=tab,rows=rows[:30],has_next=len(rows)>30,page=page,msg=msg,csrf=csrf(),status=STATUS))
 @app.route('/moderation/review-replies',methods=['GET','POST'])
 def moderate_review_replies():
  if not is_moderator():abort(403)
  if request.method=='POST':
   guard()
   if not rate('moderate-review-reply:'+request.remote_addr,120):abort(429)
   ident=request.form.get('id','');decision=request.form.get('status','')
   if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',ident) or decision not in ('approved','rejected'):abort(400)
   with db() as c:
    c.execute('SELECT pg_advisory_xact_lock(903783)')
    r=c.execute('SELECT a.id,a.revision,a.review_revision,a.status,a.body,a.lang FROM owner_review_replies a '+VALID_JOIN+' AND a.id=%s FOR UPDATE OF a,r,o,m',(ident,)).fetchone()
    if not r:abort(404)
    if not secrets.compare_digest(request.form.get('token',''),mod_token(r)):abort(409)
    if r['status']!='pending' and not (r['status']=='approved' and decision=='rejected'):abort(409)
    if decision=='approved' and not valid_reply({'body':r['body'],'lang':r['lang']},1500):abort(400)
    c.execute('UPDATE owner_review_replies SET status=%s,revision=%s,updated=now() WHERE id=%s',(decision,secrets.token_urlsafe(24),ident))
    c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(ident,'owner_review_reply',decision))
   return redirect('/moderation/review-replies',303)
  with db() as c:
   rows=c.execute("SELECT a.id,a.revision,a.review_revision,a.status,a.body,a.lang,a.place,r.body review_body FROM owner_review_replies a "+VALID_JOIN+" AND a.status IN ('pending','approved') ORDER BY a.status DESC,a.updated DESC LIMIT 200").fetchall()
  for r in rows:r['token']=mod_token(r)
  return private(render_template_string(MOD,rows=rows,places=places,csrf=csrf()))
HTML="""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><title>{{t[0]}} · Guéliz Marrakech</title><link rel="stylesheet" href="/assets/editorial.css"><style>
@font-face{font-family:OwnerCairo;src:url('/assets/cairo-display.ttf') format('truetype');font-display:swap}html[lang=ar] body{font-family:OwnerCairo,Arial,sans-serif}body{background:#fff;color:#172321;font-family:Manrope,Arial,sans-serif}.inbox{max-width:1000px;margin:auto;padding:28px 20px 70px}.brand{display:flex;align-items:center;font-size:30px;font-weight:900;letter-spacing:-.08em;gap:8px}.brand i{background:#f7482c;width:9px;height:9px;border-radius:50%;display:inline-block}.head{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #dfe3dd;padding:0 0 18px;gap:12px}.head a:last-child{text-decoration:underline;font-weight:700;font-size:.88rem}h1{font-size:clamp(2rem,4vw,3rem);line-height:1.13;margin:28px 0 10px;letter-spacing:-.04em}.place{font-size:1.05rem;font-weight:750;color:#315d4d;margin-bottom:12px}.nav{display:flex;border-bottom:1px solid #dfe3dd;margin:24px 0}.nav a{font-weight:750;display:flex;align-items:center;gap:10px;padding:13px 22px}.nav a[aria-current=page]{border-bottom:3px solid #f7482c;color:#172321}.nav svg{width:24px;height:24px}.row{display:grid;grid-template-columns:1fr 1fr;gap:28px;padding:24px 0;border-bottom:1px solid #dfe3dd;min-width:0}.row h2{font-size:1.2rem;margin:0 0 7px}.row p{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55}.row small{color:#5d6b64}.row textarea{width:100%;margin-top:8px;min-height:100px;border:1px solid #aeb8b3;border-radius:6px;padding:10px;font:inherit;resize:vertical;box-sizing:border-box}.button{background:#172321;color:#fff;border:0;border-radius:6px;padding:11px 16px;font:inherit;font-weight:750;cursor:pointer;margin-top:8px;min-height:44px}.button.secondary{color:#7b362b;background:white;border:1px solid #aeb8b3}.status{display:inline-block;padding:3px 8px;border:1px solid #d4dfd9;font-size:.8rem;margin-bottom:10px}.notice{font-size:.88rem;color:#59635b}.message{font-weight:750;color:#215b44}.pager{display:flex;justify-content:space-between;gap:20px;margin-top:25px}.pager a{text-decoration:underline;font-weight:750}@media(max-width:650px){.row{grid-template-columns:1fr;gap:12px}.inbox{padding:18px 18px 50px}.nav a{padding:12px 16px}.head a:last-child{font-size:.8rem}.brand{font-size:25px}}:focus-visible{outline:2px solid #f7482c;outline-offset:3px}</style></head>
<body><main class="inbox"><header class="head"><a class="brand" href="/">guéliz<i></i></a><a href="/owner/workspace?lang={{lang}}&amp;place={{place}}">{{t[9]}}</a></header><h1>{{t[0]}}</h1><p class="place">{{name}}</p><p>{{t[1]}}</p>
<nav class="nav"><a href="?place={{place}}&amp;lang={{lang}}&amp;tab=reviews" {% if tab=='reviews' %}aria-current="page"{% endif %}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M4 5h16v12H9l-5 4V5Z"/><path d="M8 9h8M8 13h5"/></svg>{{t[2]}}</a><a href="?place={{place}}&amp;lang={{lang}}&amp;tab=questions" {% if tab=='questions' %}aria-current="page"{% endif %}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 2.8c-1 .4-1 1-1 2.2M12 17v.1"/></svg>{{t[3]}}</a></nav>
<p class="notice">{{t[6]}}</p>{% if msg %}<p role="status" class="message">{{msg}}</p>{% endif %}
{% for r in rows %}<article class="row"><div><h2>{{r.headline or (t[17] if tab=='reviews' else t[3])}}</h2><small>{{r.date}} {% if tab=='reviews' %}· {{r.name}} · {{r.verdict}}{% endif %}</small><p>{{r.body}}</p></div><div>{% if r.reply_status %}<span class="status">{{t[status[r.reply_status]]}}</span>{% endif %}
<form method="post" {% if tab=='questions' %}data-question="{{r.id}}"{% endif %}><input type="hidden" name="csrf" value="{{csrf}}">{% if tab=='reviews' %}<input type="hidden" name="ref" value="{{r.ref}}">{% endif %}<label><strong>{{t[4]}}</strong><textarea name="body" minlength="10" maxlength="1500" required>{{r.reply_body or ''}}</textarea></label><button class="button" type="submit" name="action" value="reply">{{t[5]}}</button>{% if tab=='reviews' and r.reply_status %}<button class="button secondary" type="submit" name="action" value="delete" formnovalidate>{{t[21]}}</button>{% endif %}<p class="notice" role="status"></p></form></div></article>{% else %}<p>{{t[7] if tab=='reviews' else t[8]}}</p>{% endfor %}
<div class="pager">{% if page>1 %}<a href="?place={{place}}&amp;lang={{lang}}&amp;tab={{tab}}&amp;page={{page-1}}">{{t[19]}}</a>{% else %}<span></span>{% endif %}{% if has_next %}<a href="?place={{place}}&amp;lang={{lang}}&amp;tab={{tab}}&amp;page={{page+1}}">{{t[20]}}</a>{% endif %}</div></main>
<script>for(const f of document.querySelectorAll('form[data-question]'))f.addEventListener('submit',async e=>{e.preventDefault();const button=f.querySelector('button');button.disabled=true;const m=f.querySelector('[role=status]');try{const r=await fetch('/api/owner/questions/'+encodeURIComponent(f.dataset.question)+'/answer',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':f.elements.csrf.value},body:JSON.stringify({body:f.elements.body.value,lang:{{lang|tojson}}})});if(!r.ok)throw Error();location.reload()}catch{m.textContent={{t[16]|tojson}};button.disabled=false}})</script></body></html>"""
MOD="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex,nofollow"><title>Business review responses · Moderation</title><style>body{font:16px/1.5 system-ui;max-width:900px;margin:30px auto;padding:0 20px}article{border-top:1px solid #ccc;padding:18px 0}p{white-space:pre-wrap;overflow-wrap:anywhere}button{padding:9px;font:inherit}</style><a href="/moderation">Return to moderation</a><h1>Business review responses</h1><p>Approve only civil, relevant business replies. Reject personal information, harassment or misleading statements.</p>{% for r in rows %}<article data-state="{{r.status}}"><strong>{{places.get(r.place,r.place)}} · {{r.status}}</strong><p>Customer review: {{r.review_body}}</p><p>Business response: {{r.body}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="id" value="{{r.id}}"><input type="hidden" name="token" value="{{r.token}}">{% if r.status=='pending' %}<button name="status" value="approved">Approve</button>{% endif %}<button name="status" value="rejected">Reject / remove</button></form></article>{% else %}<p>No replies awaiting review.</p>{% endfor %}</html>"""

