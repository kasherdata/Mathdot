"""Two-interface dielectric intensity correlation, synthetic virtual scene only.
CPU F64, original implementation; no native renderer or real device design.
"""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
rng=np.random.default_rng(4781)
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-300)
def dot(a,b):return np.sum(a*b,axis=-1)
def trace(d,n,ni,nt):
    ca=-dot(d,n);eta=ni/nt
    k=1-eta*eta*(1-ca*ca);cb=np.sqrt(np.maximum(0,k))
    out=eta*np.asarray(d)+(eta*ca-cb)[...,None]*n
    ok=(ca>0)&(k>0)
    rs=np.divide(ni*ca-nt*cb,ni*ca+nt*cb,out=np.zeros_like(ca),where=abs(ni*ca+nt*cb)>1e-30)
    rp=np.divide(nt*ca-ni*cb,nt*ca+ni*cb,out=np.zeros_like(ca),where=abs(nt*ca+ni*cb)>1e-30)
    R=np.stack((rs*rs,rp*rp),axis=-1)
    R=np.where(ok[...,None],R,1.)
    return out,R,ok,ca,cb
def pair(d1,n1,d2,n2,R1,R2):
    s1=unit(np.cross(d1,n1));s2=unit(np.cross(d2,n2))
    c2=np.clip(dot(s1,s2)**2,0,1)
    T1=1-R1;T2=1-R2
    scalar=np.mean(T1,axis=-1)*np.mean(T2,axis=-1)
    delta=(T1[...,0]-T1[...,1])*(T2[...,0]-T2[...,1])*(2*c2-1)/4
    return scalar,scalar+delta,delta
def independent(d1,n1,d2,n2,ni,ng,no,ca1,cb1,ca2,cb2):
    # Independent power-normalized electric field amplitudes using boundary
    # coefficients, two orthogonal incident basis vectors separately.
    t1s=2*ni*ca1/(ni*ca1+ng*cb1)
    t1p=2*ni*ca1/(ng*ca1+ni*cb1)
    t2s=2*ng*ca2/(ng*ca2+no*cb2)
    t2p=2*ng*ca2/(no*ca2+ng*cb2)
    flux1=ng*cb1/(ni*ca1);flux2=no*cb2/(ng*ca2)
    e1s=t1s*np.sqrt(flux1);e1p=t1p*np.sqrt(flux1)
    e2s=t2s*np.sqrt(flux2);e2p=t2p*np.sqrt(flux2)
    a=unit(np.cross(d1,n1));b=unit(np.cross(d2,a))
    c=unit(np.cross(d2,n2));e=unit(np.cross(d2,c))
    # For first pure s and p, project onto second input axes and propagate.
    return .5*((e1s*dot(a,c)*e2s)**2+(e1s*dot(a,e)*e2p)**2+(e1p*dot(b,c)*e2s)**2+(e1p*dot(b,e)*e2p)**2)

