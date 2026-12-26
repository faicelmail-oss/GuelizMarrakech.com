"""Isolated real Flask routes with SQLite adapter for SQL transitions.
No production DB or network. PostgreSQL syntax/locking itself is not emulated.
"""
import json,re,sqlite3,tempfile,sys,os,subprocess
from pathlib import Path
from flask import Flask,session,request
BASE=Path(os.environ.get('GUELIZ_TEST_SOURCE',str(Path(__file__).resolve().parents[1])))
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'community'),str(BASE/'community')]
from owner_claim import SCHEMA as CLAIM_SCHEMA,install as install_claim
from owner_workspace import SCHEMA,install,normalize,Invalid
tmp=tempfile.TemporaryDirectory()
dbfile=Path(tmp.name)/'test.sqlite'
class Conn:
    def __init__(self):
        self.conn=sqlite3.connect(dbfile,timeout=5);self.conn.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r));self.conn.execute('PRAGMA foreign_keys=ON');self.conn.create_function('to_char',2,lambda v,_:v[:10]);self.conn.create_function('octet_length',1,lambda v:len(v))
    def __enter__(self):return self
    def __exit__(self,typ,val,tb):
        if typ:self.conn.rollback()
        else:self.conn.commit()
        self.conn.close()
    def execute(self,sql,params=()):
        if 'pg_advisory_xact_lock' in sql:return self.conn.execute('SELECT 1')
        sql=sql.replace('bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT').replace('char_length','length').replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('now()','CURRENT_TIMESTAMP').replace('%s','?')
        sql=re.sub(r' FOR UPDATE(?: OF p,q)?','',sql)
        if 'CREATE TABLE' in sql:return self.conn.executescript(sql)
        return self.conn.execute(sql,params)
def rows(q,params=()):
    with Conn() as d:return d.execute(q,params).fetchall()
with Conn() as d:
    d.execute("""CREATE TABLE member(id INTEGER PRIMARY KEY,verified INTEGER NOT NULL);
CREATE TABLE moderation_audit(target TEXT,kind TEXT,status TEXT);
INSERT INTO member VALUES(1,1),(2,1),(3,0);
""")
    d.execute(CLAIM_SCHEMA);d.execute(SCHEMA)
    from photo_storage import SCHEMA as PHOTO_SCHEMA
    d.execute("CREATE TABLE photos(id TEXT PRIMARY KEY,member_id INTEGER,place TEXT,body BLOB,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP);");d.execute(PHOTO_SCHEMA)
APP=Flask(__name__);APP.config.update(SECRET_KEY='fixture-only-S'*8,TESTING=True,SESSION_COOKIE_SECURE=True)
PLACES={'alpha':'Business Alpha','beta':'Business Beta','gamma':'Business Gamma'}
RECORDS={'alpha':{'address':'123 Alpha Avenue','phone':'+212524123456','profileServices':['Service FR','Service EN','خدمة','Servicio'],'reference':'PRIVATE RESEARCH','note':'PRIVATE NOTE'},'beta':{'phone':'+212123456789','address':'Beta Road'}}
URL='https://gueliz-community.onrender.com'
ORIGIN={'Origin':URL}
def csrf():return session.setdefault('csrf','fixture-csrf-token')
def member():
    uid=session.get('uid')
    if not uid:return None
    with Conn() as c:return c.execute('SELECT id,verified FROM member WHERE id=?',(uid,)).fetchone()
def rate(*_):return not session.get('limited',False)
def mod():return bool(session.get('moderator'))
install_claim(APP,Conn,PLACES,csrf,rate,member,mod,'https://guelizmarrakech.com',True,'username')
install(APP,Conn,PLACES,RECORDS,csrf,rate,member,'https://guelizmarrakech.com',True)
def make(uid=None,admin=False):
    c=APP.test_client()
    with c.session_transaction(base_url=URL) as ss:
        if uid:ss['uid']=uid
        if admin:ss['moderator']=True
        ss['csrf']='fixture-csrf-token'
    return c
def get(c,p):return c.get(p,base_url=URL)
def form(c,p,data):return c.post(p,base_url=URL,headers=ORIGIN,data={'csrf':'fixture-csrf-token',**data})
def post(c,p,data,headers=None):return c.post(p,base_url=URL,json=data,headers=headers if headers is not None else {**ORIGIN,'X-CSRF-Token':'fixture-csrf-token'})
def check(r,s):
    assert r.status_code==s,(r.status_code,r.get_data(as_text=True)[:500])
    return r
def claim(c,place):
    r=form(c,'/owner/'+place,{'action':'claim','first_name':'LOCAL','last_name':'CLAIMANT','role':'manager','email':'private-claimant@example.com','phone':'+212600000001','website':'https://example.com/business','business_page':'https://example.com/listing','proof':'PRIVATE CLAIM PROOF','confirm':'yes'})
    check(r,303)
