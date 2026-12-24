"""Private property leads and moderator-reviewed public listings. No transactions."""
import io,json,re,secrets,uuid
from flask import request, render_template_string, abort, redirect, jsonify, send_file
from PIL import Image,ImageOps
from property_copy import LANGS,PATHS,PRIVACY,TERMS,TYPES,DEALS,FORM,PERIODS,EXTRA
SCHEMA="""CREATE TABLE IF NOT EXISTS estate_requests(
 id text PRIMARY KEY, kind text NOT NULL CHECK(kind IN('offer','search')),
 lang text NOT NULL CHECK(lang IN('fr','en','ar','es')), payload jsonb NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN('pending','published','matched','closed','rejected')),
 created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now());
 CREATE INDEX IF NOT EXISTS estate_status ON estate_requests(kind,status,created);
 CREATE TABLE IF NOT EXISTS estate_photos(
 id text PRIMARY KEY, request_id text NOT NULL REFERENCES estate_requests(id) ON DELETE CASCADE,
 body bytea NOT NULL);"""
HOSTS={'https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com','https://www.guelizmarrakech.com'}
ID=re.compile(r'^[a-f0-9]{32}$')
CSS="""*{box-sizing:border-box}body{color:#172321;background:#fff;font:16px/1.5 system-ui,sans-serif;max-width:850px;margin:32px auto;padding:0 20px}a{color:#14574f}h1{font-size:clamp(30px,5vw,47px);line-height:1.08;letter-spacing:-.03em}h2{font-size:22px;border-bottom:1px solid #ccc;padding-bottom:8px;margin:25px 0 16px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px 20px}label{display:block;font-weight:650}input:not([type=checkbox]),select,textarea{width:100%;margin-top:5px;border:1px solid #aeb9b5;border-radius:4px;padding:12px;font:inherit;background:white}textarea{min-height:110px}.wide{grid-column:1/-1}.check{display:flex;align-items:flex-start;gap:10px;font-weight:500;line-height:1.5;margin:12px 0}.check input{margin-top:5px}button{background:#14574f;color:#fff;border:0;border-radius:3px;padding:13px 22px;font:650 16px system-ui;cursor:pointer}p.note{color:#535d58}.error{color:#a41425}.status{border-inline-start:4px solid #14574f;padding:12px 18px;background:#edf5f2}article{border-top:1px solid #ccc;padding:18px 0}article p{white-space:pre-wrap;overflow-wrap:anywhere}img{width:120px;height:85px;object-fit:cover}small{display:block;color:#54615c}@media(max-width:620px){.grid{grid-template-columns:1fr}body{margin:20px auto}}"""
FORM_HTML="""<!doctype html><html lang="{{lang}}" {% if lang=='ar' %}dir="rtl"{% endif %}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{{t[0 if kind=='offer' else 1]}} | Guéliz Marrakech</title><style>{{css}}</style></head><body><main><a href="{{back}}">Guéliz Marrakech</a><h1>{{t[0 if kind=='offer' else 1]}}</h1>{% if ok %}<p role="status" class="status">{{t[23]}}</p>{% else %}{% if error %}<p role="alert" class="error">{{t[24]}}</p>{% endif %}<form method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="ref" value="{{ref}}"><h2>{{t[2]}}</h2><div class="grid"><label>{{t[3]}}<input name="name" maxlength="100" required autocomplete="name"></label><label>{{t[4]}}<input name="email" type="email" maxlength="254" required autocomplete="email"></label><label>{{t[5]}}<input name="phone" type="tel" maxlength="40" autocomplete="tel"></label>{% if kind=='offer' %}<label>{{t[6]}}<select name="role"><option value="owner">{{t[7]}}</option><option value="authorized">{{t[8]}}</option></select></label>{% endif %}</div><h2>{{t[9]}}</h2>{% if ref %}<p>{{t[31]}}: {{ref[:10]}}</p>{% endif %}<div class="grid"><label>{{t[10]}}<select name="deal">{% for k,v in deals.items() %}<option value="{{k}}" {% if k==deal %}selected{% endif %}>{{v[j]}}</option>{% endfor %}</select></label><label>{{extra[0]}}<select name="period">{% for k,v in periods.items() %}<option value="{{k}}" {% if k==period %}selected{% endif %}>{{v[j]}}</option>{% endfor %}</select></label><label>{{t[11]}}<select name="type">{% for k,v in types.items() %}<option value="{{k}}" {% if k==typ %}selected{% endif %}>{{v[j]}}</option>{% endfor %}</select></label><label>{{t[12]}}<input name="area" maxlength="100" value="{{area}}" required></label><label>{{t[14]}}<input name="surface" type="number" min="1" max="10000000" step="1" value="{{surface}}"></label><label>{{extra[1]}}<input name="bedrooms" type="number" min="0" max="200" step="1"></label><label>{{extra[2]}}<input name="bathrooms" type="number" min="0" max="200" step="1"></label>{% if kind=='offer' %}<label class="wide">{{t[13]}}<input name="address" maxlength="220"></label>{% endif %}<label>{{t[15 if kind=='offer' else 16]}}<input name="price" type="number" min="1" max="10000000000" step="1" value="{{budget}}"></label>{% if kind=='offer' %}<label class="check"><input type="checkbox" name="hide_price" value="yes">{{t[17]}}</label>{% endif %}<label class="wide">{{t[32]}}<input name="availability" maxlength="180"></label><label class="wide">{{t[18]}}<textarea name="description" minlength="15" maxlength="2000" required></textarea></label>{% if kind=='offer' %}<label class="wide">{{t[19]}}<input type="file" name="photos" multiple accept="image/jpeg,image/png,image/webp"><small>JPG / PNG / WebP · 3 × 2 MB</small></label>{% endif %}</div><p class="note">{{t[26]}}</p>{% if kind=='offer' %}<label class="check"><input type="checkbox" name="publish_consent" value="yes" required>{{t[20]}}</label>{% endif %}<label class="check"><input type="checkbox" name="contact_consent" value="yes" required>{{t[21]}}</label><p><a href="{{privacy}}">{{t[28]}}</a> · <a href="{{terms}}">{{t[29]}}</a></p><p class="note">{{t[27]}}</p><button>{{t[22]}}</button></form>{% endif %}<p><a href="{{back}}">{{t[25]}}</a></p></main></body></html>"""
# Explicit review workflow. A moderated publication has only typed factual fields, free-text description stays private.
ADMIN="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Property requests</title><style>{{css}}</style><a href="/moderation">Return to moderation</a><h1>Property requests</h1><p>Owner submissions and buyer/tenant inquiries. No contact details are published.</p>{% for r in rows %}<article><strong>{{r.kind}} · {{r.status}} · {{r.created}} · {{r.id}}</strong><p>{{r.payload.name}} | {{r.payload.email}} | {{r.payload.phone}}</p><p>{{r.payload.deal}} · {{r.payload.type}} · {{r.payload.area}} · {{r.payload.address}} · {{r.payload.surface}} m² · {{r.payload.price}} MAD · {{r.payload.availability}}</p><p>{{r.payload.description}}</p><p>Role: {{r.payload.role}} / Price private: {{r.payload.hide_price}} / Listing: {{r.payload.ref}}</p>{% for photo in photos.get(r.id,[]) %}<a href="/moderation/property/photo/{{photo}}"><img src="/moderation/property/photo/{{photo}}" alt="Submitted property photo"></a>{% endfor %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="id" value="{{r.id}}">{% if r.kind=='offer' %}<label>Public neighborhood (no personal data or exact private address)<input name="public_area" maxlength="100" value="{{r.payload.public_area or ''}}"></label>{% for code in ("fr","en","ar","es") %}<label>Reviewed public description ({{code}}; optional)<textarea name="desc_{{code}}" maxlength="1200">{{r.payload.public_desc.get(code,"") if r.payload.public_desc else ""}}</textarea></label>{% endfor %}<label class="check"><input type="checkbox" name="reviewed" value="yes">I have independently confirmed the owner’s authority, facts, availability, publication permission and image rights. No unnecessary personal information in public fields or photos.</label><button name="status" value="published">Publish reviewed listing</button> {% endif %}{% if r.status!="published" %}<button name="status" value="matched">Mark contacted</button>{% endif %} <button name="status" value="closed">Close / remove listing</button> <button name="status" value="rejected">Reject</button></form></article>{% else %}<p>No property requests yet.</p>{% endfor %}</html>"""
def valid_id(s):return bool(ID.fullmatch(s or ''))
def numeric(s,maximum):
 if not s:return None
 if not s.isascii() or not s.isdecimal() or len(s)>12 or not 1<=int(s)<=maximum:raise ValueError()
 return int(s)
