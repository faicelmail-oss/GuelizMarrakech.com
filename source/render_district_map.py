"""Generate an original axonometric geographic base map using downloaded OSM/OpenMapTiles data.
Input: nine previously cached zoom-14 PBFs of Guéliz, 2026-12-20.
Plus raw public OpenStreetMap ways from https://api.openstreetmap.org/api/0.6/map?bbox=-8.007,31.6145,-7.999,31.6168 (2026-12-25), ODbL.
The stored district-map-extension.osm is the reproducible edge dataset; no additional OpenFreeMap requests.
This is schematic cartography, not a photograph or a survey. Building elevations where recorded;
otherwise a restrained schematic elevation. Tile precision limits apply.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math,gzip,sys
ROOT=Path(__file__).resolve().parents[1]
tiles=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/gueliz-tiles')
W,H=3500,2900;OX,OY=1500,1450;S=1.05;LAT,LNG=31.636,-8.014;A=math.radians(-18);C=math.cos(A);SN=math.sin(A);PITCH=.75
# Coordinate conversion identical to the interactive client.
def project(lat,lng):
 x=(lng-LNG)*111320*math.cos(math.radians(LAT)); y=(LAT-lat)*111320
 return (OX+(x*C-y*SN)*S,OY+(x*SN+y*C)*S*PITCH)
def var(b,i):
 v=0;s=0
 while True:
  c=b[i];i+=1;v|=(c&127)<<s
  if c<128:return v,i
  s+=7
def fields(b):
 i=0
 while i<len(b):
  k,i=var(b,i);w=k&7
  if w==0:v,i=var(b,i)
  elif w==2:l,i=var(b,i);v=b[i:i+l];i+=l
  elif w in (1,5):l=8 if w==1 else 4;v=b[i:i+l];i+=l
  else:raise ValueError(w)
  yield k>>3,v
def ints(b):
 i=0
 while i<len(b):v,i=var(b,i);yield v
def txt(v):
 try:return v.decode()
 except:return ''
def geo(g,tx,ty,ext):
 k=0;x=y=0;segments=[];cur=[]
 while k<len(g):
  cmd=g[k]&7;count=g[k]>>3;k+=1
  if cmd in (1,2):
   for j in range(count):
    x+=(g[k]>>1)^-(g[k]&1);y+=(g[k+1]>>1)^-(g[k+1]&1);k+=2
    lng=(tx+x/ext)/16384*360-180;lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(ty+y/ext)/16384))))
    if cmd==1:
     if cur:segments.append(cur)
     cur=[]
    cur.append(project(lat,lng))
  elif cmd==7:
   if cur:cur.append(cur[0])
  else:break
 if cur:segments.append(cur)
 return segments
layers={}
for p in tiles.glob('*.pbf'):
 tx,ty=map(int,p.stem.split('-'));b=p.read_bytes()
 if b[:2]==b'\x1f\x8b':b=gzip.decompress(b)
 for k,l in fields(b):
  if k!=3:continue
  f=list(fields(l));name=next(txt(v) for k,v in f if k==1)
  if name not in ['building','landcover','landuse','transportation','transportation_name','park','water']:continue
  keys=[txt(v) for k,v in f if k==3];vals=[next((txt(w) if a==1 else w for a,w in fields(v)),None) for k,v in f if k==4];ext=next(v for k,v in f if k==5)
  for k,v in f:
   if k!=2:continue
   ff=dict(fields(v));tags=list(ints(ff.get(2,b'')));props={keys[a]:vals[b] for a,b in zip(tags[::2],tags[1::2])}
   seg=geo(list(ints(ff.get(4,b''))),tx,ty,ext)
   for poly in seg:
    if len(poly)<2 or max(x for x,y in poly)<-30 or min(x for x,y in poly)>W+30 or max(y for x,y in poly)<-30 or min(y for x,y in poly)>H+30:continue
    layers.setdefault(name,[]).append((props,poly,ff.get(3)))
# Raw OSM extension (official map API, recorded bbox), covering only the small southeastern tile gap.
import xml.etree.ElementTree as ET
root=ET.parse(Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).with_name('district-map-extension.osm')).getroot()
nodes={n.attrib['id']:(float(n.attrib['lat']),float(n.attrib['lon'])) for n in root.findall('node')}
for way in root.findall('way'):
 tags={t.attrib['k']:t.attrib['v'] for t in way.findall('tag')}
 ids=[n.attrib['ref'] for n in way.findall('nd')]
 if any(i not in nodes for i in ids):continue
 poly=[project(*nodes[i]) for i in ids]
 if len(poly)<2:continue
 cl=tags.get('highway')
 if cl:
  klass={'primary':'primary','secondary':'secondary','tertiary':'tertiary','residential':'minor','unclassified':'minor','service':'service','track':'track','footway':'path','path':'path','cycleway':'path','pedestrian':'path'}.get(cl,'minor')
  layers.setdefault('transportation',[]).append(({'class':klass},poly,2))
 elif ids[0]==ids[-1]:
  if tags.get('landuse') in ['orchard','forest','village_green','grass']:
   layers.setdefault('landcover',[]).append(({'class':'wood' if tags['landuse'] in ['orchard','forest'] else 'grass'},poly,3))
  elif tags.get('leisure') in ['park','garden','pitch','recreation_ground']:
   layers.setdefault('park',[]).append(({'class':tags['leisure']},poly,3))
  elif tags.get('natural') in ['wood','water']:
   layers.setdefault('water' if tags['natural']=='water' else 'landcover',[]).append(({'class':tags['natural']},poly,3))
print({k:len(v) for k,v in layers.items()})
im=Image.new('RGB',(W,H),'#e9eeed');draw=ImageDraw.Draw(im)
# Bright neutral city blocks with green parks and genuine mapped greenery.
for name in ['landuse','landcover','park','water']:
 for p,poly,t in layers.get(name,[]):
  if t!=3:continue
  cl=p.get('class','');color=None
  if name=='park' or cl in ['grass','park','garden','pitch','recreation_ground']:color='#a6cfad'
  elif cl in ['wood','forest']:color='#80b697'
  elif cl in ['cemetery']:color='#b1ceae'
  elif cl in ['residential','commercial','retail']:color='#e1e8e7'
  elif cl in ['school','hospital','university']:color='#dce4e5'
  elif name=='water':color='#8fc5d3'
  if color:draw.polygon(poly,fill=color,outline='#c6d1d1' if color=='#e1e8e7' else color)
# Accurate road centre-lines; stylized visual widths by class, not measured carriageway widths.
def road_width(p):
 return {'motorway':20,'trunk':22,'primary':18,'secondary':15,'tertiary':12,'minor':8,'service':5,'track':4,'path':2.5,'rail':3,'transit':3}.get(p.get('class'),5)*S
roads=[(p,poly,t) for p,poly,t in layers.get('transportation',[]) if t==2 and p.get('brunnel')!='tunnel']
roads.sort(key=lambda r:road_width(r[0]))
for p,poly,t in roads:
 width=road_width(p)
 draw.line(poly,fill='#c4cfd2',width=max(1,int(width+3)),joint='curve')
for p,poly,t in roads:
 width=road_width(p);cl=p.get('class')
 fill='#ffffff' if cl in ['trunk','primary','motorway'] else '#f9fbfa'
 if cl in ['rail','transit']:fill='#75858d'
 elif cl=='path':fill='#f3f7f6'
 draw.line(poly,fill=fill,width=max(1,int(width)),joint='curve')
# Roof footprints and extruded facades: only real OSM footprint rings, no imagined structures.
buildings=[]
for p,poly,t in layers.get('building',[]):
 if t!=3 or len(poly)<4:continue
 area=sum(poly[k][0]*poly[k+1][1]-poly[k+1][0]*poly[k][1] for k in range(len(poly)-1))/2
 if abs(area)<2:continue
 if area<0:continue # interior ring; do not make a building from a courtyard
 h=p.get('render_height',6)
 if not isinstance(h,(int,float)):h=6
 h=max(3,min(42,h))*S*.57
 buildings.append((poly,h))
# Remove duplicated tile buffer rings using quantized centroid and bounds.
unique={}
for poly,h in buildings:
 key=tuple(round(q/2) for q in (min(x for x,y in poly),min(y for x,y in poly),max(x for x,y in poly),max(y for x,y in poly)));unique.setdefault(key,(poly,h))
buildings=sorted(unique.values(),key=lambda z:max(y for x,y in z[0]))
print('footprints',len(buildings))
for poly,h in buildings:
 roof=[(x,y-h) for x,y in poly]
 draw.polygon([(x+h*.32,y+h*.24) for x,y in poly],fill='#c0cdd0')
 for i in range(len(poly)-1):
  a,b=poly[i],poly[i+1];c,d=roof[i+1],roof[i]
  if b[0]-a[0]<0:continue
  draw.polygon([a,b,c,d],fill='#8fabb5' if b[1]-a[1]>0 else '#b5c8cd')
 draw.polygon(roof,fill='#f0f5f4',outline='#aabdc1',width=1)
# Selected principal avenue labels from OSM, with a crisp readable halo.
fonts=['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf']
font=ImageFont.truetype(next(p for p in fonts if Path(p).exists()),21) if any(Path(p).exists() for p in fonts) else ImageFont.load_default(size=20)
seen=set();labels=[]
for p,poly,t in sorted(layers.get('transportation_name',[]),key=lambda d:-sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(d[1],d[1][1:]))):
 name=p.get('name:latin') or p.get('name')
 if not name or not isinstance(name,str) or not any(c.isalpha() and ord(c)<128 for c in name) or p.get('class') not in ['primary','secondary','trunk','tertiary']:continue
 if name in seen:continue
 m=max(zip(poly,poly[1:]),key=lambda v:math.hypot(v[1][0]-v[0][0],v[1][1]-v[0][1]));a,b=m
 if math.hypot(b[0]-a[0],b[1]-a[1])<120:continue
 x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
 if not (120<x<W-120 and 90<y<H-90) or any(math.hypot(x-u,y-v)<160 for u,v in labels):continue
 angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));angle=angle+180 if angle<-90 else angle-180 if angle>90 else angle
 box=font.getbbox(name);lab=Image.new('RGBA',(box[2]+20,box[3]+16),(0,0,0,0));ld=ImageDraw.Draw(lab);ld.text((10,5),name,font=font,fill='#334e56',stroke_width=3,stroke_fill='#fbfdfc');lab=lab.rotate(-angle,expand=True,resample=Image.Resampling.BICUBIC);im.paste(lab,(int(x-lab.width/2),int(y-lab.height/2)),lab);seen.add(name);labels.append((x,y))
print('labels',seen)
im.save(ROOT/'public/assets/district-map.webp','WEBP',quality=78,method=6)
# Low-res preview for local visual inspection only.
im.resize((1400,1160)).save(ROOT/'preview.png')
