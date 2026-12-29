#!/usr/bin/env python3
import sys,json,collections
from fractions import Fraction as F
def vec(x):return tuple(x)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cr(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def mat(m,v):return tuple(dot(m[i:i+3],v) for i in range(0,9,3))
def f(x):return F(float.fromhex(x))
n=0;refSignMismatch=0;outSigns=[0]*4;maxRel=[0.]*4;ref_nonpos=0
for l in open(sys.argv[1]):
 if not l.startswith("DYADIC "):continue
 z=l.split();soft=int(z[1]);a=list(map(f,z[2:-5]))
 ma,mb=a[:2];rA,rB,t=vec(a[2:5]),vec(a[5:8]),vec(a[8:11]);A,B=a[11:20],a[20:29]
 q=cr(rA,t);v=cr(rB,t)
 exact=ma+mb+dot(q,mat(A,q))+(0 if soft else dot(v,mat(B,v)))
 # Last token is decimal long-double reference, not parsed as hex.
 out=list(map(f,z[-5:-1]));ref=F(z[-1]);n+=1
 if (ref>0)!=(exact>0):refSignMismatch+=1
 if exact<=0:ref_nonpos+=1
 for j,x in enumerate(out):
  if (x>0)!=(exact>0):outSigns[j]+=1
  if exact!=0:maxRel[j]=max(maxRel[j],float(abs(x-exact)/abs(exact)))
print(json.dumps({"cases":n,"exact_stored_reference_nonpos":ref_nonpos,"long_double_sign_mismatches":refSignMismatch,"method_sign_mismatches":outSigns,"max_relative_error":maxRel},indent=2))
