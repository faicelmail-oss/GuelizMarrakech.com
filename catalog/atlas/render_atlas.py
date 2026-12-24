"""Generate a georeferenced illustrated atlas from OpenStreetMap/OpenFreeMap vector tiles.
The drawing deliberately exaggerates building height, never the footprint/position.
Raw tile data license ODbL, attribution visible on map.
"""
import math,json,html,collections
from pathlib import Path
D=Path(__file__).parent
B=(-8.031,31.619,-7.984,31.650)
Z=14; N=2**Z
def merc(lat,lon): return ((lon+180)/360*N,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*N)
left,top=merc(B[3],B[0]);right,bottom=merc(B[1],B[2]);S=4100/(right-left);W=4100;H=round((bottom-top)*S)
def xy(tx,ty,x,y,e):return ((tx+x/e-left)*S,(ty+y/e-top)*S)
def vint(d,i):
 v=0;s=0
 while True:
  b=d[i];i+=1;v|=(b&127)<<s
  if b<128:return v,i
  s+=7
def fields(d):
 i=0
 while i<len(d):
  tag,i=vint(d,i);f,w=tag>>3,tag&7
  if w==0: v,i=vint(d,i)
  elif w==2:n,i=vint(d,i);v=d[i:i+n];i+=n
  elif w==1:v=d[i:i+8];i+=8
  elif w==5:v=d[i:i+4];i+=4
  else:raise ValueError(w)
  yield f,v
def ints(d):
 i=0;a=[]
 while i<len(d):v,i=vint(d,i);a.append(v)
 return a
def zig(n):return (n>>1)^-(n&1)
def value(d):
 for f,v in fields(d):
  if f==1:return v.decode()
  if f in (4,5):return v
  if f==6:return zig(v)
  if f==7:return bool(v)
  if f in (2,3):
   import struct
   return struct.unpack('<f' if f==2 else '<d',v)[0]
def geom(g,tx,ty,e):
 i=0;x=y=0;out=[];cur=[]
 while i<len(g):
  c=g[i];i+=1;op=c&7;n=c>>3
  if op in (1,2):
   for j in range(n):
    x+=zig(g[i]);y+=zig(g[i+1]);i+=2
    if op==1:
     if cur:out.append(cur)
     cur=[]
    cur.append(xy(tx,ty,x,y,e))
  elif op==7:
   if cur:cur.append(cur[0])
  else:break
 if cur:out.append(cur)
 return out
features=collections.defaultdict(list)
for p in sorted(D.glob('*.pbf')):
 tx,ty=map(int,p.stem.split('-'))
 for f,data in fields(p.read_bytes()):
  if f!=3:continue
  name='';fs=[];keys=[];vs=[];e=4096
  for k,v in fields(data):
   if k==1:name=v.decode()
   elif k==2:fs.append(v)
   elif k==3:keys.append(v.decode())
   elif k==4:vs.append(value(v))
   elif k==5:e=v
  if name not in {'building','transportation','transportation_name','landcover','landuse','park','water','waterway','place','boundary'}:continue
  for a in fs:
   tags=[];g=[];typ=0
   for k,v in fields(a):
    if k==2:tags=ints(v)
    elif k==3:typ=v
    elif k==4:g=ints(v)
   prop={keys[tags[i]]:vs[tags[i+1]] for i in range(0,len(tags),2)}
   paths=geom(g,tx,ty,e)
   if paths and any(-100<x<W+100 and -100<y<H+100 for path in paths for x,y in path):features[name].append((typ,prop,paths))
print({k:len(v) for k,v in features.items()})
print('road class',collections.Counter(d.get('class') for _,d,_ in features['transportation']))
print('landcover',collections.Counter(d.get('class') for _,d,_ in features['landcover']))
print('landuse',collections.Counter(d.get('class') for _,d,_ in features['landuse']))
def path(paths,dx=0,dy=0):
 return ' '.join('M'+'L'.join(f'{x+dx:.1f},{y+dy:.1f}' for x,y in ps) for ps in paths if len(ps)>1)
def svgpath(p,fill='none',stroke='none',sw=0,**attrs):
 return f'<path d="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '+ ' '.join(f'{k.replace("_","-")}="{v}"' for k,v in attrs.items())+'/>'
def area(ps):return abs(sum(x*y2-x2*y for (x,y),(x2,y2) in zip(ps,ps[1:])))/2
def label(x,y,t,size=27,fill='#605042',angle=0,weight=600):
 return f'<text x="{x:.1f}" y="{y:.1f}" transform="rotate({angle:.1f} {x:.1f} {y:.1f})" font-family="Arial,sans-serif" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="middle" paint-order="stroke" stroke="#f8efdb" stroke-width="5" stroke-linejoin="round">{html.escape(t)}</text>'
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><title>Guéliz illustrated urban atlas</title><defs><pattern id="garden" width="30" height="27" patternUnits="userSpaceOnUse"><circle cx="7" cy="10" r="5.5" fill="#73946a" opacity=".6"/><circle cx="22" cy="21" r="4" fill="#8ca77a" opacity=".7"/></pattern><pattern id="paper" width="26" height="23" patternUnits="userSpaceOnUse"><circle cx="6" cy="5" r=".7" fill="#c6a579" opacity=".15"/><circle cx="19" cy="16" r=".5" fill="#b4a07f" opacity=".2"/></pattern><clipPath id="frame"><rect width="{W}" height="{H}"/></clipPath></defs><g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="#f3e7d0"/><rect width="{W}" height="{H}" fill="url(#paper)"/>']
for layer in ['landuse','landcover','park','water']:
 for typ,d,ps in features[layer]:
  if typ!=3:continue
  c=d.get('class','');color=None
  if layer=='water':color='#9fc8c6'
  elif layer=='park' or c in ['grass','wood','park','forest','garden','scrub','cemetery','recreation_ground','village_green']:color='#a9bd8f' if c in ['wood','forest','garden','park'] or layer=='park' else '#c2cea0'
  elif c in ['residential','commercial','retail','industrial','suburb']:color={'residential':'#eadac0','commercial':'#e5d1b4','retail':'#e7d5b9','industrial':'#e8dbc4'}.get(c,'#e8dcc5')
  elif c in ['school','hospital','university','college','pitch','stadium','sports_centre']:color='#dddabc'
  elif c in ['farmland','sand','bare_rock']:color='#e6d3ad'
  if color:
   pp=path(ps);out.append(svgpath(pp,color,fill_rule='evenodd'))
   if layer=='park' or c in ['wood','forest','garden','park','grass']:out.append(svgpath(pp,'url(#garden)',fill_rule='evenodd',opacity='.48' if c=='grass' else '.9'))
