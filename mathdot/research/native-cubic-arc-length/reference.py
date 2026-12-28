from pathlib import Path
from fractions import Fraction
from math import isfinite,isqrt,ldexp
import random,struct,json,sys,statistics,time
d=Path(sys.argv[1]);mode=sys.argv[2]
B=128; MAXD=22; CAP=400000
def flatten(p):return [float(x) for point in p for x in point]
def fresh_cases():
 rng=random.Random(9185724); rows=[]
 families=['axis_line','integer_line','gentle','arch','zigzag','loop','reversal','random','offset','near_collinear']
 for fam in families:
  for k in range(8):
   scale=[-500,0,500,1,-20,20,100,-100][k]
   r=lambda: rng.randrange(-1024,1025)/1024
   p0=[0,0,0];p3=[1,0,0]
   if fam=='axis_line':p=[[0,0,0],[.25,0,0],[.75,0,0],[1,0,0]]
   elif fam=='integer_line':p=[[0,0,0],[1,2,-3],[2,4,-6],[3,6,-9]]
   elif fam=='gentle':p=[p0,[.25,.015*r(),.015*r()],[.75,.015*r(),.015*r()],p3]
   elif fam=='arch':p=[p0,[0,1+.25*r(),.25*r()],[1,1+.25*r(),.25*r()],p3]
   elif fam=='zigzag':p=[p0,[.2,.8*r(),.8],[.8,-.8*r(),-.8],p3]
   elif fam=='loop':p=[p0,[1,.7+.2*r(),.2*r()],[-1,.7+.2*r(),-.2*r()],p0]
   elif fam=='reversal':p=[p0,[1+.2*r(),0,0],[-1+.2*r(),0,0],p0]
   elif fam=='random':p=[[r(),r(),r()] for _ in range(4)]
   elif fam=='offset':p=[[2**20+r(),-2**20+r(),2**20+r()] for _ in range(4)]
   else:p=[p0,[.3,r()/1024,r()/1024],[.6,r()/1024,r()/1024],p3]
   # All the oracle arithmetic below uses exact actual binary64 coordinates,
   # even when decimal constants or offsets were rounded before the call.
   p=[ldexp(x,scale) for x in flatten(p)]
   tol=ldexp(1e-5 if k%2==0 else 1e-3,scale)
   for projected in [False,True]:
    rows.append({'family':fam,'group':f'{fam}_{k}','p':p,'abs':tol,'rel':0.,'local':True,'depth':20,'cap':20001,'projected':projected,'expect':'OK'})
 loop=flatten([[0,0,0],[1,1,0],[-1,1,0],[0,0,0]])
 def add(label,p,ab,rel,local,depth,cap,exp):
  rows.append({'family':label,'group':label,'p':p,'abs':ab,'rel':rel,'local':local,'depth':depth,'cap':cap,'projected':True,'expect':exp})
 for k in [-1000,1000]:
  add(f'extreme_{k}',[ldexp(v,k) for v in loop],0.,1e-5,True,20,20001,'OK')
 add('bad_provenance',loop,1e-5,0.,False,20,20001,'NOT_OK')
 add('depth_cap',loop,1e-12,0.,True,0,20001,'NOT_OK')
 add('node_cap',loop,1e-12,0.,True,20,1,'NOT_OK')
 add('exact_point',[1e300,1,0]*4,0.,0.,True,20,20001,'OK')
 sub=ldexp(1.,-1074)
 add('subnormal_loose',[0.,0.,0.,0.,0.,0.,sub,0.,0.,sub,0.,0.],1e-300,0.,True,20,20001,'EITHER')
 add('subnormal_strict',[0.,0.,0.,0.,0.,0.,sub,0.,0.,sub,0.,0.],0.,1e-7,True,20,20001,'NOT_OK')
 add('overflow_line',[-1e308,0.,0.,-1e308,0.,0.,1e308,0.,0.,1e308,0.,0.],0.,1e-5,True,20,20001,'NOT_OK')
 add('collapsed_unknown',[x+2**54 for x in loop],1e-5,0.,False,20,20001,'NOT_OK')
 add('collapsed_asserted_local',[x+2**54 for x in loop],0.,0.,True,20,20001,'OK')
 return rows
def sdyad(p):
 den=max(x.as_integer_ratio()[1].bit_length()-1 for x in p)
 raw=[x.as_integer_ratio() for x in p]
 Z=[n<<(den-(d.bit_length()-1)) for n,d in raw]
 origin=Z[:3];Z=[z-origin[i%3] for i,z in enumerate(Z)]
 return [Z[3*i:3*i+3] for i in range(4)],den
def dist(a,b):
 v=sum((x-y)**2 for x,y in zip(a,b));z=v<<(2*B);k=isqrt(z)
 return k,k+int(k*k!=z)
def exact_line(p):
 d=[b-a for a,b in zip(p[0],p[3])]
 if all(x==0 for x in d):return all(x==p[0] for x in p)
 j=next(j for j,z in enumerate(d) if z)
 for a,b in zip(p,p[1:]):
  u=[y-x for x,y in zip(a,b)]
  if u[j]*d[j]<0:return False
  if any(u[k]*d[j]!=u[j]*d[k] for k in range(3)):return False
 return True
