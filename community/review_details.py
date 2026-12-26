"""Category-specific review details. Legacy reviews remain valid and readable."""
from pathlib import Path
from datetime import date
import json,re,unicodedata
ROOT=Path(__file__).resolve().parents[1]
TAX=json.loads((ROOT/'catalog/review-taxonomy.json').read_text())
TYPES={t:key for key,g in TAX['groups'].items() for t in g['types']}
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
RECORDS=json.loads((ROOT/'catalog/establishments.json').read_text())
PLACE_TYPES={slug(r['name']):r['type'] for r in RECORDS}
PLACES={p:TYPES.get(t,'general') for p,t in PLACE_TYPES.items()}
def context_sections(place):
 group=TAX['groups'][PLACES.get(place,'general')]
 override=TAX.get('context_type_overrides',{}).get(PLACE_TYPES.get(place))
 return [override if override and sec['key']==override['key'] else sec for sec in group['context_sections']]
HOTEL_INFO=json.loads((ROOT/'catalog/hotel-info.json').read_text())
def legacy_sections(place):
 group=PLACES.get(place,'general')
 return TAX['question_type_sets'].get(PLACE_TYPES.get(place),TAX['question_sets'][group])
def rating_layout(place):
 """Same listing-specific definition used by API validation and the client build.
 Every previously supported rating remains valid; no old review is reinterpreted."""
 group=PLACES.get(place,'general');typ=PLACE_TYPES.get(place,'')
 old_sections=legacy_sections(place)
 old_questions={k for sec in old_sections for k in sec['questions']}
 old=[k for k in TAX['rating_preferences'].get(group,TAX['rating_preferences']['general']) if k in old_questions][:6]
 primary=list(dict.fromkeys(TAX.get('rating_place_primary',{}).get(place,TAX.get('rating_primary_types',{}).get(typ,TAX.get('rating_primary_groups',{}).get(group,old)))))
 optional=[]
 # Amenities are optional, not statements of what every visitor used.
 # Only separately documented dining/spa/pool are added to hotel amenities.
 allowed=set(old_questions)|set(primary)
 if group=='hotel':
  facts=HOTEL_INFO.get(place,{}).get('facts',{})
  for fact,keys in {'food':['food_taste','drinks','atmosphere'],'breakfast':['breakfast_quality'],'spa':['spa_quality'],'pool':['pool_facilities'],'wifi':['wifi_reliability'],'meeting':['meeting_space']}.items():
   if fact in facts:
    allowed.update(keys)
    optional.extend(keys)
 # For a documented restaurant/nightlife hybrid, include meal details even
 # when the overall listing is categorized as a nightclub.
 if group=='nightlife' and 'food_taste' in primary:
  allowed.update(('food_taste','food_quality','menu_variety','meal_type','price_per_person','order_accuracy'))
  optional.append('menu_variety')
 optional.extend(k for k in TAX.get('rating_extra_groups',{}).get(group,[]) if k in allowed)
 optional.extend(old)
 primary=[k for k in primary if k in TAX['questions']]
 hidden=set(TAX.get('rating_hide_types',{}).get(typ,[]))
 secondary=[k for k in dict.fromkeys(optional) if k not in primary and k not in hidden and k in TAX['questions']]
 # Additional factual questions are valid but remain optional in the UI.
 sections=[{'key':s['key'],'questions':list(s['questions'])} for s in old_sections]
 missing=[k for k in dict.fromkeys(primary+secondary+sorted(allowed-old_questions)) if k not in old_questions and k in TAX['questions']]
 if missing:sections.append({'key':'extra_experience','questions':missing})
 return {'primary':primary,'secondary':secondary,'legacy':[k for k in old if k not in primary+secondary],'hiddenQuestions':sorted(hidden),'sections':sections}
def quality_questions(place):
 return {key:TAX['questions'][key] for section in rating_layout(place)['sections'] for key in section['questions']}
def rating_fields(place):
 lay=rating_layout(place)
 return lay['primary']+lay['secondary']+lay['legacy']
