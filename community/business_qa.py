"""Moderated business questions and verified-owner answers.
All public attributions are anonymous for members and institutional for owners.
"""
import re, secrets, hashlib, hmac, json
from flask import request, jsonify, abort, redirect, render_template_string

SCHEMA = """
CREATE TABLE IF NOT EXISTS business_questions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 member_id bigint NOT NULL REFERENCES member ON DELETE CASCADE,
 place text NOT NULL,
 lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),
 body text NOT NULL CHECK(char_length(body) BETWEEN 10 AND 1000),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
 revision bigint NOT NULL DEFAULT 1,
 created timestamptz NOT NULL DEFAULT now(),
 updated timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS business_questions_place_idx ON business_questions(place,status,created);
CREATE INDEX IF NOT EXISTS business_questions_member_idx ON business_questions(member_id,created);
CREATE TABLE IF NOT EXISTS business_answers (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 question_id bigint NOT NULL REFERENCES business_questions ON DELETE CASCADE,
 claim_id bigint NOT NULL REFERENCES owner_claims ON DELETE CASCADE,
 lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),
 body text NOT NULL CHECK(char_length(body) BETWEEN 10 AND 1500),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
 revision bigint NOT NULL DEFAULT 1,
 created timestamptz NOT NULL DEFAULT now(),
 updated timestamptz NOT NULL DEFAULT now(),
 UNIQUE(question_id,claim_id)
);
CREATE INDEX IF NOT EXISTS business_answers_status_idx ON business_answers(status,created);
"""

LANGS={'fr','en','ar','es'}
# Prevent common direct identifiers and link spam; human moderation still must
# reject indirect identifying details, harassment, private information, etc.
PRIVATE=re.compile(r'(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|(?:https?://|www\.)|(?<!\w)(?:\+?\d[\s().-]*){8,}(?!\w)')
def valid(d, maximum):
 if not isinstance(d,dict):return None
 lang=d.get('lang')
 body=d.get('body')
 if not isinstance(body,str) or not isinstance(lang,str) or lang not in LANGS:return None
 body=body.strip()
 if not 10<=len(body)<=maximum or PRIVATE.search(body) or any(ord(x)<32 and x not in '\n\r\t' for x in body):return None
 return body,lang

PUBLIC_Q="""SELECT q.id,q.place,q.lang,q.body,q.created,q.updated,q.member_id,q.revision FROM business_questions q
 WHERE q.place=%s AND q.status='approved' ORDER BY q.created DESC,q.id DESC LIMIT 100"""
PUBLIC_A="""SELECT a.id,a.lang,a.body,a.updated FROM business_answers a JOIN owner_claims c ON c.id=a.claim_id
 JOIN member m ON m.id=c.member_id JOIN business_questions q ON q.id=a.question_id
 WHERE a.question_id=%s AND a.status='approved' AND q.status='approved' AND c.status='approved'
 AND m.verified=true AND c.place=q.place ORDER BY a.updated DESC,a.id DESC LIMIT 1"""
CLAIM="""SELECT c.id FROM owner_claims c JOIN member m ON m.id=c.member_id
 WHERE c.member_id=%s AND c.place=%s AND c.status='approved' AND m.verified=true"""
PUBLIC_KEYS=('id','place','lang','body','created','updated')
def public(row):return {k:row[k] for k in PUBLIC_KEYS}

