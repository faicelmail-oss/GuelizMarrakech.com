"""Private fixture only; no production writes or network."""
import re,sqlite3,tempfile,sys
from datetime import timedelta
from pathlib import Path
from flask import Flask,session
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from owner_publications import SCHEMA,install,local_today,normalize
tmp=tempfile.TemporaryDirectory()
dbfile=Path(tmp.name)/'test.sqlite'
class Conn:
 def __enter__(self):
  self.conn=sqlite3.connect(dbfile);self.conn.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r));self.conn.execute('PRAGMA foreign_keys=ON');return self
 def __exit__(self,typ,val,tb):
  self.conn.rollback() if typ else self.conn.commit(); self.conn.close()
 def execute(self,sql,params=()):
  if 'pg_advisory_xact_lock' in sql:return self.conn.execute('SELECT 1')
  sql=sql.replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('now()','CURRENT_TIMESTAMP').replace('%s','?')
  sql=re.sub(r' FOR UPDATE','',sql)
  if 'CREATE TABLE' in sql:return self.conn.executescript(sql)
  return self.conn.execute(sql,params)
with Conn() as d:
 d.execute("""CREATE TABLE member(id INTEGER PRIMARY KEY,verified INTEGER NOT NULL);
 CREATE TABLE owner_claims(id INTEGER PRIMARY KEY,member_id INTEGER REFERENCES member(id),place TEXT,status TEXT);
 CREATE TABLE photos(id TEXT PRIMARY KEY,member_id INTEGER,place TEXT,status TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE photo_attribution(photo_id TEXT PRIMARY KEY,claim_id INTEGER);
 INSERT INTO photos(id,member_id,place,status) VALUES('photo-a',1,'alpha','approved'),('photo-b',2,'beta','approved'),('photo-pending',1,'alpha','pending');
 INSERT INTO photo_attribution VALUES('photo-a',1),('photo-b',2),('photo-pending',1);
 CREATE TABLE moderation_audit(target TEXT,kind TEXT,status TEXT);
 INSERT INTO member VALUES(1,1),(2,1),(3,0),(4,1);
 INSERT INTO owner_claims VALUES(1,1,'alpha','approved'),(2,2,'beta','approved'),(3,3,'gamma','approved'),(4,4,'delta','pending');
 """);d.execute(SCHEMA)
APP=Flask(__name__);APP.config.update(SECRET_KEY='fixture-only-S'*8,TESTING=True)
PLACES={'alpha':'Business Alpha','beta':'Business Beta','gamma':'Business Gamma','delta':'Business Delta'}
URL='https://guelizmarrakech.com'
def csrf():return session.setdefault('csrf','fixture-csrf-token')
def member():
 with Conn() as c:return c.execute('SELECT id,verified FROM member WHERE id=?',(session.get('uid'),)).fetchone()
def mod():return bool(session.get('moderator'))
install(APP,Conn,PLACES,csrf,lambda *a:True,member,mod,URL,True)
def make(uid=None,admin=False):
 c=APP.test_client()
 with c.session_transaction(base_url=URL) as ss:
  if uid:ss['uid']=uid
  if admin:ss['moderator']=True
  ss['csrf']='fixture-csrf-token'
 return c
def get(c,p):return c.get(p,base_url=URL)
def post(c,p,data,headers={'Origin':URL},csrf_token='fixture-csrf-token'):return c.post(p,base_url=URL,headers=headers,data={'csrf':csrf_token,**data})
def chk(r,s):
 assert r.status_code==s,(r.status_code,r.get_data(as_text=True)[:350]);return r
