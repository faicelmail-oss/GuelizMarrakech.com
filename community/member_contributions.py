"""Owner-only contribution management; uses the site's global Origin/CSRF gate.

Install after the core schema and protected/rate helpers have been loaded.
"""
import io
import re
import secrets
from flask import request, jsonify, send_file

# Existing reviews keep their data; all new/revised reviews receive a fresh nonce.
SCHEMA = "ALTER TABLE reviews ADD COLUMN IF NOT EXISTS revision text NOT NULL DEFAULT '';"
PHOTO_ID = re.compile(r'^[A-Za-z0-9_-]{1,80}$')
SLUG = re.compile(r'^[a-z0-9-]{1,250}$')


def install(app, db, protected, fail, rate, PLACES):
 def valid_place(p):
  return bool(SLUG.fullmatch(p)) and p in PLACES
 def own_mutation(m):
  return rate('member-contribution:'+str(m['id']),60)

 @app.post('/api/me/reviews/<p>/edit')
 @protected
 def edit_review(m,p):
  if not valid_place(p):return fail('not_found',404)
  if not own_mutation(m):return fail('rate',429)
  data=request.get_json(silent=True)
  if not isinstance(data,dict):return fail('invalid')
  body=data.get('text','');rec=data.get('recommend')
  if not isinstance(body,str):return fail('invalid')
  body=body.strip()
  if not 20<=len(body)<=2000 or '\x00' in body or rec not in ('yes','no'):return fail('invalid')
  with db() as c:
   # Never create a new contribution on an edit endpoint, and match the current owner.
   row=c.execute("UPDATE reviews SET body=%s,recommend=%s,status='pending',created=now(),revision=%s WHERE member_id=%s AND place=%s RETURNING body,recommend,status,to_char(created,'YYYY-MM-DD') date",(body,rec=='yes',secrets.token_urlsafe(24),m['id'],p)).fetchone()
  if not row:return fail('not_found',404)
  return jsonify(ok=True,review=dict(row,slug=p,name=PLACES[p]))

 @app.post('/api/me/reviews/<p>/delete')
 @protected
 def delete_review(m,p):
  # Permit deleting one's older review even if the listing is removed from the catalogue.
  if not SLUG.fullmatch(p):return fail('not_found',404)
  if not own_mutation(m):return fail('rate',429)
  with db() as c:
   row=c.execute('DELETE FROM reviews WHERE member_id=%s AND place=%s RETURNING place',(m['id'],p)).fetchone()
  if not row:return fail('not_found',404)
  return jsonify(ok=True)

 @app.get('/api/me/photos/<pid>')
 @protected
 def preview_photo(m,pid):
  if not PHOTO_ID.fullmatch(pid):return fail('not_found',404)
  if not rate('member-photo-preview:'+str(m['id']),300):return fail('rate',429)
  with db() as c:
   row=c.execute('SELECT body FROM photos WHERE member_id=%s AND id=%s',(m['id'],pid)).fetchone()
  if not row:return fail('not_found',404)
  response=send_file(io.BytesIO(row['body']),mimetype='image/webp',conditional=False,max_age=0)
  response.headers['Cache-Control']='private, no-store'
  return response

 @app.post('/api/me/photos/<pid>/delete')
 @protected
 def delete_photo(m,pid):
  if not PHOTO_ID.fullmatch(pid):return fail('not_found',404)
  if not own_mutation(m):return fail('rate',429)
  with db() as c:
   row=c.execute('DELETE FROM photos WHERE member_id=%s AND id=%s RETURNING id',(m['id'],pid)).fetchone()
  if not row:return fail('not_found',404)
  return jsonify(ok=True)

 @app.post('/api/me/saved/<p>')
 @protected
 def set_saved(m,p):
  data=request.get_json(silent=True)
  if not isinstance(data,dict) or not isinstance(data.get('saved'),bool):return fail('invalid')
  desired=data['saved']
  if not SLUG.fullmatch(p) or (desired and p not in PLACES):return fail('not_found',404)
  if not own_mutation(m):return fail('rate',429)
  with db() as c:
   # Serialize with the existing listing-page toggle, avoiding duplicate/racing writes.
   c.execute('SELECT id FROM member WHERE id=%s FOR UPDATE',(m['id'],))
   if desired:c.execute('INSERT INTO saved_places(member_id,place) VALUES(%s,%s) ON CONFLICT DO NOTHING',(m['id'],p))
   else:c.execute('DELETE FROM saved_places WHERE member_id=%s AND place=%s',(m['id'],p))
  return jsonify(ok=True,saved=desired)
