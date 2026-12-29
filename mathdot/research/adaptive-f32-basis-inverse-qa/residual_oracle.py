import struct,math,json
from fractions import Fraction
from collections import defaultdict
def f(x):return struct.unpack('<f',struct.pack('<I',int(x)))[0]
s=defaultdict(lambda:{'n':0,'residual_over_1e-3':0,'max_exact_rounded_residual':0.0,'max_condition_proxy':0.0})
for l in open('cases.txt'):
 r=l.split();fam=r[0];status=int(r[10])
 if status!=1:continue
 A=list(map(lambda x:Fraction(f(x)),r[1:10]));B=list(map(lambda x:Fraction(f(x)),r[11:20]))
 e=max(max(sum(abs(sum(X[i*3+k]*Y[k*3+j]for k in range(3))-(i==j))for j in range(3))for i in range(3))for X,Y in [(A,B),(B,A)])
 ca=max(sum(abs(A[i*3+j])for j in range(3))for i in range(3))
 cb=max(sum(abs(B[i*3+j])for j in range(3))for i in range(3))
 z=s[fam];z['n']+=1;z['residual_over_1e-3']+=e>Fraction(1,1000);z['max_exact_rounded_residual']=max(z['max_exact_rounded_residual'],float(e));z['max_condition_proxy']=max(z['max_condition_proxy'],float(ca*cb))
print(json.dumps(s,indent=2))
