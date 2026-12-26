"""One quality-focused, strict 500 kB image budget for every community upload."""
import io,secrets
from PIL import Image,ImageOps

MAX_IMAGE_BYTES=500_000
MAX_STORAGE_BYTES=300_000_000
MAX_EDGE=1800
class PhotoError(ValueError):
    def __init__(self,code='invalid_photo',status=400):self.code=code;self.status=status

def optimize(stream):
    try:
        with Image.open(stream) as raw:
            if raw.format not in ('JPEG','PNG','WEBP') or getattr(raw,'is_animated',False):raise PhotoError()
            im=ImageOps.exif_transpose(raw)
            if im.mode in ('RGBA','LA') or 'transparency' in im.info:
                rgba=im.convert('RGBA');base=Image.new('RGB',rgba.size,'white');base.paste(rgba,mask=rgba.getchannel('A'));im=base
            else:im=im.convert('RGB')
            im.thumbnail((MAX_EDGE,MAX_EDGE),Image.Resampling.LANCZOS)
            # Favor resolution and fidelity. Reduce dimensions only when needed.
            for _ in range(8):
                for quality in (93,90,87,84,81):
                    out=io.BytesIO();im.save(out,format='WEBP',quality=quality,method=4)
                    if out.tell()<=MAX_IMAGE_BYTES:return out.getvalue()
                im=im.resize((max(1,int(im.width*.87)),max(1,int(im.height*.87))),Image.Resampling.LANCZOS)
    except PhotoError:raise
    except Exception:raise PhotoError()
    raise PhotoError('too_large')

# New metadata is separate from all existing photo rows. Legacy photos are
# visitors' photos, never inferred to be business-provided. Keep claim ID as
# provenance even if a claim is later deleted; missing/revoked claims hide photos.
SCHEMA="""
CREATE TABLE IF NOT EXISTS photo_attribution (
 photo_id text PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,
 claim_id bigint,
 source_note text NOT NULL DEFAULT ''
);
"""
PUBLIC_PHOTO_CONDITION="""(ph.review_attached=false OR EXISTS(SELECT 1 FROM reviews r WHERE r.member_id=ph.member_id AND r.place=ph.place AND r.status='approved')) AND
 (a.photo_id IS NULL OR a.claim_id IS NULL OR EXISTS(SELECT 1 FROM owner_claims q JOIN member m ON m.id=q.member_id WHERE q.id=a.claim_id AND q.member_id=ph.member_id AND q.place=ph.place AND q.status='approved' AND m.verified=true))"""
def ensure_budget(c,images,member=None):
    if any(len(x)>MAX_IMAGE_BYTES for x in images):raise PhotoError('too_large')
    c.execute('SELECT pg_advisory_xact_lock(903782)')
    used=c.execute('SELECT COALESCE(sum(octet_length(body)),0) n FROM photos').fetchone()['n']
    if used+sum(map(len,images))>MAX_STORAGE_BYTES:raise PhotoError('storage_limit',503)
    if member is not None:
        count=c.execute('SELECT count(*) n FROM photos WHERE member_id=%s',(member,)).fetchone()['n']
        if count+len(images)>100:raise PhotoError('quota',429)

def store_business(c,place,images,member=None,claim=None,note=''):
    ensure_budget(c,images,member)
    count=c.execute("SELECT count(*) n FROM photos ph JOIN photo_attribution a ON a.photo_id=ph.id WHERE ph.place=%s AND ph.status IN ('pending','approved')",(place,)).fetchone()['n']
    if count+len(images)>40:raise PhotoError('quota',429)
    for body in images:
        pid=secrets.token_urlsafe(18)
        c.execute('INSERT INTO photos(id,member_id,place,body) VALUES(%s,%s,%s,%s)',(pid,member,place,body))
        c.execute('INSERT INTO photo_attribution(photo_id,claim_id,source_note) VALUES(%s,%s,%s)',(pid,claim,note))
