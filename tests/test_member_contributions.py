"""Run against actual Flask app routes, local SQLite adapter only; no live writes."""
import os,re,sys,sqlite3,tempfile,shutil,unittest,io,json
from PIL import Image
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
from werkzeug.security import generate_password_hash
import psycopg
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
TMP=tempfile.TemporaryDirectory()
ROOT=Path(TMP.name)
shutil.copytree(BASE/'community',ROOT/'community')
for d in ('catalog','public'):(ROOT/d).symlink_to(BASE/d,target_is_directory=True)
sys.path.insert(0,str(ROOT/'community'))
DB=ROOT/'member.sqlite'
ORIGIN='https://guelizmarrakech.com'
class Conn:
 def __init__(self):
  self.c=sqlite3.connect(DB);self.c.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r));self.c.create_function('octet_length',1,lambda b:len(b));self.c.create_function('now',0,lambda:datetime.now().isoformat());self.c.create_function('to_char',2,lambda v,_:v[:10]);self.c.execute('PRAGMA foreign_keys=ON')
 def __enter__(self):return self
 def __exit__(self,typ,val,tb):
  self.c.rollback() if typ else self.c.commit();self.c.close()
 def execute(self,q,args=()):
  if 'pg_advisory_xact_lock' in q or 'CREATE TABLE IF NOT EXISTS' in q or q.startswith(('ALTER TABLE reviews ADD COLUMN','ALTER TABLE photos ADD COLUMN')):return self.c.execute('SELECT 1')
  q=re.sub(r' FOR UPDATE(?: OF [a-z,]+)?','',q.replace('%s','?'))
  return self.c.execute(q,args)

def init():
 with sqlite3.connect(DB) as c:
  c.executescript('''
  CREATE TABLE member(id INTEGER PRIMARY KEY,name TEXT,email TEXT,username TEXT,password TEXT,session_version INTEGER DEFAULT 0,verified BOOLEAN);
  CREATE TABLE reviews(member_id INTEGER,place TEXT,recommend BOOLEAN,body TEXT,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP,revision TEXT DEFAULT '',details TEXT NOT NULL DEFAULT '{}',PRIMARY KEY(member_id,place));
  CREATE TABLE photos(id TEXT PRIMARY KEY,member_id INTEGER,place TEXT,body BLOB,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP,review_attached BOOLEAN NOT NULL DEFAULT false);
  CREATE TABLE saved_places(member_id INTEGER,place TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(member_id,place));
  CREATE TABLE reactions(member_id INTEGER,place TEXT,kind TEXT,PRIMARY KEY(member_id,place,kind));
  CREATE TABLE corrections(id INTEGER PRIMARY KEY,place TEXT,lang TEXT,body TEXT,status TEXT,created TEXT);
  CREATE TABLE moderation_audit(target TEXT,kind TEXT,status TEXT);
  CREATE TABLE attempt(key TEXT,minute INTEGER,count INTEGER,PRIMARY KEY(key,minute));
  CREATE TABLE member_identity(provider TEXT,member_id INTEGER);
  CREATE TABLE owner_claims(id INTEGER PRIMARY KEY,member_id INTEGER,place TEXT,status TEXT);
  CREATE TABLE photo_attribution(photo_id TEXT PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,claim_id INTEGER REFERENCES owner_claims(id) ON DELETE CASCADE,source_note TEXT NOT NULL DEFAULT '');
  CREATE TABLE photo_orientation_hints(photo_id TEXT PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,model TEXT NOT NULL,angle INTEGER NOT NULL,confident BOOLEAN NOT NULL);
  CREATE TABLE owner_review_replies(id TEXT PRIMARY KEY,reviewer_id INTEGER,place TEXT,claim_id INTEGER,review_revision TEXT,revision TEXT,lang TEXT,body TEXT,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP,updated TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(reviewer_id,place) REFERENCES reviews(member_id,place) ON DELETE CASCADE,UNIQUE(reviewer_id,place,claim_id));
  CREATE TABLE business_questions(id INTEGER PRIMARY KEY,place TEXT,body TEXT,status TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE business_answers(id INTEGER PRIMARY KEY,question_id INTEGER,claim_id INTEGER,body TEXT,status TEXT);
  CREATE TABLE contribution_helpful(voter_id INTEGER,kind TEXT,place TEXT,target TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(voter_id,kind,place,target));
  CREATE TABLE contributor_preferences(member_id INTEGER PRIMARY KEY,show_review_count BOOLEAN NOT NULL DEFAULT false);
  ''')
  c.executemany('INSERT INTO member(id,name,username,password,verified) VALUES(?,?,?,?,?)',[(1,'A','a-user',generate_password_hash('local-password-1'),1),(2,'B','b-user',generate_password_hash('local-password-2'),1)])
