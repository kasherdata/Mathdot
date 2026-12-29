import csv, math, sys, json
from decimal import Decimal as D, getcontext
getcontext().prec=100
def oracle(img,N,modes):
 d=max(n for n,m in modes)
 # Exact analytic integration in x,y, bivariate power moments, Decimal100 evaluation.
 coords=[D(7)*(2*i-N)/(10*N) for i in range(N+1)]
 W=[[(coords[i+1]**(p+1)-coords[i]**(p+1))/(p+1) for p in range(d+1)] for i in range(N)]
 M=[[D(0) for q in range(d+1)] for p in range(d+1)]
 for y in range(N):
  r=[sum(D(img[y*N+x])/255*W[x][p] for x in range(N) if img[y*N+x]) for p in range(d+1)]
  for p in range(d+1):
   for q in range(d+1-p): M[p][q]+=r[p]*W[y][q]
 out={}
 for n,m in modes:
  re=im=D(0);K=(n-m)//2
  for s in range(K+1):
   k=K-s;c=(-1)**s*math.comb(n-s,s)*math.comb(n-2*s,K-s)
   for j in range(m+1):
    for t in range(k+1):
     a=c*math.comb(m,j)*math.comb(k,t)
     z=a*M[m-j+2*(k-t)][j+2*t]
     if j%4==0:re+=z
     elif j%4==1:im-=z
     elif j%4==2:re-=z
     else:im+=z
  out[(n,m)]=(re,im)
 return out
def error(a,b):return float(((D(a[0])-b[0])**2+(D(a[1])-b[1])**2).sqrt())
lines=open(sys.argv[1]).read().splitlines()
start=lines.index('HIGH_ORDER')
rows=[]; masks={}
for row in lines[start+1:]:
 p=row.split(',')
 if p[0]=='MASK': masks[p[1]]=list(map(int,p[2].rstrip(';').split(';')))
 else:rows.append(p)
modes=sorted({(int(r[1]),int(r[2])) for r in rows})
allres=[];refs={}
for f,img in masks.items():refs[f]=oracle(img,32,modes)
for r in rows:
 f,n,m=r[:3]; mode=int(n),int(m);v=refs[f][mode]
 allres.append(dict(family=f,n=mode[0],m=mode[1],ref=[str(x) for x in v],double_runs=error(r[3:5],v),double_edge=error(r[5:7],v),longdouble_runs=error(r[7:9],v),longdouble_edge=error(r[9:11],v)))
# Exact 90-degree rotation and reflection: magnitudes cannot distinguish mirror images.
img=masks['cutout'];N=32;rot=[img[(N-1-x)*N+y] for y in range(N) for x in range(N)];mirror=[img[y*N+N-1-x] for y in range(N) for x in range(N)]
small=[(n,m) for n in range(9) for m in range(n%2,n+1,2)]
o=oracle(img,N,small);r=oracle(rot,N,small);m=oracle(mirror,N,small)
def cmag(x):return (x[0]**2+x[1]**2).sqrt()
rotation=max(abs(cmag(o[k])-cmag(r[k])) for k in small)
reflection=max(abs(cmag(o[k])-cmag(m[k])) for k in small)
inter=sum(1 for a,b in zip(img,mirror) if a and b);union=sum(1 for a,b in zip(img,mirror) if a or b)
# Independent analytic zeroth moment: mask area (unnormalized).
area_error=max(abs(oracle(v,N,[(0,0)])[(0,0)][0]-D(sum(v))/255*(D('1.4')/N)**2) for v in masks.values())
print(json.dumps(dict(high_order=allres,rotationMagnitudeMax=str(rotation),reflectionMagnitudeMax=str(reflection),mirrorIoU=inter/union,areaOracleMax=str(area_error)),indent=2))
