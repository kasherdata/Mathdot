import csv, struct, math, json, hashlib
from pathlib import Path
import sys
if len(sys.argv)!=3: raise ValueError('usage: compare-past.py <quadrature-dir> <prior-bake-dir>')
root=Path(sys.argv[1])
prev=Path(sys.argv[2])
cases=json.loads((root/'cases.json').read_text())
q=list(struct.unpack('<2330d',(root/'converged_ref64.bin').read_bytes()))
f=list(struct.unpack('<2330d',(root/'finite_ref64.bin').read_bytes()))
a=list(struct.unpack('<2330f',(root/'ggx-quad-run3.bin').read_bytes()))
def stats(values,ref,lo,hi):
    errors=[max(abs(values[2*i]-ref[2*i]),abs(values[2*i+1]-ref[2*i+1])) for i in range(lo,hi)]
    worst=max(range(lo,hi),key=lambda i:errors[i-lo])
    return dict(count=hi-lo,worst=max(errors),mean=sum(errors)/len(errors),rms=math.sqrt(sum((values[i]-ref[i])**2 for i in range(lo*2,hi*2))/((hi-lo)*2)),worst_case=cases[worst],over1e_3=sum(e>.001 for e in errors),over1e_6=sum(e>1e-6 for e in errors))
out={'groups':{name:{'finite':stats(a,f,lo,hi),'oracle':stats(a,q,lo,hi)} for name,lo,hi in [('grid',0,1024),('stress',1024,1048),('held-out',1048,1165),('all',0,1165)]},'baselines':{}}
for name in ['32768','8192','compensated-2048','compensated-8192','compensated-32768','repeat-A1','repeat-B1']:
    p=prev/name/'ggx-vulkan.csv'
    rr=list(csv.DictReader(p.open()))
    assert len(rr)==1024 and all(int(r['x'])==i%32 and int(r['y'])==i//32 for i,r in enumerate(rr))
    b=[float(r[k]) for r in rr for k in ['A','B']]
    d=stats(b,q,0,1024)
    new=[max(abs(a[2*i]-q[2*i]),abs(a[2*i+1]-q[2*i+1])) for i in range(1024)]
    old=[max(abs(b[2*i]-q[2*i]),abs(b[2*i+1]-q[2*i+1])) for i in range(1024)]
    d['quad_better']=sum(x<y for x,y in zip(new,old)); d['quad_worse']=sum(x>y for x,y in zip(new,old)); d['quad_equal']=sum(x==y for x,y in zip(new,old));d['old_csv_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();out['baselines'][name]=d
print(json.dumps(out,separators=(',',':')))