def checks():
    m=100000
    d=unit(rng.normal(size=(m,3)));n1=unit(rng.normal(size=(m,3)))
    n1=np.where((dot(d,n1)>0)[:,None],-n1,n1)
    g=rng.uniform(1.1,2.4,m)
    # trace accepts scalar n in render; vector n needs explicitly expand eta.
    # Loop only grouped constant material to retain vectorized equations.
    rows=[]
    for n in [1.1,1.33,1.5,1.8,2.4]:
        a,b,ok,c1,b1=trace(d,n1,1.,n)
        n2=unit(rng.normal(size=(m,3)))
        n2=np.where((dot(a,n2)>0)[:,None],-n2,n2)
        q,R2,ok2,c2,b2=trace(a,n2,n,1.)
        # first interface reflected power independently, second reflected part
        # of the first transmitted branch correlated and conserves energy.
        base,true,delta=pair(d,n1,a,n2,b,R2)
        v=ok&ok2
        j=independent(d[v],n1[v],a[v],n2[v],1.,n,1.,c1[v],b1[v],c2[v],b2[v])
        rt=np.mean(1-b,axis=-1)*np.mean(R2,axis=-1)-delta
        conservation=np.mean(b,axis=-1)+true+rt
        assert np.max(np.abs(conservation-1))<1e-14
        assert np.max(np.abs(true[v]-j))<1e-13
        assert np.min(true)>-1e-12 and np.min(rt)>-1e-12
        absolute=np.abs(delta[v]);rel=absolute/np.maximum(true[v],1e-20)
        # Report physically visible power threshold, not tiny denominator only.
        keep=v & (true>.05)
        rows.append(dict(ior=n,valid=int(v.sum()),TIR_or_invalid=int((~v).sum()),max_jones=float(np.max(np.abs(true[v]-j))),energy_max=float(np.max(abs(conservation-1))),mean_abs=float(absolute.mean()),p95_abs=float(np.quantile(absolute,.95)),max_abs=float(absolute.max()),visible_relative_p95=float(np.quantile(abs(delta[keep])/true[keep],.95)),visible_relative_max=float(np.max(abs(delta[keep])/true[keep])),positive=int(np.sum(delta[v]>0)),negative=int(np.sum(delta[v]<0))))
    # Exact special cases: aligned incidence planes produce positive correction;
    # perpendicular planes negative at same contrast, 45deg zero.
    R1=np.array([.3,.04]);R2=np.array([.38,.02]);T1=1-R1;T2=1-R2
    pred=[float(np.mean(T1)*np.mean(T2)+(T1[0]-T1[1])*(T2[0]-T2[1])*np.cos(2*a)/4) for a in [0,np.pi/4,np.pi/2]]
    return dict(rows=rows,ideal_axis_controls=pred)

W,H=288,192
xx,yy=np.meshgrid(np.linspace(-1,1,W),np.linspace(-1,1,H))
D=unit(np.stack([.19*xx,.13*yy,np.ones_like(xx)],axis=-1))
def room(lam,p):
    # Actual background hit location on virtual matte patterned wall.
    x,y=p[...,0],p[...,1]
    line=(np.mod(x+.5,.5)<.025)|(np.mod(y+.5,.5)<.025)
    # Three smooth authored spectral pigments, not measured material.
    color=np.where(np.sin(3*x)*np.cos(3*y)>.25,.35+.65*np.exp(-((lam-610)/85)**2),.35+.65*np.exp(-((lam-475)/82)**2))
    stone=.75+.1*np.sin(13*x+7*y)+.06*np.sin(61*x-17*y)
    return np.where(line,.12,stone*color)
def sky(lam,r):
    # Actual direction-dependent virtual environment used by front reflection.
    return (.12+.46*np.maximum(r[...,1],0)+.1*np.exp(-((lam-460)/100)**2))
