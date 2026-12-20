import pytest,math
from hypothesis import given,strategies as st
from drishti.alerts import decide
from drishti.conflict import conflict
from drishti.geometry import visibility,blocked,bus
from drishti.whatif import replay
@given(st.floats(),st.floats(),st.booleans())
def test_invariants(v,d,b):
 r=decide(d,v,(1,3),b)
 assert r['state'] in ('WARN','NO_ALERT','UNCERTAIN')
 if r['state']=='WARN':assert b and conflict(r['eta'],r['interval'],r['margin'])
 if not math.isfinite(v) or v<=0:assert r['state']=='UNCERTAIN'
@given(st.floats(0,30),st.floats(0,30))
def test_monotone(a,b):
 assert visibility(bus(min(a,b)),60,3)<=visibility(bus(max(a,b)),60,3)+1e-8
def test_invalid():
 assert replay([],bus(2)) is None
 for poly in ([],[(1,2)],[(1,2)]*3,[(math.nan,1),(1,2),(0,0)]):
  assert blocked((0,1),(0,0),poly) is None
 for x in (1e-18,1e16):
  assert isinstance(blocked((0,0),(x,x),bus(2)),bool)
 assert decide(3,1,[],True)['state']=='UNCERTAIN'
