"""Guéliz community service. Serves the existing crawlable site and same-origin API."""
import os, re, json, secrets, hashlib, hmac, io, time, urllib.request, urllib.error, unicodedata
from pathlib import Path
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, request, jsonify, session, send_file, send_from_directory, abort, redirect, render_template_string, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from PIL import Image, ImageOps
import psycopg
from psycopg.rows import dict_row
ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/'public'
URL=os.environ['DATABASE_URL']
SECRET=os.environ['SESSION_SECRET']
if len(SECRET)<32:raise RuntimeError('SESSION_SECRET must contain at least 32 characters')
EMAIL_KEY=os.environ.get('RESEND_API_KEY','')
EMAIL_FROM=os.environ.get('COMMUNITY_EMAIL_FROM','')
SITE=os.environ.get('PUBLIC_ORIGIN','https://guelizmarrakech.com').rstrip('/')
PUBLIC_ORIGINS={'https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com','https://www.guelizmarrakech.com'}
STAGING=os.environ.get('COMMUNITY_STAGING','true').lower()=='true'
MODE=os.environ.get('COMMUNITY_MODE','username')
REGISTRATION=os.environ.get('COMMUNITY_REGISTRATION','false').lower()=='true' and (MODE=='username' or bool(EMAIL_KEY and EMAIL_FROM))
MOD_KEY=os.environ.get('COMMUNITY_MODERATOR_KEY','')
TEST_KEY=os.environ.get('COMMUNITY_TEST_KEY','')
app=Flask(__name__,static_folder=None)
app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
app.config.update(SECRET_KEY=SECRET,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SECURE=True,SESSION_COOKIE_SAMESITE='Lax',MAX_CONTENT_LENGTH=7*1024*1024,PERMANENT_SESSION_LIFETIME=60*60*24*30)
Image.MAX_IMAGE_PIXELS=24_000_000
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
PLACES={slug(x['name']):x['name'] for x in json.loads((ROOT/'catalog/establishments.json').read_text())}
from private_business_demo import SLUG as DEMO_SLUG, NAME as DEMO_NAME, RECORD as DEMO_RECORD, active as demo_active, install as install_demo
PLACES[DEMO_SLUG]=DEMO_NAME
def db():return psycopg.connect(URL,row_factory=dict_row)
install_demo(app,db)
SCHEMA="""
CREATE TABLE IF NOT EXISTS member (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,email text UNIQUE NOT NULL, name text NOT NULL,password text NOT NULL, verified boolean NOT NULL DEFAULT false,created timestamptz NOT NULL DEFAULT now());
ALTER TABLE member ALTER COLUMN email DROP NOT NULL;
ALTER TABLE member ADD COLUMN IF NOT EXISTS username text;
ALTER TABLE member ADD COLUMN IF NOT EXISTS recovery_hash text;
ALTER TABLE member ADD COLUMN IF NOT EXISTS session_version int NOT NULL DEFAULT 0;
CREATE UNIQUE INDEX IF NOT EXISTS member_username_unique ON member(username) WHERE username IS NOT NULL;
CREATE TABLE IF NOT EXISTS moderation_audit (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, target text NOT NULL, kind text NOT NULL, status text NOT NULL, created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS verification (member_id bigint PRIMARY KEY REFERENCES member ON DELETE CASCADE,code_hash text NOT NULL,expires timestamptz NOT NULL);
CREATE TABLE IF NOT EXISTS reactions (member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,kind text NOT NULL CHECK(kind IN ('like','follow')),PRIMARY KEY(member_id,place,kind));
CREATE TABLE IF NOT EXISTS saved_places (member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,created timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(member_id,place));
CREATE TABLE IF NOT EXISTS reviews (member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,recommend boolean NOT NULL,body text NOT NULL,status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),created timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(member_id,place));
CREATE TABLE IF NOT EXISTS photos (id text PRIMARY KEY,member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,body bytea NOT NULL,status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS corrections (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,place text NOT NULL,lang text NOT NULL CHECK(lang IN ('fr','en','ar','es')),body text NOT NULL CHECK(char_length(body) BETWEEN 10 AND 2000),status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),created timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS corrections_status ON corrections(status,created);
CREATE INDEX IF NOT EXISTS reviews_place ON reviews(place,status);
CREATE INDEX IF NOT EXISTS photos_place ON photos(place,status);
CREATE INDEX IF NOT EXISTS reactions_place ON reactions(place,kind);
CREATE TABLE IF NOT EXISTS attempt (key text NOT NULL,minute bigint NOT NULL,count int NOT NULL,PRIMARY KEY(key,minute));
"""
from review_photos import SCHEMA as REVIEW_PHOTOS_SCHEMA, payload as attachment_payload, insert as attach_photos, AttachmentError
from member_contributions import SCHEMA as MEMBER_CONTRIBUTION_SCHEMA, install as install_member_contributions
from review_details import SCHEMA as REVIEW_DETAILS_SCHEMA, payload as review_payload, decode as decode_review, moderation_summary as review_summary, Invalid as InvalidReview
from provider_auth import SCHEMA as PROVIDER_SCHEMA, enabled_methods, install as install_provider_auth
from owner_review_replies import SCHEMA as OWNER_REVIEW_REPLY_SCHEMA, install as install_owner_review_replies, public_replies, member_replies
from owner_claim import SCHEMA as OWNER_SCHEMA, install as install_owner_claims
from owner_notifications import SCHEMA as OWNER_NOTIFICATION_SCHEMA, install_worker as install_owner_notification_worker
from photo_storage import SCHEMA as PHOTO_ATTRIBUTION_SCHEMA, optimize as optimize_photo, ensure_budget as photo_budget, store_business, PhotoError, PUBLIC_PHOTO_CONDITION
from photo_orientation import SCHEMA as PHOTO_ORIENTATION_SCHEMA, MODEL_VERSION as ORIENTATION_VERSION, isolated_hint, confirmed_angle
from owner_workspace import SCHEMA as OWNER_WORKSPACE_SCHEMA, install as install_owner_workspace
from business_qa import SCHEMA as QA_SCHEMA, install as install_business_qa
from site_contact import SCHEMA as CONTACT_SCHEMA, install as install_site_contact
from business_submission import SCHEMA as BUSINESS_SUBMISSION_SCHEMA, install as install_business_submission
from property_intake import SCHEMA as PROPERTY_SCHEMA, install as install_property_intake
from community_impact import SCHEMA as IMPACT_SCHEMA, install as install_community_impact, annotate_reviews, annotate_photos
from owner_publications import SCHEMA as OWNER_PUBLICATION_SCHEMA, install as install_owner_publications
from pharmacy_duty import SCHEMA as PHARMACY_DUTY_SCHEMA, install as install_pharmacy_duty
from landmark_weather import SCHEMA as LANDMARK_WEATHER_SCHEMA, install as install_landmark_weather
from prayer_times import SCHEMA as PRAYER_TIMES_SCHEMA, install as install_prayer_times
with db() as c:
 c.execute('SELECT pg_advisory_xact_lock(903781)')
 c.execute(SCHEMA)
 c.execute(MEMBER_CONTRIBUTION_SCHEMA)
 c.execute(REVIEW_DETAILS_SCHEMA)
 c.execute(REVIEW_PHOTOS_SCHEMA)
 c.execute(PROVIDER_SCHEMA)
 c.execute(OWNER_SCHEMA)
 c.execute(OWNER_NOTIFICATION_SCHEMA)
 c.execute(PHOTO_ATTRIBUTION_SCHEMA)
 c.execute(PHOTO_ORIENTATION_SCHEMA)
 c.execute(OWNER_REVIEW_REPLY_SCHEMA)
 c.execute(OWNER_WORKSPACE_SCHEMA)
 c.execute(QA_SCHEMA)
 c.execute(CONTACT_SCHEMA)
 c.execute(BUSINESS_SUBMISSION_SCHEMA)
 c.execute(PROPERTY_SCHEMA)
 c.execute(PHARMACY_DUTY_SCHEMA)
 c.execute(LANDMARK_WEATHER_SCHEMA)
 c.execute(PRAYER_TIMES_SCHEMA)
 c.execute(OWNER_PUBLICATION_SCHEMA)
 c.execute(IMPACT_SCHEMA)
