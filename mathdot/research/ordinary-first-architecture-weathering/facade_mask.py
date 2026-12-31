"""Offline optional weathering mask, actual original facade declared by Rig.
Row0 TOP; x=-3..3m, z=0..3.8m. No engine edits, no inferred hidden geometry.
All coefficients artistic (not a rainfall or measured stone chemistry calibration).
"""
import numpy as np
from pathlib import Path
import argparse,json
from PIL import Image
N=512; W=6.; H=3.8
CENTERS=(-2.,0.,2.)
def wall(x,z):
    inside=np.ones_like(x,dtype=bool)
    for c in CENTERS:
        hole=(np.abs(x-c)<.65)&((z<=1.60)|((z-1.60)**2+(x-c)**2<.65**2))
        inside &= ~hole
    return inside
def field(n=N,return_fraction=.08):
    if not 0<=return_fraction<=1: raise ValueError("authored lip return fraction")
    xx=(np.arange(n)+.5)*W/n-3;zz=H-(np.arange(n)+.5)*H/n
    x,z=np.meshgrid(xx,zz); solid=wall(x,z);dx=W/n;dz=H/n
    # Exact front-chart intersection with actual AABB protrusions on rays up/out.
    # User-authored weather direction distribution, not climate measurements.
    boxes=[(-3.03,3.03,3.40,3.51,.18)]
    boxes += [(c-.86,c+.86,2.60,2.71,.14) for c in CENTERS]
    expo=np.zeros_like(x); count=0
    for el in (35.,55.,75.):
        for az in (-12.,0.,12.):
            elev=np.deg2rad(el);azim=np.deg2rad(az)
            # Use q=-y (front distance); x(q)=x+q tan(az); z(q)=z+q tan(el)/cos(az).
            a=np.tan(azim);b=np.tan(elev)/np.cos(azim)
            q=(H-z)/b
            hit=(q>=0)&(q<=.15)&(x+a*q>=-3)&(x+a*q<=3) # declared coping TOP plane only; no invented thickness
            for xmin,xmax,zmin,zmax,qmax in boxes:
                qlo=np.maximum(0,(zmin-z)/b);qhi=np.minimum(qmax,(zmax-z)/b)
                if abs(a)>1e-12:
                    u=(xmin-x)/a;v=(xmax-x)/a
                    qlo=np.maximum(qlo,np.minimum(u,v));qhi=np.minimum(qhi,np.maximum(u,v))
                    hit |= qhi>qlo
                else: hit |= (qhi>qlo)&(x>=xmin)&(x<=xmax)
            expo+=~hit;count+=1
    expo=expo/count*solid
    # Shared deterministic broad material variability, bounded. No per-frame random.
    var=1+.17*np.sin(8.1*x+0.9*np.sin(4.1*z))+.08*np.sin(26.3*x+1.2*z)
    var=np.clip(var,.65,1.35)
    rain=expo*var*dx*dz # arbitrary unit rain dose per m²
    # Explicit optional authored backflow at ledge end contact. A drip lip may shed all clear of wall;
    # return_fraction=0 is required if no backflow is authored. Source masses bounded by intercepted
    # rain area of a .14m-deep ledge × its 1.72m span × chosen return fraction.
    source=np.zeros_like(rain); source_budget=0.0
    for c in CENTERS:
        m=return_fraction*(.14*1.72)
        k=int(np.argmin(np.abs(zz-2.585)))
        # two disjoint outlet neighborhoods; all actual wall cells at z=2.585.
        g=np.exp(-.5*((xx-(c-.83))/.055)**2)+np.exp(-.5*((xx-(c+.83))/.055)**2)
        g*=solid[k];source[k]+=m*g/g.sum();source_budget+=m
    # Gravity directed transport down the true front chart. Nonnegative weights sum to 1.
    # Lateral spread is bounded authored phenomenology, not fluid dynamics.
    # Cells crossing a void or chart edge exit (never hop to opposite arch surface).
    p=np.zeros(n); dep=np.zeros_like(x); exit_mass=0.; incoming=float(rain.sum()+source.sum())
    retention=1-np.exp(-dz/.72)
    for k in range(n):
        f=p+rain[k]+source[k]
        exit_mass+=float(f[~solid[k]].sum());f=f*solid[k]
        dep[k]=retention*f;p=(1-retention)*f
        # neighbor spread along row, zero outside chart.
        out=.86*p;out[1:]+=.07*p[:-1];out[:-1]+=.07*p[1:]
        exit_mass+=float(.07*(p[0]+p[-1]))
        exit_mass+=float(out[~solid[k]].sum());p=out*solid[k]
    exit_mass+=float(p.sum())
    deposited=float(dep.sum());residual=incoming-deposited-exit_mass
    assert abs(residual)<=1e-10*max(1,incoming)
    assert abs(float(source.sum())-source_budget)<1e-12
    assert not dep[~solid].any()
    # Deposit density dose, saturating artist signal. base damp is separate authored contact cue.
    # Normalize by >0 exposure reference to avoid resolution-dependent stain scaling.
    dose=dep/(dx*dz)
    flow=1-np.exp(-1.15*dose)
    damp=np.exp(-z/.22)*(.62+.38*(.5+.5*np.sin(3.1*x+.4*np.sin(10*x))))*solid
    shelter=(1-expo)*solid
    # Raw components kept separately for author choice. Modest contrast deliberately capped.
    mask=np.clip(.65*flow+.21*damp+.14*shelter,0,1)*solid
    return dict(mask=mask,flow=flow,damp=damp,shelter=shelter,solid=solid,rain=rain,source=source,dep=dep,
                receipt=dict(n=n,return_fraction=return_fraction,incoming=incoming,deposited=deposited,exit_mass=exit_mass,
                conservation_residual=residual,backflow_mass=source_budget,solid_pixels=int(solid.sum()),
                mean_mask=float(mask[solid].mean()),min_mask=float(mask[solid].min()),max_mask=float(mask[solid].max())))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);ap.add_argument("--return-fraction",type=float,default=.08)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    f=field(return_fraction=a.return_fraction);print(json.dumps(f['receipt'],indent=2))
    for name in ("mask","flow","damp","shelter","solid"):
        v=f[name];Image.fromarray(np.rint(np.clip(v,0,1)*255).astype(np.uint8)).save(a.out/(name+".png"))
    np.savez_compressed(a.out/"components.npz",**{k:v for k,v in f.items() if k!='receipt'})
    (a.out/"receipt.json").write_text(json.dumps(f["receipt"],indent=2))
