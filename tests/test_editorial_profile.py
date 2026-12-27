"""Regression tests for optional, localized profile information."""
import json,re,html,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'catalog'))
from editorial_profile import enrich,validate,CSS
data=json.loads((ROOT/'catalog/establishments.json').read_text())
record=next(d for d in data if d['name']=='Spicy Asian Kitchen')
assert len(data)==401 or len(data)>401
for j,l in enumerate(('fr','en','ar','es')):
    original=f'<html lang="{l}" dir="{"rtl" if j==2 else "ltr"}"><head><title>Spicy Asian Kitchen</title></head><body><header>Original header</header><main><nav>Existing tabs</nav><section id="about"><h2>About</h2><p class="description">Old content</p><dl>Old service details</dl></section><section id="practical"><h2>Practical</h2><ul><li>Old fact</li></ul></section><aside>Contact and opening hours</aside><section id="reviews">Reviews</section></main></body></html>'
    result=enrich(original,record,j)
    assert result!=original and result.count(CSS)==1
    assert enrich(original,{'name':'Not tailored'},j)==original
    assert 'Old service details' not in result and 'Old fact' not in result
    assert result.count('id="about"')==1 and result.count('id="practical"')==1 and result.count('id="editorial-profile-2"')==1
    for target in ['https://www.spicyasiankitchen.com/menu.pdf','https://www.spicyasiankitchen.com/sushimenu.pdf','https://www.spicyasiankitchen.com/#booking']:
        assert target in result
    for section in record['editorialProfile']['sections']:
        assert html.escape(section['title'][j]) in result
        for row in section['rows']: assert html.escape(row['title'][j]) in result
    def strip(t):
        t=t.replace(CSS,'')
        for sid in ('about','practical','editorial-profile-2'):
            t=re.sub(r'<section\b[^>]*\bid="'+sid+r'"[^>]*>.*?</section>','',t,flags=re.S)
        return t
    assert strip(original)==strip(result),f'Unexpected shell mutation {l}'
    assert ('dir="rtl"' in result)==(l=='ar')
bad=json.loads(json.dumps(record['editorialProfile']));bad['sections'][0]['title']=['Only English']
try:validate(bad);raise AssertionError('missing validation')
except ValueError:pass
bad=json.loads(json.dumps(record['editorialProfile']));bad['sections'][0]['rows'][0]['link']['url']='javascript:alert(1)'
try:validate(bad);raise AssertionError('unsafe link accepted')
except ValueError:pass
print('4 locale transformations passed; unchanged shell; fallback and input checks passed.')
