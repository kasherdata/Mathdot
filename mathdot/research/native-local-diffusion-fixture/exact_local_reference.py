from pathlib import Path
from fractions import Fraction
import json,random,math,sys
def solve(ex):
 n=ex['n'];A=[[Fraction(0) for j in range(n)] for i in range(n)]
 m=list(map(Fraction.from_float,ex['mass']));b=list(map(Fraction.from_float,ex['rhs']));tau=Fraction.from_float(ex['tau'])
 for i in range(n):
  A[i][i]=m[i]
  for k in range(ex['rows'][i],ex['rows'][i+1]):
   j=ex['col'][k];c=tau*Fraction.from_float(ex['w'][k]);A[i][i]+=c;A[i][j]-=c
 for i in range(n):
  p=next(j for j in range(i,n) if A[j][i]);A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
  v=A[i][i];A[i]=[a/v for a in A[i]];b[i]/=v
  for j in range(n):
   if j==i:continue
   c=A[j][i]
   if c:
    A[j]=[a-c*x for a,x in zip(A[j],A[i])];b[j]-=c*b[i]
 return b
def generate(p):
 r=random.Random(20261228);cases=[]
 for family in ['local_point','local_cluster']:
  for i in range(16):
   n=r.randrange(24,40);edges=set((j,j+1) for j in range(n-1))
   for a in range(n):
    for b in range(a+1,n):
     if b-a==2 and r.random()<.15:edges.add((a,b))
   e={};scale=math.ldexp(1.,r.randint(-160,160)) if family=='wide_shared' else 1.
   scalar=lambda:math.ldexp(float(r.randint(1,31)),r.randint(-170,170)) if family=='extreme' else scale*r.randint(1,256)/128
   mass=[scalar() for _ in range(n)]
   for u,v in sorted(edges):e[u,v]=scalar()
   adj=[[] for _ in range(n)]
   for (u,v),w in e.items():adj[u].append((v,w));adj[v].append((u,w))
   rows=[0];col=[];w=[]
   for a in adj:
    a.sort()
    for v,z in a:col.append(v);w.append(z)
    rows.append(len(col))
   tau=math.ldexp(float(r.randint(1,5)),r.randint(-30,30)) if family=='extreme' else (r.randint(1,80)/64)
   rhs=[m*(r.randint(-64,64)/64) for m in mass]
   if family=='mixed_sign':rhs=[m*(-1 if j%2 else 1)*(1+r.randint(0,64)/64) for j,m in enumerate(mass)]
   if i%5==0: rhs=[rhs[j] if j==0 else 0. for j in range(n)]
   tau=.08 if family=='local_point' else .10
   start=n//2
   rhs=[mass[j]*(1. if j==start else -.5 if j==start-1 else .75 if j==start+1 else 0.) if family=='local_cluster' else mass[j]*(1. if j==start else 0.) for j in range(n)]
   tol=1e-4
   cases.append({'family':family,'n':n,'rows':rows,'col':col,'w':w,'mass':mass,'tau':tau,'rhs':rhs,'tol':tol})
 with (p/'exact_input.json').open('x') as f:json.dump(cases,f,separators=(',',':'))
 print('generated',len(cases))
def check(p):
 cases=json.loads((p/'exact_input.json').read_text());obs=json.loads((p/'exact_output.json').read_text())
 assert len(cases)==len(obs)
 out={};bad=[]
 for i,(c,o) in enumerate(zip(cases,obs)):
  group=out.setdefault(c['family'],{'cases':0,'success':0,'refused':0,'max_bound':0.,'max_error':0.,'violations':0,'routes':{}})
  group['cases']+=1
  if not o['ok']:
   group['refused']+=1
   if 'solution'in o:bad.append((i,'partial result'))
   continue
  group['success']+=1
  group['routes'][o['route']]=group['routes'].get(o['route'],0)+1
  exact=solve(c);x=list(map(Fraction.from_float,o['solution']));bound=Fraction.from_float(o['error_bound'])
  err=max(abs(a-b) for a,b in zip(exact,x))
  group['max_bound']=max(group['max_bound'],float(bound));group['max_error']=max(group['max_error'],float(err))
  if err>bound or bound>Fraction.from_float(c['tol']):bad.append((i,'exact bound violation',float(err),float(bound)));group['violations']+=1
 print(json.dumps({'groups':out,'violations':bad},indent=2))
 if bad:raise SystemExit(1)
if __name__=='__main__':
 p=Path(sys.argv[2])
 (generate if sys.argv[1]=='prepare' else check)(p)
