"""Stronger authored near-constant class metadata baseline, dynamic class colors."""
from witness import *
F=np.float32
def main():
    out={}
    for amplitude in [0,1e-4,1e-3,.005,.01,.03,.1,'root_stripe']:
        y,x=np.mgrid[0:N,0:N];u=(x+.5)/N;v=(y+.5)/N;m=((x%8)<4).astype(float)
        if amplitude=='root_stripe':
            n=np.where(m[...,None]>0,unit(np.stack([.55+.028*np.sin(2*np.pi*u),.03*np.cos(2*np.pi*v),np.full_like(u,.8)],axis=-1)),unit(np.stack([np.full_like(u,-.5),.15*np.sin(2*np.pi*v),np.full_like(u,.8)],axis=-1)))
        else:
            n=unit(np.stack([np.where(m>0,.6,-.5)+amplitude*np.sin(4*np.pi*u)*np.cos(2*np.pi*v),np.where(m>0,.1,.2)+amplitude*np.cos(6*np.pi*v),np.where(m>0,.9,.8)],axis=-1))
        vv=mips(phi(n));pp=mips(m[...,None]);jj=mips(m[...,None]*phi(n))
        v0=(phi(n)*(1-m[...,None])).sum((0,1))/(1-m).sum();v1=(phi(n)*m[...,None]).sum((0,1))/m.sum()
        h0=np.concatenate([[1],v0.astype(F).astype(float)]);h1=np.concatenate([[1],v1.astype(F).astype(float)])
        uv,lod=weights();_,_,L0,L=lights(Q);LF=np.column_stack([L0,L]);lenL=np.linalg.norm(LF,axis=-1)
        p=gather(pp,uv,lod)[:,0];V=gather(vv,uv,lod);J=gather(jj,uv,lod)
        d0q=rng.uniform(0,1,Q);d1q=rng.uniform(0,1,Q)
        A0=np.column_stack([1-p,V-J]);A1=np.column_stack([p,J])
        ref=d0q*scalar(LF,A0)+d1q*scalar(LF,A1)
        result={}
        for label,pm in [('half',[qhalf(x) for x in pp]),('R8_recursive',recursive_mask(m[...,None]))]:
            ph=gather(pm,uv,lod)[:,0];pred=d0q*(1-ph)*scalar(LF,np.broadcast_to(h0,LF.shape))+d1q*ph*scalar(LF,np.broadcast_to(h1,LF.shape))
            r0=[];r1=[]
            for P,Vv,Jj,Ph in zip(pp,vv,jj,pm):
                r0.append(halfup(np.linalg.norm(np.concatenate([1-P,Vv-Jj],axis=-1)-(1-Ph)*h0,axis=-1))[...,None])
                r1.append(halfup(np.linalg.norm(np.concatenate([P,Jj],axis=-1)-Ph*h1,axis=-1))[...,None])
            loc=lenL*(d0q*gather(r0,uv,lod)[:,0]+d1q*gather(r1,uv,lod)[:,0])
            gl=lenL*(d0q*np.interp(lod,np.arange(levels),[x.max() for x in r0])+d1q*np.interp(lod,np.arange(levels),[x.max() for x in r1]))
            rs=check_stats(ref,pred,loc);gs=check_stats(ref,pred,gl)
            assert rs['violations']==gs['violations']==0
            result[label]={'local':rs,'global':gs}
        out[str(amplitude)]=result;print(amplitude,result)
    Path('mask-only-results.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
