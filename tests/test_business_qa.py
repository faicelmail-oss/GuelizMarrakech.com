"""Local Flask integration with real route handlers, SQL on SQLite adapter.
No production connection or credentials. PostgreSQL row/advisory locks are
intentionally omitted by adapter; those still require isolated PostgreSQL CI."""
import re, secrets, sqlite3, sys, tempfile
from functools import wraps
from pathlib import Path
from flask import Flask, request, jsonify, session
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from business_qa import SCHEMA, install
tmp=tempfile.TemporaryDirectory()
filename=Path(tmp.name)/'qa.sqlite'
class Conn:
 def __init__(self):
  self.c=sqlite3.connect(filename);self.c.execute('PRAGMA foreign_keys=ON')
  self.c.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r))
 def __enter__(self):return self
 def __exit__(self,typ,val,tb):
  self.c.rollback() if typ else self.c.commit();self.c.close()
 def execute(self,s,args=()):
  if 'pg_advisory_xact_lock' in s:return self.c.execute('SELECT 1')
  s=re.sub(r' FOR UPDATE(?: OF [\w,]+)?','',s).replace('%s','?').replace('now()','CURRENT_TIMESTAMP')
  return self.c.execute(s,args)

with Conn() as c:
 c.c.executescript('''CREATE TABLE member(id INTEGER PRIMARY KEY, verified boolean);
 CREATE TABLE owner_claims(id INTEGER PRIMARY KEY,member_id INTEGER REFERENCES member,place TEXT,status TEXT);
 CREATE TABLE moderation_audit(target TEXT,kind TEXT,status TEXT);
 INSERT INTO member VALUES(1,1),(2,1),(3,1),(4,1),(5,0);
 INSERT INTO owner_claims VALUES(1,2,'restaurant','approved'),(2,3,'restaurant','pending'),(3,4,'shop','approved');''')
 sql=SCHEMA.replace('bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT').replace('char_length','length').replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('REFERENCES member ON','REFERENCES member(id) ON').replace('REFERENCES business_questions ON','REFERENCES business_questions(id) ON').replace('REFERENCES owner_claims ON','REFERENCES owner_claims(id) ON')
 c.c.executescript(sql)
app=Flask(__name__);app.secret_key='local-test-secret-only';url='https://guelizmarrakech.com'
def fail(msg,code=400):return jsonify(error=msg),code
def csrf():return session.setdefault('csrf',secrets.token_urlsafe(24))
def is_moderator():return session.get('moderator') is True
def protected(f):
 @wraps(f)
 def wrapper(*args,**kw):
  with Conn() as c:m=c.execute('SELECT id,verified FROM member WHERE id=?',(session.get('uid'),)).fetchone()
  if not m or not m['verified']:return fail('sign_in',401)
  return f(m,*args,**kw)
 return wrapper
@app.before_request
def guard():
 if request.path.startswith('/api/') and request.method!='GET':
  if request.headers.get('Origin')!=url:return fail('origin',403)
  if request.headers.get('X-CSRF-Token')!=csrf():return fail('csrf',403)
install(app,Conn,{'restaurant':'Restaurant','shop':'Shop'},csrf,lambda *a:True,fail,protected,is_moderator,url)
def client(uid=None,mod=False):
 c=app.test_client()
 with c.session_transaction(base_url=url) as s:s.update(uid=uid,moderator=mod,csrf='token')
 return c
asker=client(1);owner=client(2);pending=client(3);other=client(4);unverified=client(5);guest=client();admin=client(mod=True)
def get(c,p):return c.get(p,base_url=url)
def mutate(c,p,method='POST',data=None,headers=None):return c.open(p,method=method,base_url=url,json=data or {},headers=headers or {'Origin':url,'X-CSRF-Token':'token'})
def rev(kind,id):
 html=get(admin,'/moderation/questions').get_data(as_text=True)
 match=re.search(r'name="kind" value="'+kind+r'"><input type="hidden" name="id" value="'+str(id)+r'"><input type="hidden" name="revision" value="([a-f0-9]{64})"',html)
 assert match,(kind,id,html[:1000])
 return match.group(1)
def moderate(kind,id,status,headers=None,token=None):
 return admin.post('/moderation/questions',base_url=url,data={'kind':kind,'id':str(id),'status':status,'csrf':'token','revision':token if token is not None else rev(kind,id)},headers=headers or {'Origin':url})
def status(r,n):
 assert r.status_code==n,(r.status_code,n,r.get_data(as_text=True)[:500])
 return r
