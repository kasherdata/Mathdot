#!/usr/bin/env python3
"""Independent, ordinary finite-element static test of a neutral elastomer hemisphere.

This is a mechanical test specimen on a flat rigid holder, not an anatomical
model. Coordinates are dimensionless (divide by radius R); energy is divided
by mu*R**3. The reference does not use the native cage equations. It checks a
single specimen at gravity equilibria and a single broad frictionless planar
press. It is not a dynamic, paired-contact, or full-barrel reference.
"""
from __future__ import annotations
import argparse
import itertools
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize


def mesh(n: int):
    """Freudenthal tetrahedra of a spherified half cube, with closed boundary."""
    dims=(2*n+1,2*n+1,n+1)
    xyz=np.stack(np.meshgrid(np.linspace(-1,1,dims[0]),np.linspace(-1,1,dims[1]),
                             np.linspace(0,1,dims[2]),indexing='ij'),axis=-1).reshape(-1,3)
    x,y,z=xyz.T
    p=xyz*np.sqrt(np.stack([1-y*y/2-z*z/2+y*y*z*z/3,
                            1-x*x/2-z*z/2+x*x*z*z/3,
                            1-x*x/2-y*y/2+x*x*y*y/3],axis=1))
    def ix(a):return np.ravel_multi_index(a,dims)
    t=[]
    for i,j,k in itertools.product(range(2*n),range(2*n),range(n)):
        start=np.array([i,j,k])
        for perm in itertools.permutations(range(3)):
            a=start.copy();vertices=[ix(a)]
            for d in perm:
                a=a.copy();a[d]+=1;vertices.append(ix(a))
            t.append(vertices)
    t=np.array(t,np.int64)
    dm=np.transpose(p[t[:,1:]]-p[t[:,0,None]],(0,2,1))
    neg=np.linalg.det(dm)<0
    t[neg,1],t[neg,2]=t[neg,2].copy(),t[neg,1].copy()
    dm=np.transpose(p[t[:,1:]]-p[t[:,0,None]],(0,2,1))
    det=np.linalg.det(dm);assert np.all(det>1e-12)
    # Boundary faces oriented outward by positive tet orientation.
    boundary={}
    for a,b,c,d in t:
        for f in [(b,c,d),(a,d,c),(a,b,d),(a,c,b)]:
            key=tuple(sorted(f))
            if key in boundary:
                assert boundary[key] is not None
                boundary[key]=None
            else:boundary[key]=f
    surface=np.array([f for f in boundary.values() if f is not None])
    assert len(surface)>0
    edges=np.concatenate([surface[:,[0,1]],surface[:,[1,2]],surface[:,[2,0]]])
    edges.sort(axis=1);_,counts=np.unique(edges,axis=0,return_counts=True)
    assert np.all(counts==2)
    return p,t,dm,det/6,surface


def clip_z(poly,limit,sign):
    out=[]
    if not len(poly):return out
    prev=poly[-1];pd=sign*(prev[2]-limit)
    for cur in poly:
        cd=sign*(cur[2]-limit)
        if (pd>=0)!=(cd>=0):out.append(prev+(cur-prev)*(pd/(pd-cd)))
        if cd>=0:out.append(cur)
        prev,pd=cur,cd
    return out


def contact_area(x,dome,plane,radius,slab_m=.001):
    """Projected union of clipped surface polygons, two independent raster scales.

    Pixel centers on a fixed grid are diagnostic quadrature, not exact area.
    Clipped linear coordinate extrema give the represented patch span.
    """
    delta=slab_m/radius
    polys=[]
    for tri in x[dome]:
        if tri[:,2].max()<plane-delta or tri[:,2].min()>plane+1e-10:continue
        p=clip_z(tri,plane-delta,1);p=clip_z(p,plane+1e-10,-1)
        if len(p)>=3:
            q=np.asarray(p)[:,:2]
            if abs(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))>1e-16:polys.append(q)
    if not polys:return {'slab_m':slab_m,'clipped_span_m':[0.,0.],'rasters':[]}
    pts=np.concatenate(polys);span=np.ptp(pts,axis=0)*radius
    output=[]
    for h_m in [.00025,.000125]:
        h=h_m/radius;origin=np.array([-3.,-2.]);n=np.ceil(np.array([6.,4.])/h).astype(int)
        mask=np.zeros(tuple(n),dtype=bool)
        for p in polys:
            start=np.maximum(0,np.ceil((p.min(axis=0)-origin)/h-.5).astype(int))
            stop=np.minimum(n,np.floor((p.max(axis=0)-origin)/h-.5).astype(int)+1)
            if np.any(stop<=start):continue
            grid=np.stack(np.meshgrid(origin[0]+(np.arange(start[0],stop[0])+.5)*h,
                                     origin[1]+(np.arange(start[1],stop[1])+.5)*h,indexing='ij'),axis=-1)
            winding=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
            direction=np.sign(winding)
            inside=np.ones(grid.shape[:2],bool)
            for a,b in zip(p,np.roll(p,-1,axis=0)):
                d=b-a;q=grid-a
                inside&=direction*(d[0]*q[:,:,1]-d[1]*q[:,:,0])>=-1e-12
            mask[start[0]:stop[0],start[1]:stop[1]]|=inside
        area=float(np.count_nonzero(mask)*h_m*h_m)
        output.append({'pixel_m':h_m,'area_m2':area,'equivalent_diameter_m':2*math.sqrt(area/math.pi)})
    return {'slab_m':slab_m,'clipped_span_m':span.tolist(),'rasters':output}