def valid_rating(v):return type(v) is int and 1<=v<=5
SCHEMA="ALTER TABLE reviews ADD COLUMN IF NOT EXISTS details text NOT NULL DEFAULT '{}';"
VERDICTS={'recommend':'yes','mixed':'no','not_recommend':'no'}
SCORES={'excellent','good','needs_work'}
LANGS={'fr','en','ar','es'}
class Invalid(ValueError):pass

def details(value, place, recommendation):
 if value is None:return {}
 if not isinstance(value,dict) or set(value)-{'verdict','headline','context','contexts','aspects','answers','visit_month','lang','rating','ratings'}:raise Invalid('details')
 result={}
 rating=value.get('rating')
 if rating is not None:
  if not valid_rating(rating):raise Invalid('rating')
  result['rating']=rating
 ratings=value.get('ratings',{})
 if not isinstance(ratings,dict) or set(ratings)-set(rating_fields(place)) or any(not valid_rating(v) for v in ratings.values()):raise Invalid('ratings')
 if ratings:
  if rating is None:raise Invalid('rating')
  result['ratings']=ratings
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
 selections=value.get('contexts',[])
 if not isinstance(selections,list) or len(selections)>12 or any(not isinstance(k,str) for k in selections) or len(set(selections))!=len(selections):raise Invalid('contexts')
 sections=context_sections(place)
 allowed={k for sec in sections for k in sec['options']}
 if set(selections)-allowed or any(sum(k in sec['options'] for k in selections)>sec['max'] for sec in sections):raise Invalid('contexts')
 if selections:result['contexts']=selections
 aspects=value.get('aspects',{})
 if not isinstance(aspects,dict) or set(aspects)-set(group['aspects']) or any(not isinstance(v,str) or v not in SCORES for v in aspects.values()):raise Invalid('aspects')
 if aspects:result['aspects']=aspects
 answers=value.get('answers',{})
 allowed_questions=quality_questions(place)
 if not isinstance(answers,dict) or len(answers)>30 or set(answers)-set(allowed_questions):raise Invalid('answers')
 if any(not isinstance(v,str) or v not in TAX['answer_scales'][allowed_questions[k]['scale']] for k,v in answers.items()):raise Invalid('answers')
 if answers:result['answers']=answers
 month=value.get('visit_month','')
 if not isinstance(month,str) or (month and (not re.fullmatch(r'20[0-9]{2}-(0[1-9]|1[0-2])',month) or month>date.today().strftime('%Y-%m'))):raise Invalid('month')
 if month:result['visit_month']=month
 return result
def payload(value, place):
 if not isinstance(value,dict):raise Invalid('review')
 body=value.get('text','');rec=value.get('recommend')
 raw=value.get('details')
 rating=raw.get('rating') if isinstance(raw,dict) else None
 if rating is not None:
  if not valid_rating(rating):raise Invalid('rating')
  rec='yes' if rating>=4 else 'no'
 if not isinstance(body,str) or len(body.strip())>2000 or (rating is None and len(body.strip())<20) or any(ord(c)<32 and c not in '\r\n\t' for c in body) or rec not in ('yes','no'):raise Invalid('review')
 data=details(raw,place,rec)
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
 summary=[d.get('headline'),f"{d['rating']}/5" if 'rating' in d else d.get('verdict'),d.get('visit_month'),lab(d['context']) if d.get('context') else None]
 summary.extend(f"{TAX['questions'][k]['label'][1]}: {v}/5" for k,v in d.get('ratings',{}).items())
 summary.extend(lab(k) for k in d.get('contexts',[]) if k!=d.get('context'))
 summary.extend(f"{lab(k)}: {v.replace('_',' ')}" for k,v in d.get('aspects',{}).items())
 summary.extend(f"{TAX['questions'][k]['label'][1]}: {TAX['answer_choices'][v][1]}" for k,v in d.get('answers',{}).items() if v!='not_applicable')
 out['details_summary']=' · '.join(v for v in summary if v)
 return out
