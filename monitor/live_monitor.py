"""Private, bounded change-detection queue for reviewed public establishment sources.

Run from repository checkout on the authorized scheduled worker, never from a browser
or public server request. No source text is automatically treated as an instruction or
published. State and source snapshots are stored outside public/ and outside Git.
"""
import argparse,concurrent.futures,datetime,hashlib,html,re,json,os,time,unicodedata
from pathlib import Path
from urllib.parse import urlsplit,urljoin,urlunsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from urllib.robotparser import RobotFileParser
from html.parser import HTMLParser
import fcntl
UTC=datetime.timezone.utc
UA='GuelizMarrakechMonitor/1.0'
SKIP={'facebook.com','instagram.com','youtube.com','tiktok.com','maps.google.com','google.com','goo.gl','wa.me','linktr.ee','linkedin.com','tripadvisor.com','booking.com'}
def now():return datetime.datetime.now(UTC)
def iso(t):return t.isoformat()
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def domain(host):return host.lower().removeprefix('www.')
def is_skipped(host):return any(host==d or host.endswith('.'+d) for d in SKIP)
def safe(url):
 try:
  u=urlsplit(str(url));h=(u.hostname or '').lower()
  if u.scheme!='https' or not h or u.username or u.password or u.port not in (443,None) or not re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}',h) or h.endswith(('.local','.internal','.localhost','.test','.invalid')) or is_skipped(h):return None
  return urlunsplit((u.scheme,u.netloc,u.path or '/',u.query,''))
 except ValueError:return None
def registry(root):
 catalog=root/'catalog'; places=json.loads((catalog/'establishments.json').read_text());offers=json.loads((catalog/'profile-offerings.json').read_text())['profiles'];overrides=json.loads((root/'monitor'/'sources.json').read_text())
 result={};manual=[]
 def add(place,url,kind,interval):
  u=safe(url)
  if not u:return
  key=hashlib.sha256(u.encode()).hexdigest()[:20]
  row=result.setdefault(key,{'url':u,'places':[],'kinds':[],'hours':interval,'source_id':key})
  if place not in row['places']:row['places'].append(place)
  if kind not in row['kinds']:row['kinds'].append(kind)
  row['hours']=min(row['hours'],interval)
 for p in places:
  key=slug(p['name']);website=safe(p.get('website'))
  if website:
   add(key,website,'official_site',168)
   ref=safe(p.get('reference'))
   if ref and domain(urlsplit(ref).hostname)==domain(urlsplit(website).hostname):add(key,ref,'reviewed_reference',72)
  else:manual.append({'place':key,'reason':'No eligible verified public website; manual source review'})
  if key in offers:add(key,offers[key]['url'],'menu_or_catalogue',24)
 for x in overrides:
  interval=min(x['hours'],6) if x['kind'] in PROGRAMME_KINDS else x['hours']
  add(x['place'],x['url'],x['kind'],interval)
 return {'places':len(places),'sources':list(result.values()),'manual_only':manual}
class Text(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.hidden=0
 def handle_starttag(self,tag,attrs):
  if tag in {'script','style','noscript','svg','nav','footer'}:self.hidden+=1
 def handle_endtag(self,tag):
  if tag in {'script','style','noscript','svg','nav','footer'}:self.hidden=max(0,self.hidden-1)
 def handle_data(self,data):
  if not self.hidden:
   d=' '.join(data.split())
   if d:self.parts.append(d)
def visible(body):
 p=Text();p.feed(body);return '\n'.join(p.parts)
class SameSite(HTTPRedirectHandler):
 def __init__(self,host):self.host=domain(host)
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=safe(newurl)
  if not u or domain(urlsplit(u).hostname)!=self.host:raise HTTPError(newurl,403,'Unapproved redirect',headers,fp)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,headers=None,cap=1_000_000):
 host=urlsplit(url).hostname;opener=build_opener(SameSite(host))
 req=Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/json,text/plain,application/xml;q=0.8',**(headers or {})})
 with opener.open(req,timeout=12) as res:
  content=res.read(cap+1)
  if len(content)>cap:raise ValueError('Response too large')
  return content.decode(res.headers.get_content_charset() or 'utf-8',errors='replace'),res.headers
def permitted(url):
 u=urlsplit(url);robots=u.scheme+'://'+u.netloc+'/robots.txt'
 try:
  text,_=fetch(robots,cap=100_000);p=RobotFileParser();p.parse(text.splitlines());return p.can_fetch(UA,url),'robots.txt checked'
 except HTTPError as e:
  if e.code in (404,410):return True,'no robots file'
  return False,'robots unavailable or access denied: '+str(e.code)
 except Exception:return False,'robots unavailable'
