"""Authenticated helpful votes and optional, factual contributor recognition.
Public output contains opaque revision-specific references and counts, never
voter identities or an association between anonymous questions and reviewers.
"""
import hashlib,hmac,re,json
from flask import request,jsonify
from photo_storage import PUBLIC_PHOTO_CONDITION
SCHEMA="""
CREATE TABLE IF NOT EXISTS contribution_helpful (
 voter_id bigint NOT NULL REFERENCES member(id) ON DELETE CASCADE,
 kind text NOT NULL CHECK(kind IN ('review','photo','question')),
 place text NOT NULL, target text NOT NULL,
 created timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(voter_id,kind,place,target));
CREATE INDEX IF NOT EXISTS contribution_helpful_target ON contribution_helpful(kind,place,target);
CREATE TABLE IF NOT EXISTS contributor_preferences (
 member_id bigint PRIMARY KEY REFERENCES member(id) ON DELETE CASCADE,
 show_review_count boolean NOT NULL DEFAULT false);
"""
KINDS=('review','photo','question')
REF=re.compile(r'^[0-9a-f]{48}$')
PHOTO=re.compile(r'^[A-Za-z0-9_-]{1,80}$')
def ref(secret,kind,place,identifier,revision=''):
 if isinstance(secret,str):secret=secret.encode('utf-8')
 data=json.dumps(['helpful-v1',kind,place,str(identifier),str(revision)],ensure_ascii=True,separators=(',',':')).encode('ascii')
 return hmac.new(secret,data,hashlib.sha256).hexdigest()[:48]
def state(c,kind,place,items,member_id=None):
 """items: [(public ref, contributor id)] (only already approved public items)."""
 if not items:return {}
 targets=list(dict.fromkeys(x[0] for x in items));slots=','.join(['%s']*len(targets))
 rows=c.execute('SELECT h.target,count(*) n FROM contribution_helpful h JOIN member v ON v.id=h.voter_id AND v.verified=true WHERE h.kind=%s AND h.place=%s AND h.target IN ('+slots+') AND NOT EXISTS (SELECT 1 FROM owner_claims o WHERE o.member_id=h.voter_id AND o.place=h.place AND o.status=\'approved\') GROUP BY h.target',(kind,place,*targets)).fetchall()
 counts={x['target']:int(x['n']) for x in rows}
 mine=set();owned=False
 if member_id is not None:
  owned=bool(c.execute("SELECT 1 n FROM owner_claims WHERE member_id=%s AND place=%s AND status='approved'",(member_id,place)).fetchone())
  mine={x['target'] for x in c.execute('SELECT target FROM contribution_helpful WHERE voter_id=%s AND kind=%s AND place=%s AND target IN ('+slots+')',(member_id,kind,place,*targets)).fetchall()}
 return {key:{'ref':key,'count':counts.get(key,0),'voted':key in mine and not owned,'own':member_id is not None and (owner==member_id or owned)} for key,owner in items}
def annotate_reviews(c,rows,place,member_id,secret):
 items=[(ref(secret,'review',place,r['member_id'],r['revision']),r['member_id']) for r in rows]
 result=state(c,'review',place,items,member_id)
 mids=list(dict.fromkeys(r['member_id'] for r in rows));published={}
 if mids:
  slots=','.join(['%s']*len(mids))
  data=c.execute('SELECT r.member_id,count(*) n FROM reviews r JOIN contributor_preferences p ON p.member_id=r.member_id AND p.show_review_count=true JOIN member m ON m.id=r.member_id AND m.verified=true WHERE r.status=\'approved\' AND r.member_id IN ('+slots+') GROUP BY r.member_id',tuple(mids)).fetchall()
  published={r['member_id']:int(r['n']) for r in data}
 for r,(key,mid) in zip(rows,items):
  r['helpful']=result[key]
  if mid in published:r['contributorReviewCount']=published[mid]
  r.pop('revision',None)
def annotate_photos(c,rows,place,member_id,secret):
 # No helpful vote on business-owned photographs or private review attachments.
 items=[(ref(secret,'photo',place,r['id']),r['member_id']) for r in rows if r.get('source')=='visitor' and r.get('member_id') is not None]
 result=state(c,'photo',place,items,member_id)
 for r in rows:
  if r.get('source')=='visitor' and r.get('member_id') is not None:r['helpful']=result[ref(secret,'photo',place,r['id'])]
  r.pop('member_id',None)
def annotate_questions(c,rows,place,member_id,secret):
 items=[(ref(secret,'question',place,r['id'],r['revision']),r['member_id']) for r in rows]
 result=state(c,'question',place,items,member_id)
 return {r['id']:result[key] for r,(key,_) in zip(rows,items)}