def fail(message,code=400):return jsonify(error=message),code
def rate(key,limit):
 minute=int(time.time()//3600)
 digest=hashlib.sha256((SECRET+key).encode()).hexdigest()
 with db() as c:
  row=c.execute('INSERT INTO attempt(key,minute,count) VALUES(%s,%s,1) ON CONFLICT(key,minute) DO UPDATE SET count=attempt.count+1 RETURNING count',(digest,minute)).fetchone()
  c.execute('DELETE FROM attempt WHERE minute < %s',(minute-2,))
 return row['count']<=limit
def member():
 if not session.get('uid'):return None
 with db() as c:return c.execute('SELECT id,name,email,username,verified FROM member WHERE id=%s AND session_version=%s',(session['uid'],session.get('version',0))).fetchone()
def public_user(m):return {'name':m['name'],'username':m.get('username')} if m and m['verified'] else None
def csrf():return session.setdefault('csrf',secrets.token_urlsafe(32))
@app.before_request
def guard():
 if request.path.startswith('/api/auth/') and request.method!='GET' and not REGISTRATION and request.path!='/api/auth/logout':
  if not (STAGING and TEST_KEY and secrets.compare_digest(request.headers.get('X-Community-Test',''),TEST_KEY)):return fail('registration_closed',503)
 if request.path.startswith('/api/') and request.method!='GET':
  if request.headers.get('Origin') not in {SITE,'https://gueliz-community.onrender.com',request.host_url.rstrip('/')}:
   return fail('origin',403)
  if not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),csrf()):return fail('csrf',403)
@app.after_request
def headers(r):
 r.headers['X-Content-Type-Options']='nosniff'
 r.headers['X-Frame-Options']='DENY'
 r.headers['Referrer-Policy']=('no-referrer' if request.path.startswith('/owner/demo-entry/') else 'same-origin') if request.path.startswith('/owner/') else 'strict-origin-when-cross-origin'
 if STAGING:r.headers['X-Robots-Tag']='noindex, nofollow'
 if request.method=='GET' and request.path.startswith('/api/places/') and request.headers.get('Origin') in PUBLIC_ORIGINS:
  r.headers['Access-Control-Allow-Origin']=request.headers['Origin']
  r.headers['Vary']='Origin'
 if request.path.startswith('/api/') or request.path.startswith('/moderation'):
  r.headers['Cache-Control']='no-store'
  r.headers['X-Robots-Tag']='noindex'
 return r
def protected(f):
 @wraps(f)
 def wrapper(*args,**kw):
  m=member()
  if not m or not m['verified']:return fail('sign_in',401)
  if not REGISTRATION and not (STAGING and TEST_KEY and secrets.compare_digest(request.headers.get('X-Community-Test',''),TEST_KEY)):return fail('registration_closed',503)
  return f(m,*args,**kw)
 return wrapper
def place_ok(p):return p in PLACES
from correction import install as install_correction
install_correction(app, db, PLACES, csrf, rate, fail, SITE)
def send_verification(email,code,lang='en',purpose='verify',business_path=None):
 locales={'fr':('/', 'Vérifiez votre adresse e-mail','Vérifier mon adresse','Réinitialisez votre mot de passe','Réinitialiser mon mot de passe','Lien valable 15 minutes. Si vous n’êtes pas à l’origine de cette demande, ignorez ce message.'),
 'en':('/en/','Verify your account','Verify my email','Reset your password','Reset my password','Valid for 15 minutes. If you did not request this, ignore this message.'),
 'ar':('/ar/','تأكيد بريدك الإلكتروني','تأكيد بريدي الإلكتروني','إعادة تعيين كلمة المرور','إعادة تعيين كلمة المرور','الرابط صالح لمدة 15 دقيقة. إذا لم تطلب ذلك، فتجاهل الرسالة.'),
 'es':('/es/','Verifica tu correo','Verificar mi correo','Restablece tu contraseña','Restablecer mi contraseña','Válido durante 15 minutos. Si no lo solicitaste, ignora este mensaje.')}
 path,verify_title,verify_cta,reset_title,reset_cta,foot=locales.get(lang,locales['en'])
 title,cta=(reset_title,reset_cta) if purpose=='reset' else (verify_title,verify_cta)
 url=SITE+(business_path or path)+'#'+('reset-password' if purpose=='reset' else 'verify-email')+'='+code
 fallback='' if purpose=='reset' else f'\nVerification code / Code de confirmation / رمز التحقق / Código de verificación: {code}'
 html_fallback='' if purpose=='reset' else f'<p style="font-size:15px">Verification code / Code de confirmation / رمز التحقق / Código de verificación: <strong>{code}</strong></p>'
 html_body=f'<div style="font:16px Arial,sans-serif;color:#192725;max-width:560px;margin:32px auto;padding:24px;border:1px solid #e2e6e2"><h1 style="font-size:28px;letter-spacing:-1px">guéliz<span style="color:#f44a36">.</span></h1><h2 style="font-size:22px">{title}</h2><p><a href="{url}" style="display:inline-block;background:#24574e;color:#fff;text-decoration:none;padding:14px 22px;border-radius:6px;font-weight:bold">{cta}</a></p>{html_fallback}<p style="font-size:14px;color:#52615c">{foot}</p></div>'
 data=json.dumps({'from':EMAIL_FROM,'to':[email],'subject':'Guéliz Marrakech — '+title,'text':f'Guéliz Marrakech\n{cta}: {url}{fallback}\n{foot}','html':html_body}).encode()
 req=urllib.request.Request('https://api.resend.com/emails',data=data,headers={'Authorization':'Bearer '+EMAIL_KEY,'Content-Type':'application/json','User-Agent':'GuelizMarrakech/1.0'},method='POST')
 try:
  with urllib.request.urlopen(req,timeout=15) as res:res.read()
 except urllib.error.HTTPError as ex:
  # Log only a safe diagnostic category, not provider payloads, addresses, tokens or codes.
  try:
   obj=json.loads(ex.read(4096)); msg=str(obj.get('message','')).lower(); name=str(obj.get('name','')).lower()
  except Exception:msg=name=''
  if 'domain' in msg and ('verif' in msg or 'not allowed' in msg):reason='sender_domain_not_verified'
  elif 'api key' in msg or name in ('invalid_api_key','missing_api_key','restricted_api_key'):reason='api_key_invalid_or_restricted'
  elif 'from' in msg or 'sender' in msg:reason='sender_address_invalid_or_restricted'
  elif 'test' in msg and 'email' in msg:reason='test_recipient_restriction'
  elif ex.code==429:reason='rate_limit'
  elif ex.code==401:reason='authentication_failed'
  elif ex.code==403:reason='provider_permission_denied'
  elif ex.code>=500:reason='provider_unavailable'
  else:reason='provider_request_rejected'
  app.logger.warning('Verification email delivery failed: HTTP %s, %s',ex.code,reason)
  raise
 except (urllib.error.URLError,TimeoutError) as ex:
  app.logger.warning('Verification email delivery failed: network_or_timeout')
  raise
