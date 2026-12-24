"""Public presentation: research evidence stays in private catalog files."""
import re,html
from urllib.parse import urlencode
CORRECTION_ORIGIN='https://gueliz-community.onrender.com'
LANGS=['fr','en','ar','es']
LABEL=['Signaler une erreur','Report incorrect information','الإبلاغ عن معلومة غير صحيحة','Comunicar un error']
def clean_profile(s, path=None):
    """Remove research-source blocks and replace with one private report action."""
    m=re.search(r'<[^>]+\bdata-place="([a-z0-9-]+)"',s)
    if not m:return s
    slug=m[1]
    l=re.search(r'<html\b[^>]*\blang="([a-z]{2})"',s)
    lang=l[1] if l and l[1] in LANGS else 'fr'
    if path is None:
        p=re.search(r'<link rel="canonical" href="https?://[^/]+([^"]+)"',s)
        path=p[1] if p else '/'
    href=CORRECTION_ORIGIN+'/correction/'+slug+'?'+urlencode({'lang':lang,'return':path})
    button='<div class="profile-correction"><a class="action-secondary" href="'+html.escape(href,quote=True)+'">'+LABEL[LANGS.index(lang)]+'</a></div>'
    pattern=r'<section\b[^>]*class="[^"]*\bsource-section\b[^"]*"[^>]*>.*?</section>'
    if re.search(pattern,s,re.S):
        s=re.sub(pattern,lambda _:button,s,count=1,flags=re.S)
        s=re.sub(pattern,'',s,flags=re.S)
    elif 'class="profile-correction"' not in s:
        s=s.replace('</main>',button+'</main>',1)
    return s