def boundary_contact_diagnostic(x,faces,tol=1e-9):
    """Numerical SAT on AABB-overlapping, non-adjacent boundary triangles.

    Shared-vertex pairs are excluded; zero candidates does not certify the
    full manifold or exact global injectivity. Touch/near-touch is counted
    conservatively. This is independent of the tetra determinant sum.
    """
    tris=x[faces];lo=tris.min(axis=1);hi=tris.max(axis=1)
    order=np.argsort(lo[:,0]);candidates=0;contacts=[]
    for idx,i in enumerate(order):
        A=tris[i];ea=np.roll(A,-1,axis=0)-A;na=np.cross(ea[0],ea[1])
        for j in order[idx+1:]:
            if lo[j,0]>hi[i,0]+tol:break
            if np.any(lo[j]>hi[i]+tol) or np.any(lo[i]>hi[j]+tol):continue
            if np.intersect1d(faces[i],faces[j]).size:continue
            candidates+=1;B=tris[j];eb=np.roll(B,-1,axis=0)-B;nb=np.cross(eb[0],eb[1])
            axes=[na,nb]+[np.cross(e,f) for e in ea for f in eb]+[np.cross(na,e) for e in ea]+[np.cross(nb,e) for e in eb]
            separated=False
            for axis in axes:
                norm=np.linalg.norm(axis)
                if norm<1e-13:continue
                ap=A@(axis/norm);bp=B@(axis/norm)
                if min(ap.max(),bp.max())+tol<max(ap.min(),bp.min()):
                    separated=True;break
            if not separated:contacts.append([int(i),int(j)])
    return {'aabb_candidates_excluding_shared_vertices':candidates,'possible_contacts':len(contacts),
            'first_pairs':contacts[:20],'tolerance_dimensionless':tol,
            'scope':'nonadjacent numerical SAT only; not exact injectivity certification'}