def parse_form(kind,f,files):
 d={k:f.get(k,'').strip() for k in ('name','email','phone','role','deal','type','area','address','description','availability','ref')}
 limits={'name':100,'email':254,'phone':40,'area':100,'address':220,'description':2000,'availability':180}
 if any(len(d[k])>n for k,n in limits.items()) or not 1<=len(d['name'])<=100 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',d['email']) or not 2<=len(d['area']) or not 15<=len(d['description']) or d['deal'] not in DEALS or d['type'] not in TYPES or f.get('contact_consent')!='yes':raise ValueError()
 if d['phone'] and not re.fullmatch(r'[+0-9() .-]{6,40}',d['phone']):raise ValueError()
 d['period']=f.get('period','month') if d['deal']=='rent' else None
 if d['period'] is not None and d['period'] not in PERIODS:raise ValueError()
 d['bedrooms']=numeric(f.get('bedrooms',''),200) if f.get('bedrooms','')!='0' else 0;d['bathrooms']=numeric(f.get('bathrooms',''),200) if f.get('bathrooms','')!='0' else 0
 d['surface']=numeric(f.get('surface',''),10000000);d['price']=numeric(f.get('price',''),10000000000);d['hide_price']=f.get('hide_price')=='yes'
 d['contact_consent']=True
 if kind=='offer':
  if d['role'] not in ('owner','authorized') or f.get('publish_consent')!='yes':raise ValueError()
  d['publish_consent']=True;d['ref']=''
 else:
  d['address']='';d['role']='';d['hide_price']=True
  if d['ref'] and not valid_id(d['ref']):raise ValueError()
  if files:raise ValueError()
 photos=[]
 if len(files)>3:raise ValueError()
 for file in files:
  raw=file.read(2*1024*1024+1)
  if len(raw)>2*1024*1024 or not raw:raise ValueError()
  try:
   with Image.open(io.BytesIO(raw)) as im:
    if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>24_000_000:raise ValueError()
    im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1500,1500));out=io.BytesIO();im.save(out,'WEBP',quality=82);photos.append(out.getvalue())
  except Exception:raise ValueError()
 return d,photos
