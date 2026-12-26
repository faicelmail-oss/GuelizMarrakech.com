"""Isolated test DB and actual Flask routes. No public reviews or votes created."""
import sqlite3,re,tempfile,sys
from pathlib import Path
from functools import wraps
from flask import Flask,session,request,jsonify
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from community_impact import SCHEMA,install,ref,annotate_reviews,annotate_photos,annotate_questions
tmp=tempfile.TemporaryDirectory();f=Path(tmp.name)/'impact.sqlite'
class Conn:
 def __enter__(self):
  self.c=sqlite3.connect(f);self.c.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r));self.c.execute('PRAGMA foreign_keys=ON');return self
 def __exit__(self,typ,val,tb):
  self.c.rollback() if typ else self.c.commit();self.c.close()
 def execute(self,s,args=()):
  if 'pg_advisory_xact_lock' in s:return self.c.execute('SELECT 1')
  s=s.replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('%s','?')
  s=re.sub(r' FOR UPDATE(?: OF ph)?','',s)
  return self.c.executescript(s) if 'CREATE TABLE' in s else self.c.execute(s,args)
with Conn() as c:
 c.execute("""CREATE TABLE member (id INTEGER PRIMARY KEY,verified INTEGER NOT NULL);
 INSERT INTO member VALUES (1,1),(2,1),(3,0),(4,1),(5,1);
 CREATE TABLE reviews(member_id INTEGER,place TEXT,status TEXT,revision TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(member_id,place));
 INSERT INTO reviews(member_id,place,status,revision) VALUES(1,'alpha','approved','rev-one'),(1,'beta','approved','rev-two'),(2,'alpha','pending','secret-pending');
 CREATE TABLE photos(id TEXT PRIMARY KEY,member_id INTEGER,place TEXT,status TEXT,review_attached INTEGER);
 INSERT INTO photos VALUES('photo-one',1,'alpha','approved',0),('photo-pending',1,'alpha','pending',0),('photo-business',5,'alpha','approved',0),('photo-attached',2,'alpha','approved',1);
 CREATE TABLE photo_attribution(photo_id TEXT PRIMARY KEY,claim_id INTEGER);
 INSERT INTO photo_attribution VALUES('photo-business',1);
 CREATE TABLE owner_claims(id INTEGER PRIMARY KEY,member_id INTEGER,place TEXT,status TEXT);
 INSERT INTO owner_claims VALUES(1,5,'alpha','approved');
 CREATE TABLE business_questions(id INTEGER PRIMARY KEY,member_id INTEGER,place TEXT,status TEXT,revision INTEGER);
 INSERT INTO business_questions VALUES(1,1,'alpha','approved',1),(2,1,'alpha','pending',1);
 """);c.execute(SCHEMA)
APP=Flask(__name__);APP.config.update(SECRET_KEY='fixture-only-S'*8,TESTING=True)
SECRET='test-only-opaque-key';URL='https://guelizmarrakech.com'
def fail(code,status=400):return jsonify(error=code),status
def protected(fn):
 @wraps(fn)
 def wrap(*a,**kw):
  with Conn() as c:m=c.execute('SELECT id,verified FROM member WHERE id=?',(session.get('uid'),)).fetchone()
  if not m or not m['verified']:return fail('sign_in',401)
  if request.method=='POST' and (request.headers.get('Origin')!=URL or request.headers.get('X-CSRF-Token')!='test'):return fail('csrf',403)
  return fn(m,*a,**kw)
 return wrap
install(APP,Conn,{'alpha':'Alpha','beta':'Beta'},protected,lambda *a:True,fail,SECRET)
def make(uid=None):
 c=APP.test_client()
 with c.session_transaction(base_url=URL) as ss:
  if uid:ss['uid']=uid
 return c
def get(c,p):return c.get(p,base_url=URL)
def post(c,p,data,headers={'Origin':URL,'X-CSRF-Token':'test'}):return c.post(p,base_url=URL,json=data,headers=headers)
def chk(r,s):
 assert r.status_code==s,(r.status_code,r.get_data(as_text=True)[:350]);return r