def challenge(m):
 code=str(secrets.randbelow(900000)+100000)
 digest=hashlib.sha256((SECRET+str(m['id'])+code).encode()).hexdigest()
 with db() as c:c.execute("INSERT INTO verification VALUES(%s,%s,now()+interval '15 minutes') ON CONFLICT(member_id) DO UPDATE SET code_hash=EXCLUDED.code_hash,expires=EXCLUDED.expires",(m['id'],digest))
 send_verification(m['email'],code)
 session['pending']=m['id']
 return jsonify(verify=True,csrf=csrf())

def normalized_username(value):
 return str(value).strip().lower()
def new_recovery():
 return secrets.token_urlsafe(32)
def recovery_digest(code):
 return hmac.new(SECRET.encode(),code.encode(),hashlib.sha256).hexdigest()
def login_member(m,code=None):
 demo_access=session.get('private_business_demo') if demo_active() else None
 session.clear();session.permanent=True;session['uid']=m['id'];session['version']=m['session_version']
 if demo_access:session['private_business_demo']=demo_access
 response={'user':public_user(m),'csrf':csrf()}
 if code:response['recoveryCode']=code
 return jsonify(response)
def auth_methods():return enabled_methods(REGISTRATION,EMAIL_KEY,EMAIL_FROM)
register_email,login_email,verify_email,recover_email=install_provider_auth(app,db=db,rate=rate,fail=fail,csrf=csrf,login_member=login_member,new_recovery=new_recovery,recovery_digest=recovery_digest,send_verification=send_verification,site=SITE,methods=auth_methods,member=member)

def register_username():
 data=request.get_json(silent=True) or {};name=str(data.get('name','')).strip();username=normalized_username(data.get('username',''));pw=str(data.get('password',''))
 if not rate('reg:'+request.remote_addr,20):return fail('rate',429)
 if data.get('consent')!='yes':return fail('consent_required')
 if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,29}',username) or username in {'admin','moderator','gueliz','guelizmarrakech','support'} or not 2<=len(name)<=60 or not 12<=len(pw)<=128:return fail('invalid')
 code=new_recovery()
 with db() as c:
  m=c.execute('INSERT INTO member(username,name,password,recovery_hash,verified) VALUES(%s,%s,%s,%s,true) ON CONFLICT DO NOTHING RETURNING *',(username,name,generate_password_hash(pw),recovery_digest(code))).fetchone()
 if not m:return fail('username_unavailable',409)
 return login_member(m,code)
def login_username():
 data=request.get_json(silent=True) or {};username=normalized_username(data.get('username',''));pw=str(data.get('password',''))
 if not rate('login:'+request.remote_addr,60) or not rate('login-name:'+username,15):return fail('rate',429)
 with db() as c:m=c.execute('SELECT * FROM member WHERE username=%s',(username,)).fetchone()
 if not m or len(pw)>128 or not check_password_hash(m['password'],pw):return fail('invalid',401)
 return login_member(m)
@app.post('/api/auth/recover')
def recover():
 data=request.get_json(silent=True) or {}
 method=data.get('method',MODE)
 if method=='email':return recover_email(data)
 if method!='username':return fail('method_unavailable',503)
 username=normalized_username(data.get('username',''));code=str(data.get('code','')).strip();pw=str(data.get('password',''))
 if not rate('recover:'+request.remote_addr,20) or not rate('recover-name:'+username,10):return fail('rate',429)
 if not 12<=len(pw)<=128 or not re.fullmatch(r'[A-Za-z0-9_-]{43}',code):return fail('invalid')
 replacement=new_recovery()
 with db() as c:
  m=c.execute('UPDATE member SET password=%s,recovery_hash=%s,session_version=session_version+1 WHERE username=%s AND recovery_hash=%s RETURNING *',(generate_password_hash(pw),recovery_digest(replacement),username,recovery_digest(code))).fetchone()
 if not m:return fail('invalid',401)
 return login_member(m,replacement)
@app.post('/api/me/recovery')
@protected
def rotate_recovery(m):
 pw=str((request.get_json(silent=True) or {}).get('password',''))
 if not rate('rotate:'+str(m['id']),8):return fail('rate',429)
 code=new_recovery()
 with db() as c:
  row=c.execute('SELECT password FROM member WHERE id=%s FOR UPDATE',(m['id'],)).fetchone()
  if not row or len(pw)>128 or not check_password_hash(row['password'],pw):return fail('invalid',401)
  c.execute('UPDATE member SET recovery_hash=%s WHERE id=%s',(recovery_digest(code),m['id']))
 return jsonify(recoveryCode=code)

