"""Reproduce exact binary64 holder bounds from frozen Holder and verify with Fractions."""
from pathlib import Path
import sys,importlib.util,json,hashlib
from fractions import Fraction
import numpy as np
O=Path(__file__).resolve().parent;D=O.parent;sys.path.insert(0,str(D))
from free_holder import *
for f,s in [(D/"free_holder.py","b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"),(D/"side.py",SIDE_SHA),(D/"reference.py",REF_SHA),(D/"fixture-4.json",MESH_SHA)]:
    pin(f,s)
spec=importlib.util.spec_from_file_location("side",D/"side.py");side=importlib.util.module_from_spec(spec);spec.loader.exec_module(side)
r=side.load_reference(D/"reference.py");m=Holder(side,D/"fixture-4.json",r)
bb=m.bounds(np.zeros(3));data=np.concatenate((np.array(bb[:4],dtype="<f8"),*(np.asarray(v,dtype="<f8") for v in bb[4:])))
assert len(data)==652 
b=data.tobytes();assert hashlib.sha256(b).hexdigest()=="c95120154882262887e7aae772f1687577fa400b69f110f4cbbe797ad28c2b23"
f=Fraction.from_float
# Strict interior floor/finite box boundaries by exact binary64 rational comparison.
assert f(bb[0])> -f(.25)-f(CENTER) and f(bb[1])<f(.25)-f(CENTER)
assert f(bb[2])>-f(.25) and f(bb[3])<f(.25)
for j,k in enumerate(m.s.capxy):
    x=f(float(m.p.X.ravel()[k]))
    assert f(float(bb[4][j]))>x-f(1.10*R) and f(float(bb[5][j]))<x+f(1.10*R)
    assert f(float(bb[6][j]))>=x-f(.5*R) and f(float(bb[7][j]))<=x+f(.5*R)
dest=O/"holder-bounds-f64le.bin"
if dest.exists():assert dest.read_bytes()==b
else:dest.write_bytes(b)
print(json.dumps(dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),order=["xlo","xhi","ylo","yhi","caplo[162]","caphi[162]","smalllo[162]","smallhi[162]"],cap_tangential_order="cap index source order, x then y",format="little-endian IEEE binary64 no header",independent_fraction_bounds=True),indent=2))
