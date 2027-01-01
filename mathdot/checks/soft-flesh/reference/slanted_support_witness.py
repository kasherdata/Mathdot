#!/usr/bin/env python3
"""Dimensionless geometric checks of neutral cylinder display vs capsule proxy."""
import math,json,numpy as np
r=.42; hs=.58; hc=1.; ang=math.radians(20); a=np.array([math.cos(ang),math.sin(ang),0.]); b=np.array([-math.sin(ang),math.cos(ang),0.])
def capsule(p,c,a):
    rel=p-c; t=rel@a; d=rel-np.clip(t,-hs,hs)[:,None]*a
    L=np.linalg.norm(d,axis=1)
    g=np.divide(d,L[:,None],out=np.zeros_like(d),where=L[:,None]>0)
    valid=(L>1e-3)&(np.abs(np.abs(t)-hs)>2e-5)
    return L-r,g,valid
def cylinder(p,c,a):
    rel=p-c; t=rel@a; z=rel-t[:,None]*a; rho=np.linalg.norm(z,axis=1)
    dr=np.divide(z,rho[:,None],out=np.zeros_like(z),where=rho[:,None]>0); dh=np.sign(t)[:,None]*a
    d=np.stack([rho-r,np.abs(t)-hc],axis=1)
    e=np.maximum(d,0); L=np.linalg.norm(e,axis=1); outside=L>0
    gt=np.divide(e,L[:,None],out=np.zeros_like(e),where=L[:,None]>0)
    gt[~outside,0]=(d[~outside,0]>=d[~outside,1]);gt[~outside,1]=1-gt[~outside,0]
    g=gt[:,0,None]*dr+gt[:,1,None]*dh
    valid=((rho>1e-3)|(gt[:,0]==0))&((np.abs(t)>1e-3)|(gt[:,1]==0))
    valid&=(outside|(np.abs(d[:,0]-d[:,1])>2e-5))
    valid&=(np.min(np.abs(d),axis=1)>2e-5)
    return L+np.minimum(np.max(d,axis=1),0),g,valid
def finite_test(fn,p,c,a,h=2e-6):
    sdf,g,ok=fn(p,c,a)
    fd=np.zeros_like(g); pe=np.zeros_like(g)
    for i in range(3):
        q=np.zeros(3);q[i]=h
        fp=fn(p+q,c,a)[0];fm=fn(p-q,c,a)[0]
        fd[:,i]=(fp-fm)/(2*h);pe[:,i]=(.5*np.minimum(fp,0)**2-.5*np.minimum(fm,0)**2)/(2*h)
    ge=np.max(np.abs(fd-g),axis=1)[ok]
    pg=np.max(np.abs(pe-np.minimum(sdf,0)[:,None]*g),axis=1)[ok]
    return dict(n=len(p),accepted=int(ok.sum()),sdf_gradient_max=float(ge.max()),penalty_gradient_max=float(pg.max()),sdf_gradient_p99=float(np.quantile(ge,.99)))
def main():
    rng=np.random.default_rng(20270101)
    p=rng.uniform(-1.7,1.7,size=(20000,3));c=np.array([0,-.55,.45])
    cc=capsule(p,c,a)[0];cy=cylinder(p,c,a)[0]
    result={'gradient':{'capsule':finite_test(capsule,p,c,a),'cylinder':finite_test(cylinder,p,c,a)},'sampled_subset_violations':int(np.count_nonzero(cc<cy-1e-12))}
    N=96;xy=-1+(np.arange(N)+.5)*2/N;z=(np.arange(N)+.5)/N
    grid=np.stack(np.meshgrid(xy,xy,z,indexing='ij'),axis=-1).reshape(-1,3)
    grid=grid[np.sum(grid*grid,axis=1)<=1]
    result['rest_sample_count']=len(grid);result['geometry']={}
    for y in [-1.55,-.55]:
        c=np.array([0,y,.45])
        cp=capsule(grid,c,a)[0];cy=cylinder(grid,c,a)[0]
        result['geometry'][str(y)]={'capsule_penetrating':int((cp<0).sum()),'cylinder_penetrating':int((cy<0).sum()),'cylinder_only':int(((cy<0)&(cp>=0)).sum()),'capsule_only':int(((cp<0)&(cy>=0)).sum()),'max_capsule_penetration_R':max(0.,float(-cp.min())),'max_cylinder_penetration_R':max(0.,float(-cy.min()))}
    c=np.array([0,-.55,.45]);q=grid.copy();q[:,1]+=50*q[:,2]
    result['affine_shear']={'detJ':1.,'capsule_min_gap_R':float(capsule(q,c,a)[0].min()),'cylinder_min_gap_R':float(cylinder(q,c,a)[0].min()),'max_axis_stretch':float(np.linalg.svd(np.array([[1,0,0],[0,1,50],[0,0,1]]),compute_uv=False)[0])}
    edge=np.array([c-.5*b,c+.5*b,c]);result['edge_false_nodal_clearance_R']=capsule(edge,c,a)[0].tolist()
    hc_x=math.cos(ang)+r*math.sin(ang);hs_x=hs*math.cos(ang)+r
    result['pair']={'cylinder_half_width_R':hc_x,'capsule_half_width_R':hs_x,'visual_overlap_R':2*(hc_x-1.08),'capsule_gap_R':2*(1.08-hs_x),'loaded_cylinder_y_max_R':-.55+math.sin(ang)+r*math.cos(ang)}
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