@app.get('/api/session')
def get_session():
 m=member();u=public_user(m)
 if u:
  with db() as c:u['providers']=[r['provider'] for r in c.execute('SELECT provider FROM member_identity WHERE member_id=%s',(m['id'],)).fetchall()]
 return jsonify(user=u,csrf=csrf(),enabled=REGISTRATION,mode=MODE,methods=auth_methods())
@app.post('/api/auth/register')
def register():
 data=request.get_json(silent=True) or {};method=data.get('method',MODE)
 if method=='username':
  if 'email' in auth_methods():return fail('method_unavailable',503)
  return register_username()
 if method=='email':return register_email(data)
 return fail('method_unavailable',503)
@app.post('/api/auth/login')
def login():
 data=request.get_json(silent=True) or {};method=data.get('method',MODE)
 if method=='username':return login_username()
 if method=='email':return login_email(data)
 return fail('method_unavailable',503)
@app.post('/api/auth/verify')
def verify():
 if session.get('email_signup'):return verify_email(request.get_json(silent=True) or {})
 pending=session.get('pending');code=str((request.get_json(silent=True) or {}).get('code',''))
 if not pending or not rate('verify:'+str(pending),10):return fail('invalid',429)
 digest=hashlib.sha256((SECRET+str(pending)+code).encode()).hexdigest()
 with db() as c:
  row=c.execute('DELETE FROM verification WHERE member_id=%s AND code_hash=%s AND expires>now() RETURNING member_id',(pending,digest)).fetchone()
  if not row:return fail('invalid')
  m=c.execute('UPDATE member SET verified=true WHERE id=%s RETURNING *',(pending,)).fetchone()
 return login_member(m)
@app.post('/api/auth/logout')
def logout():session.clear();return jsonify(ok=True)
@app.post('/api/me/delete')
@protected
def delete(m):
 data=request.get_json(silent=True) or {};pw=str(data.get('password',''))
 with db() as c:
  row=c.execute('SELECT password FROM member WHERE id=%s FOR UPDATE',(m['id'],)).fetchone()
  if not row:return fail('invalid',401)
  social=c.execute('SELECT provider FROM member_identity WHERE member_id=%s',(m['id'],)).fetchone()
  recent_social=social and data.get('confirm')=='delete' and 0<=time.time()-session.get('provider_reauth_at',0)<=600
  if not recent_social and (len(pw)>128 or not check_password_hash(row['password'],pw)):return fail('invalid',401)
  c.execute('DELETE FROM member WHERE id=%s',(m['id'],))
 session.clear();return jsonify(ok=True)
@app.get('/api/me/follows')
@protected
def follows(m):
 with db() as c:rows=c.execute("SELECT place FROM reactions WHERE member_id=%s AND kind='follow'",(m['id'],)).fetchall()
 return jsonify(places=[{'slug':r['place'],'name':PLACES[r['place']]} for r in rows if r['place'] in PLACES])
@app.get('/api/me/portal')
@protected
def account_portal(m):
 with db() as c:
  reactions=c.execute("SELECT place,kind FROM reactions WHERE member_id=%s UNION ALL SELECT place,'save' kind FROM saved_places WHERE member_id=%s ORDER BY place,kind",(m['id'],m['id'])).fetchall()
  reviews=c.execute("SELECT place,recommend,body,status,details,to_char(created,'YYYY-MM-DD') date FROM reviews WHERE member_id=%s ORDER BY created DESC LIMIT 100",(m['id'],)).fetchall()
  photos=c.execute("SELECT id,place,status,review_attached,to_char(created,'YYYY-MM-DD') date FROM photos WHERE member_id=%s ORDER BY created DESC LIMIT 100",(m['id'],)).fetchall()
  providers=c.execute("SELECT provider FROM member_identity WHERE member_id=%s ORDER BY provider",(m['id'],)).fetchall()
  replies=member_replies(c,m['id'])
 for review in reviews:review['reply']=replies.get(review['place']);review['photos']=[{'id':x['id'],'status':x['status']} for x in photos if x['review_attached'] and x['place']==review['place']]
 places={}
 for r in reactions:
  if r['place'] in PLACES:
   item=places.setdefault(r['place'],{'slug':r['place'],'name':PLACES[r['place']],'kinds':[]});item['kinds'].append(r['kind'])
 def contributions(rows):
  return [dict(r,slug=r['place'],name=PLACES.get(r['place'],r['place'])) for r in rows if r['place'] in PLACES]
 return jsonify(profile={'name':m['name'],'username':m.get('username'),'email':m.get('email'),'providers':[r['provider'] for r in providers]},places=list(places.values()),reviews=contributions([decode_review(r) for r in reviews]),photos=contributions(photos))

@app.post('/api/me/settings')
@protected
def account_settings(m):
 if not rate('settings:'+str(m['id']),20):return fail('rate',429)
 data=request.get_json(silent=True) or {};name=str(data.get('name','')).strip()
 if not 2<=len(name)<=60 or any(ord(x)<32 for x in name):return fail('invalid')
 with db() as c:
  row=c.execute('UPDATE member SET name=%s WHERE id=%s RETURNING name,username,verified',(name,m['id'])).fetchone()
 return jsonify(user=public_user(row),csrf=csrf())

