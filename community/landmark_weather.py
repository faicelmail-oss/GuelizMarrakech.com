"""Latest observed weather at Marrakech Menara (GMMX). No visitor location or forecast is used.
Public NOAA Aviation Weather Center METAR API, fixed station, bounded shared cache.
"""
import json, math, re, time
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
URL='https://aviationweather.gov/api/data/metar?ids=GMMX&format=json'
SOURCE='https://aviationweather.gov/data/metar/?id=GMMX'
REFRESH=300
MAX_AGE=7200
SCHEMA="""CREATE TABLE IF NOT EXISTS landmark_weather_cache (id integer PRIMARY KEY CHECK(id=1), payload text NOT NULL, attempted bigint NOT NULL, checked bigint NOT NULL);"""
class Invalid(ValueError): pass
class FixedOrigin(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=urlsplit(newurl)
  if u.scheme!='https' or u.hostname!='aviationweather.gov':raise Invalid('unexpected redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)

def parse(rows,now):
 if not isinstance(rows,list): raise Invalid('response')
 rows=[r for r in rows if isinstance(r,dict) and r.get('icaoId')=='GMMX' and isinstance(r.get('obsTime'),(int,float)) and math.isfinite(r['obsTime']) and 0<=now-r['obsTime']<=MAX_AGE]
 if not rows: raise Invalid('no recent Marrakech observation')
 r=max(rows,key=lambda a:a['obsTime']);raw=str(r.get('rawOb','')).upper();wx=str(r.get('wxString') or '').upper()
 if not re.search(r'\bGMMX\b',raw):raise Invalid('station mismatch')
 cover={'CLR':0,'SKC':0,'NSC':0,'NCD':0,'FEW':.2,'SCT':.48,'BKN':.78,'OVC':1,'VV':1}
 codes=[str(r.get('cover') or '').upper()]+[str(c.get('cover') or '').upper() for c in r.get('clouds',[]) if isinstance(c,dict)]
 vals=[cover[c] for c in codes if c in cover]
 if not vals:
  if 'CAVOK' in raw:vals=[0]
  else:raise Invalid('sky coverage absent')
 cloud=max(vals)
 # Only present-weather fields; recent-weather, vicinity and forecasts are not rain at the station.
 tokens=wx.split()
 if not tokens:
  tokens=[w for w in raw.split() if re.fullmatch(r'[+-]?(?:TS|SH|FZ|DR|BL|MI|BC|PR)?(?:RA|DZ|SN|SG|PL|GR|GS|BR|FG|HZ|DU|SA|FU|SQ|PO|FC)+',w)]
 tokens=[w for w in tokens if not w.startswith(('VC','RE'))]
 rain=0
 for w in tokens:
  if re.fullmatch(r'[+-]?(?:TS|SH|FZ)?(?:RA|DZ|SN|SG|PL|GR|GS)+',w) and ('RA' in w or 'DZ' in w):
   rain=max(rain,.33 if w.startswith('-') or 'DZ' in w else (1 if w.startswith('+') else .7))
 obscure=any(re.search(r'FG|BR|HZ|DU|SA|FU',w) for w in tokens)
 temp=r.get('temp');wind=r.get('wspd')
 temp=float(temp) if type(temp) in (float,int) and math.isfinite(temp) and -30<=temp<=60 else None
 wind=float(wind) if type(wind) in (float,int) and math.isfinite(wind) and 0<=wind<=160 else None
 return {'station':'GMMX','observedAt':int(r['obsTime']),'cloud':cloud,'rain':rain,'obscured':obscure,'temperatureC':temp,'windKnots':wind,'source':SOURCE,'kind':'airport_observation'}

def fetch(now):
 req=Request(URL,headers={'User-Agent':'GuelizMarrakechWeather/1.0 (+https://guelizmarrakech.com/)','Accept':'application/json'})
 with build_opener(FixedOrigin()).open(req,timeout=9) as f:
  raw=f.read(64001)
  if len(raw)>64000:raise Invalid('response size')
  return parse(json.loads(raw),now)

def result(row,now):
 if row:
  try:
   data=json.loads(row['payload']);age=now-data['observedAt']
   if 0<=age<=MAX_AGE:return dict(data,status='observed',checkedAt=row['checked'],validUntil=data['observedAt']+MAX_AGE)
  except (ValueError,TypeError,KeyError):pass
 return {'status':'unavailable','station':'GMMX','source':SOURCE,'kind':'airport_observation'}

def install(app,db):
 from flask import jsonify
 @app.get('/api/weather/marrakech')
 def landmark_weather():
  now=int(time.time());row=None
  try:
   with db() as c:
    row=c.execute('SELECT payload,attempted,checked FROM landmark_weather_cache WHERE id=1').fetchone()
    if row and now-row['attempted']<REFRESH:return jsonify(result(row,now))
    # Across workers, only one upstream request per five minutes. Do not block concurrent page loads.
    lock=c.execute('SELECT pg_try_advisory_xact_lock(903784) AS acquired').fetchone()
    if not lock['acquired']:return jsonify(result(row,now))
    row=c.execute('SELECT payload,attempted,checked FROM landmark_weather_cache WHERE id=1').fetchone()
    if row and now-row['attempted']<REFRESH:return jsonify(result(row,now))
    prev=row['payload'] if row else '{}';checked=row['checked'] if row else 0
    try:prev=json.dumps(fetch(now));checked=now
    except (OSError,ValueError,TypeError,KeyError,AttributeError):pass
    c.execute('INSERT INTO landmark_weather_cache(id,payload,attempted,checked) VALUES(1,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload,attempted=EXCLUDED.attempted,checked=EXCLUDED.checked',(prev,now,checked))
    return jsonify(result({'payload':prev,'checked':checked},now))
  except Exception:
   return jsonify(result(row,now))
