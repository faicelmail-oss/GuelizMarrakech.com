"""Build-time guarded textual profile enrichment.

No new identities, routes, map coordinates, categories, authentication or
community state. The original source catalogue is unchanged in Git. Merge
after the M Avenue catalogue and location correction, before the existing
source-profile regeneration. Every replacement has exact expected prior
fields and source evidence; conflicts abort rather than overwrite newer data.
"""
from pathlib import Path
from datetime import date
import copy,json,re,unicodedata
from urllib.parse import urlsplit
from editorial_profile import validate as validate_editorial

# Deliberately excludes name, ID, category/type, address, map, coordinate,
# mavenueChildSlug, officialId, and any registration/community settings.
FIELDS=frozenset(('profileDescriptions','profileMeta','profileServices','editorialProfile',
                  'profileReviewed','decisionFacts','phone','email','website','menu',
                  'officialHours','hoursLabel','hoursNote','closedDays','instagram',
                  'whatsapp','visitorLinks','reference','hours'))
def slug(s):
 return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def safe_url(v):
 u=urlsplit(v);return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
def dump(p,value):
 p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def read(p):return json.loads(p.read_text())
def localized(v,key):
 if not isinstance(v,list) or len(v)!=4 or any(not isinstance(x,str) or not x.strip() for x in v):
  raise ValueError(f'{key}: expected four complete locale strings')

def apply_updates(records,manifest,dining_records=None):
 """Pure read/validate/merge. Returns copies or raises before a write."""
 data=copy.deepcopy(records);dining=copy.deepcopy(dining_records or {})
 by={slug(x['name']):x for x in data}
 if len(by)!=len(data):raise ValueError('Duplicate catalogue identity')
 seen=set()
 for patch in manifest.get('patches',[]):
  key=patch['slug'];record=by.get(key)
  if key in seen or not record or record['name']!=patch['name'] or record.get('id')!=patch.get('id'):
   raise ValueError(f'{key}: exact identity mismatch')
  if patch.get('officialId') is not None and record.get('officialId')!=patch['officialId']:
   raise ValueError(f'{key}: exact M Avenue official ID mismatch')
  updates=patch['set'];expected=patch['expected'];remove=set(patch.get('remove',[]));absent=set(patch.get('expectedAbsent',[]))
  guarded=set(expected)|absent
  if not updates or set(updates)&remove or not (set(updates)|remove)<=guarded or guarded!=(set(updates)|remove) or not guarded<=FIELDS or not patch['sources'] or not all(safe_url(s) for s in patch['sources']):
   raise ValueError(f'{key}: unsupported or unguarded fields/source')
  for f in absent:
   if f in record:raise ValueError(f'{key}: expected absent field {f}')
  for f,v in expected.items():
   if record.get(f)!=v:raise ValueError(f'{key}: stale expected value for {f}')
  for f,v in updates.items():
   if f in ('profileDescriptions','profileMeta','profileServices','hoursLabel','hoursNote'):localized(v,f)
   if f=='editorialProfile':validate_editorial(v)
   if f=='profileReviewed':date.fromisoformat(v)
   if f in ('website','menu','instagram','whatsapp','reference') and v and not safe_url(v):raise ValueError(f'{key}: invalid URL {f}')
  record.update(updates)
  for f in remove:record.pop(f,None)
  seen.add(key)
 # A later independently sourced contact correction may update only
 # exact contact fields on an already reviewed identity. Immutable earlier
 # editorial manifests remain intact; all guards inspect the post-merge
 # record and duplicate follow-ups are rejected.
 contacts_seen=set()
 for patch in manifest.get('contactCorrections',[]):
  key=patch['slug'];record=by.get(key)
  if key not in seen or key in contacts_seen or not record or record['name']!=patch['name'] or record.get('id')!=patch.get('id') or record.get('address')!=patch['address']:
   raise ValueError(f'{key}: contact correction exact identity mismatch')
  values=patch['set'];expected=patch['expected'];absent=set(patch.get('expectedAbsent',[]))
  if not values or set(values)!=(set(expected)|absent) or set(expected)&absent or not set(values)<={'phone','whatsapp'} or not patch['sources'] or not all(safe_url(x) for x in patch['sources']):
   raise ValueError(f'{key}: unsupported or unguarded contact correction')
  if any(record.get(f)!=v for f,v in expected.items()) or any(f in record for f in absent):
   raise ValueError(f'{key}: stale contact correction expected fields')
  if 'phone' in values and not re.fullmatch(r'\+[1-9]\d{8,14}',values['phone']):raise ValueError(f'{key}: invalid verified telephone')
  if 'whatsapp' in values and not re.fullmatch(r'https://wa\.me/[1-9]\d{8,14}',values['whatsapp']):raise ValueError(f'{key}: invalid verified WhatsApp')
  record.update(values);contacts_seen.add(key)
 for patch in manifest.get('diningPatches',[]):
  key=patch['slug'];record=by.get(key)
  if not record or record['name']!=patch['name'] or record.get('id')!=patch.get('id'):
   raise ValueError(f'{key}: dining exact identity mismatch')
  if dining.get(key)!=patch['expected']:
   raise ValueError(f'{key}: stale expected dining record')
  # Validate exact format using the existing dining renderer without
  # mutating a published menu or importing data from competitive aggregators.
  from restaurant_dining_details import validate
  validate(patch['set']);dining[key]=copy.deepcopy(patch['set']);seen.add(key)
 assert len(by)==len(records)
 return data,dining,seen