def approve(admin,ident):
    check(form(admin,'/moderation/owners',{'kind':'claim','id':ident,'status':'approved','method':'official_contact','verified':'yes','note':'Fixture-only independent authority check'}),303)
guest=make();a=make(1);b=make(2);bad=make(3);admin=make(admin=True)
api='/api/owner/businesses'
pa=api+'/alpha/proposals';pb=api+'/beta/proposals'
def edit(kind,data):return {'kind':kind,'data':data}
contact=edit('contact',{'field':'phone','value':'+212 600 000 000'})
# Unauthenticated, unverified, ordinary members.
check(get(guest,api),401);check(get(bad,api),401);check(post(guest,pa,contact),401)
assert check(get(guest,'/api/places/alpha/ownership'),200).json=={'verified':False}
assert check(get(a,api),200).json['businesses']==[]
check(get(a,api+'/alpha'),403);check(post(a,pa,contact),403)
# All four authenticated forms expose proper native typed fields, required role/name/contact.
for lang,label in [('fr','Prénom'),('en','First name'),('ar','الاسم الشخصي'),('es','Nombre')]:
    h=check(get(a,'/owner/alpha?lang='+lang),200).get_data(as_text=True)
    assert 'id="business-claim-form"' in h and label in h and 'name="first_name"' in h and 'name="last_name"' in h and 'name="role" required' in h
    assert 'name="email" type="email"' in h and 'name="phone" type="tel"' in h and 'name="website" type="url"' in h and 'name="business_page" type="url"' in h
    assert 'preferred' not in h.lower() and 'claim-brand' in h and 'noindex,nofollow,noarchive' in h
    if lang=='ar':assert 'dir="rtl"' in h
    assert 'https://gueliz-marrakech.onrender.com' not in h
claim(a,'alpha')
assert not check(get(a,api),200).json['businesses']
assert check(get(guest,'/api/places/alpha/ownership'),200).json=={'verified':False}
r=get(a,api);assert r.json['requests'][0]['status']=='pending' and 'PRIVATE' not in r.get_data(as_text=True) and 'private-claimant@example.com' not in r.get_data(as_text=True)
check(get(a,api+'/alpha'),403);check(post(a,pa,contact),403)
cid=rows("SELECT id FROM owner_claims WHERE place='alpha'")[0]['id'];approve(admin,cid)
assert check(get(guest,'/api/places/alpha/ownership'),200).json=={'verified':True}
claim(b,'beta');bid=rows("SELECT id FROM owner_claims WHERE place='beta'")[0]['id'];approve(admin,bid)
# Approved-only list and exact ownership boundaries.
r=check(get(a,api+'?lang=es'),200);assert len(r.json['businesses'])==1 and r.json['businesses'][0]['slug']=='alpha'
assert r.json['businesses'][0]['profile_url'].endswith('/es/establecimiento/alpha/')
assert 'PRIVATE' not in r.get_data(as_text=True) and 'no-store' in r.headers['Cache-Control']
check(get(a,api+'/beta'),403);check(post(a,pb,contact),403);check(get(b,api+'/alpha'),403);check(post(b,pa,contact),403);check(get(a,api+'/nonexistent'),404)
detail=check(get(a,api+'/alpha?lang=en'),200);assert detail.json['business']['current']['services']=='Service EN' and not detail.json['proposals'];assert 'PRIVATE' not in detail.get_data(as_text=True)
# CSRF and same-origin; no data write without either.
check(post(a,pa,contact,ORIGIN),403);check(post(a,pa,contact,{'Origin':'https://evil.test','X-CSRF-Token':'fixture-csrf-token'}),403)
# Strict fields, malformed values, untrusted links and markup.
for x in [
 edit('contact',{'field':'name','value':'Injected'}),edit('contact',{'field':'phone','value':'abcd'}),edit('contact',{'field':'email','value':'x@y'}),
 edit('hours',{'day':'Yesterday','mode':'open','intervals':[{'open':'09:00','close':'17:00'}]}),
 edit('hours',{'day':'Monday','mode':'open','intervals':[{'open':'09:00','close':'17:00'},{'open':'12:00','close':'18:00'}]}),
 edit('hours',{'day':'Monday','mode':'closed','intervals':[{'open':'09:00','close':'17:00'}]}),
 edit('description',{'lang':'en','value':'<script>alert(1)</script>'}),
 edit('services',{'lang':'en','items':['One','One']}),
 edit('links',{'field':'website','url':'http://example.com/'}),edit('links',{'field':'website','url':'https://127.0.0.1/'}),edit('links',{'field':'website','url':'https://user@example.com/'}),edit('links',{'field':'website','url':'https://host.local/'}),
 edit('links',{'field':'instagram','url':'https://example.com/'}),edit('links',{'field':'whatsapp','url':'https://wa.me/abcdef'}),
 edit('post',{'lang':'en','title':'Example post title','body':'A reasonable body.','date':'2026-02-31'}),
 {'kind':'contact','data':{'field':'phone','value':'+212600000000','member_id':2}}
]:
    check(post(a,pa,x),400)
