"""Deterministic confidence and quarter-turn contract; no model download."""
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'community'))
from photo_orientation import decide,confirmed_angle,CONFIRMED
im=Image.new('RGB',(480,900))
def test(probs,expected):
 it=iter(probs);assert decide(lambda _:next(it),im)==expected
test([[.93,.02,.02,.03]],{'angle':0,'confident':True})
test([[.03,.92,.02,.03],[.93,.03,.02,.02]],{'angle':270,'confident':True})
test([[.03,.02,.02,.93],[.91,.03,.03,.03]],{'angle':90,'confident':True})
test([[.02,.03,.92,.03],[.93,.03,.02,.02]],{'angle':180,'confident':True})
test([[.0824,.8471,.0353,.0352],[.902,.031,.031,.036]],{'angle':270,'confident':True})
test([[.055,.098,.055,.792]],{'angle':0,'confident':False})
test([[.03,.92,.02,.03],[.05,.05,.87,.03]],{'angle':0,'confident':False})
test([[.25,.25,.25,.25]],{'angle':0,'confident':False})
pid=next(iter(CONFIRMED));assert confirmed_angle(pid,'le-68-bar-a-vin')==270;assert confirmed_angle(pid,'different-place') is None;assert confirmed_angle(pid,'le-68-bar-a-vin',b'wrong') is None
print('Confirmed conservative orientation, clockwise/counterclockwise mapping, upright and ambiguous abstention.')
