import sys,json,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from landmark_weather import parse,result,Invalid,MAX_AGE
class Weather(unittest.TestCase):
 def setUp(self):
  self.now=1798329000
  self.r={'icaoId':'GMMX','obsTime':self.now-1800,'rawOb':'METAR GMMX 262300Z 09004KT 8000 NSC 10/05 Q1029 NOSIG','cover':'CLR','clouds':[],'temp':10,'wspd':4}
 def test_clear(self):
  r=parse([self.r],self.now);self.assertEqual((r['cloud'],r['rain'],r['temperatureC']),(0,0,10));self.assertEqual(r['station'],'GMMX')
 def test_rain(self):
  r=parse([{**self.r,'wxString':'-RA BR','cover':'OVC','clouds':[{'cover':'OVC'}]}],self.now);self.assertEqual((r['cloud'],r['rain'],r['obscured']),(1,.33,True))
  r=parse([{**self.r,'wxString':'+TSRA','cover':'BKN'}],self.now);self.assertEqual(r['rain'],1)
 def test_no_vicinity_or_recent_rain(self):
  for w in ('VCSH','RERA','VCTS'):
   self.assertEqual(parse([{**self.r,'wxString':w,'cover':'SCT'}],self.now)['rain'],0)
 def test_reject_stale_wrong_location(self):
  for r in ({**self.r,'icaoId':'OTHER'},{**self.r,'obsTime':self.now-MAX_AGE-1},{**self.r,'obsTime':self.now+1}):
   with self.assertRaises(Invalid):parse([r],self.now)
 def test_cache_age(self):
  r=parse([self.r],self.now);row={'payload':json.dumps(r),'checked':self.now};self.assertEqual(result(row,self.now)['status'],'observed');self.assertEqual(result(row,self.now+MAX_AGE)['status'],'unavailable')
 def test_no_unknown_sky(self):
  with self.assertRaises(Invalid):parse([{**self.r,'cover':None,'clouds':[],'rawOb':'METAR GMMX 262300Z 09004KT 8000 10/05 Q1029 NOSIG'}],self.now)
if __name__=='__main__':unittest.main()
