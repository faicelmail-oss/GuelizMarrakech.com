"""Apply a reviewed exact-string editorial ledger to generated public copy."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape,unescape
import json,re

def lookup(s,m):
    return m.get(s,s)

def data_json(obj,m):
    if isinstance(obj,str):return lookup(obj,m)
    if isinstance(obj,list):return [data_json(x,m) for x in obj]
    if isinstance(obj,dict):return {k:data_json(v,m) for k,v in obj.items()}
    return obj

class VoiceParser(HTMLParser):
    def __init__(self,src,m):
        super().__init__(convert_charrefs=False)
        self.src,self.m=src,m
        self.edits=[];self.main=0;self.blocked=[];self.pending=None;self.ld=False
        self.lines=[0]+[v.end() for v in re.finditer(r'\n',src)]
    def raw_offset(self):
        l,c=self.getpos();return self.lines[l-1]+c
    def flush(self):
        if self.pending:
            start,end=self.pending
            raw=self.src[start:end]
            plain=unescape(raw)
            a=plain.strip()
            b=self.m.get(a)
            if b is not None and b!=a:
                lead=plain[:len(plain)-len(plain.lstrip())]
                tail=plain[len(plain.rstrip()):]
                self.edits.append((start,end,escape(lead+b+tail,quote=False),a,b))
        self.pending=None
    def handle_starttag(self,tag,attrs):
        self.flush()
        if tag=='main':self.main+=1
        if tag in ('script','style','template','form'):self.blocked.append(tag)
        a=dict(attrs)
        if tag=='script':self.ld=a.get('type')=='application/ld+json'
        if tag=='meta' and (a.get('name')=='description' or a.get('property')=='og:description' or a.get('name')=='twitter:description'):
            old=a.get('content','');new=self.m.get(old)
            if new is not None and old!=new:
                t=self.get_starttag_text()
                found=re.search(r'(\bcontent\s*=\s*)(["\'])(.*?)\2',t,re.S|re.I)
                if found:
                    start=self.raw_offset()+found.start(3);end=self.raw_offset()+found.end(3)
                    self.edits.append((start,end,escape(new,quote=True),old,new))
    def handle_endtag(self,tag):
        self.flush()
        if tag=='main':self.main=max(0,self.main-1)
        if tag=='script':self.ld=False
        if tag in self.blocked:self.blocked.remove(tag)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs);self.handle_endtag(tag)
    def handle_data(self,d):
        start=self.raw_offset();end=start+len(d)
        if self.ld:
            try: obj=json.loads(d);new=data_json(obj,self.m)
            except ValueError:return
            if new!=obj:self.edits.append((start,end,json.dumps(new,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'),d,'JSON-LD'))
        elif self.main and not self.blocked:
            if self.pending and self.pending[1]==start:self.pending=(self.pending[0],end)
            else:self.flush();self.pending=(start,end)
    def handle_entityref(self,name):self.handle_data('&'+name+';')
    def handle_charref(self,name):self.handle_data('&#'+name+';')
    def handle_comment(self,data):self.flush()
    def result(self):
        self.feed(self.src);self.close();self.flush()
        out=self.src
        for start,end,new,old,after in sorted(self.edits,reverse=True):out=out[:start]+new+out[end:]
        return out,self.edits

def locale(path):
    part=str(path).strip('/').split('/')[0]
    return part if part in ('en','es','ar') else 'fr'

def build(root,indexed,dry_run=False):
    root=Path(root);public=root/'public'
    maps=json.loads((root/'catalog/editorial-voice-map.json').read_text())
    allm={k:v for m in maps.values() for k,v in m.items()}
    count=0
    for route in indexed:
        path=public/str(route).strip('/')/'index.html'
        if not path.is_file():continue
        src=path.read_text();new,edits=VoiceParser(src,maps[locale(route)]).result()
        if edits:
            count+=len(edits)
            if not dry_run:path.write_text(new)
    path=public/'assets/gueliz-search-index.json'
    if path.exists():
        obj=json.loads(path.read_text());new=data_json(obj,allm)
        if new!=obj and not dry_run:path.write_text(json.dumps(new,ensure_ascii=False,separators=(',',':')))
    print('Editorial exact changes:',count)
    return count