# Streets: draw underneath buildings, with warm ink edges and creamy roadways.
roads=collections.defaultdict(list)
roadstyles={'motorway':(35,'#f5d6a0'),'trunk':(33,'#f5d6a0'),'primary':(29,'#f8e1ae'),'secondary':(23,'#fff6df'),'tertiary':(18,'#fff8e9'),'minor':(12,'#fffaed'),'service':(7,'#fff9e9'),'track':(7,'#ecdaba'),'path':(4,'#fbebd2'),'rail':(8,'#92837b'),'transit':(6,'#a3988c')}
for typ,d,ps in features['transportation']:
 if typ!=2 or d.get('brunnel')=='tunnel':continue
 c=d.get('class','minor');roads[c].append(path(ps))
for c in ['path','track','service','minor','tertiary','secondary','primary','trunk','motorway','rail','transit']:
 if not roads[c]:continue
 w,col=roadstyles[c];p=' '.join(roads[c]);out.append(svgpath(p,stroke='#c8ad8d',sw=w+3,stroke_linecap='round',stroke_linejoin='round'));out.append(svgpath(p,stroke=col,sw=w,stroke_linecap='round',stroke_linejoin='round'))
 if c=='rail':out.append(svgpath(p,stroke='#f2e7d3',sw=3,stroke_dasharray='6 10'))
# Actual footprints with raised roofs and warm facade relief; no fictional building placements.
buildings=[]
for typ,d,ps in features['building']:
 if typ!=3:continue
 for ring in ps:
  a=area(ring)
  if a<5 or len(ring)<4:continue
  ax=sum(p[0] for p in ring)/len(ring);ay=sum(p[1] for p in ring)/len(ring)
  # modest elevation exaggeration; use mapped height where available
  h=max(6,min(29,float(d.get('render_height') or 5)*1.5))
  buildings.append((ay,ring,h,a,ax))
buildings.sort()
for _,ring,h,a,x in buildings:
 p=path([ring]);dx=-h*.45;dy=-h*.9
 out.append(svgpath(path([ring],h*.45,h*.35),'#927259',opacity='.19'))
 for (x1,y1),(x2,y2) in zip(ring,ring[1:]):
  # Only visible south/east-facing walls.
  if x2-x1<0 or y2-y1>0:
   p2=f'M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}L{x2+dx:.1f},{y2+dy:.1f}L{x1+dx:.1f},{y1+dy:.1f}Z';out.append(svgpath(p2,'#bd8d71' if y2-y1>0 else '#9f795e'))
 shade=['#d9b494','#e2c4a6','#efd4b3','#c99577','#e6c6a0'][int(x*7+a)%5]
 out.append(svgpath(path([ring],dx,dy),shade,'#b99b80',.55))
# A few main street names from geographic name layer; not every road.
seen=[]
for typ,d,ps in sorted(features['transportation_name'],key=lambda x: {'primary':0,'trunk':0,'secondary':1,'tertiary':2}.get(x[1].get('class'),3)):
 n=d.get('name:latin') or d.get('name');cl=d.get('class')
 if not n or cl not in ['primary','secondary','trunk','tertiary']:continue
 for seg in ps:
  if len(seg)<2:continue
  x,y=seg[len(seg)//2];a,b=seg[0],seg[-1]
  if not (120<x<W-120 and 90<y<H-90) or math.dist(a,b)<135:continue
  if any(math.hypot(x-xx,y-yy)<250 or (n==nn and math.hypot(x-xx,y-yy)<800) for xx,yy,nn in seen):continue
  if len(seen)>=30:break
  angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));angle=(angle+90)%180-90
  seen.append((x,y,n));out.append(label(x,y,n,21,'#79644d',angle,600))
out.append('</g></svg>')
(D/'gueliz-atlas.svg').write_text(''.join(out))
(D/'atlas-bounds.json').write_text(json.dumps({'bounds':[[B[1],B[0]],[B[3],B[2]]],'width':W,'height':H,'tileSource':'https://tiles.openfreemap.org/planet/20261220_080001_pt/{z}/{x}/{y}.pbf','license':'© OpenStreetMap contributors · OpenFreeMap (ODbL)'}))
print(W,H,len(buildings),(D/'gueliz-atlas.svg').stat().st_size)