class Specimen:
    def __init__(self,n,radius,anchor,bulk):
        self.p,self.t,dm,self.vol,self.surface=mesh(n)
        self.inv=np.linalg.inv(dm);self.radius=radius
        self.anchor=anchor;self.lam=bulk-2/3
        self.base=np.flatnonzero(self.p[:,2]<1e-12)
        self.mass=np.zeros(len(self.p));np.add.at(self.mass,self.t.ravel(),np.repeat(self.vol/4,4))
        self.area=np.zeros(len(self.p))
        self.cap=self.surface[np.all(self.p[self.surface,2]<1e-12,axis=1)]
        self.dome=self.surface[~np.all(self.p[self.surface,2]<1e-12,axis=1)]
        a,b,c=self.p[self.cap].transpose(1,0,2)
        da=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
        np.add.at(self.area,self.cap.ravel(),np.repeat(da/3,3))
        assert np.all(self.area[self.base]>0)
        self.edges=np.unique(np.sort(np.concatenate([self.dome[:,[0,1]],self.dome[:,[1,2]],self.dome[:,[2,0]]]),axis=1),axis=0)
        self.rest_edges=np.linalg.norm(self.p[self.edges[:,1]]-self.p[self.edges[:,0]],axis=1)
        self.rest_volume=float(self.vol.sum())
        check=self.surface_volume(self.p)
        assert abs(check-self.rest_volume)<1e-9

    def deformation(self,x):
        ds=np.transpose(x[self.t[:,1:]]-x[self.t[:,0,None]],(0,2,1))
        F=ds@self.inv
        C=np.stack([np.cross(F[:,:,1],F[:,:,2]),np.cross(F[:,:,2],F[:,:,0]),np.cross(F[:,:,0],F[:,:,1])],axis=2)
        J=np.einsum('ei,ei->e',F[:,:,0],C[:,:,0])
        return F,C,J

    def objective(self,flat,gravity):
        x=flat.reshape(-1,3)
        F,C,J=self.deformation(x)
        # Continue the volumetric energy quadratically below J=.05 so rejected
        # line-search trial inversions have a finite derivative. Any accepted
        # equilibrium using this continuation is invalid as physical evidence.
        eps=.05;j=np.maximum(J,eps);log=np.log(j)
        phi=-log+.5*self.lam*log*log
        dphi=(-1+self.lam*log)/j
        below=J<eps
        if np.any(below):
            dd=(1+self.lam*(1-math.log(eps)))/eps**2
            delta=J[below]-eps
            phi[below]+=dphi[below]*delta+.5*dd*delta*delta
            dphi[below]+=dd*delta
        energy=np.sum(self.vol*(.5*(np.sum(F*F,axis=(1,2))-3)+phi))
        P=F+dphi[:,None,None]*C
        g=((P@self.inv.transpose(0,2,1))*self.vol[:,None,None]).transpose(0,2,1)
        grad=np.zeros_like(x)
        np.add.at(grad,self.t[:,0],-g.sum(axis=1))
        for j in range(3):np.add.at(grad,self.t[:,j+1],g[:,j])
        disp=x-self.p
        energy+=.5*self.anchor*np.sum(self.area[:,None]*disp[:,:2]**2)
        grad[:,:2]+=self.anchor*self.area[:,None]*disp[:,:2]
        energy-=np.sum(self.mass[:,None]*disp*gravity)
        grad-=self.mass[:,None]*gravity
        return float(energy),grad.ravel()

    def surface_volume(self,x):
        a,b,c=x[self.surface].transpose(1,0,2)
        return float(np.sum(np.einsum('ij,ij->i',a,np.cross(b,c)))/6)

    def result(self,x,gravity,angle,plane,success,message,nit,bounds,check_boundary):
        _,_,J=self.deformation(x);v=float(np.sum(self.vol*J))
        c=np.sum(self.mass[:,None]*x,axis=0)/self.mass.sum()
        c0=np.sum(self.mass[:,None]*self.p,axis=0)/self.mass.sum()
        # Native display-proxy measurement is geometric (volume centroid),
        # not material mass centroid; keep both quantities distinct.
        cv=np.sum((self.vol*J)[:,None]*x[self.t].mean(axis=1),axis=0)/v
        ratio=np.linalg.norm(x[self.edges[:,1]]-x[self.edges[:,0]],axis=1)/self.rest_edges
        direction=np.array([0,-math.cos(angle),math.sin(angle)])
        hang=np.max(x@direction);hang0=np.max(self.p@direction)
        near=x[np.abs(x[:,2]-plane)<.001/self.radius] if plane is not None else np.zeros((0,3))
        _,pg=self.objective(x.ravel(),gravity)
        pg=pg.copy();flat=x.ravel()
        for i,(lo,hi) in enumerate(bounds):
            if lo is not None and flat[i]<=lo+1e-9 and pg[i]>0:pg[i]=0
            if hi is not None and flat[i]>=hi-1e-9 and pg[i]<0:pg[i]=0
        projected_per_mass=np.linalg.norm(pg.reshape(-1,3),axis=1)/self.mass
        return dict(volume_ratio=v/self.rest_volume,surface_volume_relative_error=abs(self.surface_volume(x)-v)/self.rest_volume,
                    min_J=float(J.min()),max_J=float(J.max()),centroid_delta_m=((c-c0)*self.radius).tolist(),
                    centroid_shift_m=float(np.linalg.norm(c-c0)*self.radius),hanging_length_m=float(hang*self.radius),
                    volume_centroid_delta_m=((cv-c0)*self.radius).tolist(),
                    volume_centroid_shift_m=float(np.linalg.norm(cv-c0)*self.radius),
                    rest_hanging_length_m=float(hang0*self.radius),hanging_ratio=float(hang/hang0),
                    stretch_p95=float(np.percentile(ratio,95)),stretch_top5_mean=float(np.sort(ratio)[-max(1,math.ceil(.05*len(ratio))):].mean()),
                    max_base_slide_m=float(np.linalg.norm((x-self.p)[self.base,:2],axis=1).max()*self.radius),
                    base_z_max_abs_m=float(np.abs(x[self.base,2]).max()*self.radius),
                    min_free_z_m=float(np.min(x[np.setdiff1d(np.arange(len(x)),self.base),2])*self.radius),
                    max_front_penetration_m=float(max(0,np.max(x[:,2]-plane))*self.radius) if plane is not None else None,
                    sampled_contact_span_m=(np.ptp(near[:,:2],axis=0)*self.radius).tolist() if len(near) else None,
                    clipped_contact_area=[contact_area(x,self.dome,plane,self.radius,h) for h in [.0005,.001,.002]] if plane is not None else None,
                    front_footprint_contains_all=bool(np.all(np.abs(x[:,0])<=3) and np.all(np.abs(x[:,1])<=2)) if plane is not None else None,
                    max_displacement_m=float(np.linalg.norm(x-self.p,axis=1).max()*self.radius),
                    projected_gradient_inf=float(np.max(np.abs(pg))),
                    projected_gradient_per_dimensionless_mass_max=float(projected_per_mass.max()),
                    projected_gradient_per_dimensionless_mass_rms=float(np.sqrt(np.average(projected_per_mass**2,weights=self.mass))),
                    boundary_contact_diagnostic=boundary_contact_diagnostic(x,self.surface) if check_boundary else None,
                    optimizer_success=bool(success),optimizer_message=str(message),optimizer_iterations=int(nit))

    def solve(self,scene,mu,density,slip,strict=False,unbounded_holder=False,check_boundary=False):
        angles={'standing':0,'lean75':75,'inverted':180,'backward_tilt':-45,'facing_down':90,'front_press':0}
        angle=math.radians(angles[scene])
        pull=np.array([0,1-math.cos(angle),math.sin(angle)])*(density*9.81*self.radius/mu)
        plane=1+.002/self.radius-.027/.065 if scene=='front_press' else None
        x=self.p.copy();result=None
        # Independently ramp load from rest: not an elapsed-time simulation.
        for fraction in np.linspace(.125,1,8):
            current_plane=1+.002/self.radius-(.027/.065)*fraction if plane is not None else None
            # Physical holder z>=0. Legacy preliminary comparator can be
            # reproduced explicitly; it did not guard the free nodes.
            bounds=[(None if unbounded_holder else 0,current_plane) if i%3==2 else (None,None) for i in range(x.size)]
            for i in self.base:
                bounds[3*i+2]=(0,0)
                for axis in range(2):bounds[3*i+axis]=(self.p[i,axis]-slip,self.p[i,axis]+slip)
            result=minimize(self.objective,x.ravel(),args=(fraction*pull,),jac=True,method='L-BFGS-B',bounds=bounds,
                            options={'maxiter':4000 if strict else 1400,'ftol':5e-14 if strict else 2e-11,'gtol':1e-8 if strict else 1e-7,'maxls':40})
            x=result.x.reshape(-1,3)
            if np.min(self.deformation(x)[2])<=.05:
                raise RuntimeError('inverted or extended-energy element accepted')
        self.last_solution=x.copy()
        return self.result(x,pull,angle,plane,result.success,result.message,result.nit,bounds,check_boundary)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--n',type=int,choices=range(2,9),required=True)
    ap.add_argument('--radius',type=float,choices=[.065,.10],default=.065)
    ap.add_argument('--anchor',type=float,choices=[.2,8.],default=.2)
    ap.add_argument('--scene',choices=['standing','lean75','inverted','backward_tilt','facing_down','front_press'],required=True)
    ap.add_argument('--slip',type=float,default=.5)
    ap.add_argument('--strict',action='store_true',help='refine numerical tolerance without changing the physical model')
    ap.add_argument('--unbounded-holder',action='store_true',help='reproduce the first preliminary calculation, lacking free-node lower support')
    ap.add_argument('--check-boundary',action='store_true',help='screen nonadjacent boundary triangles for possible contacts')
    a=ap.parse_args()
    if not 0<a.slip<=2:ap.error('positive finite slip limit <=2R required')
    s=Specimen(a.n,a.radius,a.anchor,50)
    r=s.solve(a.scene,700.,1000.,a.slip,a.strict,a.unbounded_holder,a.check_boundary)
    r.update(n=a.n,radius=a.radius,anchor=a.anchor,slip_per_tangent_axis_R=a.slip,scene=a.scene,nodes=len(s.p),tets=len(s.t),strict_numerics=a.strict,holder_lower_bound=not a.unbounded_holder,
             rest_volume_m3=s.rest_volume*a.radius**3,scope='closed single neutral specimen; static only; broad-plane contact span is sampled, not clipped area')
    print(json.dumps(r,allow_nan=False))


if __name__=='__main__':main()