guest=make();a=make(1);b=make(2);bad=make(3);pending=make(4);admin=make(admin=True)
route='/owner/publications?lang=en&place=alpha'
moderate='/moderation/publications';detail='/owner/publication/';feed='/api/places/alpha/publications'
today=local_today().isoformat();tomorrow=(local_today()+timedelta(days=1)).isoformat()
event={'kind':'event','lang':'en','title':'Example concert','body':'A genuine fixture description for local testing.','start_day':today,'end_day':today,'start_time':'20:00','end_time':'22:00','price':'120','price_mode':'fixed','url':'https://example.com/event','photo_id':'photo-a'}
for client in (guest,b,bad,pending):chk(get(client,route),403);chk(post(client,route,event),403)
chk(get(pending,'/owner/publications?place=delta'),403);chk(get(guest,moderate),403)
for lang in ('fr','en','ar','es'):
 h=chk(get(a,route.replace('lang=en','lang='+lang)),200).get_data(as_text=True)
 assert 'name="title"' in h and 'name="start_day"' in h
 if lang=='ar':assert 'dir="rtl"' in h
chk(post(a,route,event,headers={'Origin':'https://evil.test'}),403);chk(post(a,route,event,csrf_token='bad'),403)
for delta in ({'photo_id':'photo-b'},{'photo_id':'photo-pending'},{'url':'https://127.0.0.1/a'},{'body':'<script>invalid</script>'},{'price':'NaN'},{'start_day':'2026-02-31'},{'end_time':'19:00'}):
 chk(post(a,route,{**event,**delta}),400)
chk(post(a,route,event),303)
def record():
 with Conn() as c:return c.execute('SELECT * FROM owner_publications ORDER BY created DESC').fetchone()
r=record();ident=r['id'];assert r['status']=='pending'
assert not chk(get(guest,feed),200).json['publications'];chk(get(guest,detail+ident),404)
chk(post(b,route.replace('alpha','beta'),{**event,'id':ident,'revision':r['revision']}),404)
chk(get(admin,moderate),200)
rev=r['revision'];chk(post(a,route,{**event,'id':ident,'revision':rev,'title':'Example concert edited'}),303)
chk(post(admin,moderate,{'id':ident,'revision':rev,'status':'approved'}),409)
r=record();chk(post(admin,moderate,{'id':ident,'revision':r['revision'],'status':'approved'}),303)
p=chk(get(guest,feed),200).json['publications'][0]
assert p['photo_url']=='/api/photos/photo-a'
with Conn() as c:c.execute("UPDATE photos SET status='rejected' WHERE id='photo-a'")
assert 'photo_url' not in chk(get(guest,feed),200).json['publications'][0]
assert p['title']=='Example concert edited' and not {'revision','claim_id','member_id','status'}&p.keys()
assert len(chk(get(guest,'/api/publications'),200).json['publications'])==1
for lang in ('fr','en','ar','es'):
 h=chk(get(guest,detail+ident+'?lang='+lang),200).get_data(as_text=True);assert 'Example concert edited' in h and '120 MAD' in h
r=record();chk(post(a,route,{'action':'withdraw','id':ident,'revision':r['revision']}),303)
assert not chk(get(guest,feed),200).json['publications'];chk(get(guest,detail+ident),404)
menu={'kind':'menu','lang':'fr','title':'Menu example','body':'A menu for fixture testing only.','start_day':today,'end_day':tomorrow,'items':'Starter | 35\nMain | 80'}
chk(post(a,route,menu),303)
with Conn() as c:r=c.execute("SELECT id,revision FROM owner_publications WHERE kind='menu'").fetchone()
chk(post(admin,moderate,{'id':r['id'],'revision':r['revision'],'status':'approved'}),303)
h=chk(get(guest,detail+r['id']),200).get_data(as_text=True);assert 'Starter' in h and '35 MAD' in h
assert not chk(get(guest,'/api/publications'),200).json['publications'];assert len(chk(get(guest,feed),200).json['publications'])==1
chk(get(admin,moderate),200)
with Conn() as c:c.execute("UPDATE owner_claims SET status='revoked' WHERE id=1")
assert not chk(get(guest,feed),200).json['publications'];chk(get(guest,detail+r['id']),404);chk(get(a,route),403)
print('Owner publications: verified owner gating, localized forms, validation, revision-bound moderation, public visibility, menus, withdrawal and revocation passed.')
