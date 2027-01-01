#!/usr/bin/env python3
"""Offline raw-cage force ledger for exact baseline e393d267... shader.
No solver rewrite. Near-equilibrium reconstruction uses final positions; recorded
forces were computed before the final point step. Never label these exact dynamics.
"""
import argparse
import base64
import json
from pathlib import Path
import struct
import numpy as np

SIGNS = ((np.arange(8)[:,None] & np.array([4,2,1])) != 0).astype(float)*2-1
BEND_SIGNS = np.column_stack((SIGNS[:,0]*SIGNS[:,1],SIGNS[:,1]*SIGNS[:,2],
                             SIGNS[:,2]*SIGNS[:,0],np.prod(SIGNS,axis=1)))
# Exact std430 layout of shader Point, source GLSL25..34, C++393..403.
POINT = np.dtype([('rest','<f4',3),('outside','<f4'),('bones','<u2',4),
                  ('weights','<u2',4),('inv_mass','<f4'),('hold','<f4'),
                  ('skip','<u4'),('near_skin','<u4')], align=False)
assert POINT.itemsize == 48

def raw(v):
    return base64.b64decode(v, validate=True)
def parse(v, dtype, width=None):
    a=np.frombuffer(raw(v), dtype=dtype)
    return a if width is None else a.reshape(-1,width)
def push(blob, cage):
    b=raw(blob)
    assert len(b)==224, ('push bytes',len(b))
    u=struct.unpack_from('<4I',b,cage*112)
    a=struct.unpack_from('<28f',b,cage*112)
    return dict(point_count=u[0],cell_count=u[1],shape_count=u[2],flags=u[3],
                frame_time=a[7],dt=a[8],squeeze=a[9],lag=a[10],h=a[11],
                gravity=list(a[12:15]),scale=a[15],rest_gravity=list(a[16:19]),
                strength=a[19],limit=a[20],drag=a[21],rub=a[22],margin=a[23],
                bend=a[24],keep=a[25],keep_time=a[26],flat_press=a[27])

def cell_components(cell_points, movement, speed, stiff, pressure, cfg, patch=False):
    """All four components of cell force at given state, in Newtons.
    Cell order is exact sign-bit corner order (C++ body.cpp748).
    pressure is stored post-update at last cell dispatch. No post-update again.
    """
    h=cfg['h']; lag=cfg['lag']
    a=movement[cell_points]
    r=speed[cell_points]*lag
    d=np.einsum('nki,kj->nij',a,SIGNS)/(4*h)+np.eye(3)
    w=np.einsum('nki,kj->nij',r,SIGNS)/(4*h)
    co=np.stack((np.cross(d[:,:,1],d[:,:,2]),np.cross(d[:,:,2],d[:,:,0]),
                 np.cross(d[:,:,0],d[:,:,1])),axis=2)
    volume=np.sum(d[:,:,0]*co[:,:,0],axis=1)
    spread=np.trace(w,axis1=1,axis2=2)
    squeeze=np.full(len(cell_points), cfg['squeeze'])
    if patch:
        squeeze*=np.minimum(1,4.5/np.maximum(np.sum(co*co,axis=(1,2)),1e-6))
    amp=(-stiff*h*h*.25)[:,None,None]
    st_iso=(d-co/np.maximum(volume,.2)[:,None,None])*amp
    st_vol=co*(squeeze*(volume-1+pressure))[:,None,None]*amp
    st_damp=(w+w.transpose(0,2,1)+np.eye(3)*spread[:,None,None]/3)*amp
    bent=np.einsum('nki,kj->nji',a+r,BEND_SIGNS)
    bent*=np.array([3,3,3,1.5])[None,:,None]
    f_bend=np.einsum('nki,jk->nji',bent,BEND_SIGNS)*(-stiff*h/64*cfg['bend'])[:,None,None]
    comps={'isochoric':np.einsum('nij,kj->nki',st_iso,SIGNS),
           'volume':np.einsum('nij,kj->nki',st_vol,SIGNS),
           'cell_damping':np.einsum('nij,kj->nki',st_damp,SIGNS),
           'bending':f_bend}
    return comps,volume

def accumulate(cells, force, point_count):
    out=np.zeros((point_count,3),float)
    np.add.at(out,cells.ravel(),force.reshape(-1,3))
    return out

def norm(a):
    return np.linalg.norm(a,axis=-1)

def stats(a):
    a=np.asarray(a)
    if len(a)==0:return None
    return {'mean':float(np.mean(a)),'p50':float(np.percentile(a,50)),
            'p95':float(np.percentile(a,95)),'max':float(np.max(a))}

