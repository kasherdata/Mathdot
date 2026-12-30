"""Archive same original 64^2 wave/visibility direct coarse table and isolated hardware test bytes."""
import sys,json,base64,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'research'/'authored-weave-compact-conditional'))
from adaptive import *
from PIL import Image

def enc(x):return base64.b64encode(np.ascontiguousarray(x).tobytes()).decode()
def coord(v,l):
    h=unit(v+l);hz=h[2];rad=np.linalg.norm(h[:2]);a=np.arctan2(rad,hz)
    b=np.arctan2(h[1],h[0])%(2*np.pi) if rad>1e-8 else 0.
    T=np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),-np.sin(a)])
    B=np.array([-np.sin(b),np.cos(b),0.])
    x=v@T;y=v@B;z=np.clip(v@h,0,1);r=np.hypot(x,y)
    d=np.arctan2(r,z);p=np.arctan2(y,x)%np.pi if r>1e-7 else 0.
    dm=float(dmax(a,p))
    u=d/dm if dm>1e-12 else 1e9
    return h,np.rad2deg(a),np.rad2deg(b),u*90,np.rad2deg(p)

def index(z,arr,period=None):
    if period is None:
        i=np.clip(np.searchsorted(arr,z)-1,0,len(arr)-2);return int(i),int(i+1),float(np.clip((z-arr[i])/(arr[i+1]-arr[i]),0,1))
    t=z/(period/len(arr));n=np.floor(t);i=int(n)%len(arr);return i,(i+1)%len(arr),float(t-n)

def interp2(X,ax,ay,a,b,period,quant=False):
    i,j,f=index(a,ax);k,l,g=index(b,ay,period)
    if quant:f=np.round(f*256)/256;g=np.round(g*256)/256
    v00=X[i,k];v10=X[j,k];v01=X[i,l];v11=X[j,l]
    val=(1-f)*((1-g)*v00+g*v01)+f*((1-g)*v10+g*v11)
    # Conservative one whole subtexel per axis, per-channel max adjacent distances.
    allowance=(np.maximum(abs(v10-v00),abs(v11-v01))+np.maximum(abs(v01-v00),abs(v11-v10)))/256
    return val,allowance

def evaluate_table(E,tab,ax,MM,c,v,l,quant=False):
    h,a,b,u,p=c;ht,hp,dt,dp=ax
    i,j,x=index(u,dt);k,z,y=index(p,dp,180)
    vals=[];errs=[]
    for ii,jj in [(i,k),(i,z),(j,k),(j,z)]:
        val,err=interp2(tab[:,:,ii,jj],ht,hp,a,b,360,quant);vals.append(val);errs.append(err)
    q=(1-x)*((1-y)*vals[0]+y*vals[1])+x*((1-y)*vals[2]+y*vals[3])
    qerr=np.max(errs,axis=0)
    mass,dmass=interp2(MM[2],MM[0],MM[1],a,b,360,quant)
    F=fres(E,v,l,h)/(4*v[2])
    B=np.clip(q[0],0,1);rest=np.maximum(0,q[1:])
    rgb=F*mass*B+rest*l[2]
    bound=F*(dmass+mass*qerr[0])+l[2]*qerr[1:]
    return rgb,mass,B,rest,bound,dmass,qerr

def seam_pairs():
    # H-space physically valid chart probes, not arbitrary angles; stable pole and periodic wrap controls.
    pairs=[]
    for hth in [0.,.005,20.,55.]:
        for hp in [-.002,.002,359.998]:
            h=dvec(hth,hp);T,B=half_frame(h)
            for p in [.002,179.998]:
                t=.45*float(dmax(np.deg2rad(hth),np.deg2rad(p)))
                v=np.cos(t)*h+np.sin(t)*(np.cos(np.deg2rad(p))*T+np.sin(np.deg2rad(p))*B)
                l=np.cos(t)*h-np.sin(t)*(np.cos(np.deg2rad(p))*T+np.sin(np.deg2rad(p))*B);pairs.append((v,l))
    # identical directions exercise D pole; explicit reversed V/L pairs exercise reciprocity.
    for p in [0,45,180,359.998]:pairs.append((dvec(25,p),dvec(25,p)))
    pairs.extend([(l,v) for v,l in pairs[:12]])
    return pairs

