"""Public presentation: research evidence stays in private catalog files."""
import re,html
from urllib.parse import urlencode
CORRECTION_ORIGIN='https://guelizmarrakech.com'
LANGS=['fr','en','ar','es']
LABEL=['Signaler une erreur','Report incorrect information','الإبلاغ عن معلومة غير صحيحة','Comunicar un error']
OWNER_LABEL=['Je représente cet établissement','I represent this establishment','أمثل هذه المؤسسة','Represento a este establecimiento']
def clean_profile(s, path=None, public_origin=None):
    """Remove research-source blocks and replace with one private report action."""
    m=re.search(r'<[^>]+\bdata-place="([a-z0-9-]+)"',s)
    if not m:return s
    slug=m[1]
    l=re.search(r'<html\b[^>]*\blang="([a-z]{2})"',s)
    lang=l[1] if l and l[1] in LANGS else 'fr'
    if path is None:
        p=re.search(r'<link rel="canonical" href="https?://[^/]+([^"]+)"',s)
        path=p[1] if p else '/'
    if public_origin is None:
        c=re.search(r'<link rel="canonical" href="(https://[^/]+)',s)
        public_origin=c[1] if c else 'https://gueliz-marrakech.onrender.com'
    if public_origin not in {'https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com','https://www.guelizmarrakech.com'}:public_origin='https://gueliz-marrakech.onrender.com'
    href=CORRECTION_ORIGIN+'/correction/'+slug+'?'+urlencode({'lang':lang,'return':path,'site':public_origin})
    owner_href=CORRECTION_ORIGIN+'/owner/'+slug+'?'+urlencode({'lang':lang,'return':path,'site':public_origin})
    owner_link='<a class="action-secondary owner-claim-link" href="'+html.escape(owner_href,quote=True)+'">'+OWNER_LABEL[LANGS.index(lang)]+'</a>'
    button='<div class="profile-correction"><a class="action-secondary" href="'+html.escape(href,quote=True)+'">'+LABEL[LANGS.index(lang)]+'</a>'+owner_link+'</div>'
    pattern=r'<section\b[^>]*class="[^"]*\bsource-section\b[^"]*"[^>]*>.*?</section>'
    if re.search(pattern,s,re.S):
        s=re.sub(pattern,lambda _:button,s,count=1,flags=re.S)
        s=re.sub(pattern,'',s,flags=re.S)
    elif 'class="profile-correction"' not in s:
        s=s.replace('</main>',button+'</main>',1)
    elif 'class="action-secondary owner-claim-link"' not in s:
        s=re.sub(r'(<div class="profile-correction">.*?)(</div>)',lambda m:m[1]+owner_link+m[2],s,count=1,flags=re.S)
    s=re.sub(r'(<a class="action-secondary" href=")https://(?:gueliz-community\.onrender\.com|guelizmarrakech\.com)/correction/[^"]+(">)',lambda m:m[1]+html.escape(href,quote=True)+m[2],s)
    s=re.sub(r'(<a class="action-secondary owner-claim-link" href=")https://(?:gueliz-community\.onrender\.com|guelizmarrakech\.com)/owner/[^"]+(">)',lambda m:m[1]+html.escape(owner_href,quote=True)+m[2],s)
    return s