def find_target(c,kind,place,token,ident,secret):
 if kind=='review':
  rows=c.execute("SELECT member_id,revision FROM reviews WHERE place=%s AND status='approved' ORDER BY created DESC,member_id DESC LIMIT 50",(place,)).fetchall()
  match=next((x for x in rows if hmac.compare_digest(token,ref(secret,kind,place,x['member_id'],x['revision']))),None)
  if not match:return None
  row=c.execute("SELECT member_id,revision FROM reviews WHERE place=%s AND member_id=%s AND status='approved' FOR UPDATE",(place,match['member_id'])).fetchone()
  return row['member_id'] if row and hmac.compare_digest(token,ref(secret,kind,place,row['member_id'],row['revision'])) else None
 if kind=='photo':
  if not isinstance(ident,str) or not PHOTO.fullmatch(ident) or not hmac.compare_digest(token,ref(secret,kind,place,ident)):return None
  row=c.execute("SELECT ph.member_id FROM photos ph LEFT JOIN photo_attribution a ON a.photo_id=ph.id WHERE ph.id=%s AND ph.place=%s AND ph.status='approved' AND a.photo_id IS NULL AND "+PUBLIC_PHOTO_CONDITION+" FOR UPDATE OF ph",(ident,place)).fetchone()
  return row['member_id'] if row else None
 if kind=='question':
  if type(ident) is not int or not 0<ident<2**63:return None
  row=c.execute("SELECT member_id,revision FROM business_questions WHERE id=%s AND place=%s AND status='approved' FOR UPDATE",(ident,place)).fetchone()
  return row['member_id'] if row and hmac.compare_digest(token,ref(secret,kind,place,ident,row['revision'])) else None
 return None
def private_stats(c,mid):
 r=c.execute("SELECT count(*) n FROM reviews WHERE member_id=%s AND status='approved'",(mid,)).fetchone()['n']
 p=c.execute("SELECT count(*) n FROM photos ph LEFT JOIN photo_attribution a ON a.photo_id=ph.id WHERE ph.member_id=%s AND ph.status='approved' AND a.photo_id IS NULL AND "+PUBLIC_PHOTO_CONDITION,(mid,)).fetchone()['n']
 q=c.execute("SELECT count(*) n FROM business_questions WHERE member_id=%s AND status='approved'",(mid,)).fetchone()['n']
 pref=c.execute('SELECT show_review_count FROM contributor_preferences WHERE member_id=%s',(mid,)).fetchone()
 return {'reviews':int(r),'photos':int(p),'questions':int(q),'showReviewCount':bool(pref and pref['show_review_count'])}
def install(app,db,places,protected,rate,fail,secret):
 @app.post('/api/places/<place>/helpful/<kind>')
 @protected
 def contribution_helpful(m,place,kind):
  if place not in places or kind not in KINDS:return fail('not_found',404)
  d=request.get_json(silent=True)
  if not isinstance(d,dict) or not {'ref','helpful'}<=set(d)<= {'ref','helpful','id'} or not isinstance(d['ref'],str) or not REF.fullmatch(d['ref']) or type(d['helpful']) is not bool:return fail('invalid',400)
  if not rate('helpful-member:'+str(m['id']),60) or not rate('helpful-ip:'+str(request.remote_addr),180):return fail('rate',429)
  with db() as c:
   # Serialize with claim approval/revocation. Own business must not game votes.
   c.execute('SELECT pg_advisory_xact_lock(903783)')
   mid=m['id'];target=d['ref'];owner=find_target(c,kind,place,target,d.get('id'),secret)
   if owner is None:return fail('not_found',404)
   own_business=c.execute("SELECT 1 n FROM owner_claims WHERE member_id=%s AND place=%s AND status='approved'",(mid,place)).fetchone()
   if owner==mid or own_business:return fail('own_contribution',403)
   if d['helpful']:
    c.execute('INSERT INTO contribution_helpful(voter_id,kind,place,target) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING',(mid,kind,place,target))
   else:c.execute('DELETE FROM contribution_helpful WHERE voter_id=%s AND kind=%s AND place=%s AND target=%s',(mid,kind,place,target))
   return jsonify(helpful=state(c,kind,place,[(target,owner)],mid)[target])
 @app.get('/api/me/community')
 @protected
 def my_community(m):
  with db() as c:return jsonify(private_stats(c,m['id']))
 @app.post('/api/me/community')
 @protected
 def community_preferences(m):
  d=request.get_json(silent=True)
  if not isinstance(d,dict) or set(d)!={'showReviewCount'} or type(d['showReviewCount']) is not bool:return fail('invalid',400)
  if not rate('recognition:'+str(m['id']),20):return fail('rate',429)
  with db() as c:
   c.execute('INSERT INTO contributor_preferences(member_id,show_review_count) VALUES(%s,%s) ON CONFLICT(member_id) DO UPDATE SET show_review_count=EXCLUDED.show_review_count',(m['id'],d['showReviewCount']))
   return jsonify(private_stats(c,m['id']))
