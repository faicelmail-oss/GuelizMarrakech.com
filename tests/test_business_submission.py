"""Private Flask integration test; SQLite adapter, never contacts production."""
import sys,sqlite3,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from flask import Flask,session
from business_submission import install,SCHEMA
app=Flask(__name__);app.secret_key='tests-only'*4
app.config.update(TESTING=True)
conn=sqlite3.connect(':memory:',check_same_thread=False)
conn.row_factory=sqlite3.Row
conn.executescript(SCHEMA.replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP'))
class DB:
 def __enter__(self):return self
 def __exit__(self,*args):conn.commit()
 def execute(self,sql,params=()):
  if sql.startswith('DELETE FROM business_submissions'):return conn.execute('SELECT 1')
  sql=sql.replace('%s','?').replace('::jsonb','').replace('now()','CURRENT_TIMESTAMP')
  result=conn.execute(sql,params)
  class Result:
   def fetchall(self):
    return [dict(row,payload=json.loads(row['payload'])) for row in result.fetchall()]
  return Result()
site='https://guelizmarrakech.com';url='/owner/business-submission'
install(app,DB,{'al-fassia-gueliz':'Al Fassia Guéliz'},lambda:session.setdefault('csrf','testcsrf'),lambda key,n:True,lambda:session.get('admin',False),site)
@app.route("/owner/<slug>")
def generic_owner(slug):return "generic owner"
def get(client,path):return client.get(path,base_url=site)
def post(client,path,data,origin=site):return client.post(path,data=data,base_url=site,headers={'Origin':origin})
client=app.test_client()
for lang in ('fr','en','ar','es'):
 response=get(client,url+'?lang='+lang);assert response.status_code==200
 html=response.get_data(as_text=True)
 assert f'<html lang="{lang}"' in html
 assert ('dir="rtl"' in html)==(lang=='ar')
 assert 'id="business-submission-form"' in html
 assert len(re.findall(r'<option [^>]+>',html))==13
 assert 'name="consent" value="yes" required' in html
 assert 'no-store' in response.headers['Cache-Control']
 assert not any(term in response.get_data(as_text=True) for term in ('onrender.com','Download my profile','Télécharger ma fiche'))
assert b'/owner/al-fassia-gueliz?lang=en' in get(client,url+'?lang=en&q=Fassia').data
data=dict(csrf='testcsrf',name='Fictional Test Business',specialty='Test specialty',category='restaurant',address='Fictional street 12 Guéliz',public_phone='+212 600 000 000',website='https://example.com',social='',description='Testing a sample submission, not a real business.',representative='Fictional Tester',role='Manager',email='private-test@example.com',phone='+212 600 000 001',consent='yes')
count=lambda:conn.execute('SELECT count(*) FROM business_submissions').fetchone()[0]
for invalid in [{'csrf':'bad'},{'name':''},{'email':'fake'},{'phone':'invalid'},{'category':'unknown'},{'consent':''},{'website':'javascript:alert(1)'},{'description':'x'},{'social':'http://127.0.0.1'}]:
 r=post(client,url,{**data,**invalid});assert r.status_code==(403 if 'csrf' in invalid else 400),r.status_code
assert count()==0
assert post(client,url,data,origin='https://evil.example').status_code==403
assert post(client,url,{**data,'fax':'spam'}).status_code==400
r=post(client,url+'?lang=en',{**data,'name':'Al Fassia Gueliz'});assert r.status_code==409 and b'/owner/al-fassia-gueliz' in r.data
assert count()==0
r=post(client,url+'?lang=en',data)
assert r.status_code==303 and 'sent=1' in r.location
r=get(client,r.location);assert b'Your request has been received' in r.data
assert count()==1 and conn.execute('SELECT status FROM business_submissions').fetchone()[0]=='pending'
assert post(client,url,data).status_code==303 and count()==1
# No private contact data leaked to guest, no forged success.
guest=app.test_client()
assert b'private-test@example.com' not in get(guest,url).data
assert b'Your request has been received' not in get(guest,url+'?lang=en&sent=1').data
assert get(guest,'/moderation/business-submissions').status_code==303
with client.session_transaction(base_url=site) as s:s['admin']=True
r=get(client,'/moderation/business-submissions');assert r.status_code==200 and b'private-test@example.com' in r.data
record=conn.execute('SELECT id FROM business_submissions').fetchone()[0]
assert post(guest,'/moderation/business-submissions',{'csrf':'testcsrf','id':record,'status':'reviewed'}).status_code==303
assert conn.execute('SELECT status FROM business_submissions').fetchone()[0]=='pending'
assert post(client,'/moderation/business-submissions',{'csrf':'bad','id':record,'status':'reviewed'}).status_code==403
assert post(client,'/moderation/business-submissions',{'csrf':'testcsrf','id':record,'status':'reviewed'}).status_code==303
assert conn.execute('SELECT status FROM business_submissions').fetchone()[0]=='reviewed'
print('Business submission integration: four languages, duplicate lookup and rejection, validation, CSRF, private data isolation, idempotency, confirmation and moderator access passed.')
