"""Fixed CPU oracle gates with ideal sampler and quantized fractions, no GPU."""
import numpy as np,json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from point import F,hybrid,cross_stable,raw,dot,comp_product_diff
f=json.loads(Path('fixture.json').read_text())
point=cap=refusals=old_bad=overhalf=0;maxpoint=0.;maxcross=0.;maxcap={0:0.,8:0.,4:0.};maxfilter={8:0.,4:0.}
with np.errstate(all='ignore'):
    for q in f['rows']:
        g=F(q['g']);a=abs(g);s=np.array([q['s']],F);v=np.array([q['v']],F)
        valid=np.all(np.isfinite(s)) and np.all(np.isfinite(v)) and abs(float(dot(s,s)[0])-1)<.00002 and abs(float(dot(v,v)[0])-1)<.00002 and a<1
        if q['mode']==1:
            L=f['layers'][q['layer']];valid=valid and F(L['a'])==a and F(L['alpha'])==F(q['alpha']) and L['revision']==q['revision']
        assert valid==q['valid']
        if not valid:refusals+=1;continue
        ref=q['ref']
        if q['mode']==0:
            point+=1;gg=np.array([g],F)
            old=float(raw(s,v,gg)[0]);cand=float(hybrid(s,v,gg)[0]);cr=float(cross_stable(s,v,gg,True)[0])
            err=abs(cand-ref)/ref;ec=abs(cr-ref)/ref;maxpoint=max(maxpoint,err);maxcross=max(maxcross,ec)
            assert np.isfinite(cand) and cand>0 and err<3e-5 and ec<3e-5
            old_bad+=not math.isfinite(old);overhalf+=cand>65504
            if a<=.990001:assert math.isfinite(old) and abs(old-ref)/ref<.012
        else:
            cap+=1;u=s if g>=0 else -s
            cross=np.stack([comp_product_diff(u[:,1],v[:,2],u[:,2],v[:,1]),comp_product_diff(u[:,2],v[:,0],u[:,0],v[:,2]),comp_product_diff(u[:,0],v[:,1],u[:,1],v[:,0])],axis=-1)
            theta=F(np.clip(np.arctan2(np.sqrt(dot(cross,cross))[0],dot(u,v)[0]),0,F(math.pi)))
            alpha=F(q['alpha']);x=F((theta-alpha)/(F(1)-a));ax=abs(x);z=F(np.sign(x)*np.log(ax+np.sqrt(F(1)+ax*ax)))
            coord=F(np.clip((z-F(L['edge_lo']))/(F(L['edge_hi'])-F(L['edge_lo'])),0,1));tx=F(coord*511)
            i=min(int(np.floor(tx)),510);frac=float(tx-i)
            codes=np.frombuffer(bytes.fromhex(L['hex']),dtype='<u2').astype(F)/F(65535)
            masses={}
            for bits in [0,8,4]:
                w=frac if not bits else round(frac*((1<<bits)-1))/((1<<bits)-1)
                sample=F(codes[i]*(1-w)+codes[i+1]*w);mass=float(np.exp(F(F(L['lo'])+F(L['span'])*sample)))
                err=abs(mass-ref)/ref;maxcap[bits]=max(maxcap[bits],err);masses[bits]=mass
                assert np.isfinite(mass) and mass>0 and err<.01
                if bits:maxfilter[bits]=max(maxfilter[bits],abs(mass-masses[0])/ref)
assert (point,cap,refusals)==(448,672,29)
assert maxfilter[8]<.007 and maxfilter[4]<.007
print('point',point,'cap',cap,'refusals',refusals,'source nonfinite',old_bad,'phase above half',overhalf,'max point',maxpoint,'max compensated',maxcross,'cap max',maxcap,'filter max',maxfilter)