@app.get('/api/places/<p>')
def place(p):
 if not place_ok(p):return fail('not_found',404)
 m=None if request.headers.get('Origin') not in {None,SITE,request.host_url.rstrip('/')} else member()
 with db() as c:
  counts={r['kind']:r['n'] for r in c.execute('SELECT kind,count(*) n FROM reactions WHERE place=%s GROUP BY kind',(p,))}
  mine={r['kind']:True for r in c.execute('SELECT kind FROM reactions WHERE place=%s AND member_id=%s',(p,m['id']))} if m else {}
  if m:mine['save']=bool(c.execute('SELECT 1 FROM saved_places WHERE place=%s AND member_id=%s',(p,m['id'])).fetchone())
  totals=c.execute("SELECT count(*) n,count(*) FILTER(WHERE recommend) positive FROM reviews WHERE place=%s AND status='approved'",(p,)).fetchone()
  star_rows=c.execute("SELECT details FROM reviews WHERE place=%s AND status='approved'",(p,)).fetchall()
  stars=[];criteria={}
  from review_details import rating_fields,valid_rating
  allowed=set(rating_fields(p))
  for row in star_rows:
   try:
    detail=json.loads(row['details']);rating=detail.get('rating')
    if valid_rating(rating):
     stars.append(rating)
     for key,value in (detail.get('ratings',{}) if isinstance(detail.get('ratings',{}),dict) else {}).items():
      if key in allowed and valid_rating(value):criteria.setdefault(key,[]).append(value)
   except (ValueError,TypeError,AttributeError):pass
  reviews=c.execute("SELECT r.member_id,r.revision,m.name,r.recommend,r.body text,r.details, to_char(r.created,'YYYY-MM-DD') date FROM reviews r JOIN member m ON r.member_id=m.id WHERE r.place=%s AND r.status='approved' ORDER BY r.created DESC,r.member_id DESC LIMIT 50",(p,)).fetchall()
  attached=c.execute("SELECT ph.id,ph.member_id,to_char(ph.created,'YYYY-MM-DD') date FROM photos ph JOIN reviews r ON r.member_id=ph.member_id AND r.place=ph.place WHERE ph.place=%s AND ph.review_attached=true AND ph.status='approved' AND r.status='approved' ORDER BY ph.created",(p,)).fetchall()
  reply_by_member=public_replies(c,p)
  vote_member=m['id'] if m and m.get('verified') else None
  annotate_reviews(c,reviews,p,vote_member,SECRET)
  for review in reviews:
   mid=review.pop('member_id');review['reply']=reply_by_member.get(mid);review['photos']=[{'id':x['id'],'date':x['date'],'source':'visitor','member_id':mid} for x in attached if x['member_id']==mid]
  photos=c.execute("SELECT ph.id,ph.member_id,to_char(ph.created,'YYYY-MM-DD') date,CASE WHEN a.photo_id IS NULL THEN 'visitor' ELSE 'business' END source FROM photos ph LEFT JOIN photo_attribution a ON a.photo_id=ph.id WHERE ph.place=%s AND ph.status='approved' AND "+PUBLIC_PHOTO_CONDITION+" ORDER BY CASE WHEN a.photo_id IS NULL THEN 1 ELSE 0 END,ph.created DESC LIMIT 100",(p,)).fetchall()
  annotate_photos(c,photos,p,vote_member,SECRET)
  attached_rows=[item for review in reviews for item in review['photos']]
  annotate_photos(c,attached_rows,p,vote_member,SECRET)
  known=c.execute("SELECT h.photo_id,h.angle,h.confident FROM photo_orientation_hints h JOIN photos ph ON ph.id=h.photo_id WHERE ph.place=%s AND h.model=%s AND ph.status='approved'",(p,ORIENTATION_VERSION)).fetchall()
  hints={r['photo_id']:r['angle'] if r['confident'] else 0 for r in known}
  for item in photos+[item for review in reviews for item in review['photos']]:
   override=confirmed_angle(item['id'],p)
   if override is not None:item['rotation']=override;item['orientationChecked']=True
   elif item['id'] in hints:item['rotation']=hints[item['id']];item['orientationChecked']=True
 return jsonify(likes=counts.get('like',0),follows=counts.get('follow',0),mine=mine,reviewCount=totals['n'],ratedReviewCount=len(stars),averageRating=round(sum(stars)/len(stars),1) if stars else None,criterionRatings={key:{'average':round(sum(v)/len(v),1),'count':len(v)} for key,v in criteria.items()},percent=round(100*totals['positive']/totals['n']) if totals['n'] else None,reviews=[decode_review(r,p) for r in reviews],photos=photos)
@app.post('/api/places/<p>/<kind>')
@protected
def contribution(m,p,kind):
 if not place_ok(p):return fail('not_found',404)
 if not rate('write:'+str(m['id']),100):return fail('rate',429)
 if kind=='save':
  with db() as c:
   c.execute('SELECT id FROM member WHERE id=%s FOR UPDATE',(m['id'],))
   removed=c.execute('DELETE FROM saved_places WHERE member_id=%s AND place=%s RETURNING place',(m['id'],p)).fetchone()
   if not removed:c.execute('INSERT INTO saved_places(member_id,place) VALUES(%s,%s)',(m['id'],p))
 elif kind in ('follow','like'):
  with db() as c:
   c.execute('SELECT id FROM member WHERE id=%s FOR UPDATE',(m['id'],))
   removed=c.execute('DELETE FROM reactions WHERE member_id=%s AND place=%s AND kind=%s RETURNING kind',(m['id'],p,kind)).fetchone()
   if not removed:c.execute('INSERT INTO reactions VALUES(%s,%s,%s)',(m['id'],p,kind))
 elif kind=='review':
  try:
   data,images=attachment_payload();body,rec,details=review_payload(data,p)
   if images and not rate('photo:'+str(m['id']),5):return fail('rate',429)
   with db() as c:
    c.execute("INSERT INTO reviews(member_id,place,recommend,body,revision,details) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(member_id,place) DO UPDATE SET body=EXCLUDED.body,recommend=EXCLUDED.recommend,status='pending',created=now(),revision=EXCLUDED.revision,details=EXCLUDED.details",(m['id'],p,rec,body,secrets.token_urlsafe(24),details))
    attach_photos(c,m['id'],p,images)
  except InvalidReview:return fail('invalid')
  except AttachmentError as e:return fail(e.code,e.status)
 elif kind=='photo':
  if not rate('photo:'+str(m['id']),5):return fail('rate',429)
  if request.form.get('rights')!='yes':return fail('rights_required')
  f=request.files.get('photo')
  if not f:return fail('invalid')
  try:
   body=optimize_photo(f.stream)
   with db() as c:
    photo_budget(c,[body],m['id'])
    c.execute('INSERT INTO photos(id,member_id,place,body) VALUES(%s,%s,%s,%s)',(secrets.token_urlsafe(18),m['id'],p,body))
  except PhotoError as e:return fail(e.code,e.status)
 else:return fail('not_found',404)
 return jsonify(ok=True)
@app.get('/api/photos/<pid>')
def photo(pid):
 with db() as c:r=c.execute("SELECT ph.body FROM photos ph LEFT JOIN photo_attribution a ON a.photo_id=ph.id WHERE ph.id=%s AND ph.status='approved' AND "+PUBLIC_PHOTO_CONDITION,(pid,)).fetchone()
 if not r:return fail('not_found',404)
 body=bytes(r['body'])
 if len(body)>500000:
  try:body=optimize_photo(io.BytesIO(body))
  except PhotoError:return fail('invalid_photo',404)
 response=send_file(io.BytesIO(body),mimetype='image/webp')
 response.headers['Cache-Control']='public, max-age=300'
 return response
