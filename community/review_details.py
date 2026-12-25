"""Category-specific review details. Legacy reviews remain valid and readable."""
from pathlib import Path
from datetime import date
import json,re,unicodedata
ROOT=Path(__file__).resolve().parents[1]
TAX=json.loads((ROOT/'catalog/review-taxonomy.json').read_text())
TYPES={t:key for key,g in TAX['groups'].items() for t in g['types']}
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
PLACES={slug(r['name']):TYPES.get(r['type'],'general') for r in json.loads((ROOT/'catalog/establishments.json').read_text())}
SCHEMA="ALTER TABLE reviews ADD COLUMN IF NOT EXISTS details text NOT NULL DEFAULT '{}';"
VERDICTS={'recommend':'yes','mixed':'no','not_recommend':'no'}
SCORES={'excellent','good','needs_work'}
LANGS={'fr','en','ar','es'}
class Invalid(ValueError):pass

def details(value, place, recommendation):
 if value is None:return {}
 if not isinstance(value,dict) or set(value)-{'verdict','headline','context','aspects','visit_month','lang'}:raise Invalid('details')
 result={}
 verdict=value.get('verdict')
 if verdict is not None:
  if not isinstance(verdict,str) or VERDICTS.get(verdict)!=recommendation:raise Invalid('verdict')
  result['verdict']=verdict
 headline=value.get('headline','')
 if not isinstance(headline,str) or len(headline.strip())>100 or any(ord(c)<32 for c in headline):raise Invalid('headline')
 if headline.strip():result['headline']=headline.strip()
 lang=value.get('lang')
 if lang is not None:
  if not isinstance(lang,str) or lang not in LANGS:raise Invalid('lang')
  result['lang']=lang
 group=TAX['groups'][PLACES.get(place,'general')]
 context=value.get('context','')
 if not isinstance(context,str) or context and context not in group['contexts']:raise Invalid('context')
 if context:result['context']=context
 aspects=value.get('aspects',{})
 if not isinstance(aspects,dict) or set(aspects)-set(group['aspects']) or any(not isinstance(v,str) or v not in SCORES for v in aspects.values()):raise Invalid('aspects')
 if aspects:result['aspects']=aspects
 month=value.get('visit_month','')
 if not isinstance(month,str) or (month and (not re.fullmatch(r'20[0-9]{2}-(0[1-9]|1[0-2])',month) or month>date.today().strftime('%Y-%m'))):raise Invalid('month')
 if month:result['visit_month']=month
 return result
def payload(value, place):
 if not isinstance(value,dict):raise Invalid('review')
 body=value.get('text','');rec=value.get('recommend')
 if not isinstance(body,str) or not 20<=len(body.strip())<=2000 or any(ord(c)<32 and c not in '\r\n\t' for c in body) or rec not in ('yes','no'):raise Invalid('review')
 data=details(value.get('details'),place,rec)
 return body.strip(),rec=='yes',json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def decode(row,place=None):
 out=dict(row)
 raw=out.get('details','{}')
 try:
  d=json.loads(raw) if isinstance(raw,str) else raw
  out['details']=details(d,place or out.get('place',''), 'yes' if out.get('recommend') else 'no')
 except (ValueError,TypeError):out['details']={}
 return out
def moderation_summary(row):
 out=decode(row);d=out['details'];labels=TAX['labels']
 def lab(k):return labels.get(k,[k,k])[1]
 summary=[d.get('headline'),d.get('verdict'),d.get('visit_month'),lab(d['context']) if d.get('context') else None]
 summary.extend(f"{lab(k)}: {v.replace('_',' ')}" for k,v in d.get('aspects',{}).items())
 out['details_summary']=' · '.join(v for v in summary if v)
 return out