def render(theta,observer):
    ang=np.deg2rad(theta);N=np.array([-np.sin(ang),0,-np.cos(ang)])
    center=np.array([0.,0,2.]); U=np.array([np.cos(ang),0,-np.sin(ang)]); V=np.array([0.,1.,0.])
    # Finite virtual pane, virtual opaque perimeter; no fabricated design.
    h=dot(D,N);t=np.divide(dot(center,N),h,out=np.zeros_like(h),where=np.abs(h)>1e-8)
    e=t[...,None]*D;u=dot(e-center,U);v=dot(e-center,V)
    front=(t>0)&(h<0)&(abs(u)<2.2)&(abs(v)<1.5)
    backing=center-.08*N
    wall0=D*(5.5/D[...,2])[...,None]
    rr=D-2*dot(D,N)[...,None]*N
    raw=np.zeros((H,W,3));true=np.zeros_like(raw);scalar=np.zeros_like(raw);tr_true=np.zeros_like(raw);tr_scalar=np.zeros_like(raw)
    valid_all=np.zeros((H,W),bool);I0=0.
    for lam,w in observer:
        n=1.48+.012*(550/lam)**2
        d,R1,ok,c1,b1=trace(D,N,1.,n)
        dt=np.divide(dot(backing-e,N),dot(d,N),out=np.zeros_like(h),where=np.abs(dot(d,N))>1e-8)
        xb=e+dt[...,None]*d;u2=dot(xb-backing,U);v2=dot(xb-backing,V)
        out,R2,ok2,c2,b2=trace(d,N,n,1.)
        good=front&ok&ok2&(dt>0)&(abs(u2)<2.2)&(abs(v2)<1.5)&(out[...,2]>0)
        hit=xb+out*np.divide(5.5-xb[...,2],out[...,2],out=np.zeros_like(h),where=np.abs(out[...,2])>1e-8)[...,None]
        base,cor,delta=pair(D,N,d,N,R1,R2)
        # Same unpolarized first reflection, plus exact or scalar direct
        # transmission. No later internal reflections claimed.
        env=np.mean(R1,axis=-1)*sky(lam,rr)
        b=room(lam,hit);bg=room(lam,wall0)
        p0=np.where(good,b*base,0.);p1=np.where(good,b*cor,0.)
        tr_scalar+=p0[...,None]*w;tr_true+=p1[...,None]*w
        scalar+=np.where(front,env+p0,bg)[...,None]*w
        true+=np.where(front,env+p1,bg)[...,None]*w
        raw+=bg[...,None]*w
        valid_all|=good
    err=(true-scalar)
    e=np.sqrt(np.sum(err[valid_all]**2)/np.sum(true[valid_all]**2))
    et=np.sqrt(np.sum((tr_true-tr_scalar)[valid_all]**2)/np.sum(tr_true[valid_all]**2))
    return dict(scalar=scalar,true=true,trscalar=tr_scalar,trtrue=tr_true,front=front,valid=valid_all,relative=float(e),relative_trans=float(et),max_Y=float(np.max(abs(err[...,1]))),coverage=float(valid_all.mean()))
def spectrum(path):
    a=np.loadtxt(path,delimiter=',');a=a[(a[:,0]>=400)&(a[:,0]<=700)]
    w=a[:,0];power=(550/w)**5*np.expm1(2489/550)/np.expm1(2489/w)
    c=a[:,1:4]*power[:,None];c/=c[:,1].sum();o=[]
    for g in np.array_split(np.arange(len(w)),31):
        ww=c[g];o.append((float(np.sum(w[g]*ww.sum(1))/ww.sum()),ww.sum(0)))
    return o
def image(a):
    M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]])
    v=np.maximum(a@M.T,0);v=1-np.exp(-1.25*v);v=np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
    return Image.fromarray(np.uint8(np.clip(v,0,1)*255+.5))
def main():
    out=Path(sys.argv[2]);result=checks();observer=spectrum(sys.argv[1]);records=[]
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
    sheet=Image.new('RGB',(3*W+32,3*(H+34)+58),(22,25,30));dr=ImageDraw.Draw(sheet)
    dr.text((8,8),'Virtual glass: direct two-interface polarization correlation',font=bold,fill='white')
    dr.text((8,31),'CPU rays and analytic scene radiance; no actual polarized display or native GPU render',font=font,fill=(191,199,209))
    for j,angle in enumerate([0,60,78]):
        r=render(angle,observer);d=np.abs(r['true'][...,1]-r['scalar'][...,1]);baseline=image(r['scalar']);exact=image(r['true'])
        # Explicit magnified difference map: 8x absolute XYZ Y, not normal view.
        heat=np.uint8(np.clip(d*8,0,1)*255+.5)
        hm=Image.fromarray(np.stack([heat,heat//3,np.zeros_like(heat)],-1))
        records.append(dict(theta=angle,RMS=r['relative'],transmitted_RMS=r['relative_trans'],max_Y=r['max_Y'],coverage=r['coverage'],display_max=int(np.max(abs(np.asarray(exact).astype(int)-np.asarray(baseline).astype(int))))))
        for i,(im,name) in enumerate([(baseline,'Independent Fresnel averages'),(exact,'Correlated two-interface'),(hm,'8x amplified Y difference')]):
            x=8+i*(W+8);y=58+j*(H+34);dr.text((x,y),f'{angle} deg: {name}',font=font,fill='white');sheet.paste(im,(x,y+23))
    sheet.save(out/'slab-polarization.png');result['scene']=records
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
