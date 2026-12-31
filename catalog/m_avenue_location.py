"""Location correction for M Avenue only. The avenue's verified address and individual unit IDs remain intact."""
from pathlib import Path
import json,re,html
from urllib.parse import quote,quote_plus

MAV_RE=re.compile(r'\bm avenue\b|\bmeydene\b',re.I)
OLD_RE=re.compile(r'hivernage|الحي الشتوي|حيفرناج|الحيفرناج',re.I)
def is_m_avenue(row):
    return bool(MAV_RE.search(str(row.get('name',''))+' '+str(row.get('address',''))))

# Target only descriptions/addresses of the documented M Avenue complex and its tenants.
# Keep the rest of the site's neighbourhood taxonomy and other Hivernage businesses unchanged.
P=[
 ("M Avenue est une promenade commerçante à ciel ouvert de l’Hivernage.","M Avenue est une promenade commerçante à ciel ouvert sur l’avenue de la Ménara."),
 ("M Avenue es un paseo comercial al aire libre de Hivernage, en la avenida de la Ménara","M Avenue es un paseo comercial al aire libre en la avenida de la Ménara"),
 ("Sur l’avenue de la Ménara, elle associe","Elle associe"),
 ("Hivernage branch at M Avenue","M Avenue branch"),
 ("Hivernage's shopping promenade","M Avenue's shopping promenade"),
 ("Hivernage shopping promenade","M Avenue shopping promenade"),
 ("dans le quartier de l’Hivernage","sur l’avenue de la Ménara"),
 ("dans le quartier de l'Hivernage","sur l’avenue de la Ménara"),
 ("dans le cadre commerçant de l'Hivernage","dans le cadre commerçant de M Avenue"),
 ("de l’Hivernage","de Marrakech"),("de l'Hivernage","de Marrakech"),
 (", dans l’Hivernage",""),(", dans l'Hivernage",""),
 (" dans l’Hivernage",""),(" dans l'Hivernage",""),
 (" à l’Hivernage"," à M Avenue"),(" à l'Hivernage"," à M Avenue"),
 ("en el barrio de Hivernage","en M Avenue"),
 ("En el barrio de Hivernage","En M Avenue"),
 (", en Hivernage, ",", "),(" en Hivernage"," en M Avenue"),
 (" de Hivernage"," de M Avenue"),
 (" in Hivernage",""),(" In Hivernage",""),
 (", Hivernage",""),("، الحي الشتوي",""),
 ("بالحي الشتوي",""),("بالحيفرناج",""),(" في الحي الشتوي"," في إم أفنيو"),
 (" وسط الحي الشتوي"," في مراكش"),
]
def clean(s):
    # Prioritize the more specific contextual phrases; no general neighbourhood replacement.
    for a,b in P:s=s.replace(a,b)
    # Exact M Avenue record boundary makes a final neutral wording safe.
    s=re.sub(r'\bHivernage\b','M Avenue',s,flags=re.I)
    s=s.replace('الحي الشتوي','إم أفنيو').replace('الحيفرناج','إم أفنيو').replace('حيفرناج','إم أفنيو')
    s=re.sub(r' {2,}',' ',s).replace('شارع المنارة .','شارع المنارة.')
    s=s.replace('M Avenue, sur l’avenue de la Ménara, sur l’avenue de la Ménara','M Avenue, sur l’avenue de la Ménara')
    return s
class Correction:
    def __init__(self):
        self.replacements={}
        self.names=set()
    def remember(self,a,b):
        if a!=b:
            self.replacements[a]=b
            # The homepage search index often keeps only a profile's opening sentence.
            for sentence in re.split(r'(?<=[.!?؟])\s+',a):
                if OLD_RE.search(sentence) and len(sentence)>20:
                    self.replacements[sentence]=clean(sentence)
        return b
    def recur(self,v):
        if isinstance(v,str):
            if OLD_RE.search(v) and not re.search(r'^https?://',v):return self.remember(v,clean(v))
            return v
        if isinstance(v,list):return [self.recur(x) for x in v]
        if isinstance(v,dict):return {k:self.recur(x) for k,x in v.items()}
        return v
    def prepare(self,root):
        cat=root/'catalog'
        p=cat/'establishments.json';rows=json.loads(p.read_text())
        for i,row in enumerate(rows):
            if not is_m_avenue(row):continue
            self.names.add(row['name']);rows[i]=self.recur(row)
        p.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
        # Neighbourhood listing source includes M Avenue units as well.
        p=cat/'neighbourhood.json';data=json.loads(p.read_text())
        def walk(v):
            if isinstance(v,dict):
                if is_m_avenue(v):return self.recur(v)
                return {k:walk(a) for k,a in v.items()}
            if isinstance(v,list):return [walk(x) for x in v]
            return v
        p.write_text(json.dumps(walk(data),ensure_ascii=False,indent=2)+'\n')
        # notes is imported by the profile generator. Update only exact known venue names.
        import notes
        for name in self.names:
            if name in notes.N:notes.N[name]=self.recur(notes.N[name])
        print(f'M Avenue location correction prepared for {len(self.names)} records.')
    def apply_public(self,out,profile_paths):
        # Old static source pages carry prior address/description values. Replace only exact
        # corrected strings, and their escaped or URL-encoded renditions throughout output.
        pairs={}
        for a,b in self.replacements.items():
            for fn in (lambda x:x,lambda x:html.escape(x,quote=True),quote,quote_plus,lambda x:json.dumps(x,ensure_ascii=False)[1:-1],lambda x:json.dumps(x,ensure_ascii=True)[1:-1]):
                x,y=fn(a),fn(b)
                if old_replacement_safe(x):pairs[x]=y
        pattern=re.compile('|'.join(re.escape(x) for x in sorted(pairs,key=len,reverse=True))) if pairs else None
        count=0
        for p in out.rglob('*'):
            if not p.is_file() or p.suffix not in {'.html','.json','.js'}:continue
            s=p.read_text(encoding='utf-8');v=pattern.sub(lambda m:pairs[m.group(0)],s) if pattern else s
            if p in profile_paths:
                # The inherited titles, schema and directions URLs may include this exact venue address.
                # Preserve all unrelated similar-address recommendation content.
                v=re.sub(r'(?<=<title>)(.*?)(?=</title>)',lambda m:clean(m.group()),v)
                v=re.sub(r'(<meta (?:name|property)="(?:description|og:title|og:description)" content=")([^"]+)(")',lambda m:m[1]+clean(m[2])+m[3],v)
                # Scoped title/description/address fields in JSON-LD only; leave link URLs intact except exact old address matches above.
                def clean_graph(m):
                    obj=json.loads(m[2])
                    def fields(a):
                        if isinstance(a,list):return [fields(x) for x in a]
                        if isinstance(a,dict):
                            return {k:clean(x) if k in ('name','description','streetAddress','addressLocality') and isinstance(x,str) and OLD_RE.search(x) else fields(x) for k,x in a.items()}
                        return a
                    return m[1]+json.dumps(fields(obj),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+m[3]
                v=re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',clean_graph,v,flags=re.S)
            if v!=s:p.write_text(v,encoding='utf-8');count+=1
        print(f'M Avenue correction applied to {count} generated public files.')
def old_replacement_safe(s):
    # Every substitution is from a named M Avenue record. Do not match freestanding neighbourhood names.
    return len(s)>20 and (bool(OLD_RE.search(s)) or '%20Hivernage' in s or '+Hivernage' in s or '\\u' in s)
