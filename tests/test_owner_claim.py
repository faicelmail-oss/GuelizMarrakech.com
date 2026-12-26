"""Integration with the real Flask route registration and session guards.
SQLite adapter exercises SQL transitions, unique indexes, transactions and access.
PostgreSQL-specific advisory locks and dialect are not reproduced here.
Never connects to a production database.
"""
import os,re,sys,sqlite3,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
BASE=Path(os.environ.get('GUELIZ_TEST_SOURCE',str(ROOT)))
sys.path[:0]=[str(ROOT/'community'),str(BASE/'community'),str(BASE/'catalog')]
import psycopg
from werkzeug.security import generate_password_hash

tmp=tempfile.TemporaryDirectory()
dbfile=Path(tmp.name)/'test.sqlite'
def init():
    with sqlite3.connect(dbfile) as c:
        c.executescript("""
        CREATE TABLE member(id INTEGER PRIMARY KEY, name TEXT, email TEXT, username TEXT, password TEXT, session_version INTEGER DEFAULT 0, verified boolean);
        CREATE TABLE moderation_audit(target TEXT,kind TEXT,status TEXT);
        CREATE TABLE photos(id TEXT PRIMARY KEY,member_id INTEGER,place TEXT,body BLOB,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE attempt(key TEXT,minute INTEGER,count INTEGER,PRIMARY KEY(key,minute));
        """)
        c.executemany("INSERT INTO member(id,name,username,password,verified) VALUES(?,?,?,?,?)",[(1,'A','claimant',generate_password_hash('local-password-1'),1),(2,'B','other',generate_password_hash('local-password-2'),1),(3,'C','unverified',generate_password_hash('local-password-3'),0)])
init()

class Conn:
    def __init__(self):
        self.conn=sqlite3.connect(dbfile,timeout=5);self.conn.row_factory=lambda _,r:dict(zip([c[0] for c in _.description],r));self.conn.execute('PRAGMA foreign_keys=ON');self.conn.create_function('to_char',2,lambda v,_:v[:10]);self.conn.create_function('octet_length',1,lambda v:len(v))
    def __enter__(self):return self
    def __exit__(self,typ,val,tb):
        if typ:self.conn.rollback()
        else:self.conn.commit()
        self.conn.close()
    def execute(self,sql,params=()):
        if 'pg_advisory_xact_lock' in sql:return self.conn.execute('SELECT 1')
        if 'CREATE TABLE IF NOT EXISTS member (' in sql or sql.startswith('ALTER TABLE'):return self.conn.execute('SELECT 1')
        sql=sql.replace('bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT').replace('char_length','length').replace('timestamptz NOT NULL DEFAULT now()','TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP').replace('now()','CURRENT_TIMESTAMP').replace('%s','?')
        sql=re.sub(r' FOR UPDATE(?: OF p,q)?','',sql)
        if 'CREATE TABLE' in sql:return self.conn.executescript(sql)
        return self.conn.execute(sql,params)