@app.get('/api/photos/<pid>/orientation')
def photo_orientation(pid):
 if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',pid):return fail('not_found',404)
 with db() as c:
  r=c.execute("SELECT ph.body,ph.place,h.model,h.angle,h.confident FROM photos ph LEFT JOIN photo_attribution a ON a.photo_id=ph.id LEFT JOIN photo_orientation_hints h ON h.photo_id=ph.id WHERE ph.id=%s AND ph.status='approved' AND "+PUBLIC_PHOTO_CONDITION,(pid,)).fetchone()
 if not r:return fail('not_found',404)
 override=confirmed_angle(pid,r['place'],bytes(r['body']))
 if override is not None:return jsonify(angle=override,confident=True)
 if r['model']==ORIENTATION_VERSION:return jsonify(angle=r['angle'],confident=r['confident'])
 # Analysis is optional and cached per approved photo. The viewer already
 # displays the original immediately; no model ever receives an external photo.
 if not rate('photo-orientation:'+request.remote_addr,120):return jsonify(angle=0,confident=False,pending=True)
 hint=isolated_hint(bytes(r['body']))
 if hint is None:return jsonify(angle=0,confident=False,pending=True)
 with db() as c:
  c.execute("INSERT INTO photo_orientation_hints(photo_id,model,angle,confident) SELECT id,%s,%s,%s FROM photos WHERE id=%s AND status='approved' ON CONFLICT(photo_id) DO UPDATE SET model=EXCLUDED.model,angle=EXCLUDED.angle,confident=EXCLUDED.confident",(ORIENTATION_VERSION,hint['angle'],hint['confident'],pid))
 return jsonify(hint)
@app.get('/healthz')
def health():
 with db() as c:c.execute('SELECT 1 FROM member LIMIT 1')
 return jsonify(ok=True)
@app.get('/',defaults={'path':''})
@app.get('/<path:path>')
def static(path):
 if path.startswith('api/'):return fail('not_found',404)
 path=path.rstrip('/')
 if not path or (PUBLIC/path/'index.html').is_file():path=(path+'/' if path else '')+'index.html'
 m=re.fullmatch(r'(?:etablissement|en/place|ar/makan|es/establecimiento)/([a-z0-9-]+)/index.html',path)
 if m and m[1] in PLACES and (PUBLIC/path).is_file():
  import sys
  if str(ROOT/'catalog') not in sys.path:sys.path.insert(0,str(ROOT/'catalog'))
  from public_hygiene import clean_profile
  return clean_profile((PUBLIC/path).read_text(encoding='utf-8'))
 return send_from_directory(PUBLIC,path)

# Owner-only moderation console. All decisions are POST + CSRF, never GET.
def is_moderator():
 return bool(MOD_KEY and len(MOD_KEY)>=24 and session.get('moderator_until',0)>time.time() and secrets.compare_digest(session.get('moderator_proof',''),hmac.new(SECRET.encode(),MOD_KEY.encode(),hashlib.sha256).hexdigest()))