def prepare(root):
 cat=root/'catalog';p=cat/'profile-content-updates.json'
 if not p.exists():return {}
 m=read(p)
 # Additional immutable reviewed batches retain the first source manifest.
 # Merge their guards together before any ephemeral write; a duplicate
 # catalogue update or stale expected value fails the entire build.
 for batch in sorted(cat.glob('profile-content-updates.batch-*.json')):
  q=read(batch)
  m.setdefault('patches',[]).extend(q.get('patches',[]))
  m.setdefault('diningPatches',[]).extend(q.get('diningPatches',[]))
  m.setdefault('contactCorrections',[]).extend(q.get('contactCorrections',[]))
 records=read(cat/'establishments.json')
 dining=read(cat/'restaurant-dining-details.json')
 new,menus,changed=apply_updates(records,m,dining)
 # Entire batch validated first; only ephemeral build artifacts are replaced.
 dump(cat/'establishments.json',new)
 if menus!=dining:
  dump(cat/'restaurant-dining-details.json',menus)
  # The validator imports the module containing a snapshot of DATA. Reload
  # after the guarded ephemeral write, so this same build sees the new menu.
  import importlib,restaurant_dining_details
  importlib.reload(restaurant_dining_details)
 v=read(cat/'visitor-profile-evidence.json')
 # Menu-only updates can be appended to already accurate historical source
 # profiles at canonical rendering time. Do not select these for a generic
 # raw-record rebuild, which would regress source-verified hours and prose.
 # Catalogue changes always require a rebuild; existing earlier selections
 # are retained, preserving previous immutable releases.
 preserve={p['slug'] for p in m.get('diningPatches',[]) if p.get('preserveExistingProfile') is True}
 # Pure editorial additions can likewise be rendered from current d
 # without rebuilding (and potentially losing historic richer contacts).
 # All true establishment/contact/description/hour changes still rebuild.
 editorial_only={p['slug'] for p in m.get('patches',[]) if p.get('preserveExistingProfile') is True and set(p['set'])<={'editorialProfile','profileReviewed'} and not p.get('remove')}
 preserve|=editorial_only
 preserve-={p['slug'] for p in m.get('patches',[]) if p['slug'] not in editorial_only}
 v['existing_slugs']=sorted(set(v['existing_slugs'])|(changed-preserve))
 dump(cat/'visitor-profile-evidence.json',v)
 reviewed={slug(x['name']):x.get('profileReviewed') for x in new if slug(x['name']) in changed}
 for patch in m.get('diningPatches',[]):reviewed[patch['slug']]='2026-12-31'
 print('Guarded profile enrichments:',len(changed),'identities; all existing IDs/routes preserved')
 return reviewed
