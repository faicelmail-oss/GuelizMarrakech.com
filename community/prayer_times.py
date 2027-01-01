"""Official Marrakech daily prayer timetable. Public Ministry data; JSON parsing only.
The ministry currently specifies GMT. Only a dated, validated row for Marrakech is returned.
"""
import json,re,calendar
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlsplit,urljoin
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from html.parser import HTMLParser
BASE='https://www.habous.gov.ma/'
UA='GuelizMarrakechPrayerTimes/1.0'
TTL=6*3600
RETRY=900
SOURCE='Ministry of Habous and Islamic Affairs (Morocco)'
FIELDS=['Fajr','Chorouq','Dhuhr','Asr','Maghrib','Ishae']
KEYS=['fajr','sunrise','dhuhr','asr','maghrib','isha']
SCHEMA="""CREATE TABLE IF NOT EXISTS prayer_times_cache (id integer PRIMARY KEY CHECK(id=1), payload text NOT NULL, month text NOT NULL, checked text NOT NULL, attempted text NOT NULL);"""
class Invalid(ValueError):pass
class SameOrigin(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=urlsplit(newurl)
  if u.scheme!='https' or u.hostname!='www.habous.gov.ma':raise Invalid('redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,cap):
 u=urlsplit(url)
 if u.scheme!='https' or u.hostname!='www.habous.gov.ma':raise Invalid('origin')
 with build_opener(SameOrigin()).open(Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/javascript,text/plain','Cache-Control':'no-cache'}),timeout=7) as r:
  data=r.read(cap+1)
  if len(data)>cap:raise Invalid('response size')
  return data.decode('utf-8-sig',errors='strict')
class Scripts(HTMLParser):
 def __init__(self):super().__init__();self.urls=[]
 def handle_starttag(self,tag,attrs):
  if tag=='script':
   src=dict(attrs).get('src','')
   if src:self.urls.append(src)
def discover(home,year,month):
 p=Scripts();p.feed(home)
 pattern=r'/data/horaires-'+str(year)+r'-'+f'{month:02d}'+r'\.js'
 matches=[]
 for ref in p.urls:
  full=urljoin(BASE,ref);u=urlsplit(full)
  if u.scheme=='https' and u.hostname=='www.habous.gov.ma' and re.fullmatch(pattern,u.path) and (not u.query or re.fullmatch(r'v=[a-fA-F0-9]+',u.query)):
   matches.append(full)
 if len(set(matches))!=1:raise Invalid('current month not published')
 return matches[0]
def parse(script,year,month):
 # The public resource is an assignment wrapper around JSON; never execute code.
 m=re.fullmatch(r'\s*\(window\.HORAIRES_MOIS=window\.HORAIRES_MOIS\|\|\[\]\)\.push\((\{.*\})\);?\s*',script,re.S)
 if not m:raise Invalid('format')
 data=json.loads(m[1])
 if data.get('annee')!=year or data.get('mois')!=month or data.get('fuseau')!='GMT' or data.get('cols')!=FIELDS:raise Invalid('month or time convention')
 cities=[v for v in data.get('villes',[]) if v.get('c')==104 and v.get('n')=='مراكش']
 if len(cities)!=1:raise Invalid('Marrakech identity')
 rows=cities[0].get('h')
 validate_rows(rows,year,month)
 return {'year':year,'month':month,'timezone':'GMT','rows':rows}
def validate_rows(rows,year,month):
 # The Ministry can publish a contiguous beginning-of-month schedule.
 # Reject gaps, malformed days and oversized arrays, never interpolate.
 if not isinstance(rows,list) or not 1<=len(rows)<=calendar.monthrange(year,month)[1]:raise Invalid('calendar coverage')
 for row in rows:validate_row(row)
def validate_row(row):
 if not isinstance(row,list) or len(row)!=6 or not all(isinstance(t,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',t) for t in row):raise Invalid('time format')
 if any(a>=b for a,b in zip(row,row[1:])):raise Invalid('time order')
def verified_snapshot(dt):
 # Pinned exact Ministry rows already verified for city 104, not an
 # alternative calculation or a runtime dependency on another website.
 try:
  s=json.loads(Path(__file__).with_name('prayer-times-snapshot.json').read_text())
  if (s['city'],s['cityCode'],s['timezone'],s['columns'],s['month'])!=('Marrakech',104,'GMT',FIELDS,dt.strftime('%Y-%m')):return None
  if not re.fullmatch(r'[a-f0-9]{64}',s['sha256']):return None
  u=urlsplit(s['source']);expected=f'/data/horaires-{dt.year}-{dt.month:02d}.js'
  if (u.scheme,u.hostname,u.path,u.query)!=('https','www.habous.gov.ma',expected,'v='+s['sha256'][:10]):return None
  validate_rows(s['times'],dt.year,dt.month)
  if dt.day>len(s['times']):return None
  return s['times'][dt.day-1],s['recordedAt']
 except (OSError,ValueError,KeyError,TypeError):return None
def collect(dt):
 rp=RobotFileParser()
 try:rp.parse(fetch(urljoin(BASE,'robots.txt'),80000).splitlines())
 except HTTPError as e:
  if e.code not in (404,410):raise
  rp.allow_all=True
 if not rp.can_fetch(UA,BASE):raise Invalid('robots restriction')
 home=fetch(BASE,500000);url=discover(home,dt.year,dt.month)
 if not rp.can_fetch(UA,url):raise Invalid('robots restriction')
 return parse(fetch(url,700000),dt.year,dt.month)
def now():return datetime.now(timezone.utc)
def public(payload,dt,checked):
 empty={'status':'unavailable','date':dt.date().isoformat(),'city':'Marrakech','timezone':'GMT','source':SOURCE,'times':None}
 # A live dated row takes priority; use the independently verified
 # snapshot only for a matching date absent from the valid live cache.
 if isinstance(payload,dict) and payload.get('year')==dt.year and payload.get('month')==dt.month and payload.get('timezone')=='GMT':
  try:
   row=payload['rows'][dt.day-1];validate_row(row)
   return {**empty,'status':'published','times':dict(zip(KEYS,row)),'checkedAt':checked}
  except (IndexError,KeyError,TypeError,Invalid):pass
 snapshot=verified_snapshot(dt)
 if snapshot:
  row,recorded=snapshot
  return {**empty,'status':'published','times':dict(zip(KEYS,row)),'checkedAt':recorded}
 return empty
def install(app,db):
 from flask import jsonify
 @app.get('/api/prayer-times/marrakech')
 def prayer_times():
  dt=now();stamp=dt.isoformat();month=dt.strftime('%Y-%m')
  with db() as c:
   row=c.execute('SELECT payload,month,checked,attempted FROM prayer_times_cache WHERE id=1').fetchone()
   def due(r):
    if not r:return True
    last=datetime.fromisoformat(r['attempted'])
    if last.strftime('%Y-%m')!=month:return True
    age=(dt-last).total_seconds()
    return age >= (TTL if r['month']==month and r['checked']==r['attempted'] else RETRY)
   if due(row):
    lock=c.execute('SELECT pg_try_advisory_xact_lock(903817) acquired').fetchone()
    if lock and lock['acquired']:
     row=c.execute('SELECT payload,month,checked,attempted FROM prayer_times_cache WHERE id=1').fetchone()
     if due(row):
      payload=json.loads(row['payload']) if row else {};oldmonth=row['month'] if row else '';checked=row['checked'] if row else ''
      try:payload=collect(dt);checked=now().isoformat();stamp=checked;oldmonth=month
      except Exception as exc:app.logger.warning('Official prayer timetable unavailable: %s',type(exc).__name__)
      c.execute('INSERT INTO prayer_times_cache(id,payload,month,checked,attempted) VALUES(1,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload,month=EXCLUDED.month,checked=EXCLUDED.checked,attempted=EXCLUDED.attempted',(json.dumps(payload,separators=(',',':')),oldmonth,checked,stamp))
      row={'payload':json.dumps(payload),'month':oldmonth,'checked':checked,'attempted':stamp}
  return jsonify(public(json.loads(row['payload']) if row else {},now(),row['checked'] if row else None)),200,{'Cache-Control':'no-store'}
