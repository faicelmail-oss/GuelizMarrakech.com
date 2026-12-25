"""Owner-only contribution management; uses the site's global Origin/CSRF gate.

Install after the core schema and protected/rate helpers have been loaded.
"""
import io
import re
import secrets
from flask import request, jsonify, send_file
from review_photos import payload as attachment_payload, insert as attach_photos, AttachmentError
from review_details import payload as review_payload, decode as decode_review, Invalid as InvalidReview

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
  try:
   data,images=attachment_payload();body,rec,details=review_payload(data,p)
   if images and not rate('photo:'+str(m['id']),5):return fail('rate',429)
   with db() as c:
    row=c.execute("UPDATE reviews SET body=%s,recommend=%s,status='pending',created=now(),revision=%s,details=%s WHERE member_id=%s AND place=%s RETURNING body,recommend,status,details,to_char(created,'YYYY-MM-DD') date",(body,rec,secrets.token_urlsafe(24),details,m['id'],p)).fetchone()
    if not row:return fail('not_found',404)
    attach_photos(c,m['id'],p,images)
  except InvalidReview:return fail('invalid')
  except AttachmentError as e:return fail(e.code,e.status)
  return jsonify(ok=True,review=dict(decode_review(row,p),slug=p,name=PLACES[p]))

 @app.post('/api/me/reviews/<p>/delete')
 @protected
 def delete_review(m,p):
  # Permit deleting one's older review even if the listing is removed from the catalogue.
  if not SLUG.fullmatch(p):return fail('not_found',404)
  if not own_mutation(m):return fail('rate',429)
  with db() as c:
   row=c.execute('DELETE FROM reviews WHERE member_id=%s AND place=%s RETURNING place',(m['id'],p)).fetchone()
   if row:c.execute('DELETE FROM photos WHERE member_id=%s AND place=%s AND review_attached=true',(m['id'],p))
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