os.environ.update(DATABASE_URL='local-test-never-production',SESSION_SECRET='S'*64,COMMUNITY_MODERATOR_KEY='M'*32,COMMUNITY_MODE='username',COMMUNITY_REGISTRATION='true',COMMUNITY_STAGING='true',PUBLIC_ORIGIN='https://guelizmarrakech.com')
with patch.object(psycopg,'connect',lambda *a,**kw:Conn()):
    import app as module
    app=module.app
    app.config.update(TESTING=True)
    URL='https://gueliz-community.onrender.com'
    H={'Origin':URL}
    slug='al-fassia-gueliz'
    owner='/owner/'+slug+'?lang=en&return=/en/restaurants/'+slug+'/'
    first=app.test_client();other=app.test_client();guest=app.test_client();admin=app.test_client()
    def get(c,p):return c.get(p,base_url=URL)
    def csrf(c):return get(c,'/api/session').json['csrf']
    def post(c,p,data,headers=H):return c.post(p,base_url=URL,data={'csrf':csrf(c),**data},headers=headers)
    def login(c,user,pw):
        r=c.post('/api/auth/login',base_url=URL,json={'username':user,'password':pw},headers={**H,'X-CSRF-Token':csrf(c)})
        assert r.status_code==200 and r.json['user']
    def rows(q,params=()):
        with Conn() as d:return d.execute(q,params).fetchall()
    def assert_status(r,status):
        assert r.status_code==status,(r.status_code,r.get_data(as_text=True)[:300])
    # Public entry links and fully localized pages, private/noindex, no unsafe redirect.
    for lang,legacy,label in [('fr','etablissement','Je représente cet établissement'),('en','en/place','I represent this establishment'),('ar','ar/makan','أمثل هذه المؤسسة'),('es','es/establecimiento','Represento a este establecimiento')]:
        p=get(guest,'/'+legacy+'/'+slug+'/')
        assert_status(p,200)
        s=p.get_data(as_text=True)
        assert s.count('owner-claim-link')==1 and label in s and s.count('class="profile-correction"')==1 and 'source-section' not in s
        r=get(guest,'/owner/'+slug+'?lang='+lang+'&return=//evil.test/')
        assert_status(r,200);assert 'no-store' in r.headers['Cache-Control'] and 'noindex' in r.headers['X-Robots-Tag']
        assert 'evil.test' not in r.get_data(as_text=True)
    assert_status(get(guest,'/owner/nonexistent'),404)
    assert_status(get(guest,'/moderation/owners'),403)
    assert_status(post(guest,owner,{'action':'claim'}),401)
    login(first,'claimant','local-password-1')
    claim={'action':'claim','first_name':'Fictional','last_name':'Claimant','role':'manager','role_detail':'Operations','email':'private-claimant@example.com','phone':'+212 600 000 001','website':'https://example.com/business','business_page':'https://example.com/public-listing','proof':'Fixture public verification information.','confirm':'yes'}
    assert_status(first.post(owner,base_url=URL,data={**claim,'csrf':'bad'},headers=H),403)
    assert_status(post(first,owner,claim,headers={'Origin':'https://evil.test'}),403)
    for lang in ('fr','en','ar','es'):
        html=get(first,'/owner/'+slug+'?lang='+lang).get_data(as_text=True)
        assert 'id="business-claim-form"' in html and 'name="first_name"' in html and 'name="last_name"' in html and 'name="role" required' in html
        assert 'name="email" type="email"' in html and 'name="phone" type="tel"' in html and 'name="website" type="url"' in html and 'name="business_page" type="url"' in html
        assert 'preferred' not in html.lower() and 'noindex,nofollow,noarchive' in html
    # Invalid requests are rejected and escaped, not persisted.
    for patch in [{'first_name':''},{'last_name':''},{'role':''},{'role':'CEO'},{'role':'other','role_detail':''},{'email':'not-an-email'},{'phone':'invalid'},{'website':'javascript:alert(1)'},{'business_page':'http://127.0.0.1/'},{'proof':'Test <script>alert(1)</script>'},{'confirm':''}]:
        invalid=post(first,owner,{**claim,**patch})
        assert_status(invalid,400)
        assert '<script>alert(1)</script>' not in invalid.get_data(as_text=True)
    assert rows('SELECT * FROM owner_claims')==[]
    assert_status(post(first,owner,claim),303)
    claims=rows('SELECT * FROM owner_claims');assert len(claims)==1 and claims[0]['status']=='pending'
    cid=claims[0]['id'];challenge=claims[0]['challenge'];assert challenge.startswith('GZ-')
    r=get(first,owner);assert challenge in r.get_data(as_text=True) and 'private-claimant@example.com' in r.get_data(as_text=True)
    details=rows('SELECT * FROM owner_claim_details');assert len(details)==1 and details[0]['first_name']=='Fictional' and details[0]['role_code']=='manager' and details[0]['website']=='https://example.com/business'
    assert 'private-claimant@example.com' not in get(guest,owner).get_data(as_text=True)
    assert_status(post(first,owner,claim),409)
    assert_status(post(first,owner,{'action':'propose','claim_id':cid,'kind':'hours','body':'The new confirmed opening hours.'}),403)
    login(other,'other','local-password-2')
    assert challenge not in get(other,owner).get_data(as_text=True) and 'private-claimant@example.com' not in get(other,owner).get_data(as_text=True)
    assert_status(post(other,owner,{'action':'proof','claim_id':cid,'proof':'Not my claim'}),403)
    assert_status(post(other,owner,{'action':'withdraw','claim_id':cid,'confirm':'yes'}),403)
    assert_status(post(other,owner,claim),303)
    otherid=rows("SELECT id FROM owner_claims WHERE member_id=2")[0]['id']
    assert_status(post(first,owner,{'action':'proof','claim_id':cid,'proof':'Official public verification location: https://example.com/verify','website':'https://example.com/verify','business_page':'https://example.com/public-listing'}),303)
    assert_status(post(first,'/moderation/owners',{'kind':'claim','id':cid,'status':'approved'}),403)
    assert_status(post(admin,'/moderation/login',{'key':'M'*32}),303)
    mod=get(admin,'/moderation/owners');assert_status(mod,200);assert challenge in mod.get_data(as_text=True) and 'private-claimant@example.com' in mod.get_data(as_text=True) and 'Submitted contact and links are not verified' in mod.get_data(as_text=True)
    assert_status(post(admin,'/moderation/owners',{'kind':'claim','id':cid,'status':'approved'}),400)
    approve={'kind':'claim','id':cid,'status':'approved','method':'official_web_challenge','note':'Local fixture independent challenge check, not a real business.','verified':'yes'}
    assert_status(post(admin,'/moderation/owners',approve),303)
    assert_status(post(admin,'/moderation/owners',{**approve,'id':otherid}),409)
    assert len(rows("SELECT id FROM owner_claims WHERE status='approved'"))==1
    assert_status(post(other,owner,{'action':'propose','claim_id':cid,'kind':'hours','body':'Not allowed on someone else claim'}),403)
    assert_status(post(other,owner,{'action':'propose','claim_id':otherid,'kind':'hours','body':'Not approved.'}),403)
    # Verified owner proposes a change; never appears publicly until actual build.
    body='Local fixture only: corrected hours, 10:30 to 19:45.'
    assert_status(post(first,owner,{'action':'propose','claim_id':cid,'kind':'hours','body':body}),303)
    prop=rows('SELECT id,status FROM owner_proposals')[0];pid=prop['id'];assert prop['status']=='pending'
    assert body in get(first,owner).get_data(as_text=True)
    assert body not in get(other,owner).get_data(as_text=True)
    assert body not in get(guest,'/en/place/'+slug+'/').get_data(as_text=True)
    assert_status(post(admin,'/moderation/owners',{'kind':'proposal','id':pid,'status':'published','published':'yes'}),409)
    assert_status(post(admin,'/moderation/owners',{'kind':'proposal','id':pid,'status':'accepted'}),303)
    assert rows('SELECT status FROM owner_proposals WHERE id=?',(pid,))[0]['status']=='accepted'
    assert body not in get(guest,'/en/place/'+slug+'/').get_data(as_text=True)
    assert_status(post(admin,'/moderation/owners',{'kind':'proposal','id':pid,'status':'published'}),409)
    # Revoke while an accepted proposal still awaits real publication.
    assert_status(post(admin,'/moderation/owners',{'kind':'claim','id':cid,'status':'revoked','note':'Ownership verification withdrawn in local fixture'}),303)
    assert rows('SELECT status FROM owner_proposals WHERE id=?',(pid,))[0]['status']=='withdrawn'
    assert_status(post(first,owner,{'action':'propose','claim_id':cid,'kind':'hours','body':'Revoked access should be denied.'}),403)
    assert_status(post(admin,'/moderation/owners',{'kind':'proposal','id':pid,'status':'published','published':'yes'}),409)
    assert_status(post(admin,'/moderation/owners',{**approve,'id':otherid}),303)
    # Owner relinquishment; no lingering access.
    assert_status(post(other,owner,{'action':'withdraw','claim_id':otherid}),400)
    assert_status(post(other,owner,{'action':'withdraw','claim_id':otherid,'confirm':'yes'}),303)
    assert_status(post(other,owner,{'action':'propose','claim_id':otherid,'kind':'menu','body':'Cannot act after withdrawal'}),403)
    assert len(rows("SELECT id FROM owner_claims WHERE status='approved'"))==0
    assert all(r['status']!='approved' for r in rows('SELECT status FROM owner_claims'))
    with Conn() as d:
        old=d.execute("INSERT INTO owner_claims(member_id,place,lang,role,contact,proof,challenge) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id",(1,slug,'en','Legacy manager','legacy@example.com','Old proof <script>alert(1)</script>','GZ-LEGACY-FIXTURE')).fetchone()['id']
    page=get(first,owner).get_data(as_text=True)
    assert 'GZ-LEGACY-FIXTURE' in page and 'Existing request' in page and '&lt;script&gt;' in page and '<script>alert(1)</script>' not in page
    assert_status(post(first,owner,{'action':'proof','claim_id':old,'proof':'Legacy request new public proof.'}),303)
    assert_status(post(first,owner,{'action':'withdraw','claim_id':old,'confirm':'yes'}),303)
    assert not rows('SELECT * FROM owner_claim_details WHERE claim_id=?',(old,))

    # A normal unverified member session cannot submit claims.
    bad=app.test_client()
    with bad.session_transaction(base_url=URL) as ss:ss['uid']=3;ss['version']=0
    assert_status(post(bad,owner,claim),401)
    print('Flask integration passed: 4 localized links/forms; account login; origin/CSRF; duplicate claims; claim privacy; proof update; moderator verification; competing claimant; membership/ownership boundaries; private proposals; publication gating; revocation, relinquishment, audit. Production DB not used.')
