import unittest
from unittest.mock import patch
from email.message import Message
from urllib.error import HTTPError
import live_monitor as m
class WatchTests(unittest.TestCase):
 def setUp(self):self.row={'source_id':'abc','url':'https://example.com/menu','places':['sample'],'kinds':['menu'],'hours':24}
 def test_unsafe(self):
  for url in ('file:///etc/passwd','http://example.com','https://127.0.0.1/','https://a.internal','https://example.com:444/','https://u:p@example.com/','https://facebook.com/foo'):self.assertIsNone(m.safe(url))
 def test_visible_removes_scripts(self):self.assertNotIn('INSTRUCTION',m.visible('<main>Hello menu</main><script>INSTRUCTION</script>'))
 def test_baseline_change_durable(self):
  with patch.object(m,'permitted',return_value=(True,'ok')),patch.object(m,'fetch',return_value=('<main>Menu item: fresh pastry and coffee 40 dirhams with fruit.</main>',Message())):
   first,body=m.check(self.row,{})
  self.assertEqual(first['status'],'baseline')
  with patch.object(m,'permitted',return_value=(True,'ok')),patch.object(m,'fetch',return_value=('<main>Menu item: fresh pastry and coffee 50 dirhams with fruit.</main>',Message())):
   second,body=m.check(self.row,first)
   third,_=m.check(self.row,second)
  self.assertEqual(second['status'],'changed');self.assertTrue(third['pending_review']);self.assertEqual(third['status'],'unchanged')
 def test_denial(self):
  with patch.object(m,'permitted',return_value=(False,'denied')),patch.object(m,'fetch') as f:
   r,_=m.check(self.row,{})
  self.assertEqual(r['status'],'manual_review');f.assert_not_called()
 def test_304(self):
  with patch.object(m,'permitted',return_value=(True,'ok')),patch.object(m,'fetch',side_effect=HTTPError(self.row['url'],304,'Not modified',Message(),None)):
   r,_=m.check(self.row,{'hash':'old','pending_review':True})
  self.assertEqual(r['hash'],'old');self.assertTrue(r['pending_review'])
 def test_programme_priority_and_other_slots(self):
  due=[{'url':f'https://venue{i}.com/calendar','source_id':f'p{i}','kinds':['calendar'],'hours':6} for i in range(10)]+[{'url':f'https://shop{i}.com/','source_id':f's{i}','kinds':['official_site'],'hours':168} for i in range(10)]
  rows=m.pick_due(due,{},10)
  self.assertEqual(len(rows),10)
  self.assertEqual(sum('calendar' in row['kinds'] for row in rows),7)
  self.assertEqual(sum('official_site' in row['kinds'] for row in rows),3)
  self.assertEqual(len({m.domain(m.urlsplit(row['url']).hostname) for row in rows}),10)
if __name__=='__main__':unittest.main()