def analyze(doc,cage_name):
    s=doc['snapshot']; meta=doc['fixture']; c=s[cage_name]; is_patch=cage_name=='touch'
    cfg=push(s['push'],int(is_patch))
    pts=parse(c['points'],POINT)
    n=len(pts); moving=cfg['point_count']; nc=cfg['cell_count']
    motion=parse(c['motions'],'<f4',8).astype(float)
    pulls=parse(c['pulls'],'<f4',4).astype(float)
    walls=parse(c['walls'],'<f4',12).astype(float).reshape(n,3,4)
    cp=parse(c['cell_points'],'<u4',8)
    point_cells=parse(c['point_cells'],'<u4',8)
    stiff=parse(c['stiffness'],'<f4').astype(float)
    pressure=parse(c['pressures'],'<f4').astype(float)
    force=parse(c['forces'],'<f4',24).astype(float).reshape(-1,8,3)
    assert n==len(motion)==len(pulls)==len(walls)==len(point_cells)
    assert len(cp)==len(stiff)==len(force)==len(pressure)
    assert moving<=n and nc<=len(cp)
    assert np.max(cp)<n
    # Root geometry selection in fixture local coordinate, row basis front maps rest→internal.
    # Relative displacement and internal force directions share internal coordinate.
    front=np.asarray(s['front_rows'],float)
    assert front.shape==(3,3) and np.linalg.norm(front.T@front-np.eye(3))<1e-4
    local=pts['rest'].astype(float)@front  # inverse rotation for row vectors
    r=float(meta['radius'])
    centers=[float(v) for v in meta['centers_x']]
    u=motion[:,:3]; v=motion[:,4:7]
    packed=motion[:,7]
    hold=np.floor(packed); reach=(packed-hold)*.128
    taut=np.zeros_like(hold)
    ok=reach>0
    taut[ok]=10000*np.minimum((np.sum(u[ok]**2,axis=1)/reach[ok]**2)**2,20)
    mass=1/pts['inv_mass'].astype(float)
    assert np.all(np.isfinite(mass)) and np.all(mass>0)
    # Sleeping touched cage is slaved to whole-cage guide. Skip it for forces.
    awake=np.arange(n)<moving
    if is_patch:
        awake &= motion[:,3]!=-1
        # GATHER clears AWAKE flags after consuming them; actual dispatch lists live in BLOCKS.
        blocks=parse(c['blocks'],'<u4'); counts=parse(c['counts'],'<u4')
        point_blocks=(moving+63)//64
        assert len(counts)==6 and counts[0]<=point_blocks and counts[3]<=(nc+63)//64
        dispatched_points=(blocks[:counts[0],None].astype(np.int64)*64+np.arange(64)).ravel()
        dispatched_cells=(blocks[point_blocks:point_blocks+counts[3],None].astype(np.int64)*64+np.arange(64)).ravel()
        dispatched_mask=np.zeros(n,bool); dispatched_mask[dispatched_points[dispatched_points<moving]]=True
        awake &= dispatched_mask
        active_cells=dispatched_cells[dispatched_cells<nc]
    else:
        active_cells=np.arange(nc)
    active_cp=cp[active_cells]
    comps,vol=cell_components(active_cp,u,v,stiff[active_cells],pressure[active_cells],cfg,is_patch)
    whole={name:accumulate(active_cp,ff,n) for name,ff in comps.items()}
    reconstructed=whole['isochoric']+whole['volume']+whole['cell_damping']+whole['bending']
    recorded=accumulate(active_cp,force[active_cells],n)
    terms=dict(whole)
    terms['point_hold']=-mass[:,None]*hold[:,None]*u
    terms['skin_taut']=-mass[:,None]*taut[:,None]*u
    terms['differential_gravity_and_inertia']=mass[:,None]*pulls[:,:3]
    # Approximate instantaneous drag/implicit velocity term at final speed. At static equilibrium zero.
    terms['implicit_point_damping']=-mass[:,None]*v*((cfg['dt']+cfg['lag'])*(hold+taut)+cfg['drag'])[:,None]
    mask_touch=(motion[:,3]==1)&awake
    wall_depth=walls[:,:,3]-np.einsum('nki,ni->nk',walls[:,:,:3],u)
    total=np.sum(list(terms.values()),axis=0)
    pad_results=[]
    for x in centers:
        rel=local-np.array([x,0,0])
        # Geometric interior selection includes base plane; assign nearest pad uniquely.
        near_id=np.argmin(np.abs(local[:,0,None]-np.array(centers)),axis=1)
        this=centers.index(x)
        roi=(rel[:,2]>=-1e-6)&(norm(rel)<=r+1e-6)&(near_id==this)
        used=roi&awake
        if not np.any(used):
            pad_results.append({'center_x':x,'no_active_points':True,'selected_points':int(roi.sum())})
            continue
        m=mass[used]
        load=np.sum(terms['differential_gravity_and_inertia'][used],axis=0)
        mag=float(np.linalg.norm(load))
        axis=load/mag if mag>1e-9 else np.zeros(3)
        projected={k:float(np.sum(q[used],axis=0)@axis) for k,q in terms.items()}
        projected['net_no_contact']=float(np.sum(total[used],axis=0)@axis)
        delta=norm((reconstructed-recorded)[used])
        load_per_node=norm(terms['differential_gravity_and_inertia'][used])
        residual_ratio=float(np.sum(delta)/max(1e-12,np.sum(load_per_node)))
        centroid=(np.sum(m[:,None]*u[used],axis=0)/np.sum(m))@front
        cell_sel=roi[active_cp].any(axis=1)
        data={'center_x':x,'selected_points':int(roi.sum()),'active_points':int(used.sum()),
              'selected_solver_cage_mass_kg':float(np.sum(m)),
              'selected_touch_points':int((used&mask_touch).sum()),
              'centroid_displacement_fixture_local_mm':(1000*centroid).tolist(),
              'speed_mm_s':stats(norm(v[used])*1000),
              'base_hold_N_m_kg':stats(hold[used]),'taut_hold_N_m_kg':stats(taut[used]),
              'reach_mm':stats(reach[used]*1000),'applied_pull_m_s2':stats(norm(pulls[used,:3])),
              'signed_force_along_load_N':projected,
              'load_axis_internal':axis.tolist(),'net_load_N':mag,
              'force_fraction_resisting':{k:-x/mag for k,x in projected.items() if k!='differential_gravity_and_inertia'} if mag>1e-9 else None,
              'recorded_vs_final_reconstructed_force_L1_relative_to_load':residual_ratio,
              'recorded_vs_reconstructed_force_norm_N':stats(delta),
              'active_cells_touching_roi':int(cell_sel.sum()),
              'active_cell_det':stats(vol[cell_sel]),
              'active_cell_det_min':float(np.min(vol[cell_sel])) if np.any(cell_sel) else None,
              'max_positive_wall_depth_mm':float(max(0,np.max(wall_depth[used&mask_touch],initial=0))*1000)}
        # This gate is diagnostic only. No evidence of static balance if moving, walls active, or force reconstruction inconsistent.
        data['static_attribution_gate']=bool(mag>1e-8 and np.max(norm(v[used]))<.001 and
               not np.any(mask_touch[used]) and residual_ratio<.05)
        pad_results.append(data)
    return {'cage':cage_name,'cfg':cfg,'active_cells':int(len(active_cells)),'pads':pad_results,
            'scope':'native raw state + CPU reconstructed final-state terms; recorded force from pre-final point update; no contact impulse or exact dynamic attribution; cage-centroid/volume is not physical surface geometry'}