# Successful structured submissions and existing legacy proposal history.
payloads=[contact,edit('hours',{'day':'Friday','mode':'open','intervals':[{'open':'12:00','close':'14:00'},{'open':'19:00','close':'00:00'}]}),edit('description',{'lang':'fr','value':'Une présentation à vérifier avant toute publication.'}),edit('services',{'lang':'en','items':['Service one','Service two']}),edit('links',{'field':'website','url':'https://example.com/business'}),edit('post',{'lang':'en','title':'Fixture only post','body':'This post exists only in the local test database.','date':'2027-01-02','url':'https://example.com/event'})]
for x in payloads:assert check(post(a,pa,x),201).json['proposal']['status']=='pending'
check(post(a,pa,contact),409)
check(form(a,'/owner/alpha',{'action':'propose','claim_id':cid,'kind':'menu','body':'Legacy proposal fixture text.'}),303)
d=check(get(a,api+'/alpha?lang=en'),200).json
assert len(d['proposals'])==7 and {p['structured_kind'] for p in d['proposals']}=={None,'contact','hours','description','services','links','post'}
assert not check(get(b,api+'/beta'),200).json['proposals']
assert any(p['payload'] and p['payload'].get('value')==contact['data']['value'] for p in d['proposals'])
assert all('decision_note' not in p and 'claim_id' not in p for p in d['proposals'])
# Current catalogue unchanged, new contact not automatically made public.
assert d['business']['current']['phone']==RECORDS['alpha']['phone'] and d['business']['current']['phone']!=contact['data']['value']
# Full-page workspace in all four languages, existing moderation shows plain summary.
for lang in ('fr','en','ar','es'):
    html=check(get(a,'/owner/workspace?lang='+lang+'&place=alpha'),200).get_data(as_text=True)
    assert 'id="ow-form"' in html and 'PRIVATE' not in html and 'Fixture only post' in html and 'Business Beta' not in html
    for script in re.findall(r'<script>(.*?)</script>',html,re.S):
        proc=subprocess.run(['node','--check'],input=script,text=True,capture_output=True)
        assert proc.returncode==0,proc.stderr
check(get(a,'/owner/workspace?place=beta'),403)
html=get(admin,'/moderation/owners').get_data(as_text=True)
assert 'Fixture only post' in html and 'Public business contact: phone' in html
pid=check(get(a,api+'/alpha'),200).json['proposals'][0]['id']
check(form(admin,'/moderation/owners',{'kind':'proposal','id':pid,'status':'accepted'}),303)
assert next(p['status'] for p in get(a,api+'/alpha').json['proposals'] if p['id']==pid)=='accepted'
assert RECORDS['alpha']['phone']=='+212524123456'
# Revocation invalidates access and pending/accepted proposals.
check(form(admin,'/moderation/owners',{'kind':'claim','id':cid,'status':'revoked','note':'Fixture-only revocation check'}),303)
assert not get(a,api).json['businesses'] and get(a,api).json['requests'][0]['status']=='revoked'
assert check(get(guest,'/api/places/alpha/ownership'),200).json=={'verified':False}
with Conn() as d:d.execute('UPDATE member SET verified=0 WHERE id=2')
assert check(get(guest,'/api/places/beta/ownership'),200).json=={'verified':False}
with Conn() as d:d.execute('UPDATE member SET verified=1 WHERE id=2')
check(get(a,api+'/alpha'),403);check(post(a,pa,contact),403)
assert all(x['status']=='withdrawn' for x in rows('SELECT status FROM owner_proposals WHERE claim_id=?',(cid,)))
assert len(rows('SELECT * FROM owner_structured_proposals'))==6
# Owner still has no access to competitor; rate limiter.
with b.session_transaction(base_url=URL) as ss:ss['limited']=True
check(post(b,pb,contact),429)
if os.environ.get('GUELIZ_TEST_SOURCE'):
    for lang,path in [('fr','/compte/'),('en','/en/account/'),('ar','/ar/hisabi/'),('es','/es/cuenta/')]:
        h=check(get(guest,'/owner/alpha?lang='+lang+'&site=https://gueliz-marrakech.onrender.com'),200).get_data(as_text=True)
        assert 'https://guelizmarrakech.com'+path in h and 'owner-login' not in h and 'https://gueliz-marrakech.onrender.com' not in h
print('Owner workspace tests passed: 6 structured kinds, legacy integration, approved-only ownership, pending and revoked status, CSRF/origin, invalid fields/URLs, duplicate suppression, private history, moderator queue and revocation. No production DB.')