def body(r,n=200):return status(r,n).json
qpath='/api/places/restaurant/questions';q={'body':'Is the outdoor terrace open in winter?','lang':'en'}
status(mutate(guest,qpath,data=q),401)
status(mutate(unverified,qpath,data=q),401)
status(mutate(asker,qpath,data=q,headers={'Origin':'https://evil.test','X-CSRF-Token':'token'}),403)
status(mutate(asker,qpath,data=q,headers={'Origin':url,'X-CSRF-Token':'invalid'}),403)
status(mutate(asker,qpath,data={'lang':'en','body':'Please email me at user@example.test.'}),400)
status(mutate(asker,qpath,data={'lang':'en','body':'Phone +33 1 11 22 33 44 please.'}),400)
status(mutate(asker,'/api/places/unknown/questions',data=q),404)
qid=body(mutate(asker,qpath,data=q),201)['id']
assert body(get(guest,qpath))=={'questions':[]}
assert body(get(asker,'/api/me/questions'))['questions'][0]['status']=='pending'
assert body(get(owner,'/api/owner/questions'))=={'questions':[]}
status(get(asker,'/moderation/questions'),403)
status(moderate('question',qid,'approved',{'Origin':'https://evil.test'}),403)
stale=rev('question',qid)
status(mutate(asker,f'/api/me/questions/{qid}','PATCH',{'body':'Is the outdoor terrace heated in winter?','lang':'en'}),200)
status(moderate('question',qid,'approved',token=stale),409)
assert body(get(guest,qpath))=={'questions':[]}
status(moderate('question',qid,'approved'),303)
public=body(get(guest,qpath))['questions'][0]
assert public['answer'] is None and not {'name','member_id','email','status'} & set(public)
assert body(get(pending,'/api/owner/questions'))=={'questions':[]}
assert body(get(other,'/api/owner/questions'))=={'questions':[]}
ans={'body':'Yes, weather permitting during opening hours.','lang':'en'}
apath=f'/api/owner/questions/{qid}/answer'
status(mutate(pending,apath,data=ans),404);status(mutate(other,apath,data=ans),404)
aid=body(mutate(owner,apath,data=ans),201)['id']
assert body(get(guest,qpath))['questions'][0]['answer'] is None
assert body(get(owner,'/api/owner/questions'))['questions'][0]['answer']['status']=='pending'
stale=rev('answer',aid)
body(mutate(owner,apath,data={'body':'The terrace is open depending on weather.','lang':'en'}),201)
status(moderate('answer',aid,'approved',token=stale),409)
assert body(get(guest,qpath))['questions'][0]['answer'] is None
body(mutate(owner,apath,data=ans),201)
status(moderate('answer',aid,'approved'),303)
published=body(get(guest,qpath))['questions'][0]['answer']
assert published['body']==ans['body'] and published['attribution']=='verified_business'
assert not {'member_id','name','email','claim_id','status'} & set(published)
# Updates require renewed moderation.
body(mutate(owner,apath,data={'body':'The terrace is open on sunny days.','lang':'en'}),201)
assert body(get(guest,qpath))['questions'][0]['answer'] is None
status(moderate('answer',aid,'approved'),303)
with Conn() as c:c.execute("UPDATE owner_claims SET status='revoked' WHERE id=1")
assert body(get(guest,qpath))['questions'][0]['answer'] is None
status(mutate(owner,apath,data=ans),404)
assert body(get(owner,'/api/owner/questions'))=={'questions':[]}
# Cannot take over/edit someone else's question. Question edits remove stale replies.
mypath=f'/api/me/questions/{qid}'
status(mutate(other,mypath,'PATCH',q),404);status(mutate(other,mypath,'DELETE'),404)
status(mutate(asker,mypath,'PATCH',{'body':'Do you have indoor seating?','lang':'en'}),200)
assert body(get(guest,qpath))=={'questions':[]}
with Conn() as c:assert c.execute('SELECT id FROM business_answers').fetchall()==[]
status(moderate('question',qid,'approved'),303)
status(moderate('question',qid,'rejected'),303)
assert body(get(guest,qpath))=={'questions':[]}
status(mutate(asker,mypath,'DELETE'),200)
assert body(get(asker,'/api/me/questions'))=={'questions':[]}
print('Local Q&A tests passed: verified permissions, moderation, pending visibility, privacy, edits, revocation, deletion, CSRF, contact rejection.')
