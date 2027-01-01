"""Partial official schedules are date-indexed and never extrapolated."""
import json,sys,unittest
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
import prayer_times as p

class PrayerTimes(unittest.TestCase):
 def setUp(self):
  self.snap=json.loads(Path(p.__file__).with_name('prayer-times-snapshot.json').read_text())
 def script(self,rows,**kw):
  data={'annee':2027,'mois':1,'fuseau':'GMT','cols':p.FIELDS,'villes':[{'c':104,'n':'مراكش','h':rows}]}
  data.update(kw)
  return '(window.HORAIRES_MOIS=window.HORAIRES_MOIS||[]).push('+json.dumps(data,ensure_ascii=False)+');'
 def test_partial_exact_dates(self):
  rows=self.snap['times'];parsed=p.parse(self.script(rows),2027,1)
  self.assertEqual(len(parsed['rows']),9)
  for day,row in enumerate(rows,1):
   dt=datetime(2027,1,day,10,tzinfo=timezone.utc)
   from_live=p.public(parsed,dt,'live')
   self.assertEqual(from_live['times'],dict(zip(p.KEYS,row)))
   self.assertEqual(from_live['checkedAt'],'live')
   self.assertEqual(p.public({},dt,None)['times'],from_live['times'])
  unpub=datetime(2027,1,10,12,tzinfo=timezone.utc)
  self.assertEqual(p.public(parsed,unpub,'live')['status'],'unavailable')
  self.assertIsNone(p.public({},unpub,None)['times'])
  self.assertEqual(p.public({},datetime(2027,2,1,tzinfo=timezone.utc),None)['status'],'unavailable')
 def test_live_preferred(self):
  dt=datetime(2027,1,1,tzinfo=timezone.utc)
  changed=[self.snap['times'][0].copy()];changed[0][0]='05:59'
  self.assertEqual(p.public(p.parse(self.script(changed),2027,1),dt,'checked')['times']['fajr'],'05:59')
 def test_reject_gaps_oversized_and_wrong_identity(self):
  row=self.snap['times'][0]
  for rows in ([],[row,None],[row]*32,[['bad']*6],[list(reversed(row))]):
   with self.subTest(rows=rows),self.assertRaises(p.Invalid):p.parse(self.script(rows),2027,1)
  with self.assertRaises(p.Invalid):p.parse(self.script([row],fuseau='UTC+1'),2027,1)
  with self.assertRaises(p.Invalid):p.parse(self.script([row],villes=[{'c':105,'n':'مراكش','h':[row]}]),2027,1)
if __name__=='__main__':unittest.main()
