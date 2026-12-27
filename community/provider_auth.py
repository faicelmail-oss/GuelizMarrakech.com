"""Optional account methods. Only enabled after operator-configured provider credentials.

Social accounts are identified by provider subject, never silently linked on email.
OAuth authorization code, state, Google OIDC nonce & PKCE handled by Authlib.
"""
import os, re, secrets, time, hashlib, hmac
from urllib.parse import urlsplit, urlencode
from flask import request, session, jsonify, redirect
from werkzeug.security import generate_password_hash, check_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS member_identity (
 provider text NOT NULL CHECK(provider IN ('google','facebook')),
 subject text NOT NULL,
 member_id bigint NOT NULL REFERENCES member ON DELETE CASCADE,
 PRIMARY KEY(provider,subject), UNIQUE(member_id,provider)
);
CREATE TABLE IF NOT EXISTS pending_email_signup (
 ticket_hash text PRIMARY KEY, email text NOT NULL, name text NOT NULL,
 password_hash text NOT NULL, code_hash text NOT NULL, expires timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS pending_email_expiry ON pending_email_signup(expires);
CREATE TABLE IF NOT EXISTS email_password_reset (
 member_id bigint PRIMARY KEY REFERENCES member ON DELETE CASCADE,
 token_hash text NOT NULL UNIQUE,
 expires timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS email_password_reset_expiry ON email_password_reset(expires);
"""
LANG_HOME = {'fr':'/', 'en':'/en/', 'ar':'/ar/', 'es':'/es/'}


BUSINESS_HOME={'fr':'/compte/entreprises/','en':'/en/account/businesses/','ar':'/ar/hisabi/moassasati/','es':'/es/cuenta/negocios/'}
def business_return(data,lang):
 if data.get('business_context') is not True:return None
 path=BUSINESS_HOME.get(lang,BUSINESS_HOME['fr'])
 slug=data.get('business_claim','')
 if isinstance(slug,str) and re.fullmatch(r'[a-z0-9-]{1,160}',slug):
  params={'claim':slug}
  profile=data.get('business_profile_path','')
  if isinstance(profile,str) and re.fullmatch(r'/[a-z0-9/-]{1,240}/',profile) and '//' not in profile and profile.endswith('/'+slug+'/'):params['return']=profile
  path+='?'+urlencode(params)
 return path

def email_valid(value):
 return bool(len(value)<=254 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value))


def enabled_methods(registration, email_key, email_from):
 if not registration: return []
 result = ['username']
 if email_key and email_from: result.append('email')
 # Explicit operator activation is required *in addition* to credentials.
 for provider in ('google','facebook'):
  prefix=provider.upper()
  if os.environ.get(prefix+'_LOGIN_ENABLED','').lower() == 'true' and all(os.environ.get(prefix+'_'+suffix) for suffix in ('CLIENT_ID','CLIENT_SECRET')):
   result.append(provider)
 return result


def install(app, *, db, rate, fail, csrf, login_member, new_recovery,
            recovery_digest, send_verification, site, methods, member):
 def digest(value):
  return hmac.new(app.secret_key.encode(),value.encode(),hashlib.sha256).hexdigest()
 def email_enabled(): return 'email' in methods()
 def normalize(data): return str(data.get('email','')).strip().lower()

 def register_email(data):
  if not email_enabled(): return fail('method_unavailable',503)
  email, name, pw = normalize(data), str(data.get('name','')).strip(), str(data.get('password',''))
  if data.get('consent')!='yes': return fail('consent_required')
  if not email_valid(email) or not 2<=len(name)<=60 or not 12<=len(pw)<=128: return fail('invalid')
  if not rate('email-reg-ip:'+request.remote_addr,8) or not rate('email-reg:'+email,4): return fail('rate',429)
  ticket=secrets.token_urlsafe(32); code=str(100000+secrets.randbelow(900000))
  ticket_hash=digest(ticket)
  # Do not reserve email with an attacker-selected password before verification.
  with db() as c:
   c.execute('DELETE FROM pending_email_signup WHERE expires<now()')
   exists=c.execute('SELECT id FROM member WHERE email=%s',(email,)).fetchone()
   if exists: return fail('unavailable',409)
   c.execute("INSERT INTO pending_email_signup VALUES(%s,%s,%s,%s,%s,now()+interval '15 minutes')",(ticket_hash,email,name,generate_password_hash(pw),digest(ticket+code)))
  try:
   target=business_return(data,data.get('lang','en'))
   if target:send_verification(email,code,data.get('lang','en'),business_path=target)
   else:send_verification(email,code,data.get('lang','en'))
  except Exception:
   with db() as c: c.execute('DELETE FROM pending_email_signup WHERE ticket_hash=%s',(ticket_hash,))
   return fail('delivery_unavailable',503)
  session['email_signup']=ticket
  return jsonify(verify=True,csrf=csrf())

 def verify_email(data):
  if not email_enabled(): return fail('method_unavailable',503)
  ticket=session.get('email_signup',''); code=str(data.get('code',''))
  if not ticket or not re.fullmatch(r'[0-9]{6}',code): return fail('invalid')
  if not rate('email-verify:'+ticket,8) or not rate('email-verify-ip:'+request.remote_addr,30): return fail('rate',429)
  recovery=new_recovery()
  with db() as c:
   pending=c.execute('DELETE FROM pending_email_signup WHERE ticket_hash=%s AND code_hash=%s AND expires>now() RETURNING email,name,password_hash',(digest(ticket),digest(ticket+code))).fetchone()
   if not pending: return fail('invalid')
   row=c.execute('INSERT INTO member(email,name,password,recovery_hash,verified) VALUES(%s,%s,%s,%s,true) ON CONFLICT DO NOTHING RETURNING *',(pending['email'],pending['name'],pending['password_hash'],recovery_digest(recovery))).fetchone()
  session.pop('email_signup',None)
  if not row: return fail('unavailable',409)
  return login_member(row,recovery)

 def login_email(data):
  if not email_enabled(): return fail('method_unavailable',503)
  email,pw=normalize(data),str(data.get('password',''))
  if not email_valid(email) or len(pw)>128: return fail('invalid',401)
  if not rate('email-login-ip:'+request.remote_addr,30) or not rate('email-login:'+email,12): return fail('rate',429)
  with db() as c: row=c.execute('SELECT * FROM member WHERE email=%s AND verified=true',(email,)).fetchone()
  if not row or not check_password_hash(row['password'],pw): return fail('invalid',401)
  return login_member(row)

 def recover_email(data):
  if not email_enabled():return fail('method_unavailable',503)
  email,pw,code=normalize(data),str(data.get('password','')),str(data.get('code','')).strip()
  if not email_valid(email) or not 12<=len(pw)<=128 or not re.fullmatch(r'[A-Za-z0-9_-]{43}',code):return fail('invalid')
  if not rate('email-recover-ip:'+request.remote_addr,20) or not rate('email-recover:'+email,10):return fail('rate',429)
  replacement=new_recovery()
  with db() as c:
   row=c.execute('UPDATE member SET password=%s,recovery_hash=%s,session_version=session_version+1 WHERE email=%s AND recovery_hash=%s AND verified=true RETURNING *',(generate_password_hash(pw),recovery_digest(replacement),email,recovery_digest(code))).fetchone()
  if not row:return fail('invalid',401)
  return login_member(row,replacement)

 @app.post('/api/auth/email-reset/request')
 def request_email_reset():
  if not email_enabled():return fail('method_unavailable',503)
  data=request.get_json(silent=True) or {};email=normalize(data)
  if not email_valid(email):return fail('invalid')
  if not rate('email-reset-ip:'+request.remote_addr,12) or not rate('email-reset-address:'+email,4):return fail('rate',429)
  token=secrets.token_urlsafe(32)
  with db() as c:
   row=c.execute('SELECT id FROM member WHERE email=%s AND verified=true',(email,)).fetchone()
   c.execute('DELETE FROM email_password_reset WHERE expires<now()')
   if row:c.execute("INSERT INTO email_password_reset(member_id,token_hash,expires) VALUES(%s,%s,now()+interval '15 minutes') ON CONFLICT(member_id) DO UPDATE SET token_hash=EXCLUDED.token_hash,expires=EXCLUDED.expires",(row['id'],digest(token)))
  if row:
   try:
    target=business_return(data,data.get('lang','en'))
    if target:send_verification(email,token,data.get('lang','en'),'reset',business_path=target)
    else:send_verification(email,token,data.get('lang','en'),'reset')
   except Exception:
    with db() as c:c.execute('DELETE FROM email_password_reset WHERE token_hash=%s',(digest(token),))
  # Identical response whether or not an account exists.
  return jsonify(ok=True)

 @app.post('/api/auth/email-reset/complete')
 def complete_email_reset():
  if not email_enabled():return fail('method_unavailable',503)
  data=request.get_json(silent=True) or {};token=str(data.get('token',''));pw=str(data.get('password',''))
  if not re.fullmatch(r'[A-Za-z0-9_-]{43}',token) or not 12<=len(pw)<=128:return fail('invalid')
  if not rate('email-reset-complete:'+request.remote_addr,20):return fail('rate',429)
  newcode=new_recovery()
  with db() as c:
   row=c.execute('DELETE FROM email_password_reset WHERE token_hash=%s AND expires>now() RETURNING member_id',(digest(token),)).fetchone()
   if not row:return fail('invalid',401)
   m=c.execute('UPDATE member SET password=%s,recovery_hash=%s,session_version=session_version+1 WHERE id=%s AND verified=true RETURNING *',(generate_password_hash(pw),recovery_digest(newcode),row['member_id'])).fetchone()
  if not m:return fail('invalid',401)
  return login_member(m,newcode)

 from authlib.integrations.flask_client import OAuth
 oauth=OAuth(app)
 if 'google' in methods():
  oauth.register('google',client_id=os.environ['GOOGLE_CLIENT_ID'],client_secret=os.environ['GOOGLE_CLIENT_SECRET'],server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',client_kwargs={'scope':'openid email profile','code_challenge_method':'S256','token_endpoint_auth_method':'client_secret_post'})
 if 'facebook' in methods():
  version=os.environ.get('FACEBOOK_GRAPH_VERSION','v26.0')
  if not re.fullmatch(r'v\d{2}\.0',version):raise RuntimeError('invalid FACEBOOK_GRAPH_VERSION')
  graph='https://graph.facebook.com/'+version+'/'
  oauth.register('facebook',client_id=os.environ['FACEBOOK_CLIENT_ID'],client_secret=os.environ['FACEBOOK_CLIENT_SECRET'],authorize_url='https://www.facebook.com/'+version+'/dialog/oauth',access_token_url=graph+'oauth/access_token',api_base_url=graph,client_kwargs={'scope':'public_profile','token_endpoint_auth_method':'client_secret_post'})

 @app.post('/api/auth/<provider>/start')
 def social_start(provider):
  if provider not in ('google','facebook') or provider not in methods():return fail('method_unavailable',503)
  data=request.get_json(silent=True) or {}; lang=data.get('lang','fr')
  if lang not in LANG_HOME:lang='fr'
  if data.get('consent')!='yes':return fail('consent_required')
  if not rate('oauth-start:'+request.remote_addr,20):return fail('rate',429)
  # Do not allow unexpected account switches in a logged-in session.
  active=member(); purpose=data.get('purpose','login')
  if purpose not in ('login','reauth'):return fail('invalid')
  if (purpose=='reauth' and not active) or (purpose=='login' and active):return fail('invalid',409)
  session['social_flow']={'provider':provider,'started':int(time.time()),'lang':lang,'purpose':purpose,'uid':active['id'] if active else None,'business_path':business_return(data,lang) if purpose=='login' else None}
  # Never derive redirect URI from reverse-proxy Host headers.
  callback=site+'/api/auth/'+provider+'/callback'
  client=oauth.create_client(provider)
  try:
   response=client.authorize_redirect(callback, **({'prompt':'select_account'} if provider=='google' else {}))
   return jsonify(url=response.location)
  except Exception:
   session.pop('social_flow',None); return fail('provider_unavailable',503)

 @app.get('/api/auth/<provider>/callback')
 def social_callback(provider):
  if provider not in ('google','facebook') or provider not in methods(): return fail('method_unavailable',503)
  flow=session.pop('social_flow',{}); home=LANG_HOME.get(flow.get('lang'),'/')
  # Error detail never contains tokens or exception messages.
  def back(error=None):
   target=flow.get('business_path')
   if target and target.split('?')[0] in BUSINESS_HOME.values():
    resp=redirect(site+target+(('&' if '?' in target else '?')+'auth_error='+error if error else ''))
   else:resp=redirect(site+home+'?community=account'+('&auth_error='+error if error else ''))
   resp.headers['Referrer-Policy']='no-referrer'
   return resp
  if flow.get('provider')!=provider or time.time()-flow.get('started',0)>600:return back('expired')
  if not rate('oauth-callback:'+request.remote_addr,30):return back('rate')
  try:
   client=oauth.create_client(provider); token=client.authorize_access_token()
   if provider=='google':
    info=token.get('userinfo')  # Authlib validates signed OIDC ID token and nonce.
    if not info or not info.get('sub') or info.get('email_verified') is not True: return back('unverified')
    subject=str(info['sub']);name=str(info.get('name') or 'Member').strip()[:60];email=str(info.get('email','')).strip().lower()
    if not email_valid(email):return back('unverified')
   else:
    access=token.get('access_token','')
    if not access:return back('invalid')
    proof=hmac.new(os.environ['FACEBOOK_CLIENT_SECRET'].encode(),access.encode(),hashlib.sha256).hexdigest()
    # Validate that the token belongs to this application and this exact user.
    import requests
    debug=requests.get(graph+'debug_token',params={'input_token':access},headers={'Authorization':'Bearer '+os.environ['FACEBOOK_CLIENT_ID']+'|'+os.environ['FACEBOOK_CLIENT_SECRET']},timeout=10).json().get('data',{})
    if debug.get('is_valid') is not True or str(debug.get('app_id'))!=os.environ['FACEBOOK_CLIENT_ID'] or debug.get('type')!='USER':return back('invalid')
    result=client.get('me',params={'fields':'id,name','appsecret_proof':proof},token=token);result.raise_for_status();info=result.json()
    subject=str(info.get('id',''))
    if not subject or subject!=str(debug.get('user_id','')):return back('invalid')
    name=str(info.get('name') or 'Member').strip()[:60];email=None
   if not subject or len(subject)>256:return back('invalid')
   active=member()
   with db() as c:
    # Serialize account creation for the same provider identity, including races.
    c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(provider+':'+subject,))
    row=c.execute('SELECT m.* FROM member_identity i JOIN member m ON m.id=i.member_id WHERE i.provider=%s AND i.subject=%s',(provider,subject)).fetchone()
    if flow.get('purpose')=='reauth':
     if not active or not row or row['id']!=active['id'] or row['id']!=flow.get('uid'):return back('invalid')
    else:
     if active:return back('invalid')
     if not row:
      # Never silently take over an existing email/username account. Leave it unchanged.
      if email and c.execute('SELECT id FROM member WHERE email=%s',(email,)).fetchone():return back('existing_account')
      row=c.execute('INSERT INTO member(email,name,password,verified) VALUES(%s,%s,%s,true) ON CONFLICT DO NOTHING RETURNING *',(email,name or 'Member',generate_password_hash(secrets.token_urlsafe(48)))).fetchone()
      if not row:return back('existing_account')
      c.execute('INSERT INTO member_identity(provider,subject,member_id) VALUES(%s,%s,%s)',(provider,subject,row['id']))
    if not row['verified']:return back('invalid')
   login_member(row)
   session['provider_reauth_at']=int(time.time())
   return back()
  except Exception:
   # Keep errors generic. Tokens and server details must never reach the browser or logs.
   return back('provider_unavailable')

 return register_email,login_email,verify_email,recover_email
