"""Independent stricter near-rigid domain and native world pair arithmetic receipt.
Usage: PYTHONPATH=directory-containing-exact-world_guard_exact.py python strict_replay.py native-world-final.log near_basis.log
"""
import sys,json,hashlib,collections,math,time
from pathlib import Path
import world_guard_exact as g
def blob(path):
 raw=Path(path).read_bytes();return hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
assert blob(g.__file__)=='bbcc83dad819a2dbf190569b3ec721cf828d8cc5'
assert blob(g.w.__file__)=='e5a177f95904a4bbaabab7a3735ee377d7a426dd'
old_guard=g.proper_upright
def strict_guard(B):
 if not old_guard(B):return False
 x,y,z=list(map(g.fv,B))
 if x[2]!=0 or y[2]!=0 or z!=(0.,0.,1.) or x[0]!=y[1] or x[1]!=-y[0]:return False
 # Exact F32 planar rotation structure, norm tolerance just larger than exact component rounding error.
 return abs(x[0]*x[0]+x[1]*x[1]-1.)<=2*2**-24+2**-48
def read(path,prefix):return json.loads(next(l for l in open(path) if l.startswith(prefix)))
near=read(sys.argv[2],'[')
for r in near:
 st=g.status_for_emulated_clip(r)
 g.proper_upright=old_guard;out,p=g.source_world_candidate(r,st)
 g.proper_upright=strict_guard;out2,p2=g.source_world_candidate(r,st)
 print(r['name'],'native_hit',r['hit'],'old_pairs',r['pairs'],'old_guard',out,len(p),'strict_guard',out2,len(p2))
 assert bool(p2)==(r['name']=='ordinary')
j=read(sys.argv[1],'{');assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='18d2c582e063b3f0f4b82b72f7083f0d05c653e31ec99e20e52380de9ca5d747'
results=[];c=collections.Counter();maxerr=0.;start=time.monotonic()
g.proper_upright=strict_guard
for r in j['world_receipts']:
 r.update(feature_A='face',feature_B='face',precision='F32',with_margin=False)
 st=g.status_for_emulated_clip(r);assert st['completed'] and st['calls']==0
 for f in ['A','B']:
  x,y,z=list(map(g.fv,r[f]['basis']));assert strict_guard(r[f]['basis'])
  maxerr=max(maxerr,abs(x[0]*x[0]+x[1]*x[1]-1.))
 out,p=g.source_world_candidate(r,st)
 c[out]+=1;assert out=='recovered'
 results.append(dict(A=r['A']['world'],B=r['B']['world'],axis=r['axis'],planeA=r['A']['plane'],planeB=r['B']['plane'],pairs=p))
raw=json.dumps(results,separators=(',',':'))
Path('native_validate_input.json').write_text(raw)
print('strict replay',dict(c),'pairs',sum(len(r['pairs']) for r in results),'max norm error',maxerr,'receipt SHA256',hashlib.sha256(raw.encode()).hexdigest(),'seconds',time.monotonic()-start)
