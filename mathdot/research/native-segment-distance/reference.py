from fractions import Fraction
from pathlib import Path
import math,random,struct,json,sys,statistics
d=Path(sys.argv[1]);mode=sys.argv[2]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def add(a,b):return [x+y for x,y in zip(a,b)]
def scale(a,t):return [x*t for x in a]
def clamp(x):return max(Fraction(0),min(Fraction(1),x))
def oracle(p):
 P=[list(map(Fraction.from_float,p[i:i+3])) for i in range(0,12,3)]
 u=sub(P[1],P[0]);v=sub(P[3],P[2]);r=sub(P[0],P[2])
 aa=dot(u,u);bb=dot(u,v);cc=dot(v,v);dd=dot(u,r);ee=dot(v,r);det=aa*cc-bb*bb
 pairs=[(Fraction(s),Fraction(t)) for s in (0,1) for t in (0,1)]
 if cc:
  for s in (0,1):pairs.append((Fraction(s),clamp((ee+s*bb)/cc)))
 if aa:
  for t in (0,1):pairs.append((clamp((t*bb-dd)/aa),Fraction(t)))
 if det>0:
  s=(bb*ee-cc*dd)/det;t=(aa*ee-bb*dd)/det
  if 0<=s<=1 and 0<=t<=1:pairs.append((s,t))
 return min(dot(w,w) for s,t in pairs for w in [sub(add(r,scale(u,s)),scale(v,t))])
def generate():
 rng=random.Random(562018)
 rows=[]
 fams=['random','cross','skew','almost_parallel','degenerate_point','coincident_endpoint','offset','near_endpoint','mixed_scale','collinear_overlap']
 for fam in fams:
  for k in range(40):
   ex=[-1000,-500,-100,0,50,100,500,1000][k%8]
   r=lambda:rng.randrange(-4096,4097)/1024
   if fam=='random':p=[[r(),r(),r()] for _ in range(4)]
   elif fam=='cross':
    L=ld=2**(k%20);p=[[0,0,0],[L,0,0],[0,-1,0],[L,1,0]]
   elif fam=='skew':
    L=2**(k%20);p=[[0,0,0],[L,0,0],[0,-1,.125],[L,1,.125]]
   elif fam=='almost_parallel':
    delta=2**(-(k%40+1));p=[[0,0,0],[1,0,0],[.125,delta,delta],[1.125,2*delta,delta]]
   elif fam=='degenerate_point':
    a=[r(),r(),r()];p=[a,a,[r(),r(),r()],[r(),r(),r()]]
   elif fam=='coincident_endpoint':
    a=[r(),r(),r()];p=[[r(),r(),r()],a,a,[r(),r(),r()]]
   elif fam=='offset':
    p=[[2**20+r(),-2**20+r(),2**20+r()] for _ in range(4)]
   elif fam=='near_endpoint':
    de=2**(-(k%30+1));p=[[0,0,0],[1,0,0],[1+de,de,0],[1+de,1,1]]
   elif fam=='mixed_scale':
    v=2**(-(k%60+1));p=[[0,0,0],[v,0,0],[0,v,1],[1,0,1]]
   else:p=[[0,0,0],[1,2,3],[.5,1,1.5],[2,4,6]]
   p=[math.ldexp(float(v),ex) for x in p for v in x]
   ab=math.ldexp(1e-7,ex) if k%3 else 0.
   rel=0. if k%3 else 1e-7
   rows.append({'family':fam,'p':p,'abs':ab,'rel':rel,'local':True,'must_ok':fam=='coincident_endpoint'})
 for L in [1.,10.,100.,1000.,10000.,100000.,1000000.]:
  for z in [0.,1.]:rows.append({'family':'native_witness','p':[0.,0.,0.,L,0.,0.,0.,-1.,z,L,1.,z],'abs':1e-7,'rel':0.,'local':True,'must_ok':True})
 # exact caller provenance false, pathological huge cancellation and invalid tolerance
 rows.append({'family':'unknown_provenance','p':[0.,0.,0.,1.,0.,0.,0.,-1.,0.,1.,1.,0.],'abs':1e-7,'rel':0.,'local':False,'must_ok':False})
 M=float.fromhex('0x1.fffffffffffffp+1022')
 rows.append({'family':'extreme_mixed','p':[0.,0.,0.,M,0.,0.,0.,1.,1.,M,-1.,1.],'abs':1e-6,'rel':1e-5,'local':True,'must_ok':False})
 return rows
if mode=='prepare':
 rows=generate();(d/'manifest.json').write_text(json.dumps(rows,separators=(',',':')))
 (d/'cases.bin').write_bytes(b''.join(struct.pack('<14dI',*r['p'],r['abs'],r['rel'],int(r['local'])) for r in rows))
 print(json.dumps({'cases':len(rows)}))
else:
 rows=json.loads((d/'manifest.json').read_text());got=json.loads((d/'results.json').read_text());assert len(rows)==len(got)
 groups={};miss=bad=must=invalid=accepted=refused=unsupported=0
 for i,(row,z) in enumerate(zip(rows,got)):
  a=z['result'];fam=row['family'];g=groups.setdefault(fam,{'n':0,'accepted':0,'refused':0,'unsupported':0,'invalid':0,'exact_miss':0,'routes':{}})
  g['n']+=1
  if a['ok']:g['accepted']+=1;accepted+=1
  elif a['status']=='REFUSED_TOLERANCE':g['refused']+=1;refused+=1
  elif a['status']=='UNSUPPORTED_ARITHMETIC':g['unsupported']+=1;unsupported+=1
  else:g['invalid']+=1;invalid+=1
  if row['must_ok'] and not a['ok']:must+=1
  if not row['local'] and a['status']!='INVALID_INPUT':bad+=1
  if a.get('candidate_count',0)>6 or a.get('certificate_count',0)>2:bad+=1
  if all(k in a for k in ('lower','upper','midpoint','radius')):
   lo,hi,m,rad=[Fraction.from_float(a[k]) for k in ('lower','upper','midpoint','radius')]
   true=oracle(row['p']);fail=not (0<=lo and lo*lo<=true<=hi*hi)
   miss+=int(fail);g['exact_miss']+=int(fail)
   if not lo<=m<=hi or max(m-lo,hi-m)>rad:bad+=1
   if a['ok'] and rad>Fraction.from_float(row['abs'])+Fraction.from_float(row['rel'])*lo:bad+=1
   g['routes'][a['route']]=g['routes'].get(a['route'],0)+1
 result={'cases':len(rows),'accepted':accepted,'refused_tolerance':refused,'unsupported':unsupported,'invalid':invalid,'exact_interval_misses':miss,'status_tolerance_cap_failures':bad,'must_accept_failures':must,'groups':groups}
 (d/'anonymous_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
 assert miss==bad==must==0
