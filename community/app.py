"""Guéliz community service. Serves the existing crawlable site and same-origin API."""
import os, re, json, secrets, hashlib, io, time, urllib.request, unicodedata
from pathlib import Path
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, request, jsonify, session, send_file, send_from_directory, abort, redirect
from werkzeug.security import generate_password_hash, check_password_hash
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
STAGING=os.environ.get('COMMUNITY_STAGING','true').lower()=='true'
REGISTRATION=bool(EMAIL_KEY and EMAIL_FROM) and os.environ.get('COMMUNITY_REGISTRATION','false').lower()=='true'
app=Flask(__name__,static_folder=None)
app.config.update(SECRET_KEY=SECRET,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SECURE=True,SESSION_COOKIE_SAMESITE='Lax',MAX_CONTENT_LENGTH=7*1024*1024,PERMANENT_SESSION_LIFETIME=60*60*24*30)
Image.MAX_IMAGE_PIXELS=24_000_000
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
PLACES={slug(x['name']):x['name'] for x in json.loads((ROOT/'catalog/establishments.json').read_text())}
def db():return psycopg.connect(URL,row_factory=dict_row)
SCHEMA="""
CREATE TABLE IF NOT EXISTS member (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,email text UNIQUE NOT NULL, name text NOT NULL,password text NOT NULL, verified boolean NOT NULL DEFAULT false,created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS verification (member_id bigint PRIMARY KEY REFERENCES member ON DELETE CASCADE,code_hash text NOT NULL,expires timestamptz NOT NULL);
CREATE TABLE IF NOT EXISTS reactions (member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,kind text NOT NULL CHECK(kind IN ('like','follow')),PRIMARY KEY(member_id,place,kind));
CREATE TABLE IF NOT EXISTS reviews (member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,recommend boolean NOT NULL,body text NOT NULL,status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),created timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(member_id,place));
CREATE TABLE IF NOT EXISTS photos (id text PRIMARY KEY,member_id bigint REFERENCES member ON DELETE CASCADE,place text NOT NULL,body bytea NOT NULL,status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),created timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS reviews_place ON reviews(place,status);
CREATE INDEX IF NOT EXISTS photos_place ON photos(place,status);
CREATE INDEX IF NOT EXISTS reactions_place ON reactions(place,kind);
CREATE TABLE IF NOT EXISTS attempt (key text NOT NULL,minute bigint NOT NULL,count int NOT NULL,PRIMARY KEY(key,minute));
"""
with db() as c:
 c.execute('SELECT pg_advisory_xact_lock(903781)')
 c.execute(SCHEMA)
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
 with db() as c:return c.execute('SELECT id,name,email,verified FROM member WHERE id=%s',(session['uid'],)).fetchone()
def public_user(m):return {'name':m['name']} if m and m['verified'] else None
def csrf():return session.setdefault('csrf',secrets.token_urlsafe(32))
@app.before_request
def guard():
 if request.path.startswith('/api/auth/') and request.method!='GET' and not REGISTRATION and request.path!='/api/auth/logout':return fail('registration_closed',503)
 if request.path.startswith('/api/') and request.method!='GET':
  if request.headers.get('Origin') not in {SITE,request.host_url.rstrip('/')}:
   return fail('origin',403)
  if not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),csrf()):return fail('csrf',403)
@app.after_request
def headers(r):
 r.headers['X-Content-Type-Options']='nosniff'
 r.headers['X-Frame-Options']='DENY'
 r.headers['Referrer-Policy']='strict-origin-when-cross-origin'
 if STAGING:r.headers['X-Robots-Tag']='noindex, nofollow'
 if request.path.startswith('/api/'):
  r.headers['Cache-Control']='no-store'
  r.headers['X-Robots-Tag']='noindex'
 return r
def protected(f):
 @wraps(f)
 def wrapper(*args,**kw):
  m=member()
  if not m or not m['verified']:return fail('sign_in',401)
  return f(m,*args,**kw)
 return wrapper