def check(row,prior):
 t=now();url=row['url'];old=prior or {}
 allowed,reason=permitted(url)
 meta={'source_id':row['source_id'],'url':url,'places':row['places'],'kinds':row['kinds'],'checked':iso(t)}
 if not allowed:return {**old,**meta,'status':'manual_review','reason':reason,'next_check':iso(t+datetime.timedelta(hours=24))},None
 headers={}
 if 'cinema_programme' not in row['kinds']:
  if old.get('etag'):headers['If-None-Match']=old['etag']
  if old.get('last_modified'):headers['If-Modified-Since']=old['last_modified']
 next_time=iso(t+datetime.timedelta(hours=row['hours']))
 try:
  body,h=fetch(url,headers);text=visible(body)
  if len(text)<40:raise ValueError('Insufficient readable content')
  digest=hashlib.sha256(text.encode()).hexdigest();status='baseline' if not old.get('hash') else 'changed' if digest!=old['hash'] else 'unchanged'
  result={**old,**meta,'status':status,'hash':digest,'etag':h.get('ETag',''),'last_modified':h.get('Last-Modified',''),'last_success':iso(t),'next_check':next_time}
  # Preserve an unread change even if the next check is unchanged. No promotion without review.
  if status=='changed':result['pending_review']=True;result['changed_at']=iso(t)
  if 'cinema_programme' in row['kinds']:
   from cinema_extract import extract
   try:result['programme_candidate']=extract(body.encode('utf-8'),t.astimezone(__import__('zoneinfo').ZoneInfo('Africa/Casablanca')))
   except Exception as e:result['programme_candidate']=None;result['status']='manual_review';result['reason']='Programme parser rejected source: '+type(e).__name__
  return result, text if status in ('baseline','changed') else None
 except HTTPError as e:
  if e.code==304:return {**old,**meta,'status':'unchanged','last_success':iso(t),'next_check':next_time},None
  return {**old,**meta,'status':'manual_review' if e.code in (401,403,429) else 'retry','reason':'HTTP '+str(e.code),'next_check':iso(t+datetime.timedelta(hours=24 if e.code in (401,403,429) else 6))},None
 except Exception as e:return {**old,**meta,'status':'retry','reason':type(e).__name__,'next_check':iso(t+datetime.timedelta(hours=6))},None
# Event-discovery pages are more time-sensitive than general establishment facts.
PROGRAMME_KINDS={'calendar','programme','cinema_programme','cinema_upcoming','cinema_programme_candidate','nightclub_calendar','nightclub_programme_candidate','restaurant_programme','events','exhibitions','museum_updates'}
def pick_due(due,state,limit):
 def key(s):return (s['hours'],state.get(s['source_id'],{}).get('checked',''),s['url'])
 programmes=sorted((s for s in due if PROGRAMME_KINDS.intersection(s['kinds'])),key=key)
 other=sorted((s for s in due if not PROGRAMME_KINDS.intersection(s['kinds'])),key=key)
 picked=[];hosts=set()
 def fill(rows,target):
  for row in rows:
   if len(picked)>=target:break
   host=domain(urlsplit(row['url']).hostname)
   if host in hosts:continue
   hosts.add(host);picked.append(row)
 # Reserve a portion of each cycle for ordinary source freshness, even when a
 # large programme backlog is due. Fill unused slots with other due sources.
 fill(programmes,max(1,(limit*7)//10))
 fill(other,limit)
 fill(programmes,limit)
 return picked
def run(root,state_dir,limit=20):
 state_dir.mkdir(parents=True,exist_ok=True)
 with (state_dir/'lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  reg=registry(root);path=state_dir/'state.json';state=json.loads(path.read_text()) if path.exists() else {}
  t=iso(now());due=[s for s in reg['sources'] if state.get(s['source_id'],{}).get('next_check','')<=t]
  picked=pick_due(due,state,limit)
  records=[];snap=state_dir/'snapshots';snap.mkdir(exist_ok=True)
  def task(row):return row,check(row,state.get(row['source_id']))
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
   for row,(result,body) in pool.map(task,picked):
    state[row['source_id']]=result;records.append(result)
    if body is not None:(snap/(row['source_id']+'-'+result['hash'][:12]+'.txt')).write_text(body[:600000])
    if 'cinema_programme' in row['kinds'] and result.get('programme_candidate'):
     (state_dir/'cinema-programme-candidate.json').write_text(json.dumps(result['programme_candidate'],ensure_ascii=False,indent=2))
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2));os.replace(tmp,path)
  report={'checked_at':iso(now()),'establishments':reg['places'],'registered_sources':len(reg['sources']),'manual_without_site':len(reg['manual_only']),'checked_now':len(records),'status_counts':{k:sum(r['status']==k for r in records) for k in ('baseline','changed','unchanged','retry','manual_review')},'pending_changes':[r for r in state.values() if r.get('pending_review')],'due_remaining':max(0,len(due)-len(records)),'records':records}
  (state_dir/'registry.json').write_text(json.dumps(reg,ensure_ascii=False,indent=2));(state_dir/'latest-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
  return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--state',type=Path,required=True);p.add_argument('--limit',type=int,default=20);p.add_argument('--registry-only',action='store_true');a=p.parse_args()
 if a.registry_only:
  r=registry(a.root);print(json.dumps({'establishments':r['places'],'registered_sources':len(r['sources']),'manual_without_site':len(r['manual_only'])}));raise SystemExit
 r=run(a.root,a.state,max(1,min(30,a.limit)));print(json.dumps({k:v for k,v in r.items() if k not in ('records','pending_changes')},ensure_ascii=False))