MOD_HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Guéliz · Moderation</title><style>body{font:16px system-ui;color:#182c28;background:#f5f7f5;max-width:1000px;margin:40px auto;padding:0 20px}h1{font-size:30px}h2{font-size:20px}article{background:white;border:1px solid #dfe6e2;padding:20px;margin:14px 0;border-radius:6px}label{display:block}input,button,select{font:inherit;padding:10px;border:1px solid #bac8c0;border-radius:4px}button{background:#215c54;color:white;cursor:pointer}form{margin:10px 0}img{max-width:100%;max-height:300px;object-fit:contain}p{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#60716b}</style></head><body><h1>Guéliz · Moderation</h1>{% if error %}<p role="alert">{{error}}</p>{% endif %}{% if not authorized %}<form method="post" action="/moderation/login"><input name="csrf" type="hidden" value="{{csrf}}"><label>Moderator access key <input type="password" name="key" autocomplete="current-password" required></label><p><button>Sign in</button></p></form>{% else %}<form method="post" action="/moderation/logout"><input name="csrf" type="hidden" value="{{csrf}}"><button>Sign out</button></form><p><a href="/moderation/owners">Business verification and owner proposals</a> · <a href="/moderation/questions">Business questions and answers</a> · <a href="/moderation/review-replies">Business review responses</a> · <a href="/moderation/publications">Business publications</a> · <a href="/moderation/business-submissions">New business submissions</a> · <a href="/moderation/contact">Contact and privacy requests</a> · <a href="/moderation/property">Real estate requests</a></p><h2>Information corrections awaiting review ({{corrections|length}})</h2>{% for r in corrections %}<article data-state="pending"><strong>{{places.get(r.place,r.place)}}</strong><small> · {{r.lang}} · {{r.created}}</small><p>{{r.body}}</p>{% if r.details_summary %}<small>{{r.details_summary}}</small>{% endif %}<form method="post" action="/moderation/decision"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="correction"><input type="hidden" name="id" value="{{r.id}}"><button name="status" value="approved">Mark resolved</button> <button name="status" value="rejected">Dismiss</button></form></article>{% else %}<p>No pending corrections.</p>{% endfor %}<h2>Reviews awaiting moderation ({{reviews|length}})</h2>{% for r in reviews %}<article data-state="pending"><strong>{{places.get(r.place,r.place)}}</strong><small> · {{r.name}} · {% if r.recommend %}Recommends{% else %}Does not recommend{% endif %}</small><p>{{r.body}}</p>{% if r.details_summary %}<small>{{r.details_summary}}</small>{% endif %}<form method="post" action="/moderation/decision"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="review"><input type="hidden" name="member" value="{{r.member_id}}"><input type="hidden" name="place" value="{{r.place}}"><input type="hidden" name="review_revision" value="{{r.revision}}"><input type="hidden" name="review_status" value="{{r.status}}"><button name="status" value="approved">Approve</button> <button name="status" value="rejected">Reject</button></form></article>{% else %}<p>No pending reviews.</p>{% endfor %}<h2>Add business-provided photos</h2><form method="post" action="/moderation/business-photos" enctype="multipart/form-data" data-photo-upload data-moderator="yes" data-success="Photos queued for individual moderation." data-error="The upload could not be saved."><input type="hidden" name="csrf" value="{{csrf}}"><label>Establishment <select name="place" required><option value="">Select</option>{% for slug,name in places|dictsort if slug!='bistrot-azurial-test-f4427cd1' %}<option value="{{slug}}">{{name}}</option>{% endfor %}</select></label><label>Private source/permission record <textarea name="note" minlength="10" maxlength="500" required></textarea></label><label>Photos (up to 4) <input name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple required></label><label><input type="checkbox" name="rights" value="yes" required> I have verified that the establishment provided these photos and authorized publication.</label><button>Upload for individual moderation</button><p class="photo-upload-message" role="status"></p></form><h2>Photos awaiting moderation ({{photos|length}})</h2>{% for p in photos %}<article data-state="pending"><strong>{{places.get(p.place,p.place)}}</strong><small> · {{p.name}} · {{p.source}} · {{p.created}}</small>{% if p.source_note %}<p>Private source: {{p.source_note}}</p>{% endif %}<p><img src="/moderation/photo/{{p.id}}" alt="Submitted photo awaiting moderation"></p><form method="post" action="/moderation/decision"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="photo"><input type="hidden" name="id" value="{{p.id}}"><button name="status" value="approved">Approve</button> <button name="status" value="rejected">Reject</button></form></article>{% else %}<p>No pending photos.</p>{% endfor %}<h2>Published contributions</h2>{% for r in published_reviews %}<article data-state="approved"><strong>{{places.get(r.place,r.place)}}</strong><small> · {{r.name}}</small><p>{{r.body}}</p>{% if r.details_summary %}<small>{{r.details_summary}}</small>{% endif %}<form method="post" action="/moderation/decision"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="review"><input type="hidden" name="member" value="{{r.member_id}}"><input type="hidden" name="place" value="{{r.place}}"><input type="hidden" name="review_revision" value="{{r.revision}}"><input type="hidden" name="review_status" value="{{r.status}}"><button name="status" value="rejected">Remove from public view</button></form></article>{% endfor %}{% for p in published_photos %}<article data-state="approved"><strong>{{places.get(p.place,p.place)}}</strong><small> · {{p.source}} · {{p.created}}</small><p><img src="/moderation/photo/{{p.id}}" alt="Published community photo"></p><form method="post" action="/moderation/decision"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="kind" value="photo"><input type="hidden" name="id" value="{{p.id}}"><button name="status" value="rejected">Remove from public view</button></form></article>{% endfor %}{% endif %}<script defer src="/assets/photo-upload.js?v=1"></script></body></html>"""
@app.get('/moderation')
def moderation():
 if not MOD_KEY or len(MOD_KEY)<24:abort(404)
 auth=is_moderator();reviews=[];photos=[];published_reviews=[];published_photos=[];corrections=[]
 if auth:
  with db() as c:
   corrections=c.execute("SELECT id,place,lang,body,created FROM corrections WHERE status='pending' ORDER BY created LIMIT 100").fetchall()
   reviews=c.execute("SELECT r.member_id,r.place,r.body,r.recommend,r.revision,r.status,r.details,m.name FROM reviews r JOIN member m ON r.member_id=m.id WHERE r.status='pending' ORDER BY r.created LIMIT 100").fetchall()
   photos=c.execute("SELECT p.id,p.place,COALESCE(m.name,'Business-provided') name,p.created,CASE WHEN a.photo_id IS NULL THEN 'visitor' ELSE 'business' END source,a.source_note FROM photos p LEFT JOIN member m ON p.member_id=m.id LEFT JOIN photo_attribution a ON a.photo_id=p.id WHERE p.status='pending' ORDER BY p.created LIMIT 100").fetchall()
   published_reviews=c.execute("SELECT r.member_id,r.place,r.body,r.recommend,r.revision,r.status,r.details,m.name FROM reviews r JOIN member m ON r.member_id=m.id WHERE r.status='approved' ORDER BY r.created DESC LIMIT 100").fetchall()
   published_photos=c.execute("SELECT p.id,p.place,p.created,CASE WHEN a.photo_id IS NULL THEN 'visitor' ELSE 'business' END source FROM photos p LEFT JOIN photo_attribution a ON a.photo_id=p.id WHERE p.status='approved' ORDER BY p.created DESC LIMIT 100").fetchall()
 return render_template_string(MOD_HTML,authorized=auth,csrf=csrf(),corrections=corrections,reviews=[review_summary(r) for r in reviews],photos=photos,published_reviews=[review_summary(r) for r in published_reviews],published_photos=published_photos,places=PLACES,error=None)
def mod_post_guard():
 if not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
 if request.headers.get('Origin') not in {SITE,'https://gueliz-community.onrender.com',request.host_url.rstrip('/')}:abort(403)
@app.post('/moderation/login')
def mod_login():
 if not MOD_KEY or len(MOD_KEY)<24:abort(404)
 mod_post_guard()
 if not rate('moderator:'+request.remote_addr,10):abort(429)
 if not secrets.compare_digest(request.form.get('key',''),MOD_KEY):return render_template_string(MOD_HTML,authorized=False,csrf=csrf(),error='Invalid access key'),401
 session['moderator_proof']=hmac.new(SECRET.encode(),MOD_KEY.encode(),hashlib.sha256).hexdigest()
 session['moderator_until']=time.time()+3600
 return redirect('/moderation',303)
@app.post('/moderation/logout')
def mod_logout():
 mod_post_guard();session.pop('moderator_proof',None);session.pop('moderator_until',None)
 return redirect('/moderation',303)
@app.post('/moderation/decision')
def mod_decision():
 if not is_moderator():abort(403)
 mod_post_guard();kind=request.form.get('kind');status=request.form.get('status')
 if status not in ('approved','rejected'):abort(400)
 with db() as c:
  if kind=='review':
   member_id=request.form.get('member','');p=request.form.get('place','')
   if not member_id.isdigit() or p not in PLACES:abort(400)
   target=member_id+':'+p
   revision=request.form.get('review_revision');previous=request.form.get('review_status')
   if revision is None or len(revision)>80 or previous not in ('pending','approved'):abort(409)
   if previous=='approved' and status!='rejected':abort(409)
   changed=c.execute('UPDATE reviews SET status=%s WHERE member_id=%s AND place=%s AND revision=%s AND status=%s returning member_id',(status,int(member_id),p,revision,previous)).fetchone()
   if not changed:abort(409)
  elif kind=='correction':
   target=request.form.get('id','')
   if not target.isdigit() or len(target)>18:abort(400)
   changed=c.execute("UPDATE corrections SET status=%s WHERE id=%s AND status='pending' returning id",(status,int(target))).fetchone()
  elif kind=='photo':
   target=request.form.get('id','')
   if status=='approved':
    c.execute('SELECT pg_advisory_xact_lock(903783)')
    at=c.execute('SELECT a.claim_id,ph.place,ph.member_id FROM photo_attribution a JOIN photos ph ON ph.id=a.photo_id WHERE a.photo_id=%s',(target,)).fetchone()
    if at and at['claim_id'] is not None and not c.execute("SELECT q.id FROM owner_claims q JOIN member m ON m.id=q.member_id WHERE q.id=%s AND q.member_id=%s AND q.place=%s AND q.status='approved' AND m.verified=true",(at['claim_id'],at['member_id'],at['place'])).fetchone():abort(409)
   changed=c.execute('UPDATE photos SET status=%s WHERE id=%s AND status!=%s returning id',(status,target,status)).fetchone()
  else:abort(400)
  if not changed:abort(404)
  c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(target,kind,status))
 return redirect('/moderation',303)
