"""Generate source pages for the verified visitor-service listing additions.
Existing source content and hero composition are preserved. No new article.
"""
from pathlib import Path
import json,re,sys,subprocess,html
ROOT=Path(__file__).resolve().parents[1]
def build():
 catalog=ROOT/'catalog'
 manifest=json.loads((catalog/'visitor-profile-evidence.json').read_text())
 targets=set(manifest['new_slugs'])
 if not targets:return
 src=(catalog/'build_catalog.py').read_text()
 marker='\nfor l in L:\n j=L.index(l);u=U[j]\n body='
 ns={'__file__':str(catalog/'build_catalog.py')}
 exec(src.split(marker)[0].replace("HOST='https://gueliz-marrakech.onrender.com'","HOST='https://guelizmarrakech.com'"),ns)
 found=[d for d in ns['D'] if d['slug'] in targets]
 assert len(found)==len(targets)
 for d in found:
  for lang in ns['L']:
   p=ROOT/'public'/ns['route'](lang,d).lstrip('/')/'index.html'
   if not p.exists():ns['write'](ns['route'](lang,d),ns['profile'](d,lang))
 sitemap=ROOT/'public/sitemap.xml';s=sitemap.read_text();new=[]
 for d in found:
  for lang in ns['L']:
   u=ns['HOST']+ns['route'](lang,d)
   if '<loc>'+u+'</loc>' in s:continue
   alts=''.join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{ns["HOST"]+ns["route"](k,d)}" />' for k in ns['L'])
   new.append(f'<url><loc>{u}</loc><lastmod>2026-12-26</lastmod>{alts}<xhtml:link rel="alternate" hreflang="x-default" href="{ns["HOST"]+ns["route"]("fr",d)}" /></url>')
 if new:sitemap.write_text(s.replace('</urlset>','\n'+'\n'.join(new)+'\n</urlset>'))
 # Align the original map data and directory source with new actual placements.
 for lang in ns['L']:
  p=ROOT/'public'/ns['H'][lang].lstrip('/')/'index.html';s=p.read_text()
  m=re.search(r'const data=(.*?);\nconst cats=',s,re.S);c=re.search(r'const coords=([^;]*);',s);rows=json.loads(m[1]);coords=json.loads(c[1]);assert len(rows)==len(coords)
  known={x['n'] for x in rows}
  for d in found:
   if d['name'] in known:continue
   row={'n':d['name'],'c':d['group'],'i':ns['IC'][d['group']],'extra':[],'profile':ns['route'](lang,d),'mapurl':d['maps'],'url':d.get('website','')}
   for i,key in enumerate(ns['L']):
    row[key]=d['types'][i]+' · '+d['address']
    row['d'+key]=re.split(r'(?<=[.!?؟])\s+',ns['info'](d,i))[0]
   rows.append(row);coords.append(d['coord'])
  s=s[:c.start(1)]+json.dumps(coords,separators=(',',':'))+s[c.end(1):]
  s=s[:m.start(1)]+json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+s[m.end(1):]
  p.write_text(s)
 # Rebuild just the actual provider pages, not homepage or unrelated pages.
 subprocess.run([sys.executable,str(catalog/'rebuild_profiles.py'),*sorted(targets|set(manifest['existing_slugs']))],cwd=ROOT,check=True)