def self_test():
    # Pure implementation checks of decomposition. No actual fixture/engine data.
    cp=np.arange(8)[None,:]
    z=np.zeros((8,3)); e=np.zeros(1)
    cfg={'h':.02,'lag':.012,'squeeze':8,'bend':1}
    f,vol=cell_components(cp,z,z,np.array([700.]),e,cfg)
    assert np.max(np.abs(sum(f.values())))==0 and vol[0]==1
    translation=np.repeat(np.array([[.013,.007,-.002]]),8,axis=0)
    f,v=cell_components(cp,translation,z,np.array([700.]),e,cfg)
    assert np.max(np.abs(sum(f.values())))<1e-14 and abs(v[0]-1)<1e-12
    # Uniform 10% compression in X, no bending/damping. Analytic volume .9 and cofactor diag(1,.9,.9).
    displacement=SIGNS*.01*np.array([-.1,0,0])
    f,v=cell_components(cp,displacement,z,np.array([700.]),e,cfg)
    assert abs(v[0]-.9)<1e-12
    assert np.max(np.abs(f['bending']))<1e-15 and np.max(np.abs(f['cell_damping']))==0
    expected=np.diag([1,.9,.9])*(-.8)*(-700*.02**2/4)
    assert np.max(np.abs(f['volume'][0]-SIGNS@expected.T))<1e-14
    for a in f.values():assert np.linalg.norm(np.sum(a,axis=(0,1)))<1e-14
    print('DIAGNOSTIC_MATH_SELF_TEST passed (analytical shape checks only; not native)')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path,nargs='?')
    p.add_argument('--self-test',action='store_true')
    ns=p.parse_args()
    if ns.self_test:self_test()
    if ns.input:
        doc=json.loads(ns.input.read_text())
        result={'fixture':doc['fixture'],'cages':[analyze(doc,k) for k in ('body','touch') if k in doc['snapshot']]}
        print(json.dumps(result,indent=2,allow_nan=False))
    elif not ns.self_test:p.error('input required')
if __name__=='__main__':main()