def install(app,db,csrf,rate,is_moderator):
 def secure_headers():return {'Cache-Control':'no-store, private','X-Robots-Tag':'noindex,nofollow','Referrer-Policy':'no-referrer'}
 def guard():
  if request.headers.get('Origin') not in {'https://gueliz-community.onrender.com',request.host_url.rstrip('/')} or not secrets.compare_digest(request.form.get('csrf',''),csrf()):abort(403)
 def cleanup(c):
  c.execute("UPDATE estate_requests SET status='closed',updated=now() WHERE kind='offer' AND status='published' AND updated < now()-interval '60 days'")
  c.execute("DELETE FROM estate_requests WHERE status IN ('closed','rejected','pending','matched') AND updated < now()-interval '180 days'")
 @app.route('/real-estate/<kind>',methods=['GET','POST'])
 def intake(kind):
  if kind not in ('offer','search'):abort(404)
  lang=request.args.get('lang','fr');lang=lang if lang in LANGS else 'fr';j=LANGS.index(lang);t=FORM[j]
  host=request.args.get('site','');host=host if host in HOSTS else 'https://gueliz-marrakech.onrender.com'
  typ=request.args.get('type','apartment');typ=typ if typ in TYPES else 'apartment'
  deal=request.args.get('deal','sale');deal=deal if deal in DEALS else 'sale';ref=request.args.get('ref','')
  ref=ref if kind=='search' and valid_id(ref) else ''
  area='';period=request.args.get('period','month');period=period if period in PERIODS else 'month'
  try:budget=numeric(request.args.get('budget',''),10000000000) or '';surface=numeric(request.args.get('surface',''),10000000) or ''
  except ValueError:budget=surface=''
  if ref:
   with db() as c:
    row=c.execute("SELECT payload FROM estate_requests WHERE id=%s AND kind='offer' AND status='published' AND updated >= now()-interval '60 days'",(ref,)).fetchone()
   if not row:abort(404)
   typ=row['payload']['type'];deal=row['payload']['deal'];area=row['payload']['public_area'];period=row['payload'].get('period') or 'month'
  def page(ok=False,error=False,status=200):return render_template_string(FORM_HTML,lang=lang,j=j,t=t,kind=kind,css=CSS,csrf=csrf(),ok=ok,error=error,types=TYPES,deals=DEALS,extra=EXTRA[j],periods=PERIODS,typ=typ,deal=deal,area=area,period=period,budget=budget,surface=surface,ref=ref,back=host+PATHS[j],privacy=host+PRIVACY[j],terms=host+TERMS[j]),status,secure_headers()
  if request.method=='GET':return page()
  guard()
  if not rate('realestate:'+request.remote_addr,5):return page(error=True,status=429)
  try:d,photos=parse_form(kind,request.form,[f for f in request.files.getlist('photos') if f.filename])
  except ValueError:return page(error=True,status=400)
  with db() as c:
   if d['ref']:
    row=c.execute("SELECT payload FROM estate_requests WHERE id=%s AND kind='offer' AND status='published' AND updated >= now()-interval '60 days'",(d['ref'],)).fetchone()
    if not row:return page(error=True,status=400)
    d['type']=row['payload']['type'];d['deal']=row['payload']['deal'];d['period']=row['payload'].get('period')
   cleanup(c);i=uuid.uuid4().hex;c.execute("INSERT INTO estate_requests(id,kind,lang,payload) VALUES(%s,%s,%s,%s::jsonb)",(i,kind,lang,json.dumps(d,ensure_ascii=False)))
   for photo in photos:c.execute("INSERT INTO estate_photos(id,request_id,body) VALUES(%s,%s,%s)",(uuid.uuid4().hex,i,photo))
  return page(ok=True)
 @app.get('/real-estate/listings')
 def listings():
  with db() as c:
   rows=c.execute("SELECT id,payload FROM estate_requests WHERE kind='offer' AND status='published' AND updated >= now()-interval '60 days' ORDER BY updated DESC LIMIT 200").fetchall()
   photos=c.execute("SELECT p.id,p.request_id FROM estate_photos p JOIN estate_requests r ON r.id=p.request_id WHERE r.kind='offer' AND r.status='published' AND r.updated >= now()-interval '60 days' ORDER BY p.id").fetchall()
  by={}
  for p in photos:by.setdefault(p['request_id'],[]).append(p['id'])
  items=[]
  for row in rows:
   d=row['payload'];items.append({'id':row['id'],'type':d['type'],'deal':d['deal'],'area':d['public_area'],'surface':d['surface'],'period':d.get('period'),'bedrooms':d.get('bedrooms'),'bathrooms':d.get('bathrooms'),'description':d.get('public_desc',{}),'price':None if d['hide_price'] else d['price'],'photo':by.get(row['id'],[None])[0]})
  r=jsonify(items=items);r.headers['Cache-Control']='no-store';r.headers['X-Robots-Tag']='noindex'
  if request.headers.get('Origin') in HOSTS:r.headers['Access-Control-Allow-Origin']=request.headers['Origin'];r.headers['Vary']='Origin'
  return r
 @app.get('/real-estate/photo/<pid>')
 def public_photo(pid):
  if not valid_id(pid):abort(404)
  with db() as c:r=c.execute("SELECT p.body FROM estate_photos p JOIN estate_requests e ON e.id=p.request_id WHERE p.id=%s AND e.status='published' AND e.kind='offer' AND e.updated >= now()-interval '60 days'",(pid,)).fetchone()
  if not r:abort(404)
  a=send_file(io.BytesIO(r['body']),mimetype='image/webp');a.headers['Cache-Control']='no-store';return a
 @app.route('/moderation/property',methods=['GET','POST'])
 def admin():
  if not is_moderator():return redirect('/moderation',303)
  if request.method=='POST':
   guard();i=request.form.get('id','');status=request.form.get('status','')
   if not valid_id(i) or status not in ('published','matched','closed','rejected'):abort(400)
   with db() as c:
    row=c.execute("SELECT kind,payload FROM estate_requests WHERE id=%s FOR UPDATE",(i,)).fetchone()
    if not row:abort(404)
    d=row['payload']
    if status=='published':
     area=request.form.get('public_area','').strip()
     if row['kind']!='offer' or not d.get('publish_consent') or request.form.get('reviewed')!='yes' or not 2<=len(area)<=100 or '@' in area or re.search(r'\d{6,}',area):abort(400)
     d['public_area']=area
     d['public_desc']={l:request.form.get('desc_'+l,'').strip() for l in LANGS}
     if any(len(x)>1200 or '@' in x for x in d['public_desc'].values()):abort(400)
    c.execute("UPDATE estate_requests SET status=%s,payload=%s::jsonb,updated=now() WHERE id=%s",(status,json.dumps(d,ensure_ascii=False),i))
   return redirect('/moderation/property',303)
  with db() as c:
   cleanup(c);rows=c.execute("SELECT * FROM estate_requests ORDER BY (status IN ('closed','rejected')),created DESC LIMIT 200").fetchall();images=c.execute("SELECT id,request_id FROM estate_photos").fetchall()
  by={}
  for p in images:by.setdefault(p['request_id'],[]).append(p['id'])
  return render_template_string(ADMIN,css=CSS,csrf=csrf(),rows=rows,photos=by),200,secure_headers()
 @app.get('/moderation/property/photo/<pid>')
 def admin_photo(pid):
  if not is_moderator():abort(403)
  if not valid_id(pid):abort(404)
  with db() as c:r=c.execute("SELECT body FROM estate_photos WHERE id=%s",(pid,)).fetchone()
  if not r:abort(404)
  a=send_file(io.BytesIO(r['body']),mimetype='image/webp');a.headers.update(secure_headers());return a
