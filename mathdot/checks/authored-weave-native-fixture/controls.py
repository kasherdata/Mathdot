"""Actual authored geometry negatives, no new table or engine edits."""
from generate import *
def run():
    E=fabric('silk');S=grid(E,64)
    pairs=[(v,l) for v,l in direction_set() if min(v[2],l[2])>.35][:32]
    planar=np.array([render_pair(E,S,v,l).mean(0) for v,l in pairs])
    for angle in [5,15,30,45]:
        out=[]
        for v,l in pairs:
            total=np.zeros(3);den=0.
            for sign in [-1,1]:
                a=np.deg2rad(sign*angle)
                R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
                vv=R.T@v;ll=R.T@l
                w=max(0.,vv[2]);den+=w
                if min(vv[2],ll[2])>0:total+=w*render_pair(E,S,vv,ll).mean(0)
            out.append(total/max(den,1e-12))
        out=np.array(out)
        print('two planar chart orientations independent, no mutual occlusion',angle,'pairs',len(pairs),
            'single central exact vs projected area local references',rel(planar,out) if 'rel' in globals() else np.linalg.norm(planar-out)/np.linalg.norm(out),flush=True)
    # Small authored patch near-field: full tile average vs actual 1/4-period square phase.
    for x,y in [(0.,0.),(.22,.22),(.68,.4),(1.2,.7)]:
        mask=(S['x']>=x)&(S['x']<x+.25)&(S['y']>=y)&(S['y']<y+.25)
        arr=np.array([render_pair(E,S,v,l)[mask].mean(0) for v,l in pairs])
        print('unresolved phase',x,y,'samples',mask.sum(),'full tile vs subpatch',np.linalg.norm(planar-arr)/np.linalg.norm(arr),flush=True)
    # Native exact anisotropic visibility vs reference; separate-rounded native FP16 is not claimed.
    rng=np.random.default_rng(234);mx=0.;ct=0
    for kind in ['silk','linen','velvet']:
        e=fabric(kind);s=grid(e,64)
        for v,l in pairs:
            nv=s['N']@v;nl=s['N']@l;tv=s['T']@v;tl=s['T']@l;bv=s['B']@v;bl=s['B']@l
            ok=(nv>1e-8)&(nl>1e-8)
            G=2/(smith_a(e,s,v)+smith_a(e,s,l))
            ref=G[ok]/(4*nv[ok]*nl[ok])
            # Native anisotropic visibility form from mathematical identity, no engine code imported.
            new=.5/(nl[ok]*np.sqrt((e.rough_t*tv[ok])**2+(e.rough_b*bv[ok])**2+nv[ok]**2)+nv[ok]*np.sqrt((e.rough_t*tl[ok])**2+(e.rough_b*bl[ok])**2+nl[ok]**2))
            mx=max(mx,np.max(abs(ref-new)/ref));ct+=len(ref)
    print('native-shaped anisotropic exact Smith visibility',ct,'max relative',mx,flush=True)
    for kind in ['silk','narrow','flat']:
        e=fabric(kind);s=grid(e,64);MM=mass_map(e,s,2);errors=[]
        for v,l in direction_set():
            if min(v[2],l[2])<.25:continue
            h=unit(v+l);r=ndf(e,s,h)@s['A']/len(s['A'])
            m=lookup(MM[2],MM[0],MM[1],h)
            errors.append(abs(m-r)/max(r,1e-20))
        print('2 degree packed mass bandwidth control',kind,len(errors),'mean/max relative',np.mean(errors),max(errors),flush=True)
if __name__=='__main__':run()
