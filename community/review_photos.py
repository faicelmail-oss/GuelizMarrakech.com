"""Atomic photo attachments for moderated member reviews."""
import io,json,secrets
from flask import request
from photo_storage import optimize,ensure_budget,PhotoError

SCHEMA="ALTER TABLE photos ADD COLUMN IF NOT EXISTS review_attached boolean NOT NULL DEFAULT false;"
MAX_PHOTOS=4
class AttachmentError(ValueError):
 def __init__(self,code='invalid',status=400):self.code=code;self.status=status

def payload():
 if not request.mimetype=='multipart/form-data':
  return request.get_json(silent=True),[]
 try:
  data=json.loads(request.form.get('review',''))
 except (ValueError,TypeError):raise AttachmentError()
 files=request.files.getlist('photos')
 if len(files)>MAX_PHOTOS:raise AttachmentError('photo_limit')
 if files and request.form.get('rights')!='yes':raise AttachmentError('rights_required')
 result=[]
 for f in files:
  try:result.append(optimize(f.stream))
  except PhotoError as e:raise AttachmentError(e.code,e.status)
 return data,result

def insert(c,member,p,photos):
 if not photos:return
 try:ensure_budget(c,photos,member)
 except PhotoError as e:raise AttachmentError(e.code,e.status)
 n=c.execute('SELECT count(*) n FROM photos WHERE member_id=%s AND place=%s AND review_attached=true',(member,p)).fetchone()['n']
 if n+len(photos)>MAX_PHOTOS:raise AttachmentError('photo_limit')
 for body in photos:c.execute('INSERT INTO photos(id,member_id,place,body,review_attached) VALUES(%s,%s,%s,%s,true)',(secrets.token_urlsafe(18),member,p,body))
