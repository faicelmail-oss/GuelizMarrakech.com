"""Private Flask integration test; SQLite adapter; no production requests or email sending."""
import sys,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from flask import Flask,session
from site_contact import install,SCHEMA,DEPARTMENTS,TOPICS

app=Flask(__name__);app.secret_key='local-tests-only';app.config['TESTING']=True
conn=sqlite3.connect(':memory:',check_same_thread=False)
conn.row_factory=sqlite3.Row
conn.executescript(SCHEMA.replace('bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT').replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('timestamptz','TEXT'))
class DB:
 def __enter__(self):return self
 def __exit__(self,typ,*a):
  if typ:conn.rollback()
  else:conn.commit()
 def execute(self,sql,params=()):
  if sql.startswith('DELETE FROM site_contact'):return conn.execute('SELECT 1')
  return conn.execute(sql.replace('%s','?').replace('now()','CURRENT_TIMESTAMP'),params)
site='https://guelizmarrakech.com';url='/site-contact'
install(app,DB,lambda:session.setdefault('csrf','testcsrf'),lambda key,n:True,lambda:session.get('admin',False))
client=app.test_client()
def get(c,p):return c.get(p,base_url=site)
def post(c,p,data,origin=site):return c.post(p,data=data,base_url=site,headers={'Origin':origin})
for lang in ('fr','en','ar','es'):
 for alias,topic in [('info','general'),('commercial','business'),('support','content'),('legal','privacy'),('rights','rights')]:
  r=get(client,url+'?lang='+lang+'&topic='+alias+'&site=https://evil.example')
  assert r.status_code==200
  html=r.get_data(as_text=True)
  assert f'<html lang="{lang}"' in html and ('dir="rtl"' in html)==(lang=='ar')
  assert f'href="mailto:{DEPARTMENTS[topic]}"' in html
  assert 'id="site-contact-form"' in html and 'evil.example' not in html and 'onrender.com' not in html
  assert 'no-store' in r.headers['Cache-Control'] and 'noindex' in r.headers['X-Robots-Tag']
data={'csrf':'testcsrf','email':'private-test@example.com','body':'A fictional test message, not an actual contact.','topic':'support'}
count=lambda:conn.execute('SELECT count(*) FROM site_contact').fetchone()[0]
for invalid in [{'csrf':'bad'},{'email':'bad'},{'body':'short'},{'topic':'bad'},{'fax':'spam'}]:
 r=post(client,url,{**data,**invalid});assert r.status_code==(403 if 'csrf' in invalid else 400),r.status_code
assert count()==0
assert post(client,url,data,origin='https://unrelated.example').status_code==403
assert count()==0
r=post(client,url+'?lang=en',data)
assert r.status_code==303 and 'sent=1' in r.location
r=get(client,r.location);assert b'Your message has been received' in r.data
assert count()==1 and conn.execute('SELECT topic FROM site_contact').fetchone()[0]=='content'
# The confirmation is session-bound; refreshing is GET, never another insertion.
assert b'Your message has been received' not in get(client,url+'?lang=en&topic=content&sent=1').data
guest=app.test_client()
assert b'private-test@example.com' not in get(guest,url).data
assert get(guest,'/moderation/contact').status_code==303
with client.session_transaction(base_url=site) as s:s['admin']=True
r=get(client,'/moderation/contact');assert r.status_code==200 and b'private-test@example.com' in r.data and b'support@guelizmarrakech.com' in r.data
record=conn.execute('SELECT id FROM site_contact').fetchone()[0]
assert post(guest,'/moderation/contact',{'csrf':'testcsrf','id':str(record)}).status_code==303
assert conn.execute('SELECT resolved FROM site_contact').fetchone()[0] is None
assert post(client,'/moderation/contact',{'csrf':'bad','id':str(record)}).status_code==403
assert post(client,'/moderation/contact',{'csrf':'testcsrf','id':str(record)}).status_code==303
assert conn.execute('SELECT resolved FROM site_contact').fetchone()[0]
print('Contact integration passed: 20 localized topic entries, correct direct department emails, existing storage schema, aliases, CSRF, origin guard, validation, private confirmation and moderator access.')
