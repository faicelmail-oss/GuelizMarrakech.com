"""Read the same source-led public catalogue as the static build, without writes."""
import importlib.util, re, unicodedata
from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load_records(root=ROOT):
    source=root/'catalog/m_avenue_profiles.py'
    spec=importlib.util.spec_from_file_location('gueliz_m_avenue_catalog',source)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_records(root)
MAV_PARENT={
    'fr':'/shopping/m-avenue-marrakech/',
    'en':'/en/shopping/m-avenue-marrakech/',
    'ar':'/ar/tasawwoq/m-avenue-marrakech/',
    'es':'/es/compras/m-avenue-marrakech/',
}
def mavenue_path(record,lang):
    from re import fullmatch
    child=record.get('mavenueChildSlug','')
    return MAV_PARENT[lang]+child+'/' if child and fullmatch(r'[a-z0-9-]+',child) else None

@lru_cache(maxsize=1)
def _mavenue_routes():
    def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
    return {slug(row['name']):row for row in load_records() if row.get('mavenueChildSlug')}

def canonical_mavenue_path(slug,lang):
    return mavenue_path(_mavenue_routes().get(slug,{}),lang)
