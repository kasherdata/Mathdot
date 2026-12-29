"""CPU source-shaped fixed rows; actual R8 format/decoder not executed."""
import json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from witness import rough,route,simple,source,quantize
F=np.float32
rows=json.loads(Path('fixture.json').read_text())
active=zero=stale=oldbad=oldchanged=0;worst_ref=worst_adv=0.;new_sum=old_sum=0.
with np.errstate(all='ignore'):
    for q in rows:
        r=rough(np.array([q['code']]));h=np.array([q['h']],F);scale=F(q['scale']);W=q['W'];m=q['m'];ref=q['ref_lod']
        stable=float(route(r,h,W,m,simple)[0]);old=float(route(r,h,W,m,source)[0])
        a=bool((r>F(.001))&(r<F(.7)));active+=a
        assert a==(0<min(q['code'],255-q['code'])<=88)
        assert stable>=0 and stable<=scale and scale>=q['bound']
        e=abs(stable-ref);worst_ref=max(worst_ref,e);assert e<3e-5
        f,fc=quantize([stable],14);n,nc=quantize([stable],scale)
        f=float(f[0]);n=float(n[0]);fc=int(fc[0]);nc=int(nc[0])
        if h[0]==0 or not a:
            zero+=1;assert stable==0 and fc==nc==0
        if math.isfinite(old):
            o,oc=quantize([old],14);oldchanged+=int(oc[0])!=fc
        else:oldbad+=1
        err=abs(n-stable);fe=abs(f-stable);inc=err-fe
        worst_adv=max(worst_adv,inc);assert err<=float(scale)/510+3e-6 and fe<=14/510+3e-6 and inc<=2e-6
        new_sum+=err*err;old_sum+=fe*fe
        stale_scale=14 if scale==7 else 7;stale+=abs(nc/255*stale_scale-n)>.01
assert active>300 and zero>100 and stale>100 and new_sum<old_sum
print('rows',len(rows),'active',active,'zero',zero,'stale wrong',stale,'old nonfinite',oldbad,'old finite byte changes',oldchanged,'worst ref',worst_ref,'worst nested adverse',worst_adv,'fixed rms',math.sqrt(old_sum/len(rows)),'nested rms',math.sqrt(new_sum/len(rows)))
