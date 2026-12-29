import csv,struct,sys
from fractions import Fraction
def f(b):return struct.unpack('<f',struct.pack('<I',int(b)))[0]
def q(b):return Fraction(f(b))
def row(x):
    lo=[q(x['lo'+c]) for c in 'xyz'];hi=[q(x['h'+c]) for c in 'xyz'];p=[q(x['f'+c]) for c in 'xyz'];d=[q(x['d'+c]) for c in 'xyz'];mn=mx=None;axis=None;near=None
    for i in range(3):
        if d[i]==0:
            if not lo[i]<=p[i]<=hi[i]:return False,False,None,None,None
            continue
        t0=(lo[i]-p[i])/d[i];t1=(hi[i]-p[i])/d[i];tlo,thi=sorted([t0,t1])
        if thi<0:return False,False,None,None,None
        if mn is None or tlo>=mn:mn=tlo;axis=i
        if mx is None or thi<mx:mx=thi
        if mn>mx:return False,False,None,None,None
    if axis is None:return True,True,0,-1,None
    pt=[p[i]+d[i]*mn for i in range(3)]
    return True,mn<0,axis,-1 if d[axis]>0 else 1,pt
n=bad=point=0;maxerr=0.0
for x in csv.DictReader(open(sys.argv[1] if len(sys.argv)>1 else 'held.csv')):
    h,ins,axis,sign,pt=row(x);n+=1
    if h!=bool(int(x['hit'])) or h and (ins!=bool(int(x['inside'])) or axis!=int(x['axis']) or sign!=int(x['sign'])):bad+=1
    if pt:
        a=[q(x['p'+c]) for c in 'xyz']
        for p,r in zip(a,pt):
            # compare to nearest binary32 of exact rational, round through double except midpoint risks
            want=struct.unpack('<f',struct.pack('<f',float(r)))[0]
            if float(p)!=want:point+=1
            maxerr=max(maxerr,float(abs(p-r)))
print('exact Fraction queries',n,'classification/inside/axis/sign disagreements',bad,'point nearest binary32 differences',point,'max_abs_output_error',maxerr)
assert bad==0
