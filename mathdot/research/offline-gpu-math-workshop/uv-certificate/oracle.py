"""Independent arbitrary-precision checker. Stream fixed synthetic vectors from uv_cert --vectors."""
import csv, itertools, sys
counts=[0]*7; maxabs=0; n=0; gate_recover=0
for row in csv.reader(sys.stdin):
    if len(row)!=11: raise ValueError('bad row')
    g,*p,lo,hi,clo,chi=map(int,row)
    if not 0<=g<7 or len(p)!=6 or any(x<0 or x>65535 for x in p): raise ValueError('invalid encoded coordinate')
    intervals=[(max(0,2*x-1),min(131070,2*x+1)) for x in p]
    def det(z):
        a,b,c,d,e,f=z
        return a*d+c*f+e*b-b*c-d*e-f*a
    values=[det(z) for z in itertools.product(*intervals)]
    exact=(min(values),max(values))
    if exact!=(lo,hi) or not clo<=lo<=hi<=chi: raise AssertionError((p,exact,lo,hi,clo,chi))
    for k in range(3):
        z=[8*a+((n+3*j+k*5)%9)*(b-a) for j,(a,b) in enumerate(intervals)]
        d=det(z)
        if not 64*lo<=d<=64*hi: raise AssertionError('interior out of interval')
    maxabs=max(maxabs,abs(lo),abs(hi))
    gate_recover+=int((lo>0 or hi<0) and not (clo>0 or chi<0))
    counts[g]+=1;n+=1
if counts!=[4096]+[5000]*6: raise AssertionError(counts)
print(f'PY_BIGINT_PASS rows={n} corners={n*64} rationals={n*3} maxabs={maxabs} cheap_recovered={gate_recover}')