a,b,guest,unverified,third,owner=make(1),make(2),make(),make(3),make(4),make(5)
route='/api/places/alpha/helpful/'
token=ref(SECRET,'review','alpha',1,'rev-one');vote={'ref':token,'helpful':True}
assert len(token)==48 and token!=ref(SECRET,'review','alpha',1,'rev-two')
chk(post(guest,route+'review',vote),401);chk(post(unverified,route+'review',vote),401);chk(post(a,route+'review',vote),403);chk(post(owner,route+'review',vote),403);chk(post(b,route+'review',vote,headers={'Origin':URL}),403)
p=chk(post(b,route+'review',vote),200).json['helpful'];assert p['count']==1 and p['voted']
assert chk(post(b,route+'review',vote),200).json['helpful']['count']==1
assert chk(post(third,route+'review',vote),200).json['helpful']['count']==2
assert chk(post(b,route+'review',{**vote,'helpful':False}),200).json['helpful']['count']==1
chk(post(b,route+'review',{'ref':ref(SECRET,'review','alpha',2,'secret-pending'),'helpful':True}),404)
chk(post(b,route+'review',{'ref':ref(SECRET,'review','beta',1,'rev-two'),'helpful':True}),404)
assert chk(get(a,'/api/me/community'),200).json=={'reviews':2,'photos':1,'questions':1,'showReviewCount':False}
chk(get(guest,'/api/me/community'),401)
def annot(mid=None):
 with Conn() as c:
  rows=[{'member_id':1,'revision':'rev-one'}];annotate_reviews(c,rows,'alpha',mid,SECRET);return rows[0]
r=annot();assert 'revision' not in r and 'contributorReviewCount' not in r and r['helpful']['count']==1 and not r['helpful']['voted']
assert annot(4)['helpful']['voted'];assert annot(1)['helpful']['own'];assert annot(5)['helpful']['own']
chk(post(a,'/api/me/community',{'showReviewCount':True}),200);assert annot()['contributorReviewCount']==2
chk(post(a,'/api/me/community',{'showReviewCount':False}),200);assert 'contributorReviewCount' not in annot()
with Conn() as c:
 c.execute("UPDATE reviews SET revision='edited' WHERE member_id=1 AND place='alpha'")
chk(post(b,route+'review',vote),404)
for id,status in [('photo-one',200),('photo-business',404),('photo-pending',404),('photo-attached',404)]:
 t=ref(SECRET,'photo','alpha',id);chk(post(b,route+'photo',{'ref':t,'helpful':True,'id':id}),status)
with Conn() as c:
 rows=[{'id':'photo-one','member_id':1,'source':'visitor'},{'id':'photo-business','member_id':5,'source':'business'}];annotate_photos(c,rows,'alpha',2,SECRET);assert rows[0]['helpful']['voted'] and 'member_id' not in rows[0] and 'helpful' not in rows[1]
t=ref(SECRET,'question','alpha',1,1);chk(post(b,route+'question',{'ref':t,'helpful':True,'id':1}),200)
chk(post(b,route+'question',{'ref':ref(SECRET,'question','alpha',2,1),'helpful':True,'id':2}),404)
with Conn() as c:
 q=annotate_questions(c,[{'id':1,'member_id':1,'revision':1}],'alpha',2,SECRET)[1];assert q['count']==1 and q['voted']
 c.execute("UPDATE business_questions SET revision=2,status='pending' WHERE id=1")
chk(post(b,route+'question',{'ref':t,'helpful':True,'id':1}),404)
with Conn() as c:
 c.execute("UPDATE photos SET status='rejected' WHERE id='photo-one'")
 assert c.execute("SELECT COUNT(*) n FROM contribution_helpful WHERE voter_id=2").fetchone()['n']>0
 c.execute('DELETE FROM member WHERE id=2');assert c.execute("SELECT COUNT(*) n FROM contribution_helpful WHERE voter_id=2").fetchone()['n']==0
chk(post(b,route+'photo',{'ref':ref(SECRET,'photo','alpha','photo-one'),'helpful':True,'id':'photo-one'}),401)
print('Community votes: idempotent counts, privacy, verified members, own/owner prohibition, revision and pending restrictions, photo visibility, opt-in and account deletion passed.')
