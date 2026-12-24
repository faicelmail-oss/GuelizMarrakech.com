"""Use the locally recognized Arabic spelling on every published surface."""
from pathlib import Path
# Construct old variants internally; keep accepted query typos as aliases, never display them.
VARIANTS=tuple(''.join(map(chr,points)) for points in ((0x643,0x64a,0x644,0x64a,0x632),(0x62c,0x64a,0x644,0x64a,0x632),(0x643,0x644,0x64a,0x632)))
CANONICAL='جليز'
def normalize(s):
 for x in VARIANTS:s=s.replace(x,CANONICAL)
 return s
def normalize_public(root):
 count=0;files=0
 for p in Path(root).rglob('*'):
  if not p.is_file() or p.suffix.lower() not in ('.html','.json','.js','.svg','.xml','.css','.txt','.webmanifest'):continue
  try:s=p.read_text(encoding='utf-8')
  except UnicodeError:continue
  n=sum(s.count(x) for x in VARIANTS)
  if n:
   p.write_text(normalize(s),encoding='utf-8');count+=n;files+=1
 print(f'Corrected {count} Arabic district spellings in {files} public text files.')
