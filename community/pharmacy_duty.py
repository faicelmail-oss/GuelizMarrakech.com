"""Public Grand Guéliz duty roster. Fixed official source, bounded refresh and dated evidence.
Never treat a published rota as live confirmation of a pharmacy's actual door status.
"""
import json,re,html,unicodedata
from datetime import datetime,date,timedelta,timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit,urljoin,parse_qs
from urllib.robotparser import RobotFileParser
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
BASE='https://www.syndicat-pharmaciens-marrakech.com'
PATH={'day':'/pharmacies-de-garde-marrakech','night':'/pharmacies-de-garde-marrakech-nuit'}
UA='GuelizMarrakechDutyRoster/1.0'
TTL=600
MAX_STALE=1800
SCHEMA="""CREATE TABLE IF NOT EXISTS pharmacy_duty_cache (id integer PRIMARY KEY CHECK(id=1), payload text NOT NULL, checked text NOT NULL, attempted text NOT NULL);"""
class Invalid(ValueError):pass
def now():return datetime.now(timezone.utc)
def loc(dt):return dt.astimezone(timezone.utc if dt>=datetime(2026,9,20,1,tzinfo=timezone.utc) else ZoneInfo('Africa/Casablanca'))
def clean(s):return ' '.join(html.unescape(s).split())
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',clean(s)).upper() if not unicodedata.combining(c))
class SameOrigin(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if urlsplit(newurl).scheme!='https' or urlsplit(newurl).hostname!=urlsplit(BASE).hostname:raise Invalid('redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(path,cap=300000):
 if not path.startswith('/') or path.startswith('//'):raise Invalid('path')
 with build_opener(SameOrigin()).open(Request(BASE+path,headers={'User-Agent':UA,'Accept':'text/html,text/plain','Cache-Control':'no-cache'}),timeout=7) as r:
  data=r.read(cap+1)
  if len(data)>cap:raise Invalid('response size')
  return data.decode(r.headers.get_content_charset() or 'utf-8',errors='strict')
def robots():
 p=RobotFileParser()
 try:p.parse(fetch('/robots.txt',80000).splitlines())
 except HTTPError as e:
  if e.code not in (404,410):raise
  p.allow_all=True
 return p
def permitted_fetch(path,p):
 if not p.can_fetch(UA,BASE+path):raise Invalid('robots restriction')
 return fetch(path)
class Text(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.out=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('style','script','svg','noscript'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('style','script','svg','noscript'):self.skip=max(0,self.skip-1)
 def handle_data(self,d):
  if not self.skip and clean(d):self.out.append(clean(d))
def visible(s):
 p=Text();p.feed(s);return ' '.join(p.out)
def pieces(s,tag,cls):
 return re.findall(r'<'+tag+r'\b[^>]*class=["\'][^"\']*\b'+re.escape(cls)+r'\b[^"\']*["\'][^>]*>(.*?)</'+tag+r'>',s,re.I|re.S)
def texts(s,tag,cls):return [visible(x) for x in pieces(s,tag,cls)]
def parse_dates(s):
 pairs=re.findall(r'\bDu (\d{2}/\d{2}/\d{4}) au (\d{2}/\d{2}/\d{4})\b',s,re.I)
 return [(datetime.strptime(a,'%d/%m/%Y').date(),datetime.strptime(b,'%d/%m/%Y').date()) for a,b in pairs]
def shift_hours(text):
 x=re.search(r'\bDE\s+(\d{1,2})H(?:\s*([0-5]\d))?\s+A\s+(\d{1,2})H(?:\s*([0-5]\d))?\b',norm(text))
 if not x:raise Invalid('unrecognized shift')
 a,b=int(x[1])*60+int(x[2] or 0),int(x[3])*60+int(x[4] or 0)
 if a>=1440 or b>=1440 or a==b:raise Invalid('bad shift')
 return a,b
def parse_parent(s,kind):
 matches=[]
 for card in pieces(s,'article','garde-card'):
  title=texts(card,'h2','garde-card__title')
  if not title or norm(title[0])!='GRAND GUELIZ':continue
  t=visible(card);dates=parse_dates(t);count=re.search(r'\b(\d+) pharmacies?\b',t)
  if len(dates)!=1 or not count:raise Invalid('missing district period')
  a,b=dates[0];shift=shift_hours(t)
  if a>b or (b-a).days>31 or not 0<=int(count[1])<=20:raise Invalid('bad period/count')
  if (kind=='night')!=(shift[1]<shift[0]):raise Invalid('unexpected type')
  matches.append({'kind':kind,'start':a.isoformat(),'end':b.isoformat(),'open':shift[0],'close':shift[1],'count':int(count[1])})
 if len(matches)!=1:raise Invalid('district not found or duplicated')
 return matches[0]
def phone(x):
 d=re.sub(r'[^0-9+]','',x)
 if re.fullmatch(r'0[5-7][0-9]{8}',d):return '+212'+d[1:]
 if re.fullmatch(r'\+212[5-7][0-9]{8}',d):return d
 return None
def parse_district(s,meta):
 rows=[]
 for card in pieces(s,'article','pharmacy-card'):
  title=texts(card,'h2','pharmacy-card__title');data=texts(card,'p','pharmacy-card__text')
  if len(title)!=1 or len(data)!=2 or shift_hours(data[1])!=(meta['open'],meta['close']):raise Invalid('row mismatch')
  if 'GRAND GUELIZ' not in norm(data[0]):raise Invalid('unexpected district')
  address=re.sub(r',?\s*Marrakech\s+GRAND GUELIZ\s*$','',data[0],flags=re.I).strip()
  hrefs=[html.unescape(x) for x in re.findall(r'href=["\']([^"\']+)["\']',card,re.I)]
  detail=[h for h in hrefs if re.fullmatch(r'/pharmacies-de-garde-marrakech(?:-nuit)?/pharmacie/[a-z0-9-]+',h)]
  tel=[phone(h[4:]) for h in hrefs if h.startswith('tel:')]
  coords=None
  for h in hrefs:
   u=urlsplit(h)
   if u.scheme=='https' and u.hostname=='www.google.com' and u.path=='/maps/dir/':
    dest=parse_qs(u.query).get('destination',[])
    if dest and re.fullmatch(r'-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?',dest[0]):
     lat,lng=map(float,dest[0].split(','))
     if 31.4<=lat<=31.9 and -8.3<=lng<=-7.7:coords=[lat,lng]
  if len(detail)!=1 or not address or len(title[0])>120 or len(address)>300:raise Invalid('bad row')
  rows.append({'name':title[0],'address':address,'phone':next((x for x in tel if x),None),'coordinates':coords,'detail':detail[0]})
 if len(rows)!=meta['count'] or len(set(r['detail'] for r in rows))!=len(rows):raise Invalid('district count mismatch')
 return rows
def verify_detail(s,meta,row):
 # Date must be on the actual named pharmacy's matching shift, not just anywhere on the page.
 t=visible(s)
 if norm(row['name']) not in norm(t):raise Invalid('pharmacy identity mismatch')
 hit=False
 for block in pieces(s,'div','pharmacie-card__row'):
  labels=texts(block,'span','pharmacie-card__label');values=texts(block,'span','pharmacie-card__value')
  if len(labels)!=1 or len(values)!=1:continue
  if ('GARDE DE JOUR' if meta['kind']=='day' else 'GARDE DE NUIT') in norm(labels[0]):
   for a,b in parse_dates(values[0]):
    if (a.isoformat(),b.isoformat())==(meta['start'],meta['end']):hit=True
 if not hit:raise Invalid('pharmacy period differs')
def collect(previous=None):
 rp=robots();paths={k:PATH[k] for k in PATH};paths.update({k+'_district':v+'/grand-gueliz' for k,v in PATH.items()})
 with ThreadPoolExecutor(max_workers=4) as pool:
  result=dict(zip(paths,pool.map(lambda x:permitted_fetch(x,rp),paths.values())))
 out=[]
 for k in ('day','night'):
  m=parse_parent(result[k],k);rows=parse_district(result[k+'_district'],m)
  old=next((x for x in (previous or []) if x['kind']==k),None)
  # Reconfirm individual dates for a changed roster/period; otherwise the fresh count and exact matching rows suffice.
  if not old or any(old.get(key)!=m[key] for key in ('start','end','open','close','count')) or old.get('rows')!=rows:
   with ThreadPoolExecutor(max_workers=3) as pool:
    details=list(pool.map(lambda r:permitted_fetch(r['detail'],rp),rows))
   for r,s in zip(rows,details):verify_detail(s,m,r)
  out.append({**m,'rows':rows})
 return out
def shift_date(meta,dt):
 c=loc(dt);minute=c.hour*60+c.minute;a,b=meta['open'],meta['close']
 if b>a:return c.date() if a<=minute<b else None
 if minute>=a:return c.date()
 if minute<b:return c.date()-timedelta(days=1)
 return None
def valid_period(meta,date0):
 return bool(date0 and meta['start']<=date0.isoformat()<=meta['end'])
def public_data(payload,checked,attempted,dt):
 age=(dt-datetime.fromisoformat(checked)).total_seconds() if checked else 1e9
 c=loc(dt); shifts=[]
 if not payload or age>MAX_STALE or age<0:return {'status':'unavailable','checkedAt':checked or None,'shifts':[],'active':[]}
 for m in payload:
  active=valid_period(m,shift_date(m,dt));upcoming=valid_period(m,c.date())
  if not (active or upcoming):continue
  rows=[{k:v for k,v in r.items() if k!='detail'} for r in m['rows']]
  shifts.append({**{k:m[k] for k in ('kind','start','end','open','close')},'active':active,'rows':rows})
 return {'status':'fresh' if age<=TTL and checked==attempted else 'last_checked','checkedAt':checked,'shifts':shifts,'active':[x['kind'] for x in shifts if x['active']], 'source':'Syndicat des Pharmaciens de Marrakech','sector':'Grand Guéliz'}
def install(app,db):
 from flask import jsonify
 @app.get('/api/pharmacies/duty')
 def pharmacy_duty():
  t=now();stamp=t.isoformat()
  with db() as c:
   row=c.execute('SELECT payload,checked,attempted FROM pharmacy_duty_cache WHERE id=1').fetchone()
   # Cross-worker lock prevents stampeding the public source. No user-controlled URL or secret.
   last_attempt=datetime.fromisoformat(row['attempted']) if row and row['attempted'] else None
   if not last_attempt or (t-last_attempt).total_seconds()>=TTL:
    locked=c.execute('SELECT pg_try_advisory_xact_lock(903790) acquired').fetchone()
    if locked and locked['acquired']:
     row=c.execute('SELECT payload,checked,attempted FROM pharmacy_duty_cache WHERE id=1').fetchone()
     last_attempt=datetime.fromisoformat(row['attempted']) if row and row['attempted'] else None
     if not last_attempt or (t-last_attempt).total_seconds()>=TTL:
      payload=json.loads(row['payload']) if row else [];checked=row['checked'] if row else ''
      try:payload=collect(payload);checked=now().isoformat();stamp=checked
      except Exception as e:app.logger.warning('Duty roster refresh unavailable: %s',type(e).__name__)
      c.execute('INSERT INTO pharmacy_duty_cache(id,payload,checked,attempted) VALUES(1,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload,checked=EXCLUDED.checked,attempted=EXCLUDED.attempted',(json.dumps(payload,ensure_ascii=False),checked,stamp))
      row={'payload':json.dumps(payload),'checked':checked,'attempted':stamp}
  if not row:return jsonify({'status':'unavailable','checkedAt':None,'shifts':[],'active':[]}),200,{'Cache-Control':'no-store'}
  return jsonify(public_data(json.loads(row['payload']),row['checked'],row['attempted'],now())),200,{'Cache-Control':'no-store'}
