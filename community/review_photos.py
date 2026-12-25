"""Atomic photo attachments for moderated member reviews."""
import io,json,secrets
from flask import request
from PIL import Image,ImageOps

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
  try:
   with Image.open(f.stream) as im:
    if im.format not in ('JPEG','PNG','WEBP') or getattr(im,'is_animated',False):raise AttachmentError()
    im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1500,1500))
    out=io.BytesIO();im.save(out,format='WEBP',quality=80)
   if out.tell()>800000:raise AttachmentError('too_large')
   result.append(out.getvalue())
  except AttachmentError:raise
  except Exception:raise AttachmentError('invalid_photo')
 return data,result

def insert(c,member,p,photos):
 if not photos:return
 c.execute('SELECT pg_advisory_xact_lock(903782)')
 n=c.execute('SELECT count(*) n FROM photos WHERE member_id=%s AND place=%s AND review_attached=true',(member,p)).fetchone()['n']
 if n+len(photos)>MAX_PHOTOS:raise AttachmentError('photo_limit')
 n=c.execute('SELECT count(*) n FROM photos WHERE member_id=%s',(member,)).fetchone()['n']
 if n+len(photos)>100:raise AttachmentError('quota',429)
 n=c.execute('SELECT COALESCE(sum(octet_length(body)),0) n FROM photos').fetchone()['n']
 if n+sum(map(len,photos))>300_000_000:raise AttachmentError('storage_limit',503)
 for body in photos:c.execute('INSERT INTO photos(id,member_id,place,body,review_attached) VALUES(%s,%s,%s,%s,true)',(secrets.token_urlsafe(18),member,p,body))
