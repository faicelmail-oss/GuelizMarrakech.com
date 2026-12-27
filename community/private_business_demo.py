"""Private, expiring fictional business walkthrough. Not part of the public catalogue."""
import hashlib,hmac,re,time
from pathlib import Path
from flask import abort,request,session,redirect,jsonify
SLUG="bistrot-azurial-test-f4427cd1"
NAME='Bistrot Azurial'
TOKEN_HASH="d11e54d61f97e095390d74b440d594b7ec905e0a1fa81aa5bfd56660321e48a6"
APPROVAL_HASH="450d83d3294cf83cd1f62a965cd4ea9e6fd86d6eb5d2f2a8fa1826807aafa8fd"
EXPIRES=1798551356
PREVIEW='/owner/demo-preview/'+SLUG+'/'
LANGS=('fr','en','ar','es')
def preview(lang):return '/owner/demo-preview/'+(lang if lang in LANGS else 'en')+'/'+SLUG+'/'
RECORD={'name':NAME,'type':'bistrot','address':'Guéliz, Marrakech — fictional demonstration address','hours':'Monday 12:00-22:00, Tuesday 12:00-22:00, Wednesday 12:00-22:00, Thursday 12:00-22:00, Friday 12:00-23:00, Saturday 12:00-23:00, Sunday 12:00-22:00','profileDescriptions':['Bistrot contemporain fictif, conçu uniquement pour une démonstration privée.','A contemporary bistro with a seasonal menu, lunch and dinner service, and a relaxed dining room. Fictional demonstration only.','مطعم تجريبي غير حقيقي، للعرض الخاص فقط.','Bistró ficticio, únicamente para una demostración privada.'],'profileServices':['Cuisine de bistrot • Déjeuner • Dîner','Bistro cuisine • Lunch • Dinner','مطبخ بيسترو • غداء • عشاء','Cocina de bistró • Almuerzo • Cena']}
def active():return time.time()<EXPIRES and session.get('private_business_demo')==TOKEN_HASH
def grant(token):
 return time.time()<EXPIRES and hmac.compare_digest(hashlib.sha256(str(token).encode()).hexdigest(),TOKEN_HASH)
def approval(token):
 return time.time()<EXPIRES and hmac.compare_digest(hashlib.sha256(str(token).encode()).hexdigest(),APPROVAL_HASH)
def related():
 return SLUG in request.path or request.args.get('place')==SLUG or request.args.get('claim')==SLUG
def install(app, db):
 @app.before_request
 def restrict_demo():
  if related() and not active():abort(404)
  # The preview is for the claim/workspace walkthrough only. Prevent any demo
  # reviews or photos from entering the ordinary public community channels.
  if related() and request.method not in ('GET','HEAD') and request.path.startswith('/api/places/'):abort(403)
 @app.after_request
 def protect_demo_response(r):
  if related() or request.path.startswith('/owner/demo-'):
   r.headers['X-Robots-Tag']='noindex,nofollow,noarchive'
   r.headers['Cache-Control']='no-store, private'
   r.headers['Referrer-Policy']='no-referrer' if request.path.startswith('/owner/demo-entry/') else 'same-origin'
  return r
 @app.get('/owner/demo-entry/<token>')
 def demo_entry(token):
  if not grant(token):abort(404)
  session['private_business_demo']=TOKEN_HASH
  return redirect(preview(request.args.get('lang','en')),303)
 @app.get(PREVIEW)
 def demo_page_legacy():return demo_page('en')
 @app.get('/owner/demo-preview/<lang>/'+SLUG+'/')
 def demo_page(lang):
  if not active() or lang not in LANGS:abort(404)
  return Path(__file__).with_name('demo_profile_'+lang+'.html').read_text(encoding='utf-8'),200,{'Content-Type':'text/html; charset=utf-8'}
 @app.route('/owner/demo-approval',methods=['GET','POST'])
 def demo_approval():
  # Separate high-entropy test capability. This cannot affect a real listing
  # or reveal the claimant's name, email or verification evidence.
  if not approval(request.headers.get('X-Demo-Approval','')):abort(404)
  with db() as c:
   c.execute('SELECT pg_advisory_xact_lock(903783)')
   rows=c.execute("SELECT q.id,q.status FROM owner_claims q JOIN member m ON m.id=q.member_id WHERE q.place=%s AND q.status IN ('pending','approved') AND m.verified=true ORDER BY q.id",(SLUG,)).fetchall()
   if request.method=='GET':return jsonify(pending=sum(r['status']=='pending' for r in rows),approved=sum(r['status']=='approved' for r in rows))
   if len(rows)!=1 or rows[0]['status']!='pending':return jsonify(error='no_unique_pending_demo_claim'),409
   c.execute("UPDATE owner_claims SET status='approved',updated=now(),decision_note='PRIVATE DEMONSTRATION ONLY — simulated owner verification' WHERE id=%s AND place=%s AND status='pending'",(rows[0]['id'],SLUG))
   c.execute('INSERT INTO moderation_audit(target,kind,status) VALUES(%s,%s,%s)',(str(rows[0]['id']),'owner_demo_claim','approved'))
  return jsonify(approved=True)
