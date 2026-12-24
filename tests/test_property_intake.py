import os,sys,io,json
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from flask import Flask
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from property_intake import install,parse_form
from property_copy import LANGS,FORM,TYPES
class Result:
 def __init__(self,rows):self.rows=rows
 def fetchall(self):return self.rows
 def fetchone(self):return self.rows[0] if self.rows else None
class FakeDB:
 def __init__(self):self.requests={};self.photos={}
 @contextmanager
 def connect(self):yield self
 def execute(self,q,args=()):
  if q.startswith('DELETE') or q.startswith("UPDATE estate_requests SET status='closed'"):return Result([])
  if q.startswith('INSERT INTO estate_requests'):
   i,kind,l,d=args;self.requests[i]={'id':i,'kind':kind,'lang':l,'payload':json.loads(d),'status':'pending','created':'now'};return Result([])
  if q.startswith('INSERT INTO estate_photos'):
   i,r,b=args;self.photos[i]={'id':i,'request_id':r,'body':b};return Result([])
  if q.startswith('SELECT kind,payload'):return Result([self.requests[args[0]]] if args[0] in self.requests else [])
  if q.startswith('UPDATE estate_requests'):
   st,d,i=args;self.requests[i].update(status=st,payload=json.loads(d));return Result([])
  if q.startswith('SELECT payload'):
   r=self.requests.get(args[0]);return Result([r] if r and r['status']=='published' else [])
  if q.startswith('SELECT id,payload'):return Result([r for r in self.requests.values() if r['status']=='published' and r['kind']=='offer'])
  if q.startswith('SELECT p.id,p.request_id'):return Result([p for p in self.photos.values() if self.requests[p['request_id']]['status']=='published'])
  if q.startswith('SELECT * FROM estate_requests'):return Result(list(self.requests.values()))
  if q.startswith('SELECT id,request_id'):return Result(list(self.photos.values()))
  if q.startswith('SELECT p.body'):
   r=self.photos.get(args[0]);return Result([r] if r and self.requests[r['request_id']]['status']=='published' else [])
  if q.startswith('SELECT body FROM estate_photos'):
   r=self.photos.get(args[0]);return Result([r] if r else [])
  raise AssertionError(q)
def test():
 fake=FakeDB();app=Flask(__name__);app.secret_key='test';auth=[False]
 install(app,fake.connect,lambda:'token',lambda key,limit:True,lambda:auth[0]);c=app.test_client()
 for j,l in enumerate(LANGS):
  for kind in ['offer','search']:
   r=c.get('/real-estate/'+kind+'?lang='+l+'&type=garage&deal=rent&budget=8000')
   s=r.get_data(as_text=True);assert r.status_code==200 and FORM[j][22] in s and 'value="garage" selected' in s and 'value="8000"' in s
   assert 'name="photos"' in s if kind=='offer' else 'name="photos"' not in s
 assert c.get('/moderation/property').status_code==303
 payload=dict(csrf='token',name='Private Test',email='test@example.invalid',phone='+212600000000',role='owner',deal='rent',type='garage',area='Hivernage',address='PRIVATE ADDRESS',surface='20',price='2500',description='This is a fictional local mock test submission only',contact_consent='yes',publish_consent='yes',period='month',hide_price='yes')
 assert c.post('/real-estate/offer',data=payload).status_code==403
 h={'Origin':'http://localhost'}
 assert c.post('/real-estate/offer',data=dict(payload,publish_consent=''),headers=h).status_code==400
 im=Image.new('RGB',(64,64));b=io.BytesIO();im.save(b,'PNG');b.seek(0)
 r=c.post('/real-estate/offer',data=dict(payload,photos=(b,'test.png')),headers=h);assert r.status_code==200 and FORM[0][23] in r.get_data(as_text=True)
 i=next(iter(fake.requests));pid=next(iter(fake.photos));
 # Minimum viable submission: mobile number, a photo, consent, explicit type and transaction.
 img=io.BytesIO();Image.new('RGB',(16,16)).save(img,'PNG');img.seek(0)
 minimal=dict(csrf='token',name='',email='',phone='+212600000001',deal='sale',type='land',description='',publish_consent='yes',contact_consent='yes')
 r=c.post('/real-estate/offer',data=dict(minimal,photos=(img,'mock.png'),attr_land_use='commercial',attr_furnished='yes'),headers=h)
 assert r.status_code==200
 second=list(fake.requests.values())[1]['payload'];assert second['email']=='' and second['phone']=='+212600000001' and second['attributes']=={'land_use':'commercial'} and second['bedrooms'] is None
 # No contact method is rejected; no description or photo is rejected for an owner.
 assert c.post('/real-estate/offer',data=dict(minimal,phone='',description='test'),headers=h).status_code==400
 assert c.post('/real-estate/offer',data=minimal,headers=h).status_code==400
 # Keep fake extra row out of subsequent original tests.
 fake.requests.pop(list(fake.requests)[1]);fake.photos.pop(list(fake.photos)[1])
 assert c.get('/real-estate/listings').json=={'items':[]};assert c.get('/real-estate/photo/'+pid).status_code==404
 auth[0]=True
 assert c.get('/moderation/property').status_code==200
 assert c.post('/moderation/property',data=dict(csrf='token',id=i,status='published',public_area='Hivernage'),headers=h).status_code==400
 assert c.post('/moderation/property',data=dict(csrf='token',id=i,status='published',reviewed='yes',public_area='Hivernage',desc_fr='Garage de 20 m²'),headers=h).status_code==303
 r=c.get('/real-estate/listings',headers={'Origin':'https://guelizmarrakech.com'});x=r.json['items'][0];assert x['price'] is None and x['area']=='Hivernage' and x['photo']==pid and x['period']=='month'
 assert 'PRIVATE ADDRESS' not in r.get_data(as_text=True) and 'test@example.invalid' not in r.get_data(as_text=True) and x['description']==dict(fr='Garage de 20 m²',en='',ar='',es='')
 assert c.get('/real-estate/photo/'+pid).status_code==200
 assert c.get('/real-estate/search?ref='+i).status_code==200
 assert c.post('/real-estate/search',data=dict(payload,ref=i,type='villa'),headers=h).status_code==200
 assert len(fake.requests)==2 and list(fake.requests.values())[1]['payload']['type']=='garage'
 assert c.post('/moderation/property',data=dict(csrf='token',id=i,status='closed'),headers=h).status_code==303
 assert c.get('/real-estate/listings').json=={'items':[]} and c.get('/real-estate/photo/'+pid).status_code==404
 print('All four languages, eighteen types, private intake, CSRF, moderation, photo approval/withdrawal, hidden price, reference enquiry passed; no actual submissions.')
if __name__=='__main__':test()