def split(p):
 a,b,c,d=p
 def row(co):return [sum(x[j]*w for x,w in zip(p,co)) for j in range(3)]
 return [row([8,0,0,0]),row([4,4,0,0]),row([2,4,2,0]),row([1,3,3,1])],[row([1,3,3,1]),row([0,2,4,2]),row([0,0,4,4]),row([0,0,0,8])]
def oracle(points,target):
 p,den=sdyad(points)
 if exact_line(p):
  lo,hi=dist(p[0],p[-1]);return Fraction(lo,1<<(den+B)),Fraction(hi,1<<(den+B)),1,True
 # exact chord lower and polygon upper on dyadic control subdivision.
 # use max depth global common denominator, and split absolute error budget.
 tn,td=target.numerator,target.denominator;scale=den+B+3*MAXD
 stack=[(p,0)];low=high=nodes=0;complete=True
 while stack:
  q,dep=stack.pop();nodes+=1
  lo,_=dist(q[0],q[3]);hi=sum(dist(a,b)[1] for a,b in zip(q,q[1:]))
  okay=(hi-lo)*td <= tn*(1<<(den+B+2*dep))
  if okay or dep>=MAXD or nodes+len(stack)+2>=CAP:
   complete=complete and okay
   low+=lo<<(3*(MAXD-dep));high+=hi<<(3*(MAXD-dep))
  else:
   a,b=split(q);stack.append((b,dep+1));stack.append((a,dep+1))
 return Fraction(low,1<<scale),Fraction(high,1<<scale),nodes,complete
if mode=='prepare':
 rows=fresh_cases()
 (d/'manifest.json').write_text(json.dumps(rows,separators=(',',':')))
 (d/'cases.bin').write_bytes(b''.join(struct.pack('<14d4I',*r['p'],r['abs'],r['rel'],int(r['local']),r['depth'],r['cap'],int(r['projected'])) for r in rows))
 print(json.dumps({'cases':len(rows),'fresh_pairs':80}))
elif mode=='verify':
 rows=json.loads((d/'manifest.json').read_text());got=json.loads((d/'results.json').read_text())
 assert len(rows)==len(got)
 groups={}
 for i,r in enumerate(rows):groups.setdefault(r['group'],[]).append(i)
 count=0;contain=overlap_only=miss=0;oracle_nodes=0;refused=0;expected_mismatch=0;node_cap_bad=0;tol_bad=0
 data=[];group_stats={}
 for group,idxs in groups.items():
  r=rows[idxs[0]];z=[got[i]['result'] for i in idxs]
  for i,a in zip(idxs,z):
   exp=rows[i]['expect']
   if exp=='OK' and not a['ok'] or exp=='NOT_OK' and a['ok']:expected_mismatch+=1
   if a.get('nodes',0)>rows[i]['cap']:node_cap_bad+=1
   if a['ok'] and 'lower' in a:
    l,h,m,rad=map(Fraction.from_float,[a['lower'],a['upper'],a['midpoint'],a['radius']])
    budget=Fraction.from_float(rows[i]['abs'])+Fraction.from_float(rows[i]['rel'])*l
    if not l<=m<=h or max(m-l,h-m)>rad or rad>budget:tol_bad+=1
   if not a['ok']:refused+=1
  good=[a for a in z if a.get('ok') and all(x in a for x in ('lower','upper'))]
  if not good:continue
  widths=[Fraction.from_float(a['upper'])-Fraction.from_float(a['lower']) for a in good]
  positive=[x for x in widths if x>0]
  target=min(positive)/32 if positive else Fraction(1,1<<1100)
  lo,hi,n,complete=oracle(r['p'],target);oracle_nodes+=n
  for i,a in zip(idxs,z):
   if not a.get('ok'):continue
   l=Fraction.from_float(a['lower']);h=Fraction.from_float(a['upper']);count+=1
   full=l<=lo<=hi<=h
   cross=not(hi<l or lo>h)
   contain+=int(full);overlap_only+=int(cross and not full);miss+=int(not cross)
   if not full:data.append({'group':group,'i':i,'full':full,'overlap':cross,'oracle_nodes':n,'complete':complete})
   if len(idxs)==2:
    s=group_stats.setdefault('projected' if rows[i]['projected'] else 'base',{'nodes':0,'usec':[],'n':0})
    s['nodes']+=a['nodes'];s['usec'].append(got[i]['usec']);s['n']+=1
 for s in group_stats.values():
  s['median_usec']=statistics.median(s.pop('usec'))
 result={'cases':len(rows),'accepted_checked':count,'independent_reference_contained':contain,'overlap_only':overlap_only,'disjoint_misses':miss,'oracle_nodes':oracle_nodes,'refused':refused,'expected_mismatches':expected_mismatch,'node_cap_bad':node_cap_bad,'tolerance_invariant_bad':tol_bad,'pair_metrics':group_stats,'noncontainment':data}
 (d/'anonymous_results.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result))
 assert miss==expected_mismatch==node_cap_bad==tol_bad==0
