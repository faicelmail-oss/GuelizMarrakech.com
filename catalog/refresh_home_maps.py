from pathlib import Path
import json,re,urllib.parse,unicodedata
root=Path(__file__).resolve().parent
if root.name=='catalog':
 base=out=root.parent
else:
 base=root/'base';out=root/'ready'
catalog=json.loads((out/'catalog/establishments.json').read_text())
dmap={x['name']:x for x in catalog if x.get('profileReviewed')}
# Use conservative coherent, localized excerpts from authored profile notes.
namespace={};exec((out/'catalog/notes.py').read_text(),namespace)
notes=namespace['N']
langs=['fr','en','ar','es']
for loc in ['', 'en/','ar/','es/']:
 path=Path('public')/loc/'index.html';s=(base/path).read_text()
 dm=re.search(r'const data=(.*?);\nconst cats=',s,re.S);cm=re.search(r'const coords=([^;]*);',s)
 rows=json.loads(dm[1]);coords=json.loads(cm[1]);assert len(rows)==len(coords)
 before=sum(x is not None for x in coords);removed=0
 for i,row in enumerate(rows):
  d=dmap.get(row['n'])
  if not d:continue
  # The map only shows a short extract, full information lives on the profile.
  if d['name'] in notes:
   for j,l in enumerate(langs):
    txt=notes[d['name']][j];first=re.split(r'(?<=[.!؟])\s+',txt)[0]
    row['d'+l]=first if len(first)<=250 else d.get('profileMeta',[first]*4)[j]
    label=row[l].split(' · ',1)[0]
    row[l]=label+' · '+d['address'].replace(', Morocco','')
  if d.get('website'):row['url']=d['website']
  q=d['address'] if d.get('mapUnverified') else d['name']+' '+d['address']
  row['mapurl']='https://www.google.com/maps/search/?api=1&query='+urllib.parse.quote(q)
  if not d.get('mapUnverified') and (d.get('id') or '').startswith('ChIJ'):
   row['mapurl']+='&query_place_id='+d['id']
  if d.get('mapUnverified'):
   if coords[i] is not None:removed+=1
   coords[i]=None
 assert sum(x is not None for x in coords)==before-removed
 s=re.sub(r'const data=.*?;\nconst cats=',lambda m:'const data='+json.dumps(rows,ensure_ascii=False).replace('</','<\\/')+';\nconst cats=',s,count=1,flags=re.S)
 s=re.sub(r'const coords=[^;]*;',lambda m:'const coords='+json.dumps(coords)+';',s,count=1)
 (out/path).write_text(s)
 print(path,len(rows),'listings,',sum(x is not None for x in coords),'sourced pins')
