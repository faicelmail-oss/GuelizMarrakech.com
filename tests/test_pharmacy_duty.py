"""Portable fixture: no production database/network, test source and shift safeguards."""
from datetime import datetime,timezone
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from pharmacy_duty import parse_parent,parse_district,verify_detail,public_data,Invalid
def ts(s):return datetime.fromisoformat(s+'+00:00')
def parent(kind,first='26/12/2026',last='01/01/2027',count=1):
 shift='DE 09H A 22H SANS INTERRUPTION' if kind=='day' else 'DE 22H A 09H SANS INTERRUPTION'
 return f'<article class="garde-card"><h2 class="garde-card__title">GRAND GUELIZ</h2><span>{count} pharmacies</span><span>Du {first} au {last}</span><span>{shift}</span></article>'
def district(kind):
 shift='DE 09H A 22H SANS INTERRUPTION' if kind=='day' else 'DE 22H A 09H SANS INTERRUPTION'
 return f'<article class="pharmacy-card"><h2 class="pharmacy-card__title">Pharmacie Fixture</h2><p class="pharmacy-card__text">Rue de test, Marrakech GRAND GUELIZ</p><p class="pharmacy-card__text">{shift}</p><a href="tel:0524-00-00-00">Call</a><a href="/pharmacies-de-garde-marrakech/pharmacie/pharmacie-fixture">Detail</a><a href="https://www.google.com/maps/dir/?api=1&amp;destination=31.63,-8.01">Directions</a></article>'
def detail(kind,period='Du 26/12/2026 au 01/01/2027'):
 shift='jour' if kind=='day' else 'nuit'
 return f'<h1>Pharmacie Fixture</h1><div class="pharmacie-card__row"><span class="pharmacie-card__label">Garde de {shift} — En cours</span><span class="pharmacie-card__value">{period}</span></div>'
def reject(fn):
 try:fn()
 except Invalid:return
 raise AssertionError('unsafe roster accepted')
shifts=[]
for kind in ['day','night']:
 meta=parse_parent(parent(kind),kind);rows=parse_district(district(kind),meta);assert rows[0]['phone']=='+212524000000';assert rows[0]['coordinates']==[31.63,-8.01]
 verify_detail(detail(kind),meta,rows[0]);reject(lambda:verify_detail(detail(kind,'Du 19/12/2026 au 25/12/2026'),meta,rows[0]))
 reject(lambda:parse_district(district(kind),{**meta,'count':2}))
 shifts.append({**meta,'rows':rows})
for moment,active in [('2026-12-26T08:30:00',[]),('2026-12-26T09:00:00',['day']),('2026-12-26T21:59:00',['day']),('2026-12-26T22:00:00',['night']),('2026-12-27T08:59:00',['night']),('2027-01-02T08:59:00',['night']),('2027-01-02T09:00:00',[])]:
 t=ts(moment);r=public_data(shifts,t.isoformat(),t.isoformat(),t);assert r['active']==active,(moment,r['active'])
 for sh in r['shifts']:
  assert 'detail' not in sh['rows'][0]
t=ts('2026-12-26T12:00:00');assert public_data(shifts,'2026-12-26T11:00:00+00:00','2026-12-26T11:00:00+00:00',t)['status']=='unavailable'
assert public_data(shifts,'2026-12-26T11:50:00+00:00','2026-12-26T12:00:00+00:00',t)['status']=='last_checked'
print('Duty dates, exact row count/identity, rollover, stale and telephone/directions safeguards passed')
# Integration test for shared cache refresh and no unnecessary upstream access.
import sqlite3,tempfile
from flask import Flask
import pharmacy_duty as duty
with tempfile.TemporaryDirectory() as d:
 file=Path(d)/'roster.sqlite'
 class Conn:
  def __init__(self):
   self.c=sqlite3.connect(file);self.c.row_factory=lambda c,r:dict(zip([x[0] for x in c.description],r))
  def __enter__(self):return self
  def __exit__(self,typ,val,tb):self.c.rollback() if typ else self.c.commit();self.c.close()
  def execute(self,s,args=()):
   if 'pg_try_advisory' in s:return self.c.execute('SELECT 1 acquired')
   return self.c.execute(s.replace('%s','?'),args)
 with Conn() as c:c.execute(duty.SCHEMA)
 ticks=[ts('2026-12-26T12:00:00')];calls=[]
 duty.now=lambda:ticks[0]
 duty.collect=lambda prior:(calls.append(prior) or shifts)
 app=Flask(__name__);duty.install(app,Conn);guest=app.test_client()
 r=guest.get('/api/pharmacies/duty');assert r.status_code==200 and r.json['active']==['day'] and r.json['status']=='fresh' and len(calls)==1
 assert guest.get('/api/pharmacies/duty').json['status']=='fresh' and len(calls)==1
 ticks[0]=ts('2026-12-26T12:11:00')
 def fail(prior):calls.append(prior);raise Invalid('fixture error')
 duty.collect=fail
 r=guest.get('/api/pharmacies/duty');assert r.json['status']=='last_checked' and len(calls)==2
 assert guest.get('/api/pharmacies/duty').json['status']=='last_checked' and len(calls)==2
 ticks[0]=ts('2026-12-26T12:45:00');assert guest.get('/api/pharmacies/duty').json['status']=='unavailable'
 print('API shared cache, fresh/stale status and no repeated failed fetch passed.')