@app.post('/moderation/business-photos')
def moderator_business_photos():
 if not is_moderator():abort(403)
 mod_post_guard()
 p=request.form.get('place','');note=request.form.get('note','').strip()
 files=request.files.getlist('photos')
 if p not in PLACES or not 10<=len(note)<=500 or request.form.get('rights')!='yes' or not 1<=len(files)<=4:abort(400)
 try:
  images=[optimize_photo(f.stream) for f in files]
  with db() as c:store_business(c,p,images,note=note)
 except PhotoError as e:return fail(e.code,e.status)
 return redirect('/moderation',303)
@app.get('/moderation/photo/<pid>')
def mod_photo(pid):
 if not is_moderator():abort(403)
 with db() as c:r=c.execute('SELECT body FROM photos WHERE id=%s',(pid,)).fetchone()
 if not r:abort(404)
 return send_file(io.BytesIO(r['body']),mimetype='image/webp')

# Owner verification and private, moderated owner proposals.
install_member_contributions(app, db, protected, fail, rate, PLACES)
install_owner_claims(app, db, PLACES, csrf, rate, member, is_moderator, SITE, REGISTRATION, MODE, EMAIL_FROM)
install_owner_notification_worker(app, db, PLACES, EMAIL_KEY, EMAIL_FROM)
install_owner_workspace(app, db, PLACES,
    {**{slug(x['name']):x for x in json.loads((ROOT/'catalog/establishments.json').read_text())},DEMO_SLUG:DEMO_RECORD},
    csrf, rate, member, SITE, REGISTRATION)

install_business_qa(app, db, PLACES, csrf, rate, fail, protected, is_moderator, SITE, public_member=member, impact_secret=SECRET)
install_community_impact(app, db, PLACES, protected, rate, fail, SECRET)
install_owner_review_replies(app, db, PLACES, csrf, rate, member, is_moderator, SITE)
install_site_contact(app, db, csrf, rate, is_moderator)
install_business_submission(app, db, PLACES, csrf, rate, is_moderator, SITE)
install_property_intake(app, db, csrf, rate, is_moderator)
install_pharmacy_duty(app, db)
install_landmark_weather(app, db)
install_prayer_times(app, db)
install_owner_publications(app, db, PLACES, csrf, rate, member, is_moderator, SITE, REGISTRATION)
# The public domain already proxies /owner/* to this application. Keep the
# moderation console on that same domain, without exposing alternate hosting.
# Exact allowlist, original views and their authentication/CSRF checks; no new
# privileged operations. Legacy moderator URLs remain valid.
@app.route('/owner/moderation',methods=['GET'])
@app.route('/owner/moderation/<path:part>',methods=['GET','POST'])
def same_domain_moderation(part=''):
 routes={
  '':('moderation',{'GET'}),'login':('mod_login',{'POST'}),
  'logout':('mod_logout',{'POST'}),'decision':('mod_decision',{'POST'}),'business-photos':('moderator_business_photos',{'POST'}),
  'owners':('owner_moderation',{'GET','POST'}),
  'questions':('qa_moderation',{'GET','POST'}),
  'review-replies':('moderate_review_replies',{'GET','POST'}),
  'publications':('moderate_publications',{'GET','POST'}),
  'business-submissions':('moderate_business_submissions',{'GET','POST'}), 'contact':('contact_inbox',{'GET','POST'}),
  'property':('admin',{'GET','POST'})
 }
 args={}
 if part in routes:
  endpoint,methods=routes[part]
 else:
  found=re.fullmatch(r'(photo|property/photo)/([A-Za-z0-9_-]{1,80})',part)
  if not found:abort(404)
  endpoint='mod_photo' if found[1]=='photo' else 'admin_photo'
  methods={'GET'};args={'pid':found[2]}
 if request.method not in methods:abort(405)
 response=make_response(app.view_functions[endpoint](**args))
 location=response.headers.get('Location','')
 if location=='/moderation' or location.startswith('/moderation/'):
  response.headers['Location']='/owner'+location
 if response.mimetype=='text/html' and not response.direct_passthrough:
  value=response.get_data(as_text=True)
  # Only real href, src, and form-action attributes (escaped user content is
  # not markup); do not change unrelated domain, text or resource URLs.
  value=re.sub(r'(\b(?:href|src|action)=")(/moderation(?=[/"]))',r'\1/owner\2',value)
  response.set_data(value)
 response.headers['Cache-Control']='no-store, private'
 response.headers['X-Robots-Tag']='noindex,nofollow,noarchive'
 response.headers['Referrer-Policy']='no-referrer'
 return response


# A single private administration presentation layer, applied only to the
# existing authenticated HTML views and access-key sign-in page. No data or
# authorization changes to the underlying moderator routes.
from moderation_console import decorate as decorate_moderation, PAGES as MODERATION_PAGES
@app.after_request
def administration_presentation(response):
 path=request.path
 base='/owner/moderation' if path=='/owner/moderation' or path.startswith('/owner/moderation/') else ('/moderation' if path=='/moderation' or path.startswith('/moderation/') else '')
 if not base or response.mimetype!='text/html' or response.direct_passthrough:return response
 part=path[len(base):].strip('/')
 if part not in MODERATION_PAGES and part!='login':return response
 if response.status_code not in (200,400,401,409):return response
 if request.method not in ('GET','HEAD') and part not in ('login','owners'):return response
 try:
  original=response.get_data(as_text=True)
  login_form=bool(re.search(r'<form[^>]+action="/(?:owner/)?moderation/login"',original))
  marked_owner=part=='owners' and 'name="owner-console-page"' in original
  if response.status_code in (400,409) and not marked_owner:return response
  authorized=is_moderator() and not login_form and (response.status_code==200 or marked_owner)
  if not authorized and not login_form:return response
  response.set_data(decorate_moderation(original,'' if part=='login' else part,authorized,csrf(),db))
  response.headers['Cache-Control']='no-store, private'
  response.headers['X-Robots-Tag']='noindex,nofollow,noarchive'
  response.headers['Referrer-Policy']='same-origin'
 except Exception:
  # If presentation unexpectedly fails, preserve the original protected
  # moderation page and form action instead of breaking access.
  app.logger.exception('Administration presentation template failed')
 return response