MOD_HTML='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Guéliz · Q&amp;A moderation</title><style>body{font:16px/1.5 system-ui;color:#172321;max-width:900px;margin:30px auto;padding:0 20px}article{border:1px solid #dfe6e2;padding:18px;margin:10px 0}p{white-space:pre-wrap;overflow-wrap:anywhere}button{padding:9px;font:inherit}</style></head>
<body><a href="/moderation">Return to moderation</a><h1>Business Q&amp;A moderation</h1>
<p>Approve only factual, relevant, respectful contributions with no private information, threats, advertisements or personal identifiers. Reject anything that should not be public.</p>
{% for title,rows,kind in groups %}<h2>{{title}}</h2>{% for r in rows %}<article data-state="{{r.status}}"><strong>{{places.get(r.place,r.place)}}</strong> · {{r.lang}} · {{r.status}}{% if r.question_body %}<p>Question: {{r.question_body}}</p>{% endif %}<p>{{r.body}}</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="{{kind}}"><input type="hidden" name="id" value="{{r.id}}"><input type="hidden" name="revision" value="{{r.revision_token}}">{% if r.status=='pending' %}<button name="status" value="approved">Approve</button>{% endif %} <button name="status" value="rejected">Reject / remove</button></form></article>{% else %}<p>None.</p>{% endfor %}{% endfor %}</body></html>'''

def install(app, db, places, csrf, rate, fail, protected, is_moderator, site,public_member=None,impact_secret=None):
 def revision_token(kind,row):
  subject=json.dumps([kind,row['id'],row['revision'],row['status'],row['lang'],row['body']],ensure_ascii=False,separators=(',',':')).encode('utf-8')
  key=app.secret_key.encode() if isinstance(app.secret_key,str) else app.secret_key
  return hmac.new(key,subject,hashlib.sha256).hexdigest()
 def public_question(c,q):
  a=c.execute(PUBLIC_A,(q['id'],)).fetchone()
  return {**public(q),'answer':{**a,'attribution':'verified_business'} if a else None}
 @app.get('/api/places/<place>/questions')
 def qa_public(place):
  if place not in places:return fail('unknown_place',404)
  with db() as c:
   rows=c.execute(PUBLIC_Q,(place,)).fetchall()
   output=[public_question(c,r) for r in rows]
   if impact_secret is not None:
    from community_impact import annotate_questions
    m=public_member() if public_member and request.headers.get('Origin') in {None,site,request.host_url.rstrip('/')} else None
    votes=annotate_questions(c,rows,place,m['id'] if m and m.get('verified') else None,impact_secret)
    for q in output:q['helpful']=votes[q['id']]
   return jsonify(questions=output)

 @app.post('/api/places/<place>/questions')
 @protected
 def qa_ask(m,place):
  if place not in places:return fail('unknown_place',404)
  value=valid(request.get_json(silent=True),1000)
  if not value:return fail('invalid_question')
  if not rate('qa-ask:'+str(m['id']),8) or not rate('qa-ask-ip:'+request.remote_addr,20):return fail('rate',429)
  with db() as c:
   row=c.execute('INSERT INTO business_questions(member_id,place,body,lang) VALUES(%s,%s,%s,%s) RETURNING id,status',(m['id'],place,*value)).fetchone()
  return jsonify(row),201

 @app.get('/api/me/questions')
 @protected
 def qa_my(m):
  with db() as c:
   rows=c.execute('SELECT id,place,lang,body,status,created,updated FROM business_questions WHERE member_id=%s ORDER BY created DESC,id DESC LIMIT 200',(m['id'],)).fetchall()
   return jsonify(questions=[{**r,'name':places.get(r['place'],r['place']),'answer':public_question(c,r)['answer'] if r['status']=='approved' else None} for r in rows])

 @app.route('/api/me/questions/<int:qid>',methods=['PATCH','DELETE'])
 @protected
 def qa_change(m,qid):
  if not 0<qid<2**63:return fail('not_found',404)
  value=valid(request.get_json(silent=True),1000) if request.method=='PATCH' else None
  if request.method=='PATCH' and not value:return fail('invalid_question')
  if not rate('qa-edit:'+str(m['id']),20):return fail('rate',429)
  with db() as c:
   row=c.execute('SELECT id FROM business_questions WHERE id=%s AND member_id=%s FOR UPDATE',(qid,m['id'])).fetchone()
   if not row:return fail('not_found',404)
   if request.method=='DELETE':c.execute('DELETE FROM business_questions WHERE id=%s',(qid,));return jsonify(deleted=True)
   # A changed question must be reviewed again; existing replies are no longer relevant.
   c.execute('DELETE FROM business_answers WHERE question_id=%s',(qid,))
   c.execute("UPDATE business_questions SET body=%s,lang=%s,status='pending',revision=revision+1,updated=now() WHERE id=%s",(*value,qid))
  return jsonify(id=qid,status='pending')

 @app.get('/api/owner/questions')
 @protected
 def qa_owner_list(m):
  with db() as c:
   rows=c.execute("""SELECT q.id,q.place,q.lang,q.body,q.created,q.updated,
         a.id answer_id,a.lang answer_lang,a.body answer_body,a.status answer_status
         FROM business_questions q JOIN owner_claims o ON o.place=q.place
         LEFT JOIN business_answers a ON a.question_id=q.id AND a.claim_id=o.id
         WHERE o.member_id=%s AND o.status='approved' AND q.status='approved'
         ORDER BY q.created DESC,q.id DESC LIMIT 200""",(m['id'],)).fetchall()
  return jsonify(questions=[{**public(r),'answer':{'id':r['answer_id'],'lang':r['answer_lang'],'body':r['answer_body'],'status':r['answer_status']} if r['answer_id'] else None} for r in rows])

 @app.post('/api/owner/questions/<int:qid>/answer')
 @protected
 def qa_answer(m,qid):
  if not 0<qid<2**63:return fail('not_found',404)
  value=valid(request.get_json(silent=True),1500)
  if not value:return fail('invalid_answer')
  if not rate('qa-answer:'+str(m['id']),20):return fail('rate',429)
  with db() as c:
   c.execute('SELECT pg_advisory_xact_lock(903783)')
   q=c.execute("SELECT id,place FROM business_questions WHERE id=%s AND status='approved' FOR UPDATE",(qid,)).fetchone()
   if not q:return fail('not_found',404)
   claim=c.execute(CLAIM+' FOR UPDATE OF c,m',(m['id'],q['place'])).fetchone()
   if not claim:return fail('not_found',404)
   a=c.execute("""INSERT INTO business_answers(question_id,claim_id,body,lang) VALUES(%s,%s,%s,%s)
          ON CONFLICT(question_id,claim_id) DO UPDATE SET body=EXCLUDED.body,lang=EXCLUDED.lang,status='pending',revision=business_answers.revision+1,updated=now()
          RETURNING id,status""",(qid,claim['id'],*value)).fetchone()
  return jsonify(a),201

 @app.route('/moderation/questions',methods=['GET','POST'])
 def qa_moderation():
  if not is_moderator():abort(403)
  if request.method=='GET':
   with db() as c:
    q=c.execute("SELECT id,place,body,lang,status,revision FROM business_questions WHERE status IN ('pending','approved') ORDER BY status DESC,created DESC LIMIT 200").fetchall()
    a=c.execute("""SELECT a.id,q.place,a.body,a.lang,a.status,a.revision,q.body question_body FROM business_answers a
      JOIN business_questions q ON q.id=a.question_id JOIN owner_claims o ON o.id=a.claim_id JOIN member m ON m.id=o.member_id
      WHERE a.status IN ('pending','approved') AND q.status='approved' AND o.status='approved' AND m.verified=true AND o.place=q.place
      ORDER BY a.status DESC,a.created DESC LIMIT 200""").fetchall()
   return render_template_string(MOD_HTML,groups=[('Questions',[{**r,'revision_token':revision_token('question',r)} for r in q],'question'),('Answers',[{**r,'revision_token':revision_token('answer',r)} for r in a],'answer')],places=places,csrf=csrf())
  if request.headers.get('Origin') not in {site,'https://gueliz-community.onrender.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
  if not rate('qa-mod:'+request.remote_addr,120):abort(429)
  ident=request.form.get('id','');kind=request.form.get('kind');status=request.form.get('status')
  if not re.fullmatch(r'[0-9]{1,18}',ident) or kind not in {'question','answer'} or status not in {'approved','rejected'}:abort(400)
  with db() as c:
   if kind=='answer':c.execute('SELECT pg_advisory_xact_lock(903783)')
   if kind=='question':
    row=c.execute('SELECT id,body,status,lang,revision FROM business_questions WHERE id=%s FOR UPDATE',(int(ident),)).fetchone()
   else:
    row=c.execute("""SELECT a.id,a.body,a.status,a.lang,a.revision FROM business_answers a JOIN business_questions q ON q.id=a.question_id
      JOIN owner_claims o ON o.id=a.claim_id JOIN member m ON m.id=o.member_id
      WHERE a.id=%s AND q.status='approved' AND o.status='approved' AND m.verified=true AND o.place=q.place
      FOR UPDATE OF a,q,o,m""",(int(ident),)).fetchone()
   if not row:abort(404)
   token=request.form.get('revision','')
   if not re.fullmatch(r'[a-f0-9]{64}',token) or not secrets.compare_digest(token,revision_token(kind,row)):return 'This contribution changed. Reload the moderation queue and review it again.',409
   if row['status']!='pending' and not(row['status']=='approved' and status=='rejected'):abort(409)
   if status=='approved' and PRIVATE.search(row['body']):abort(400)
   # Tables come solely from validated fixed enum, never from a raw name.
   table={'question':'business_questions','answer':'business_answers'}[kind]
   c.execute('UPDATE '+table+' SET status=%s,revision=revision+1,updated=now() WHERE id=%s',(status,int(ident)))
   c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(ident,'qa_'+kind,status))
  return redirect('/moderation/questions',303)