def run():
    atlas=[];massatlas=[];queries=[];expected=[];quality=[];profiles=[]
    t,w=lagfit(6,128.)
    for id,kind in enumerate(['silk','linen','velvet']):
        E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);axes=grid_axes_warp()
        R,Q,M,mass,F=angle_table_warp(E,S,th,ph,A,axes);MM=mass_map(E,S,2)
        assert np.all(M), 'expected warped physical grid'
        # Exact previously selected 24,408-byte integer-stride layout (adaptive silk and coarse others).
        ax,rt,qt,mt=subsample(R,Q,M,axes,(3,3,2,2));assert np.all(mt)
        tab=np.concatenate([rt[...,None],qt],axis=2).reshape(tuple(map(len,ax))+(4,))
        # texture array layer order (u,phi_D) then rows Htheta, columns Hphi.
        atlas.append(tab.transpose(2,3,0,1,4).astype('<f2').reshape(len(ax[2])*len(ax[3]),len(ax[0]),len(ax[1]),4))
        massatlas.append(MM[2].astype('<f2'))
        profiles.append({'name':kind,'spec':E.spec,'rough_t':E.rough_t,'rough_b':E.rough_b,
            'native_perceptual_roughness':float((E.rough_t*E.rough_b)**.25),
            'native_anisotropy_rotated_tangent':float((1-min(E.rough_t,E.rough_b)/max(E.rough_t,E.rough_b))/.9)})
        old=half_table(E,S,th,ph,A,5,10);features,W=make_features(E,S,D,A,t);r0=16 if kind=='silk' else 8
        U=lowbasis(features,W,r0);C=(features@U).reshape(len(th),len(ph),len(t),U.shape[1]).astype(np.float16).astype(float)
        HH=htable(E,S,U,3);reps=rep_cache(E,S,clusters(S,8),A,th,ph,4)
        pairs=direction_set()+seam_pairs()+[(dvec(55,0),dvec(55,p)) for p in np.linspace(0,360,48,endpoint=False)]
        dat=[];raw=[]
        for j,(v,l) in enumerate(pairs):
            # Exact represented query bytes; normalize to unit vectors before fresh independent heightfield march.
            vf=v.astype('<f4');lf=l.astype('<f4');v=unit(vf.astype(float));l=unit(lf.astype(float))
            av=direction_factor(E,S,v);al=direction_factor(E,S,l);ref=render_pair(E,S,v,l,av,al).mean(0)
            h,dd,ff,spec,q,x,y=exact_spec(E,S,v,l,av,al,t,w)
            c=coord(v,l);guard=min(v[2],l[2])>=.25 and c[1]<=ax[0][-1]+1e-8 and c[3]<=90+1e-8
            base=render_pair(E,S,v,l,np.maximum(0,S['N']@v),np.maximum(0,S['N']@l)).mean(0)
            normal=np.array([[0.,0,1]]);tan=np.array([[1.,0,0]]);bit=np.array([[0.,1,0]])
            macro=local_brdf(E,normal,tan,bit,np.array([np.mean(S['C'],axis=0)]),v,l)[0]*l[2]
            oldsp,_=half_lookup(old,v,l);rest=rest_pred(E,reps,th,ph,v,l)
            da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);hm=hlookup(HH,h,U.shape[1]);gram=max(0,ff*np.sum(w*np.einsum('ki,ij,kj->k',da,hm,db)))+rest
            dat.append((v,l,h,spec,rest));raw.append((vf,lf,v,l,c,guard,ref,base,macro,oldsp+rest,gram))
        fitp,_=fitmacro(E,dat)
        sums=np.zeros(7);den=0.;nw=0.;nq=0;seam=[];sweep=[];ng=0
        for i,(vf,lf,v,l,c,guard,ref,base,macro,old,gram) in enumerate(raw):
            queries.append([[*vf,id],[*lf,E.spec],[1,1,1,0]])
            if not guard:
                expected.append([-1.]*3+[0]+[-1.]*8+[-1.]*3+[0.]*8);ng+=1;continue
            val,massq,b,rest,bnd,dm,qerr=evaluate_table(E,tab,ax,MM,c,v,l,False)
            hw,*_=evaluate_table(E,tab,ax,MM,c,v,l,True)
            pred=[val,hw,base,macro,old,gram,fitp[i]+dat[i][4]]
            errs=[np.sum((x-ref)**2) for x in pred]
            sums+=errs;den+=np.sum(ref*ref);nw=max(nw,np.max(np.abs(hw-val)/np.maximum(bnd+1e-7,1e-10)));nq+=1
            if i>=128 and i<128+len(seam_pairs()):seam.append([val,hw,ref])
            if i>=128+len(seam_pairs()):sweep.append([val,hw,ref])
            expected.append([*val,1,massq,b,*rest,0,0,0,*ref,*bnd,dm,*qerr])
        quality.append(np.sqrt(sums/den).tolist())
        print('PROFILE',kind,'valid',nq,'refused',ng,'bytes',atlas[-1].nbytes+massatlas[-1].nbytes,'shape',atlas[-1].shape,
            'L2 direct/hw8/normal/macro/oldhalf/gram/fitted+oldrest',quality[-1],
            'max simulated sampler allowance ratio',nw,flush=True)
        for label,rows in [('seam',seam),('sweep',sweep)]:
            r=np.array(rows);print(label,kind,len(rows),'direct/HW L2',np.linalg.norm(r[:,0]-r[:,2])/np.linalg.norm(r[:,2]),np.linalg.norm(r[:,1]-r[:,2])/np.linalg.norm(r[:,2]),flush=True)
    # explicit provenance/near/curved/narrow/flat/grazing/NaN/fractional-index checks.
    for P,Q,F in [([0,0,1,0],[0,0,1,.075],[0,1,1,0]),([0,0,1,0],[0,0,1,.075],[1,0,1,0]),
        ([0,0,1,0],[0,0,1,.075],[1,1,0,0]),([0,0,1,3],[0,0,1,.095],[1,1,1,0]),
        ([0,0,1,4],[0,0,1,.045],[1,1,1,0]),([0,0,1,.4],[0,0,1,.075],[1,1,1,0]),
        ([0,0,1,0],[0,0,1,.2],[1,1,1,0]),([.995,0,.1,0],[0,0,1,.075],[1,1,1,0]),
        ([float('nan'),0,1,0],[0,0,1,.075],[1,1,1,0]),([0,0,2,0],[0,0,1,.075],[1,1,1,0])]:
        queries.append([P,Q,F]);expected.append([-1.]*3+[0]+[-1.]*8+[-1.]*3+[0.]*8)
    print('DATA_BEGIN')
    print(json.dumps({'profiles':profiles,'query_count':len(queries),'quality':quality,'axes':[a.tolist() for a in ax],
        'direct_rgba16f':enc(np.concatenate(atlas,0)),'mass_r16f':enc(np.stack(massatlas)),
        'queries_f32':enc(np.array(queries,dtype='<f4')),'expected_f32':enc(np.array(expected,dtype='<f4'))},separators=(',',':')))
    print('DATA_END')
if __name__=='__main__':run()
