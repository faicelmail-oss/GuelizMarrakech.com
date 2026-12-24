"""Generate named accommodation reference points from the same licensed atlas source.
Not a directory/endorsement or a promise that an establishment remains open.
Search runs in-browser on locally served static data, without sending user queries to geocoders.
"""
from pathlib import Path
import math,json,unicodedata
here=Path(__file__).parent
import os
src=Path(os.environ.get('ATLAS_SOURCE',str(here if (here/'render_atlas.py').exists() else here.parent/'illustrated-atlas')))/'render_atlas.py'
ns={'__file__':str(src)};exec(src.read_text().split('features=collections.defaultdict(list)')[0],ns)
D=ns['D'];fields=ns['fields'];value=ns['value'];ints=ns['ints'];geom=ns['geom']
left,top,S,N=[ns[x] for x in ('left','top','S','N')]
def inverse(x,y):return [math.degrees(math.atan(math.sinh(math.pi*(1-2*(top+y/S)/N)))),(left+x/S)/N*360-180]
rows=[]
def key(t):return ''.join(x for x in unicodedata.normalize('NFKD',t.lower()) if x.isalnum())
for p in sorted(D.glob('*.pbf')):
 tx,ty=map(int,p.stem.split('-'))
 for a,d in fields(p.read_bytes()):
  if a!=3:continue
  name='';fs=[];keys=[];vs=[];e=4096
  for k,v in fields(d):
   if k==1:name=v.decode()
   elif k==2:fs.append(v)
   elif k==3:keys.append(v.decode())
   elif k==4:vs.append(value(v))
   elif k==5:e=v
  if name!='poi':continue
  for dat in fs:
   t=[];g=[];typ=0
   for k,v in fields(dat):
    if k==2:t=ints(v)
    elif k==3:typ=v
    elif k==4:g=ints(v)
   prop={keys[t[i]]:vs[t[i+1]] for i in range(0,len(t),2)}
   if typ!=1 or prop.get('class')!='lodging' or prop.get('subclass') not in ['guest_house','hotel','hostel','motel','apartment']:continue
   nm=prop.get('name:latin') or prop.get('name')
   if not nm or len(nm)>150:continue
   for ps in geom(g,tx,ty,e):
    if len(ps)!=1:continue
    a,b=inverse(*ps[0]);a,b=round(a,6),round(b,6)
    if not (31.612<=a<=31.653 and -8.034<=b<=-7.976):continue
    aliases=list(dict.fromkeys(str(prop[k]) for k in ['name','name:ar','name:en','name:fr','name_en'] if prop.get(k) and prop[k]!=nm))[:4]
    if any(key(x['n'])==key(nm) and math.hypot((a-x['c'][0])*111000,(b-x['c'][1])*95000)<90 for x in rows):continue
    rows.append({'n':nm,'c':[a,b],'a':aliases})
rows.sort(key=lambda x:x['n'].casefold())
(here/'journey-origins.json').write_text(json.dumps({'attribution':'OpenStreetMap contributors / OpenFreeMap, 2026-12-20','license':'ODbL-1.0','licenseUrl':'https://www.openstreetmap.org/copyright','source':'OpenFreeMap OSM vector tiles release 20261220_080001_pt','points':rows},ensure_ascii=False,separators=(',',':')))
print('Mapped accommodation points',len(rows),'bytes',(here/'journey-origins.json').stat().st_size)
for x in rows:
 if 'riad no. 37' in x['n'].lower() or 'riad' in x['n'].lower() and 'laarous' in x['n'].lower():print(x)
