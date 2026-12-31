import json,sys
from fractions import Fraction as F
import numpy as np
u=F(1,2**24);tol=2*u+u*u
def check(B):
 x,y,z=[[F(float(np.float32(v))) for v in q] for q in B]
 if z!=[0,0,1] or x[2]!=0 or y[2]!=0 or x[0]!=y[1] or x[1]!=-y[0]:return False,None
 err=abs(x[0]*x[0]+x[1]*x[1]-1)
 return err<=tol,err
j=json.loads(next(l for l in open(sys.argv[1]) if l.startswith('{')))
n=0;m=F(0)
for r in j['world_receipts']:
 for face in ['A','B']:
  ok,e=check(r[face]['basis']);assert ok;n+=1;m=max(m,e)
print('exact dyadic structured basis audit',n,'all pass; max norm error',float(m),'exact',str(m),'tol',float(tol))
for r in json.loads(next(l for l in open(sys.argv[2]) if l.startswith('['))):
 ok,e=check(r['A']['basis'])
 print(r['name'],'strict structure accepted',ok)
 assert ok==(r['name']=='ordinary')
