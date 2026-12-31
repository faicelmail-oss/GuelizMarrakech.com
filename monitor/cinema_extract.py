"""Extract explicitly dated, publicly displayed Colisée showtimes from a reviewed HTML snapshot."""
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin,urlsplit
import json,re,sys
from lxml import html
BASE='https://www.lecolisee.ma'
def extract(doc,retrieved):
 tree=html.fromstring(doc);out=[];seen=set()
 for panel in tree.xpath('//*[@role="tabpanel" and starts-with(@id,"p-")]'):
  day=panel.get('id')[2:]
  if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day):raise ValueError('Unexpected date')
  for row in panel.xpath('.//div[contains(concat(" ",normalize-space(@class)," ")," row-film ")]'):
   links=row.xpath('.//h3/a[@href]')
   if len(links)!=1:raise ValueError('Film heading missing')
   title=' '.join(links[0].text_content().split());film=urljoin(BASE,links[0].get('href'))
   if not title or len(title)>150 or urlsplit(film).hostname!='www.lecolisee.ma' or not urlsplit(film).path.startswith('/films/'):raise ValueError('Unexpected film')
   poster=None
   imgs=row.xpath('.//img[@src]')
   if len(imgs)==1:
    candidate=urljoin(BASE,imgs[0].get('src'));u=urlsplit(candidate)
    if u.scheme=='https' and u.hostname=='www.lecolisee.ma' and re.fullmatch(r'/cdn-cgi/image/width=480,quality=80,format=auto,onerror=redirect/media/[0-9a-f]{24}',u.path):poster=candidate
   tags=[' '.join(t.text_content().split()) for t in row.xpath('.//span[@class="tag"]')]
   language=next((x for x in tags if x in ('VF','VOSTFR','VO','Arabe','Darija','VOST','VOSTEN','Arabe sous-titré FR')),None)
   if not language:raise ValueError('Unknown session language')
   duration=next((x for x in tags if re.fullmatch(r'\d+ h \d{2}',x)),None)
   for a in row.xpath('.//div[contains(concat(" ",normalize-space(@class)," ")," chips ")]/a[@href]'):
    txt=' '.join(a.text_content().split());m=re.fullmatch(r'(\d{1,2}) h (\d{2})',txt)
    if not m:raise ValueError('Unknown time')
    dt=datetime.fromisoformat(day+'T'+m.group(1).zfill(2)+':'+m.group(2)).replace(tzinfo=ZoneInfo('Africa/Casablanca'))
    if dt<=retrieved or dt>retrieved+timedelta(days=7):continue
    dest=urljoin(BASE,a.get('href'));key=(film,dt.isoformat())
    if key in seen or urlsplit(dest).hostname!='www.lecolisee.ma' or urlsplit(dest).path!='/reserver':raise ValueError('Unexpected screening link')
    seen.add(key);out.append({'title':title,'film_url':film,'starts':dt.isoformat(),'language':language,'duration':duration,'booking_url':dest,**({'poster_url':poster} if poster else {})})
 if not out or len(out)>100:raise ValueError('No valid upcoming screenings or implausible count')
 return {'slug':'cinema-le-colisee','source':BASE+'/programme','retrieved':retrieved.isoformat(),'expires':(retrieved+timedelta(hours=24)).isoformat(),'screenings':sorted(out,key=lambda a:a['starts'])}
if __name__=='__main__':
 p=Path(sys.argv[1]);t=datetime.fromtimestamp(p.stat().st_mtime,ZoneInfo('Africa/Casablanca'));d=extract(p.read_bytes(),t);Path(sys.argv[2]).write_text(json.dumps(d,ensure_ascii=False,indent=2));print('Verified',len(d['screenings']),'future screenings from dated official programme')
