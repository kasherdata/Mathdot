"""Independent fraction and F32 storage-read arithmetic controls."""
from witness import *
F=np.float32
def gather_fraction(pyr,uv,lod,bits):
    if bits is None:return gather(pyr,uv,lod)
    step=(1<<bits)-1;floor=np.floor(lod);a=np.round((lod-floor)*step)/step
    lo=floor.astype(int);hi=np.minimum(lo+1,levels-1)
    out=np.zeros((len(uv),)+pyr[0].shape[2:])
    for j in range(levels):
        w=np.where(lo==j,1-a,0)+np.where(hi==j,a,0);sel=w>0
        if not np.any(sel):continue
        tex=pyr[j];sz=tex.shape[0];pos=uv[sel]*sz-.5;ij=np.floor(pos).astype(int);frac=np.round((pos-ij)*step)/step
        for dy in [0,1]:
            for dx in [0,1]:
                ii=(ij+[dx,dy])%sz;wf=w[sel]*(frac[:,0] if dx else 1-frac[:,0])*(frac[:,1] if dy else 1-frac[:,1])
                out[sel]+=tex[ii[:,1],ii[:,0]]*wf.reshape((-1,)+(1,)*(out.ndim-1))
    return out
def setup(fam):
    n,m=textures(fam);v=phi(n);pp=mips(m[...,None]);vv=mips(v);jj=mips(m[...,None]*v)
    v1=(v*m[...,None]).sum((0,1))/max(m.sum(),1);B=[j-pv*v1 for j,pv in zip(jj,pp)]
    mat=np.concatenate([b.reshape(-1,8) for b in B]);_,_,U=np.linalg.svd(mat,full_matrices=False);basis=U.T[:,:2]
    vh=v1.astype(F).astype(float);uh=basis.astype(F).astype(float)
    pm=[qhalf(x) for x in pp];Vh=[qhalf(x) for x in vv];Zh=[qhalf(b@basis) for b in B]
    Rj=[halfup(np.linalg.norm(np.concatenate([p-pq,j-(pq*vh+z@uh.T)],axis=-1),axis=-1))[...,None] for p,pq,j,z in zip(pp,pm,jj,Zh)]
    return pp,vv,jj,pm,Vh,Zh,Rj,vh,uh
def main():
    global rng
    result={}
    for fam in ['fixed_classes','coherent_stripe','correlated_random']:
        pp,vv,jj,pm,Vh,Zh,Rj,vh,uh=setup(fam)
        uv,ld=weights();_,_,L0,L=lights(Q);L0=L0.astype(F).astype(float);L=L.astype(F).astype(float)
        Df=float(F(D));df=float(F(d0));ep=np.full(8,2**-12);ep[5]=2**-11
        base_error=abs(df)*scalar(np.abs(L),np.broadcast_to(ep,L.shape));llen=np.linalg.norm(np.column_stack([L0,L]),axis=-1)
        ideal_p=gather(pp,uv,ld)[:,0];ideal_V=gather(vv,uv,ld);ideal_J=gather(jj,uv,ld)
        ideal=L0*(df+Df*ideal_p)+scalar(L,df*ideal_V+Df*ideal_J)
        stat={}
        for bits in [8,4]:
            p=gather_fraction(pp,uv,ld,bits)[:,0];V=gather_fraction(vv,uv,ld,bits);J=gather_fraction(jj,uv,ld,bits)
            ref=L0*(df+Df*p)+scalar(L,df*V+Df*J)
            ph=gather_fraction(pm,uv,ld,bits)[:,0];VF=gather_fraction(Vh,uv,ld,bits);z=gather_fraction(Zh,uv,ld,bits);r=gather_fraction(Rj,uv,ld,bits)[:,0]
            B=base_error+abs(Df)*llen*r
            pred=L0*(df+Df*ph)+scalar(L,df*VF+Df*(ph[:,None]*vh+z@uh.T))
            same=check_stats(ref,pred,B)
            different=check_stats(ideal,pred,B)
            # Tight *offline* actual footprint scalar difference, demonstrates missing separate term.
            footprint=np.abs(ideal-ref)
            safe=check_stats(ideal,pred,B+footprint)
            # Generic ideal weight L1 bound: trilinear shared floor supports x,y in each level, and lod.
            # For each fraction nearest rounding ≤.5/(2^bits−1), product-weight L1 ≤3/(2^bits−1).
            magn=max(abs(df),abs(df+Df))*(np.abs(L0)+scalar(np.abs(L),np.broadcast_to([1,1,1,1,1,2,1,1],L.shape)))
            generic=3/((1<<bits)-1)*magn
            assert np.all(footprint<=generic+1e-12)
            safe_generic=check_stats(ideal,pred,B+generic)
            # Mismatched hardware sampler fraction precision: p read from 4bit while moments/residual read8.
            p_mismatch=gather_fraction(pm,uv,ld,4)[:,0]
            wrong=L0*(df+Df*p_mismatch)+scalar(L,df*VF+Df*(p_mismatch[:,None]*vh+z@uh.T))
            mismatch=check_stats(ref,wrong,B) if bits==8 else None
            # F32 final-only texture read cast + computation with represented coeffs. Texture interpolation itself
            # exact weighted packed values here; unknown hardware fixed-point arithmetic NOT certified.
            p32=ph.astype(F);V32=VF.astype(F);z32=z.astype(F);l32=L.astype(F);l032=L0.astype(F);vh32=vh.astype(F);uh32=uh.astype(F)
            J32=(p32[:,None]*vh32+z32@uh32.T).astype(F)
            out32=(l032*(F(df)+F(Df)*p32)+np.sum(l32*(F(df)*V32+F(Df)*J32),axis=-1,dtype=F)).astype(F)
            # Gamma64 bound for straightforward binary32 sums/products and final read cast; normal finite.
            mag=np.abs(L0)*(abs(df)+abs(Df)*np.abs(ph))+abs(df)*scalar(np.abs(L),np.abs(VF))+abs(Df)*scalar(np.abs(L),np.abs(ph[:,None]*vh)+np.abs(z)@np.abs(uh).T)
            u=2**-24;gamma=64*u/(1-64*u);Rup=np.nextafter(r.astype(F),F(np.inf)).astype(float)
            b32=base_error+abs(Df)*llen*Rup+gamma*mag
            packed32=check_stats(ref,out32.astype(float),b32)
            assert same['violations']==safe['violations']==safe_generic['violations']==packed32['violations']==0
            stat[str(bits)]={'same_weights':same,'ideal_mismatch':different,'ideal_exact_offline_footprint':safe,'ideal_generic_bound':safe_generic,'same_weight_f32_final_cast':packed32,'max_footprint':float(footprint.max()),'mismatched_mask_4bit':mismatch}
        result[fam]=stat;print(fam,stat)
    Path('interpolation-results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