def place_ok(p):return p in PLACES
def send_verification(email,code):
 data=json.dumps({'from':EMAIL_FROM,'to':[email],'subject':'Guéliz Marrakech — Verify your account','text':f'Guéliz Marrakech\nVerification code / Code de confirmation / رمز التحقق / Código de verificación: {code}\nValid for 15 minutes. If you did not request this, ignore this message.'}).encode()
 req=urllib.request.Request('https://api.resend.com/emails',data=data,headers={'Authorization':'Bearer '+EMAIL_KEY,'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(req,timeout=10) as res:res.read()
def challenge(m):
 code=str(secrets.randbelow(900000)+100000)
 digest=hashlib.sha256((SECRET+str(m['id'])+code).encode()).hexdigest()
 with db() as c:c.execute("INSERT INTO verification VALUES(%s,%s,now()+interval '15 minutes') ON CONFLICT(member_id) DO UPDATE SET code_hash=EXCLUDED.code_hash,expires=EXCLUDED.expires",(m['id'],digest))
 send_verification(m['email'],code)
 session['pending']=m['id']
 return jsonify(verify=True,csrf=csrf())
@app.get('/api/session')
def get_session():return jsonify(user=public_user(member()),csrf=csrf(),enabled=REGISTRATION)
@app.post('/api/auth/register')
def register():
 data=request.get_json(silent=True) or {};email=str(data.get('email','')).strip().lower();name=str(data.get('name','')).strip();pw=str(data.get('password',''))
 if not rate('reg:'+request.remote_addr,8):return fail('rate',429)
 if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>254 or not 2<=len(name)<=60 or not 12<=len(pw)<=128:return fail('invalid')
 with db() as c:
  m=c.execute('INSERT INTO member(email,name,password) VALUES(%s,%s,%s) ON CONFLICT(email) DO NOTHING RETURNING id,email',(email,name,generate_password_hash(pw))).fetchone()
 if not m:return fail('unavailable')
 return challenge(m)
@app.post('/api/auth/login')
def login():
 data=request.get_json(silent=True) or {};email=str(data.get('email','')).strip().lower();pw=str(data.get('password',''))
 if not rate('login:'+request.remote_addr,30) or not rate('login-email:'+email,12):return fail('rate',429)
 with db() as c:m=c.execute('SELECT * FROM member WHERE email=%s',(email,)).fetchone()
 if not m or len(pw)>128 or not check_password_hash(m['password'],pw):return fail('invalid',401)
 if not m['verified']:return challenge(m)
 session.clear();session.permanent=True;session['uid']=m['id'];return jsonify(user=public_user(m),csrf=csrf())
@app.post('/api/auth/verify')
def verify():
 pending=session.get('pending');code=str((request.get_json(silent=True) or {}).get('code',''))
 if not pending or not rate('verify:'+str(pending),10):return fail('invalid',429)
 digest=hashlib.sha256((SECRET+str(pending)+code).encode()).hexdigest()
 with db() as c:
  row=c.execute('DELETE FROM verification WHERE member_id=%s AND code_hash=%s AND expires>now() RETURNING member_id',(pending,digest)).fetchone()
  if not row:return fail('invalid')
  m=c.execute('UPDATE member SET verified=true WHERE id=%s RETURNING *',(pending,)).fetchone()
 session.clear();session.permanent=True;session['uid']=m['id'];return jsonify(user=public_user(m),csrf=csrf())
@app.post('/api/auth/logout')
def logout():session.clear();return jsonify(ok=True)
@app.post('/api/me/delete')
@protected
def delete(m):
 pw=str((request.get_json(silent=True) or {}).get('password',''))
 with db() as c:
  row=c.execute('SELECT password FROM member WHERE id=%s',(m['id'],)).fetchone()
  if not row or len(pw)>128 or not check_password_hash(row['password'],pw):return fail('invalid',401)
  c.execute('DELETE FROM member WHERE id=%s',(m['id'],))
 session.clear();return jsonify(ok=True)
@app.get('/api/me/follows')
@protected
def follows(m):
 with db() as c:rows=c.execute("SELECT place FROM reactions WHERE member_id=%s AND kind='follow'",(m['id'],)).fetchall()
 return jsonify(places=[{'slug':r['place'],'name':PLACES[r['place']]} for r in rows if r['place'] in PLACES])
@app.get('/api/places/<p>')
def place(p):
 if not place_ok(p):return fail('not_found',404)
 m=member()
 with db() as c:
  counts={r['kind']:r['n'] for r in c.execute('SELECT kind,count(*) n FROM reactions WHERE place=%s GROUP BY kind',(p,))}
  mine={r['kind']:True for r in c.execute('SELECT kind FROM reactions WHERE place=%s AND member_id=%s',(p,m['id']))} if m else {}
  totals=c.execute("SELECT count(*) n,count(*) FILTER(WHERE recommend) positive FROM reviews WHERE place=%s AND status='approved'",(p,)).fetchone()
  reviews=c.execute("SELECT m.name,r.recommend,r.body text, to_char(r.created,'YYYY-MM-DD') date FROM reviews r JOIN member m ON r.member_id=m.id WHERE r.place=%s AND r.status='approved' ORDER BY r.created DESC LIMIT 50",(p,)).fetchall()
  photos=c.execute("SELECT id FROM photos WHERE place=%s AND status='approved' ORDER BY created DESC LIMIT 40",(p,)).fetchall()
 return jsonify(likes=counts.get('like',0),follows=counts.get('follow',0),mine=mine,reviewCount=totals['n'],percent=round(100*totals['positive']/totals['n']) if totals['n'] else None,reviews=reviews,photos=photos)
@app.post('/api/places/<p>/<kind>')
@protected
def contribution(m,p,kind):
 if not place_ok(p):return fail('not_found',404)
 if not rate('write:'+str(m['id']),100):return fail('rate',429)
 if kind in ('follow','like'):
  with db() as c:
   c.execute('SELECT id FROM member WHERE id=%s FOR UPDATE',(m['id'],))
   removed=c.execute('DELETE FROM reactions WHERE member_id=%s AND place=%s AND kind=%s RETURNING kind',(m['id'],p,kind)).fetchone()
   if not removed:c.execute('INSERT INTO reactions VALUES(%s,%s,%s)',(m['id'],p,kind))
 elif kind=='review':
  data=request.get_json(silent=True) or {};body=str(data.get('text','')).strip();rec=data.get('recommend')
  if not 20<=len(body)<=2000 or rec not in ('yes','no'):return fail('invalid')
  with db() as c:c.execute("INSERT INTO reviews(member_id,place,recommend,body) VALUES(%s,%s,%s,%s) ON CONFLICT(member_id,place) DO UPDATE SET body=EXCLUDED.body,recommend=EXCLUDED.recommend,status='pending',created=now()",(m['id'],p,rec=='yes',body))
 elif kind=='photo':
  if not rate('photo:'+str(m['id']),5):return fail('rate',429)
  f=request.files.get('photo')
  if not f:return fail('invalid')
  try:
   with Image.open(f.stream) as im:
    if im.format not in ('PNG','JPEG','WEBP') or getattr(im,'is_animated',False):return fail('invalid')
    im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1500,1500));out=io.BytesIO();im.save(out,format='WEBP',quality=80)
   if out.tell()>800000:return fail('too_large')
  except Exception:return fail('invalid')
  with db() as c:
   tally=c.execute('SELECT count(*) n FROM photos WHERE member_id=%s',(m['id'],)).fetchone()['n']
   if tally>=100:return fail('quota',429)
   c.execute('INSERT INTO photos(id,member_id,place,body) VALUES(%s,%s,%s,%s)',(secrets.token_urlsafe(18),m['id'],p,out.getvalue()))
 else:return fail('not_found',404)
 return jsonify(ok=True)
@app.get('/api/photos/<pid>')
def photo(pid):
 with db() as c:r=c.execute("SELECT body FROM photos WHERE id=%s AND status='approved'",(pid,)).fetchone()
 if not r:return fail('not_found',404)
 return send_file(io.BytesIO(r['body']),mimetype='image/webp')
@app.get('/healthz')
def health():
 with db() as c:c.execute('SELECT 1')
 return jsonify(ok=True)
@app.get('/',defaults={'path':''})
@app.get('/<path:path>')
def static(path):
 if path.startswith('api/'):return fail('not_found',404)
 path=path.rstrip('/')
 if not path or (PUBLIC/path/'index.html').is_file():path=(path+'/' if path else '')+'index.html'
 return send_from_directory(PUBLIC,path)