init()
os.environ.update(DATABASE_URL='local-test-never-production',SESSION_SECRET='S'*64,COMMUNITY_MODERATOR_KEY='M'*32,COMMUNITY_MODE='username',COMMUNITY_REGISTRATION='true',COMMUNITY_STAGING='false',PUBLIC_ORIGIN=ORIGIN)
with patch.object(psycopg,'connect',lambda *_a,**_k:Conn()):import app as module
module.app.config.update(TESTING=True)
SLUG=next(iter(module.PLACES));BODY='An original local-only review with twenty characters.';NEW='An edited contribution that requires a fresh review.';PID='local-test-photo-1'

def rows(q,args=()):
 with Conn() as c:return c.execute(q,args).fetchall()

def get(c,path):return c.get(path,base_url=ORIGIN)
def csrf(c):return get(c,'/api/session').json['csrf']
def post(c,path,body=None,token=True,origin=ORIGIN):return c.post(path,base_url=ORIGIN,json=body or {},headers={'Origin':origin,'X-CSRF-Token':csrf(c) if token else 'bad'})
def modpost(c,path,body):return c.post(path,base_url=ORIGIN,data={**body,'csrf':csrf(c)},headers={'Origin':ORIGIN})

class Tests(unittest.TestCase):
 def setUp(self):
  self.patch=patch.object(psycopg,'connect',lambda *_a,**_k:Conn());self.patch.start()
  with Conn() as c:
   for t in ('contribution_helpful','contributor_preferences','photo_orientation_hints','photo_attribution','owner_review_replies','owner_claims','business_answers','business_questions','reviews','photos','saved_places','reactions','attempt','moderation_audit'):c.execute('DELETE FROM '+t)
   c.execute('INSERT INTO reviews(member_id,place,recommend,body,status,revision) VALUES(?,?,?,?,?,?)',(1,SLUG,True,BODY,'approved','old-rev'))
   c.execute('INSERT INTO photos(id,member_id,place,body,status) VALUES(?,?,?,?,?)',(PID,1,SLUG,b'local-bytes','pending'))
  self.a=module.app.test_client();self.b=module.app.test_client();self.guest=module.app.test_client();self.mod=module.app.test_client()
  for c,u,p in ((self.a,'a-user','local-password-1'),(self.b,'b-user','local-password-2')):self.assertEqual(post(c,'/api/auth/login',{'username':u,'password':p}).status_code,200)
 def tearDown(self):self.patch.stop()
 def test_review_isolation_csrf_edit_delete_and_public(self):
  path='/api/me/reviews/'+SLUG
  self.assertEqual(post(self.guest,path+'/edit',{'text':NEW,'recommend':'no'}).status_code,401)
  self.assertEqual(post(self.b,path+'/edit',{'text':NEW,'recommend':'no'}).status_code,404)
  self.assertEqual(post(self.a,path+'/edit',{'text':NEW,'recommend':'no'},False).status_code,403)
  self.assertEqual(post(self.a,path+'/edit',{'text':NEW,'recommend':'no'},origin='https://evil.test').status_code,403)
  self.assertEqual(post(self.a,path+'/edit',{'text':'short','recommend':'yes'}).status_code,400)
  self.assertEqual(post(self.a,path+'/edit',{'text':NEW,'recommend':True}).status_code,400)
  r=post(self.a,path+'/edit',{'text':NEW,'recommend':'no'});self.assertEqual(r.status_code,200);self.assertEqual(r.json['review']['status'],'pending');self.assertEqual(r.json['review']['body'],NEW);self.assertFalse(r.json['review']['recommend'])
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'],[])
  self.assertEqual(get(self.a,'/api/me/portal').json['reviews'][0]['body'],NEW);self.assertEqual(get(self.b,'/api/me/portal').json['reviews'],[])
  self.assertEqual(post(self.b,path+'/delete').status_code,404)
  self.assertEqual(post(self.a,path+'/delete').status_code,200);self.assertEqual(rows('SELECT * FROM reviews'),[])
  self.assertEqual(post(self.a,path+'/delete').status_code,404)
 def test_stale_moderation_cannot_publish_new_review(self):
  path='/api/me/reviews/'+SLUG
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  post(self.a,path+'/edit',{'text':NEW,'recommend':'yes'})
  rev=rows('SELECT revision FROM reviews')[0]['revision'];self.assertNotEqual(rev,'old-rev')
  r=get(self.mod,'/moderation');self.assertEqual(r.status_code,200);self.assertIn(rev,r.get_data(as_text=True))
  wrong={'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':'old-rev','review_status':'pending'}
  self.assertEqual(modpost(self.mod,'/moderation/decision',wrong).status_code,409)
  self.assertEqual(rows('SELECT status FROM reviews')[0]['status'],'pending')
  self.assertEqual(modpost(self.mod,'/moderation/decision',{**wrong,'review_revision':rev}).status_code,303)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['text'],NEW)
 def test_structured_review_fields_and_moderation(self):
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  from review_details import PLACES as GROUPS,TAX
  group=TAX['groups'][GROUPS[SLUG]]
  details={'verdict':'mixed','headline':'Detailed local test','context':group['contexts'][0],'aspects':{group['aspects'][0]:'good'},'lang':'en','visit_month':'2026-01'}
  r=post(self.a,'/api/me/reviews/'+SLUG+'/edit',{'text':NEW,'recommend':'no','details':details})
  self.assertEqual(r.status_code,200);self.assertEqual(r.json['review']['details'],details)
  private=get(self.a,'/api/me/portal').json['reviews'][0];self.assertEqual(private['details'],details)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'],[])
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/edit',{'text':NEW,'recommend':'yes','details':details}).status_code,400)
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/edit',{'text':NEW,'recommend':'no','details':{**details,'aspects':{'invented_aspect':'excellent'}}}).status_code,400)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  public=get(self.guest,'/api/places/'+SLUG).json['reviews'][0];self.assertEqual(public['details'],details)
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/delete').status_code,200)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'],[])
  created=post(self.a,'/api/places/'+SLUG+'/review',{'text':BODY,'recommend':'no','details':details});self.assertEqual(created.status_code,200);self.assertEqual(get(self.a,'/api/me/portal').json['reviews'][0]['details'],details);self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'],[])
 def test_review_attachments_are_atomic_and_approved_only(self):
  def up(client,path,rights='yes',count=2,broken=False):
   def photo():
    b=io.BytesIO()
    if broken:b.write(b'not an image')
    else:Image.new('RGB',(16,16),(130,90,60)).save(b,'JPEG')
    b.seek(0);return b
   return client.post(path,base_url=ORIGIN,data={'review':json.dumps({'text':NEW,'recommend':'yes'}),'rights':rights,'photos':[(photo(),f'test-{i}.jpg') for i in range(count)]},headers={'Origin':ORIGIN,'X-CSRF-Token':csrf(client)})
  path='/api/places/'+SLUG+'/review'
  self.assertEqual(up(self.a,path,rights='no').status_code,400)
  self.assertEqual(up(self.a,path,count=5).status_code,400)
  self.assertEqual(up(self.a,path,broken=True).status_code,400)
  self.assertEqual(rows('SELECT count(*) n FROM photos WHERE review_attached=true')[0]['n'],0)
  self.assertEqual(up(self.a,path).status_code,200)
  private=get(self.a,'/api/me/portal').json['reviews'][0]
  self.assertEqual(len(private['photos']),2)
  self.assertEqual(get(self.b,'/api/me/portal').json['photos'],[])
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'],[])
  photo_id=private['photos'][0]['id'];self.assertEqual(get(self.guest,'/api/photos/'+photo_id).status_code,404)
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'photo','status':'approved','id':photo_id}).status_code,303)
  self.assertEqual(get(self.guest,'/api/photos/'+photo_id).status_code,404)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  public=get(self.guest,'/api/places/'+SLUG).json['reviews'][0]
  self.assertEqual([x['id'] for x in public['photos']],[photo_id]);self.assertEqual(public['photos'][0]['source'],'visitor');self.assertRegex(public['photos'][0]['date'],r'^\d{4}-\d{2}-\d{2}$');self.assertNotIn('member_id',public)
  self.assertEqual(get(self.guest,'/api/photos/'+photo_id).status_code,200)
  fail=up(self.a,path,count=3);self.assertEqual(fail.status_code,400)
  self.assertEqual(rows('SELECT status,revision FROM reviews')[0],{'status':'approved','revision':rev})
  self.assertEqual(up(self.a,'/api/me/reviews/'+SLUG+'/edit',count=1).status_code,200)
  self.assertEqual(get(self.guest,'/api/photos/'+photo_id).status_code,404)
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/delete').status_code,200)
  self.assertEqual(rows('SELECT count(*) n FROM photos WHERE review_attached=true')[0]['n'],0)
  self.assertEqual(rows('SELECT count(*) n FROM photos WHERE review_attached=false')[0]['n'],1)
 def test_verified_owner_review_replies(self):
  base='/owner/engagement?lang=en&place='+SLUG
  self.assertEqual(get(self.guest,base).status_code,403)
  self.assertEqual(get(self.b,base).status_code,403)
  with Conn() as c:c.execute("INSERT INTO owner_claims VALUES(5,2,?,'pending')",(SLUG,))
  self.assertEqual(get(self.b,base).status_code,403)
  with Conn() as c:c.execute("UPDATE owner_claims SET status='approved' WHERE id=5")
  self.assertEqual(get(self.a,base).status_code,403)
  page=get(self.b,base);self.assertEqual(page.status_code,200);self.assertIn(BODY,page.get_data(as_text=True));self.assertIn('Your response',page.get_data(as_text=True))
  self.assertEqual(get(self.b,base+'&tab=questions').status_code,200)
  ref=re.search(r'name="ref" value="([^"]+)"',page.get_data(as_text=True))[1]
  answer='Thanks for sharing your experience. We appreciate this feedback.'
  data={'ref':ref,'action':'reply','body':answer}
  self.assertEqual(modpost(self.a,base,data).status_code,403)
  self.assertEqual(modpost(self.b,base,{**data,'ref':'invalid'}).status_code,400)
  self.assertEqual(modpost(self.b,base,{**data,'body':'Contact us at test@example.com'}).status_code,200)
  self.assertEqual(rows('SELECT * FROM owner_review_replies'),[])
  self.assertEqual(modpost(self.b,base,data).status_code,303)
  self.assertIsNone(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['reply'])
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  mod=get(self.mod,'/moderation/review-replies');self.assertEqual(mod.status_code,200);body=mod.get_data(as_text=True);self.assertIn(answer,body);ident=re.search(r'name="id" value="([^"]+)"',body)[1];token=re.search(r'name="token" value="([^"]+)"',body)[1]
  # Edit pending reply; stale approval must fail.
  self.assertEqual(modpost(self.b,base,{**data,'body':answer+' Thank you.'}).status_code,303)
  self.assertEqual(modpost(self.mod,'/moderation/review-replies',{'id':ident,'token':token,'status':'approved'}).status_code,409)
  token=re.search(r'name="token" value="([^"]+)"',get(self.mod,'/moderation/review-replies').get_data(as_text=True))[1]
  self.assertEqual(modpost(self.mod,'/moderation/review-replies',{'id':ident,'token':token,'status':'approved'}).status_code,303)
  public=get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['reply']
  self.assertEqual(public['attribution'],'verified_business');self.assertNotIn('reviewer_id',public);self.assertNotIn('claim_id',public);self.assertEqual(get(self.a,'/api/me/portal').json['reviews'][0]['reply'],public);self.assertEqual(get(self.b,'/api/me/portal').json['reviews'],[])
  with Conn() as c:c.execute("UPDATE owner_claims SET status='revoked' WHERE id=5")
  self.assertIsNone(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['reply'])
  self.assertEqual(modpost(self.b,base,data).status_code,403)
  with Conn() as c:c.execute("UPDATE owner_claims SET status='approved' WHERE id=5")
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/edit',{'text':NEW,'recommend':'yes'}).status_code,200)
  self.assertEqual(modpost(self.b,base,data).status_code,409)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  self.assertIsNone(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['reply'])
  newref=re.search(r'name="ref" value="([^"]+)"',get(self.b,base).get_data(as_text=True))[1]
  self.assertEqual(modpost(self.b,base,{**data,'ref':newref}).status_code,303)
  self.assertEqual(post(self.a,'/api/me/reviews/'+SLUG+'/delete').status_code,200)
  self.assertEqual(rows('SELECT * FROM owner_review_replies'),[])
 def test_same_domain_moderation_alias(self):
  base='/owner/moderation'
  guest=get(self.guest,base);self.assertEqual(guest.status_code,200);self.assertIn('action="/owner/moderation/login"',guest.get_data(as_text=True));self.assertIn('no-store',guest.headers['Cache-Control'])
  self.assertEqual(get(self.guest,base+'/review-replies').status_code,403)
  self.assertEqual(get(self.guest,base+'/invalid').status_code,404)
  self.assertEqual(get(self.guest,base+'/decision').status_code,405)
  login=modpost(self.mod,base+'/login',{'key':'M'*32});self.assertEqual(login.status_code,303);self.assertEqual(login.headers['Location'],base)
  self.assertEqual(get(self.mod,base+'/review-replies').status_code,200)
  content=get(self.mod,base).get_data(as_text=True)
  self.assertIn('href="/owner/moderation/review-replies"',content);self.assertIn('action="/owner/moderation/decision"',content)
  response=modpost(self.mod,base+'/logout',{});self.assertEqual(response.status_code,303);self.assertEqual(response.headers['Location'],base)
  self.assertEqual(get(self.mod,base+'/review-replies').status_code,403)
 def test_contexts_are_specific_optional_and_multiple(self):
  from review_details import PLACE_TYPES,PLACES as GROUPS,TAX,context_sections,details as validate_details
  for place,typ in PLACE_TYPES.items():
   sections=context_sections(place);options=[k for sec in sections for k in sec['options']]
   self.assertEqual(len(options),len(set(options)),place);self.assertTrue(all(len(TAX['labels'][k])==4 for k in options),place)
   self.assertTrue(all(0<sec['max']<=len(sec['options']) for sec in sections),place)
   chosen=[k for sec in sections for k in sec['options'][:1]]
   self.assertEqual(validate_details({'contexts':chosen},place,'yes')['contexts'],chosen)
   self.assertEqual(validate_details({'contexts':[]},place,'yes'),{})
  def allowed(typ):
   slug=next(p for p,t in PLACE_TYPES.items() if t==typ)
   return {v for sec in context_sections(slug) for v in sec['options']}
  self.assertTrue({'lunch','dinner','brunch','business_meal','family','birthday','takeaway','delivery','solo'}.issubset(allowed('moroccan')))
  self.assertNotIn('dancing',allowed('moroccan'));self.assertIn('dancing',allowed('nightclub'));self.assertNotIn('breakfast',allowed('nightclub'))
  self.assertIn('screening',allowed('cinema'));self.assertNotIn('screening',allowed('dentist'))
  self.assertIn('prescription',allowed('pharmacy'));self.assertNotIn('prescription',allowed('gym'))
  path='/api/me/reviews/'+SLUG+'/edit';chosen=['lunch','dining','birthday','family','children']
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'contexts':chosen,'lang':'en'}}).status_code,200)
  private=get(self.a,'/api/me/portal').json['reviews'][0];self.assertEqual(private['details']['contexts'],chosen)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'contexts':['nightout']}}).status_code,400)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'contexts':['lunch','dinner','breakfast','brunch']}}).status_code,400)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'contexts':['lunch','lunch']}}).status_code,400)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'contexts':'lunch'}}).status_code,400)
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['details']['contexts'],chosen)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'context':'family'}}).status_code,200)
  self.assertEqual(get(self.a,'/api/me/portal').json['reviews'][0]['details']['context'],'family')
 def test_quality_questions_and_answers_for_every_establishment(self):
  from review_details import PLACE_TYPES,PLACES as GROUPS,TAX,quality_questions,details as validate_details
  for place,typ in PLACE_TYPES.items():
   questions=quality_questions(place)
   self.assertTrue(len(questions)>=7,place)
   self.assertTrue(all(len(v['label'])==4 and all(len(TAX['answer_choices'][k])==4 for k in TAX['answer_scales'][v['scale']]) for v in questions.values()),place)
   selected={k:TAX['answer_scales'][v['scale']][0] for k,v in questions.items()}
   self.assertEqual(validate_details({'answers':selected},place,'yes')['answers'],selected)
   self.assertEqual(validate_details({'answers':{}},place,'yes'),{})
  def allowed(typ):
   slug=next(p for p,t in PLACE_TYPES.items() if t==typ)
   return quality_questions(slug)
  restaurant=allowed('moroccan')
  self.assertTrue({'food_taste','drinks','service_speed','staff_friendliness','atmosphere','seating','cleanliness','music_volume','value','booking_ease'}.issubset(restaurant))
  self.assertNotIn('room_quality',restaurant)
  self.assertIn('room_quality',allowed('hotel'));self.assertIn('wifi_reliability',allowed('cowork'));self.assertIn('equipment_quality',allowed('gym'));self.assertIn('product_quality',allowed('clothingstore'));self.assertIn('view_quality',allowed('cinema'));self.assertIn('privacy',allowed('pharmacy'));self.assertIn('music_volume',allowed('nightclub'));self.assertIn('fee_transparency',allowed('agency'));self.assertIn('tracking',allowed('parcelservice'))
  path='/api/me/reviews/'+SLUG+'/edit';chosen={'food_taste':'excellent','service_speed':'slow','music_volume':'no_music','cleanliness':'very_clean','seating':'not_applicable','booking_ease':'easy','value':'good'}
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'answers':chosen,'lang':'en'}}).status_code,200)
  private=get(self.a,'/api/me/portal').json['reviews'][0];self.assertEqual(private['details']['answers'],chosen)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'answers':{'room_quality':'excellent'}}}).status_code,400)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'answers':{'music_volume':'excellent'}}}).status_code,400)
  self.assertEqual(post(self.a,path,{'text':NEW,'recommend':'yes','details':{'answers':['food_taste']}}).status_code,400)
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['reviews'][0]['details']['answers'],chosen)
 def test_star_review_and_real_aggregate(self):
  from review_details import PLACE_TYPES,rating_fields
  from review_details import rating_layout
  for place in PLACE_TYPES:
   self.assertGreaterEqual(len(rating_fields(place)),3,place)
   self.assertTrue(set(rating_layout(place)['primary'])<=set(rating_fields(place)),place)
  self.assertTrue({'food_taste','drinks','service_quality','atmosphere','cleanliness','value'}<=set(rating_layout('le-68-bar-a-vin')['primary']))
  self.assertNotIn('food_taste',rating_layout('theatro-marrakech')['primary'])
  self.assertIn('food_taste',rating_layout('montecristo-marrakech')['primary'])
  self.assertIn('food_taste',rating_fields('nespresso-carre-eden')) # preserve old review
  self.assertNotIn('food_taste',rating_layout('nespresso-carre-eden')['secondary'])
  self.assertIn('food_taste',rating_layout('four-seasons-resort-marrakech')['secondary'])
  url='/api/me/reviews/'+SLUG+'/edit'
  data={'text':'','details':{'rating':5,'ratings':{'food_taste':4,'service_quality':5},'answers':{'music_volume':'no_music'}}}
  self.assertEqual(post(self.a,url,data).status_code,200)
  private=get(self.a,'/api/me/portal').json['reviews'][0]
  self.assertEqual(private['details']['rating'],5);self.assertEqual(private['details']['ratings'],data['details']['ratings'])
  for invalid in [0,6,True,'5',3.5]:
   self.assertEqual(post(self.a,url,{'text':'','details':{'rating':invalid}}).status_code,400)
  self.assertEqual(post(self.a,url,{'text':'','details':{'rating':5,'ratings':{'room_quality':5}}}).status_code,400)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['ratedReviewCount'],0)
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  rev=rows('SELECT revision FROM reviews')[0]['revision']
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'review','status':'approved','member':'1','place':SLUG,'review_revision':rev,'review_status':'pending'}).status_code,303)
  public=get(self.guest,'/api/places/'+SLUG).json
  self.assertEqual(public['ratedReviewCount'],1);self.assertEqual(public['averageRating'],5);self.assertEqual(public['reviews'][0]['details']['rating'],5)
  self.assertEqual(public['criterionRatings'],{'food_taste':{'average':4,'count':1},'service_quality':{'average':5,'count':1}})
 def test_photo_gallery_business_source_permissions_and_budget(self):
  from photo_storage import optimize,MAX_IMAGE_BYTES
  import random
  rng=random.Random(44);im=Image.frombytes('RGB',(1400,1400),rng.randbytes(1400*1400*3));raw=io.BytesIO();im.save(raw,format='PNG');raw.seek(0)
  optimized=optimize(raw);self.assertLessEqual(len(optimized),MAX_IMAGE_BYTES);self.assertEqual(Image.open(io.BytesIO(optimized)).format,'WEBP')
  def photo_file():
   b=io.BytesIO();Image.new('RGB',(600,400),'red').save(b,format='PNG');b.seek(0);return b,'a.png'
  url='/api/owner/businesses/'+SLUG+'/photos'
  def owner_upload(client):return client.post(url,base_url=ORIGIN,data={'rights':'yes','photos':photo_file()},headers={'Origin':ORIGIN,'X-CSRF-Token':csrf(client)})
  self.assertEqual(owner_upload(self.guest).status_code,401);self.assertEqual(owner_upload(self.b).status_code,403)
  with Conn() as c:c.execute("INSERT INTO owner_claims(id,member_id,place,status) VALUES(1,1,%s,'approved')",(SLUG,))
  self.assertEqual(owner_upload(self.a).status_code,201)
  owner_id=rows('SELECT photo_id FROM photo_attribution WHERE claim_id=1')[0]['photo_id']
  self.assertEqual(get(self.guest,'/api/photos/'+owner_id).status_code,404)
  self.assertEqual(get(self.guest,'/api/places/'+SLUG).json['photos'],[])
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  admin_upload=self.mod.post('/owner/moderation/business-photos',base_url=ORIGIN,data={'csrf':csrf(self.mod),'place':SLUG,'rights':'yes','note':'Fixture-only approved source record','photos':photo_file()},headers={'Origin':ORIGIN})
  self.assertEqual(admin_upload.status_code,303)
  admin_id=rows('SELECT photo_id FROM photo_attribution WHERE claim_id IS NULL')[0]['photo_id']
  self.assertEqual(modpost(self.mod,'/owner/moderation/decision',{'kind':'photo','id':owner_id,'status':'approved'}).status_code,303)
  j=get(self.guest,'/api/places/'+SLUG).json;self.assertEqual(len(j['photos']),1);self.assertEqual(j['photos'][0]['source'],'business');self.assertRegex(j['photos'][0]['date'],r'^\d{4}-\d{2}-\d{2}$');self.assertNotIn('source_note',j['photos'][0])
  self.assertEqual(get(self.guest,'/api/photos/'+admin_id).status_code,404)
  self.assertEqual(modpost(self.mod,'/owner/moderation/decision',{'kind':'photo','id':admin_id,'status':'approved'}).status_code,303)
  self.assertEqual(modpost(self.mod,'/owner/moderation/decision',{'kind':'photo','id':PID,'status':'approved'}).status_code,303)
  js=get(self.guest,'/api/places/'+SLUG).json['photos'];self.assertEqual([x['source'] for x in js],['business','business','visitor'])
  with Conn() as c:c.execute("UPDATE owner_claims SET status='revoked' WHERE id=1")
  self.assertEqual(get(self.guest,'/api/photos/'+owner_id).status_code,404)
  self.assertEqual(owner_upload(self.a).status_code,403)
  self.assertEqual([x['id'] for x in get(self.guest,'/api/places/'+SLUG).json['photos']],[admin_id,PID])
  self.assertEqual(get(self.guest,'/api/photos/'+admin_id).status_code,200)
 def test_orientation_only_for_public_approved_photos_and_cached(self):
  endpoint='/api/photos/'+PID+'/orientation'
  self.assertEqual(get(self.guest,endpoint).status_code,404)
  self.assertEqual(modpost(self.mod,'/moderation/login',{'key':'M'*32}).status_code,303)
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'photo','id':PID,'status':'approved'}).status_code,303)
  with patch.object(module,'isolated_hint',return_value={'angle':270,'confident':True}) as detect:
   self.assertEqual(get(self.guest,endpoint).json,{'angle':270,'confident':True})
   self.assertEqual(get(self.guest,endpoint).json,{'angle':270,'confident':True})
   self.assertEqual(detect.call_count,1)
  public=get(self.guest,'/api/places/'+SLUG).json['photos'][0];self.assertEqual(public['rotation'],270);self.assertTrue(public['orientationChecked'])
  self.assertEqual(modpost(self.mod,'/moderation/decision',{'kind':'photo','id':PID,'status':'rejected'}).status_code,303)
  self.assertEqual(get(self.guest,endpoint).status_code,404)
 def test_photo_owner_preview_delete_and_no_public_pending(self):
  p='/api/me/photos/'+PID
  self.assertEqual(get(self.guest,p).status_code,401);self.assertEqual(get(self.b,p).status_code,404);self.assertEqual(get(self.guest,'/api/photos/'+PID).status_code,404)
  r=get(self.a,p);self.assertEqual(r.status_code,200);self.assertIn('no-store',r.headers['Cache-Control']);self.assertEqual(r.data,b'local-bytes')
  self.assertEqual(post(self.b,p+'/delete').status_code,404);self.assertEqual(post(self.a,p+'/delete',token=False).status_code,403);self.assertEqual(post(self.a,p+'/delete').status_code,200);self.assertEqual(get(self.a,p).status_code,404)
 def test_saved_idempotent_and_isolated(self):
  p='/api/me/saved/'+SLUG
  self.assertEqual(post(self.a,p,{'saved':'false'}).status_code,400)
  for _ in range(2):self.assertTrue(post(self.a,p,{'saved':True}).json['saved'])
  self.assertEqual(len(rows('SELECT * FROM saved_places')),1)
  self.assertTrue(get(self.a,'/api/places/'+SLUG).json['mine']['save']);self.assertFalse(get(self.b,'/api/places/'+SLUG).json['mine']['save'])
  post(self.b,p,{'saved':False});self.assertEqual(len(rows('SELECT * FROM saved_places')),1)
  for _ in range(2):self.assertFalse(post(self.a,p,{'saved':False}).json['saved'])
  self.assertEqual(rows('SELECT * FROM saved_places'),[])
 def test_rate_limit(self):
  import hashlib,time
  key=hashlib.sha256((module.SECRET+'member-contribution:1').encode()).hexdigest()
  with Conn() as c:c.execute('INSERT INTO attempt(key,minute,count) VALUES(?,?,?)',(key,int(time.time()//3600),60))
  self.assertEqual(post(self.a,'/api/me/saved/'+SLUG,{'saved':True}).status_code,429)

if __name__=='__main__':unittest.main(verbosity=2)
