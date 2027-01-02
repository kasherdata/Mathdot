#!/usr/bin/env python3
"""Independent auditor of actual native software/hardware Vulkan frame transaction.

Source-only oracle for native_solver_v3 (blob a69008a8d8fabe31da3b4d727815bc01bffca359).
Native force/prepare definitions: mathdot_flesh.glsl blob 879e8ab288454a26be23b49d187dd492bd3761bf.
Requires actual 4-frame input, raw 176/112/32/192-byte layouts, scene provenance and
complete bank snapshots. NumPy double independent dense solve; never invokes renderer.
--self-test exercises negative-only report/trace controls, not a fabricated captured pass.
"""
import argparse
import copy
import itertools
import json
import math
import re
import struct
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np


class Refused(ValueError):
    pass


def need(ok, why):
    if not bool(ok):
        raise Refused(why)


def integer(v, key):
    need(type(v) is int or (type(v) is float and math.isfinite(v) and v.is_integer()), key)
    return int(v)


def raw(obj, key, n):
    s=obj.get(key)
    need(isinstance(s,str) and len(s)==2*n and re.fullmatch(r"[0-9a-fA-F]*",s) is not None, f"{key}: malformed/missing/wrong-size hex")
    return bytes.fromhex(s)


def nums(obj,key,n):
    a=obj.get(key)
    need(isinstance(a,list) and len(a)==n and all(type(v) in (float,int) and math.isfinite(v) for v in a), f"{key}: invalid numeric array")
    return np.array(a,dtype=float)


def u32(b,n):
    need(len(b)==4*n,"bad uint buffer length")
    return struct.unpack("<"+"I"*n,b)


def f32buf(b,n):
    need(len(b)==4*n,"bad float buffer length")
    a=np.array(struct.unpack("<"+"f"*n,b),dtype=np.float64)
    need(np.all(np.isfinite(a)),"nonfinite buffer float")
    return a


def ident(x,key):
    need(isinstance(x,str) and re.fullmatch(r"[1-9][0-9]{0,19}",x) is not None and 0<int(x)<2**63,key+": invalid/unsafe ObjectID")
    return x


def exact(a,b,why):
    need(np.array_equal(a,b),why)


def near(a,b,tol,why):
    a,b=np.asarray(a,dtype=float),np.asarray(b,dtype=float)
    need(a.shape==b.shape or b.ndim==0,why+": shape")
    err=np.max(np.abs(a-b)) if a.size else 0.
    need(np.isfinite(err) and err<=tol, f"{why}: |error|={err:.9g} > {tol:.9g}")
    return float(err)


def scalarclose(a,b,why,rtol=2e-6):
    need(math.isfinite(a) and math.isfinite(b) and abs(a-b)<=rtol*max(abs(a),abs(b),1e-12),f"{why}: {a} != {b}")


def f32(x):
    return float(np.float32(x))


def frac(x):
    return Fraction.from_float(float(x))


def strict_instants(a,b,why):
    # Exact physical non-contact velocity preservation (zero sign may differ).
    need(float(a)==float(b),why)


H=1/32
INV=8/(1000*H**3)
AREA=H**2/4
MOUNT=35000.
SORTED=[0,4,2,6,12,14,1,5,3,7,13,15,8,10,9,11,16,17]
N=18
NC=4
CELLS=np.array([[0,1,2,3,6,7,8,9],[6,7,8,9,12,13,14,15],[2,3,4,5,8,9,10,11],[8,9,10,11,14,15,16,17]])
DEG=np.bincount(CELLS.ravel(),minlength=N)
CELL_BASE=np.array([[0,1,3,4],[3,4,6,7],[1,2,4,5],[4,5,7,8]])
SHARED=np.flatnonzero(DEG>1)
DISTAL_BASE=(4,10,16)
MIDDLE_BASE=(2,8,14)
BASE=np.arange(0,N,2)
UP=np.arange(1,N,2)
LOCAL_REST=np.array([[k>>2&1,k>>1&1,k&1] for k in range(8)],dtype=float)*H
REST=np.array([[k//6,k//2%3,k%2] for k in range(N)],dtype=float)*H
EPS=2**-23
POS_TOL=2e-6
VEL_TOL=2e-4
IMP_TOL=5e-7
FORCE_TOL=1e-5
MAX_STEPS=128
SENTINEL=0xA5
BANK_SIZES={"motion":576,"pulls":288,"forces":384,"lasts":576,"walls":864,
            "pressures":16,"shown":1312,"turn":16,"bones":48}
LABELS=["inward_contact","late_injected","retry","sibling_replay"]
NO_NODE=0xffffffff
Q=np.array([[.5*(-1 if (i&j).bit_count()%2 else 1) for j in range(4)] for i in range(4)])
SOURCE_SHA="a69008a8d8fabe31da3b4d727815bc01bffca359"


def parse_banks(row,key):
    b=row.get(key)
    need(isinstance(b,dict) and set(b)==set(BANK_SIZES),key+": exact bank key set expected")
    z={k:raw(b,k,n) for k,n in BANK_SIZES.items()}
    for k in BANK_SIZES:
        if k!="turn": f32buf(z[k],BANK_SIZES[k]//4)
    return z


def setup(report):
    owners=[ident(report.get(k),k) for k in ("soft_owner","holder_owner","flesh_node","wall_owner")]
    need(len(set(owners))==4,"soft/holder/flesh/wall ObjectIDs not distinct")
    for key,o in zip(("scene_soft_owner","scene_holder_owner","scene_flesh_node","scene_wall_owner"),owners):
        need(ident(report.get(key),key)==o,"scene/native owner mismatch")
    need(report.get("owner_ids_canonical")==[owners[0]]*N,"canonical support owner mismatch")
    need(report.get("four_cell_frame") is True and report.get("normal_gravity_released") is True,"explicit four-cell and normal gravity-release metadata")
    exact(nums(report,"cell_divisions",3),[2,2,1],"actual slab divisions")
    exact(nums(report,"adjacency_canonical",N),DEG,"canonical four-cell adjacency")
    exact(nums(report,"canonical_to_sorted",N),SORTED,"native Morton sort")
    generation=integer(report.get("generation"),"generation")
    need(generation==1 and report.get("native_restart_steps")==120 and report.get("mount_per_area")==MOUNT and report.get("cell_size")==H,"fixture geometry/generation/startup metadata")
    area=nums(report,"support_area_canonical",N)
    expected_area=np.array([AREA*DEG[i] if i%2==0 else 0. for i in range(N)])
    exact(area,expected_area,"support areas")
    raw_struct=nums(report,"raw_structural_hold_canonical",N)
    near(raw_struct,expected_area*MOUNT*INV/DEG,4e-4,"native structural hold")
    qi=nums(report,"q1_sorted_points",N*8).reshape(N,8)
    qw=nums(report,"q1_shares",N*8).reshape(N,8)
    qs=nums(report,"q1_slopes",N*24).reshape(N,8,3)
    for k in range(N):
        matches=[]
        for c,ids in enumerate(CELLS):
            if k not in ids: continue
            if np.array_equal(qi[k],np.array(SORTED)[ids]):
                matches.append(c)
                f=REST[k]/H-np.array([c%2,c//2,0])
                for j,b in enumerate(LOCAL_REST/H):
                    factors=np.where(b==1.,f,1.-f)
                    signs=2*b-1
                    d=np.array([signs[a]*np.prod(np.delete(factors,a))/H for a in range(3)])
                    need(qw[k,j]==np.prod(factors),"Q1 sorted weight")
                    exact(qs[k,j],d,"Q1 derivative-only links retained")
        need(len(matches)==1,"Q1 links must belong to one actual incident cell")
    pts=raw(report,"points",N*48)
    incidence=u32(raw(report,"point_cells",N*32),N*8)
    cells=u32(raw(report,"cell_points",NC*32),NC*8)
    need(list(cells)==list(np.array(SORTED)[CELLS].ravel()),"actual four-cell points/Morton map")
    holds=[]; inv=[]; reaches=[]
    for k,i in enumerate(SORTED):
        x,y,z,outside,*tail=struct.unpack_from("<4f8HffII",pts,i*48)
        exact([x,y,z],REST[k],"sorted Point.rest")
        need(outside==0 and tail[:8]==[0,0,0,0,65535,0,0,0],"one-bone packed Point data")
        mass_inv,hold,skip,near_skin=tail[8:]
        scalarclose(mass_inv,INV/DEG[k],"Point.inverse_mass shared incidence")
        scalarclose(hold,expected_area[k]*MOUNT*INV/DEG[k]+.5*.7*14000/1.7,"Point native total hold")
        need(skip==0 and near_skin&1 and near_skin>>1 in (16,17),"Point near_skin/reach")
        exp=[NO_NODE]*8
        for c,ids in enumerate(CELLS):
            for j,node in enumerate(ids):
                if node==k:
                    need(exp[7-j]==NO_NODE,"duplicate inverse slot")
                    exp[7-j]=8*c+j
        need(list(incidence[i*8:i*8+8])==exp,"inverse incidence")
        holds.append(hold);inv.append(mass_inv);reaches.append(near_skin>>1)
    inv=np.array(inv)
    need(np.all(inv*DEG==inv[0]),"exact shared native mass multiplicity")
    stiffness=f32buf(raw(report,"stiffness",NC*4),NC)
    for st in stiffness: scalarclose(st,2600/1.7,"native PART_BELLY stiffness")
    bone=f32buf(raw(report,"bone_pose_hex",48),12).reshape(3,4)
    exact(bone,np.array([[-1,0,0,0],[0,-1,0,0],[0,0,1,0]]),"exact inverted actual pose")
    # Derive actual Box holder min/max by transforming its measured global pose into rest.
    box=f32buf(raw(report,"holder_global_transform_hex",48),12).reshape(3,4)
    size=nums(report,"holder_box_size",3)
    exact(size,[.25,.25,.125],"actual BoxShape3D fixture dimensions")
    R=bone[:,:3]; t=bone[:,3]
    exact(R.T@box[:,:3],np.eye(3),"actual holder co-moving proper frame")
    center=R.T@(box[:,3]-t)
    low=nums(report,"holder_min",3); high=nums(report,"holder_max",3)
    exact(low,center-size*.5,"independent actual holder minimum")
    exact(high,center+size*.5,"independent actual holder maximum")
    exact(low,[-.125,-.125,-.125],"holder lower fixture bound")
    exact(high,[.125,.125,0],"holder upper fixture bound")
    # WorldBoundary Plane: n_local dot x_local=d_local. Transform through
    # actual rigid plane node into actual bone rest coordinates; no invented wall.
    wall=f32buf(raw(report,"wall_global_transform_hex",48),12).reshape(3,4)
    W=wall[:,:3]
    exact(W.T@W,np.eye(3),"actual wall transform is rigid")
    need(np.linalg.det(W)==1.,"actual wall transform proper")
    pl=nums(report,"wall_shape_plane",4)
    nw=W@pl[:3]; dw=pl[3]+float(nw@wall[:,3])
    pr=np.r_[R.T@nw,dw-float(nw@t)]
    exact(nums(report,"wall_local_plane",4),pr,"world boundary rest transform")
    exact(pr,[0,-1,0,-(2*H+H/32)],"actual static inward-contact fixture plane")
    normal_push=raw(report,"normal_push",112)
    normal_steps=integer(report.get("native_normal_steps"),"native normal steps")
    need(2<normal_steps<=128,"actual native nonrestart schedule")
    return {"owners":owners,"generation":generation,"normal_push":normal_push,"normal_steps":normal_steps,"raw_struct":raw_struct,"holds":np.array(holds),
            "inv":inv,"reach_idx":np.array(reaches),"stiffness":stiffness,"bone":bone,
            "holder_min":low,"holder_max":high,"plane":pr}


def frame_params(row,ctx,ordinal):
    push=raw(row,"push_hex",112); flags,=struct.unpack_from("<I",push,12)
    counts=struct.unpack_from("<4I",push)
    need(counts==(N,NC,0,1 if ordinal==0 else 0),"actual native Push counts/flags, no shapes/muscles")
    P=f32buf(push[16:],24)
    known={0:0,1:0,2:0,3:1/60,5:8,6:.012,7:H,8:0,9:-9.81,10:0,11:1,
           12:0,13:-9.81,14:0,15:1,16:.12,17:20,18:0,19:.04,20:1,21:0,22:1,23:4}
    if ordinal!=0:
        known[9]=known[13]=0
        exact(P[[9,13]],np.zeros(2),"actual native normal gravity release both terms")
    for i,v in known.items(): scalarclose(P[i],v,f"Push field {i}")
    h=H; dt=P[4]; k=max(ctx["stiffness"])
    sound=h/math.sqrt(k*(P[5]+2)/1000); thick=h*h/max(k*P[6]/1000,1e-9)
    longest=1/(1/(.65*sound)+1/(.15*thick))
    steps=integer(row.get("steps"),"actual expected steps")
    if ordinal==0:
        need(steps==120,"native restart steps")
        scalarclose(dt,longest,"native restart step_time")
    else:
        n=max(2,min(128,math.ceil(P[3]/longest)))
        need(steps==n==ctx["normal_steps"] and push==ctx["normal_push"],"native nonrestart _get_steps result and recorded Push")
        scalarclose(dt,min(P[3]/n,longest),"native normal step_time")
    fixture=raw(row,"fixture_hex",224)
    F=f32buf(fixture[:64],16)
    exact(F[:4],[P[4],P[6],P[17],P[7]],"actual Push and Fixture.step represented bytes")
    rho,mount,ks,alpha=F[4:8]
    need(rho==1000 and mount==MOUNT and ks==35000 and alpha==.5,"exact explicit wrapper mount/ks/glide fixture")
    exact(F[8:11],ctx["holder_min"],"Fixture holder min")
    exact(F[12:15],ctx["holder_max"],"Fixture holder max")
    need(F[11]==P[16] and F[15]==0,"Fixture travel and reserved lane")
    co=struct.unpack_from("<4I",fixture,64); ow=struct.unpack_from("<4I",fixture,80)
    need(co==(N,NC,1,0),"explicit one wall, one cube")
    need(ow==(1,2,ctx["generation"],0),"Fixture explicit owner surrogates/generation tags")
    walls=f32buf(fixture[96:144],12).reshape(3,4)
    exact(walls[0],ctx["plane"],"Fixture certified actual wall plane")
    exact(walls[1:],np.zeros((2,4)),"unused wall records must be zero")
    exact(f32buf(fixture[144:144+4*N],N),ctx["raw_struct"],"actual native raw structural Fixture buffer")
    exact(f32buf(fixture[144+4*N:],2),np.zeros(2),"unused structural lanes zero")
    std=u32(raw(row,"status_hex",32),8)
    code,node,stage,completed,gen,reported_steps,inject,reserved=std
    expected_inject=2 if ordinal==1 else NO_NODE
    need(gen==ctx["generation"] and reported_steps==steps and inject==expected_inject and reserved==0,"raw status metadata")
    need(integer(row.get("inject_after"),"inject_after")== (2 if ordinal==1 else -1),"explicit injection scenario")
    if ordinal==1:
        need((code,node,stage,completed)==(10,NO_NODE,0,2),"late injected refusal status")
    else:
        need((code,node,stage,completed)==(0,NO_NODE,4,steps),"actual successful all-substep status")
    for key,v in (("native_prepare_dispatches",1),("native_cells_dispatches",steps),("native_solver_dispatches",steps),("native_show_dispatches",1),("conditional_commit_dispatches",9)):
        need(integer(row.get(key),key)==v,"actual wrapper dispatch count "+key)
    return P,fixture,F,steps,completed,ks,alpha,code


def physical_bounds(k,ctx):
    # Exact admitted axis + finite holder lattice bounds in displacement frame.
    lo=np.full(3,-1e10); hi=np.full(3,1e10)
    r=REST[k]
    if k%2==0:
        lo[:2]=ctx["holder_min"][:2]-r[:2]
        hi[:2]=ctx["holder_max"][:2]-r[:2]
        lo[2]=hi[2]=0.
    else:
        lo[2]=-r[2]
    n=ctx["plane"][:3]; d=ctx["plane"][3]
    axes=np.flatnonzero(n)
    need(len(axes)==1 and abs(n[axes[0]])==1,"axis wall only")
    a=axes[0]
    need((frac(d)/frac(H/32)).denominator==1,"exact lattice wall")
    if n[a]>0: lo[a]=max(lo[a],d-r[a])
    else: hi[a]=min(hi[a],-d-r[a])
    return lo,hi


def check_feasible(q,v,ctx,travel):
    for i in range(N):
        lo,hi=physical_bounds(i,ctx)
        exactq=[frac(x) for x in q[i]]
        for a in range(3):
            need(frac(lo[a])<=exactq[a]<=frac(hi[a]),"exact represented displacement interval violation")
        physical=[frac(REST[i,a])+exactq[a] for a in range(3)]
        need(sum(frac(n)*x for n,x in zip(ctx["plane"][:3],physical))>=frac(ctx["plane"][3]),"physical wall penetration")
        if i%2==0:
            need(q[i,2]==0 and v[i,2]==0,"hard base normal drift")
        else:
            for a in (0,1):
                guard=32*EPS*(abs(REST[i,a])+abs(q[i,a])+abs(ctx["holder_min"][a])+abs(ctx["holder_max"][a])+H)
                need(float(physical[a])>ctx["holder_min"][a]+guard and float(physical[a])<ctx["holder_max"][a]-guard,"upper strict holder footprint failed")
        r2=travel*travel; l2=float(q[i]@q[i])
        need(r2-l2>32*EPS*(r2+l2),"travel boundary not strictly inactive")


def box_reference(A,target,lo,hi):
    """Independent dense-double enumeration with globally verified KKT early exit.
    No shader factor, working-set evolution or active labels copied.
    """
    np.linalg.cholesky(A)
    if np.all(target>=lo) and np.all(target<=hi):return target.copy()
    initial=tuple(np.where(target<lo,1,np.where(target>hi,2,0)))
    for code in itertools.chain((initial,),itertools.product((0,1,2),repeat=len(lo))):
        q=np.zeros_like(target)
        fixed=[i for i,c in enumerate(code) if c]
        free=[i for i,c in enumerate(code) if not c]
        for i in fixed: q[i]=lo[i] if code[i]==1 else hi[i]
        if free:
            M=A[np.ix_(free,free)]
            rhs=np.zeros(len(free)) if not fixed else -A[np.ix_(free,fixed)]@(q[fixed]-target[fixed])
            q[free]=target[free]+np.linalg.solve(M,rhs)
        if np.any(q<lo-1e-11) or np.any(q>hi+1e-11):continue
        g=A@(q-target)
        scale=max(float(np.max(np.abs(A)))*max(float(np.max(np.abs(q-target))),1e-9),1e-12)
        tol=5e-11*scale+1e-14
        if any((c==0 and abs(g[i])>tol) or (c==1 and g[i]<-tol) or (c==2 and g[i]>tol) for i,c in enumerate(code)):continue
        # SPD and all KKT rows certify the unique global minimizer.
        objective=float((q-target)@g)
        need(math.isfinite(objective) and objective>=0,"dense candidate objective")
        return q
    raise Refused("ordinary dense box QP has no feasible KKT solution")


def cell_force(x,v,P,k,old_pressure):
    # Source-independent matrix algebra from MODE_CELLS (523–575).
    s=2*LOCAL_REST/H-1
    h=P[7]; lag=P[6]; dt=P[4]
    d=np.eye(3)+x.T@s/(4*h)
    w=(lag*v).T@s/(4*h)
    cof=np.column_stack([np.cross(d[:,1],d[:,2]),np.cross(d[:,2],d[:,0]),np.cross(d[:,0],d[:,1])])
    volume=float(d[:,0]@cof[:,0])
    spread=float(np.trace(w))
    # Scope first private frame uses keep=0. Retain native recurrence, not
    # candidate reconstructed output, and verify the actual pressure separately.
    need(P[21]==0 and old_pressure==0,"unsupported native persistent pressure in this fixture")
    lasting=0.
    stress=(d+cof*(P[5]*(volume-1+lasting)-1/max(volume,.2))+w+w.T+np.eye(3)*(spread/3))*(-k*h*h*.25)
    a=x+lag*v
    modes=np.column_stack([s[:,0]*s[:,1],s[:,1]*s[:,2],s[:,2]*s[:,0],s[:,0]*s[:,1]*s[:,2]])
    bend=a.T@modes
    bent=3*modes[:,:3]@bend[:,:3].T+1.5*modes[:,3:4]@bend[:,3:4].T
    return s@stress.T+bent*(-k*h/64*P[20])


def velocity_component(q,pre,post,jv,lo,hi,m):
    # M is diagonal. Contact changes only an inward velocity on a reached
    # actual bound. A former A-metric non-contact impulse must fail EXACTLY.
    hit_lower=(q==lo and pre<0.)
    hit_upper=(q==hi and pre>0.)
    if hit_lower or hit_upper:
        need(post==0.0,"active inward velocity not clamped")
        need((jv>0 if hit_lower else jv<0),"physical impulse wrong sign")
        near(np.array(jv),np.array(m*(post-pre)),IMP_TOL,"M-diagonal physical impulse")
        scalarclose(jv,m*(post-pre),"M impulse magnitude from actual vpre",rtol=2e-6)
        return True
    strict_instants(pre,post,"non-contact/tangent/away velocity changed")
    need(jv==0.,"non-contact/tangent/away physical impulse not EXACT zero")
    return False


def audit_step(a,ctx,P,F,ks,alpha,cell_raw):
    # a: 8 nodes, 12 vec4 per node; columns 0..4 native NodeInput;
    # 5..11 x,v,reaction,Jpos,Jv,vpre,native_meta.
    x=a[:,0,:3]; v=a[:,1,:3]; force=a[:,2,:3]; pull=a[:,3,:3]; hold=a[:,4,:]
    q=a[:,5,:3]; vp=a[:,6,:3]; react=a[:,7,:3]; jp=a[:,8,:3]; jv=a[:,9,:3]; pre=a[:,10,:3]; meta=a[:,11,:]
    exact(a[:,[0,1,2,5,6,7,8,9,10],3],np.zeros((N,9)),"TraceNode padding")
    exact(meta[:,0],np.zeros(N),"native FREE contact state")
    exact(meta[:,1],hold[:,2],"native motion packed hold")
    exact(meta[:,2],np.zeros(N),"actual CELLS pressure keep0")
    exact(meta[:,3],SORTED,"trace native sorted index")
    exact(a[:,3,3],ctx["inv"],"native inverse mass passthrough")
    exact(hold[:,0],ctx["raw_struct"],"native raw structural trace")
    exact(hold[:,1],ctx["holds"],"native Point.hold trace")
    exact(hold[:,3],ctx["reach_idx"],"native reach bits trace")
    packed=np.floor(np.minimum(hold[:,1],5e5))+np.minimum(hold[:,3],31)/32.
    exact(hold[:,2],packed,"actual native PREPARE packed hold")
    # Reconstruct genuine native CELLS from preceding actual motion; exact F=I
    # and numerical force reference, not a fabricated external force.
    cf=cell_raw[:NC*24].reshape(NC,8,3)
    exact(cell_raw[NC*24:],np.zeros(NC),"per-cell actual keep0 pressures")
    rf=np.zeros((N,3)); scatter=np.zeros((N,3),np.float32); force_error=0.
    for c,ids in enumerate(CELLS):
        fc=cell_force(x[ids],v[ids],P,ctx["stiffness"][c],0.)
        force_error=max(force_error,near(cf[c],fc,FORCE_TOL,"independent actual per-cell force"))
        near(cf[c].sum(axis=0),np.zeros(3),8*FORCE_TOL,"per-cell internal conservation")
        rf[ids]+=fc
    # Native POINTS sums in ascending inverse slot order 0..7, not cell
    # row order. Degree-four floating-point additions must match the actual
    # order and each unique incident cell contributes exactly once.
    for k in range(N):
        for slot in range(8):
            local=7-slot
            for c,ids in enumerate(CELLS):
                if ids[local]==k:
                    scatter[k]+=cf[c,local].astype(np.float32)
    exact(force,scatter,"actual shared inverse-incidence scatter, each cell once")
    if np.all(x==0) and np.all(v==0): exact(cf,np.zeros((NC,8,3)),"rest per-cell force")
    for k in range(N):
        near(force[k],rf[k],DEG[k]*FORCE_TOL,"summed shared force (individual cell budgets unchanged)")
    near(force.sum(axis=0),np.zeros(3),NC*8*FORCE_TOL,"four-cell internal force conservation")
    check_feasible(x,v,ctx,F[11]);check_feasible(q,vp,ctx,F[11])
    dt,lag,drag,h=F[:4]; mass=1/ctx["inv"]; mb=mass[BASE]
    H0=np.floor(hold[:,2]); reach=(hold[:,2]-H0)*.128
    Htotal=H0.copy()
    for i in range(N):
        if reach[i]>0: Htotal[i]+=10000*min((float(x[i]@x[i])/reach[i]**2)**2,20.)
    hs=np.floor(hold[0,0])
    need(hs>0 and np.all(H0[BASE]>=hs),"positive structural/protected hold")
    gram=np.array([[4,2,2,1],[2,4,1,2],[2,1,4,2],[1,2,2,4]])*ks*h*h/36
    S=np.zeros((len(BASE),len(BASE))); wrongK=np.zeros_like(S)
    localK=np.linalg.inv(np.eye(4)/(mass[0]*hs)+alpha*np.linalg.inv(gram))
    for ids in CELL_BASE:
        S[np.ix_(ids,ids)]+=gram
        wrongK[np.ix_(ids,ids)]+=localK
    D=np.diag(mb*hs)
    K=np.linalg.inv(np.linalg.inv(D)+alpha*np.linalg.inv(S))
    protected=np.diag(mb*(Htotal[BASE]-hs))
    K+=protected;wrongK+=protected
    A=np.diag(mb*(1+dt*drag))+dt*(dt+lag)*K
    wrongA=np.diag(mb*(1+dt*drag))+dt*(dt+lag)*wrongK
    need(abs(K[0,2])>1e-3 and abs(wrongK[0,2])==0,"global distant coupling witness")
    lo=np.array([physical_bounds(i,ctx)[0] for i in range(N)])
    hi=np.array([physical_bounds(i,ctx)[1] for i in range(N)])
    qerr=verr=jerr=0.
    wrong_clip_gap=wrong_local_gap=0.
    clip_witness=local_witness=asym=0
    for axis in (0,1):
        xx=x[BASE,axis]; vv=v[BASE,axis]
        rhs=mb*vv+dt*(force[BASE,axis]+mb*pull[BASE,axis]); b=rhs-dt*(K@xx)
        vstar=np.linalg.solve(A,b); target=xx+dt*vstar
        ref=box_reference(A,target,lo[BASE,axis],hi[BASE,axis])
        got=q[BASE,axis]
        if axis==1 and any(q[k,1]==hi[k,1] and x[k,1]<hi[k,1] and jv[k,1]<-IMP_TOL for k in DISTAL_BASE):
            need(all(lo[k,1]<q[k,1]<hi[k,1] for k in MIDDLE_BASE),"asymmetric distal contact with free shared base")
            asym+=1
            clip=np.clip(target,lo[BASE,axis],hi[BASE,axis])
            wrongtarget=xx+dt*np.linalg.solve(wrongA,rhs-dt*(wrongK@xx))
            local=box_reference(wrongA,wrongtarget,lo[BASE,axis],hi[BASE,axis])
            e=float(np.max(np.abs(got-ref)))
            cg=float(np.max(np.abs(clip-ref))); lg=float(np.max(np.abs(local-ref)))
            wrong_clip_gap=max(wrong_clip_gap,cg);wrong_local_gap=max(wrong_local_gap,lg)
            clip_witness+=int(cg>1e-9 and e<cg/4)
            local_witness+=int(lg>1e-9 and e<lg/4)
        qerr=max(qerr,near(got,ref,POS_TOL,"coupled position QP"))
        jref=A@(got-target)/dt
        jerr=max(jerr,near(jp[BASE,axis],jref,IMP_TOL,"implicit position impulse"))
        # vpre branch is whole four-coordinate block. If float target cannot
        # be classified bit-for-bit, both mathematically equivalent branches
        # must lie within the fixed velocity budget. Real positional correction
        # beyond position tolerance requires the secant branch.
        secant=(got-xx)/dt
        err_sec=float(np.max(np.abs(pre[BASE,axis]-secant)))
        err_star=float(np.max(np.abs(pre[BASE,axis]-vstar)))
        if np.max(np.abs(got-target))>POS_TOL:
            need(err_sec<=VEL_TOL,"corrected block must use secant vpre")
            verr=max(verr,err_sec)
        else:
            need(min(err_sec,err_star)<=VEL_TOL,"native vpre block branch mismatch")
            verr=max(verr,min(err_sec,err_star))
    exact(q[BASE,2],np.zeros(len(BASE)),"hard base displacement")
    exact(vp[BASE,2],np.zeros(len(BASE)),"hard base velocity")
    exact(pre[BASE,2],np.zeros(len(BASE)),"hard base prevelocity")
    exact(jp[BASE,2],np.zeros(len(BASE)),"hard base Jpos")
    exact(jv[BASE,2],np.zeros(len(BASE)),"hard base Jv")
    exact(react[BASE,:2],np.zeros((len(BASE),2)),"hard support tangent reaction")
    near(react[BASE,2],-dt*(force[BASE,2]+mb*pull[BASE,2]),IMP_TOL,"force-only retaining impulse")
    exact(react[UP],np.zeros((len(UP),3)),"upper hard-normal reaction")
    for i in UP:
        m=mass[i]
        den=1+dt*drag+dt*(dt+lag)*Htotal[i]
        vstar=(v[i]+dt*(force[i]/m+pull[i]-Htotal[i]*x[i]))/den
        target=x[i]+dt*vstar
        ref=np.clip(target,lo[i],hi[i])
        qerr=max(qerr,near(q[i],ref,POS_TOL,"ordinary scalar upper constrained position"))
        jerr=max(jerr,near(jp[i],m*den*(q[i]-target)/dt,IMP_TOL,"scalar implicit Jpos"))
        for t in range(3):
            secant=(q[i,t]-x[i,t])/dt
            e1=abs(pre[i,t]-secant);e2=abs(pre[i,t]-vstar[t])
            need((e1 if abs(q[i,t]-target[t])>POS_TOL else min(e1,e2))<=VEL_TOL,"upper vpre mismatch")
    hard=0;contacts=0;nonzero_margin_crossings=0;free=0;tangents=0;nonzero_tangents=0
    for i in range(N):
        active=[]
        for t in range(3):
            if i%2==0 and t==2: hard+=1;continue
            # Independent KKT sign and active/free residual for implicit Jpos.
            on_l=q[i,t]==lo[i,t];on_h=q[i,t]==hi[i,t]
            if on_l: need(jp[i,t]>=-IMP_TOL,"implicit lower Jpos sign")
            elif on_h: need(jp[i,t]<=IMP_TOL,"implicit upper Jpos sign")
            else: need(abs(jp[i,t])<=IMP_TOL,"free positional Jpos residual")
            if velocity_component(q[i,t],pre[i,t],vp[i,t],jv[i,t],lo[i,t],hi[i,t],mass[i]):
                contacts+=1;active.append(t)
                # Test requires actual finite-margin inward crossing of the actual upper y plane.
                if t==1 and abs(jv[i,t])>IMP_TOL and ((on_h and x[i,t]<hi[i,t]) or (on_l and x[i,t]>lo[i,t])):
                    near(np.array(pre[i,t]),np.array((q[i,t]-x[i,t])/dt),VEL_TOL,"actual finite-margin inward crossing secant")
                    nonzero_margin_crossings+=1
            else: free+=1
        if active:
            for t in range(3):
                if t in active or (i%2==0 and t==2):continue
                need(vp[i,t]==pre[i,t] and jv[i,t]==0.,"contact tangent changed")
                tangents+=1;nonzero_tangents+=int(pre[i,t]!=0.)
    need(contacts<=8,"physical active cap exceeded")
    need(np.count_nonzero(np.abs(jp)>IMP_TOL)<=8,"nonzero positional impulse cap exceeded")
    # Includes coupled fixed bounds whose position happens to equal target;
    # the shader itself separately enforces the exact working-set cap.
    need(np.count_nonzero(((q==lo)|(q==hi)) & (np.abs(jp)>IMP_TOL))<=8,"actual nonzero bound multiplier cap")
    return {"force_error_N":force_error,"pos_error_m":qerr,"pre_vel_error_m_s":verr,"pos_impulse_error_Ns":jerr,
            "contact_velocity_axes":contacts,"actual_nonzero_inward_crossings":nonzero_margin_crossings,
            "free_velocity_axes":free,"hard_normal_axes":hard,"unchanged_tangents":tangents,
            "nonzero_unchanged_tangents":nonzero_tangents,"asymmetric_shared_contact":asym,"wrong_clip_witness":clip_witness,"wrong_local_witness":local_witness,"wrong_clip_gap_m":wrong_clip_gap,"wrong_local_gap_m":wrong_local_gap}


def motion_expected(trace_node,row_name):
    # Preserve raw bytes of xyz and actual w from trace metadata; do not
    # regenerate native motion through double conversion except signed zeros.
    out=bytearray(N*32)
    for k,i in enumerate(SORTED):
        base=k*192
        if row_name=="old":
            out[i*32:i*32+12]=trace_node[base:base+12]
            out[i*32+16:i*32+28]=trace_node[base+16:base+28]
        else:
            out[i*32:i*32+12]=trace_node[base+80:base+92]
            out[i*32+16:i*32+28]=trace_node[base+96:base+108]
        out[i*32+12:i*32+16]=trace_node[base+176:base+180]
        out[i*32+28:i*32+32]=trace_node[base+180:base+184]
    return bytes(out)


def audit_frame(row,ctx,ordinal):
    need(isinstance(row,dict) and row.get("label")==LABELS[ordinal],"frame order/label")
    P,fixture,F,steps,completed,ks,alpha,code=frame_params(row,ctx,ordinal)
    before=parse_banks(row,"before");scratch=parse_banks(row,"scratch");after=parse_banks(row,"after")
    need(completed>=1,"no successful native prefix")
    trace=raw(row,"trace_hex",steps*N*192)
    cell_trace=raw(row,"cell_trace_hex",steps*400)
    need(cell_trace[completed*400:]==bytes([SENTINEL])*((steps-completed)*400),"cell trace untouched failure suffix")
    prefix_bytes=completed*N*192
    need(trace[prefix_bytes:]==bytes([SENTINEL])*(len(trace)-prefix_bytes),"failed remainder trace not untouched A5 bytes")
    # Native actual PREPARE/PULL/HISTORY using actual current and previous bank.
    bmat=f32buf(scratch["bones"],12).reshape(3,4)
    exact(bmat,ctx["bone"],"native staged bone pose")
    oldlast=f32buf(before["lasts"],N*8).reshape(N,8)
    oldmotion=f32buf(before["motion"],N*8).reshape(N,8)
    newlast=f32buf(scratch["lasts"],N*8).reshape(N,8)
    pulls=f32buf(scratch["pulls"],N*4).reshape(N,4)
    R=bmat[:,:3];t=bmat[:,3]
    need(scratch["walls"]==bytes(N*48) and before["walls"]==bytes(N*48),"native FREE walls must stay actual zero bytes")
    need(np.all(f32buf(scratch["pressures"],NC)==0) and np.all(f32buf(before["pressures"],NC)==0),"native keep0 pressure")
    for k,i in enumerate(SORTED):
        world=R@REST[k]+t
        if ordinal==0:
            speed=np.zeros(3);change=np.zeros(3);known=0.
            exact(oldmotion[i,:],np.zeros(8),"fresh startup committed motion")
            exact(oldlast[i,:],np.zeros(8),"fresh startup committed Last")
        else:
            speed=(world-(oldlast[i,:3]-P[:3]))/P[3]
            change=np.zeros(3) if oldlast[i,7]==0 else (speed-oldlast[i,4:7])/P[3]
            known=1.
        expected_pull=(P[8:11]-change)@R-P[12:15]
        near(pulls[i,:3],expected_pull,1e-5,"actual native PREPARE gravity/acceleration pull")
        if ordinal!=0:
            exact(expected_pull,np.zeros(3),"fixed-bone released reference pull")
            exact(pulls[i,:3],np.zeros(3),"actual native released gravity pull zero")
        need(pulls[i,3]==ctx["inv"][k],"actual native PREPARE inverse mass")
        exact(newlast[i,:3],world,"native actual history world position")
        near(newlast[i,4:7],speed,1e-6,"actual native history speed")
        need(newlast[i,3]==0 and newlast[i,7]==known,"actual native restart history flags")
    first=f32buf(trace[:N*192],N*48).reshape(N,12,4)
    oldcanon=oldmotion[SORTED]
    if ordinal==0:
        exact(first[:,0,:3],np.zeros((N,3)),"actual startup old x")
        exact(first[:,1,:3],np.zeros((N,3)),"actual startup old v")
    else:
        exact(first[:,0,:3],oldcanon[:,:3],"frame PREPARE preserves committed old x")
        exact(first[:,1,:3],oldcanon[:,4:7],"frame PREPARE preserves committed old v")
    totals={"contact_velocity_axes":0,"actual_nonzero_inward_crossings":0,"free_velocity_axes":0,
            "hard_normal_axes":0,"unchanged_tangents":0,"nonzero_unchanged_tangents":0,"asymmetric_shared_contact":0,"wrong_clip_witness":0,"wrong_local_witness":0}
    maxerrs={"force_error_N":0.,"pos_error_m":0.,"pre_vel_error_m_s":0.,"pos_impulse_error_Ns":0.,"wrong_clip_gap_m":0.,"wrong_local_gap_m":0.}
    final_motion=None;last_raw=None
    for j in range(completed):
        rec=trace[j*N*192:(j+1)*N*192]
        a=f32buf(rec,N*48).reshape(N,12,4)
        exact(a[:,3,:],pulls[SORTED],"trace actual native Pulls differs staged readback")
        if final_motion is not None:
            need(motion_expected(rec,"old")==final_motion,"actual staged per-substep motion chain bytes mismatch")
        cellraw=f32buf(cell_trace[j*400:(j+1)*400],100)
        r=audit_step(a,ctx,P,F,ks,alpha,cellraw)
        for k in totals: totals[k]+=r[k]
        for k in maxerrs: maxerrs[k]=max(maxerrs[k],r[k])
        final_motion=motion_expected(rec,"new")
        last_raw=a
    need(scratch["motion"]==final_motion,"actual staged final motion bytes differ last trace")
    # Successful frame Ends with last native CELLS force before POINTS.
    # Sticky refusal still executes scratch-only CELLS for remaining scheduled
    # substeps, now on unchanged final motion; no commit.
    final_forces=f32buf(scratch["forces"],NC*24).reshape(NC,8,3)
    if code==0:
        exact(final_forces,cellraw[:NC*24].reshape(NC,8,3),"final native CELLS force differs last accepted cell trace")
    else:
        mm=f32buf(scratch["motion"],N*8).reshape(N,8)[SORTED]
        for c,ids in enumerate(CELLS):
            near(final_forces[c],cell_force(mm[ids,:3],mm[ids,4:7],P,ctx["stiffness"][c],0.),FORCE_TOL,"late scratch per-cell force on final motion")
    mfinal=f32buf(scratch["motion"],N*8).reshape(N,8)
    show=f32buf(scratch["shown"],(N+64)*4).reshape(N+64,4)
    exact(show[:N,:3],mfinal[:,:3],"actual SHOW positions")
    exact(show[:N,3],np.zeros(N),"actual SHOW padding")
    need(scratch["shown"][N*16:]==before["shown"][N*16:],"untouched SHOWN muscle tail")
    bt=u32(before["turn"],4);st=u32(scratch["turn"],4)
    need(st[0]==(bt[0]+2)&0xffffffff and st[1:]==bt[1:],"private PREPARE/SHOW turn counter delta")
    if code==0:
        need(after==scratch,"accepted committed bank does not equal actual staged bank bytes")
    else:
        need(after==before,"rejected frame modified a committed bank (motion/history/render/etc)")
        need(scratch["motion"]!=before["motion"],"late injected test had no prior real staged motion change")
        ms=f32buf(scratch["motion"],N*8).reshape(N,8)
        dx=float(np.max(np.linalg.norm(ms[:,:3]-oldmotion[:,:3],axis=1)))
        dv=float(np.max(np.linalg.norm(ms[:,4:7]-oldmotion[:,4:7],axis=1)))
        need(dx>=1e-5 and dv>=1e-3,"actual gravity release failed nontrivial staged motion gate (10um, 1mm/s)")
        # Explicitly preserve measured physical motion magnitude in the receipt.
        late_metrics={"displacement_m":dx,"velocity_change_m_s":dv}
    if code==0:late_metrics=None
    return {"label":row["label"],"completed":completed,"steps":steps,"code":code,
            "totals":totals,"max_errors":maxerrs,"late_scratch_metrics":late_metrics,"before":before,"after":after,
            "fixture":fixture,"push":raw(row,"push_hex",112),"status":raw(row,"status_hex",32),"trace":trace,"cell_trace":cell_trace}


def audit(report,sha,software):
    need(isinstance(report,dict) and report.get("mode")=="actual_native_vulkan_four_cell_frame_transaction","not actual native Vulkan frame transaction")
    need(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"expected linked commit SHA must be 40 lowercase hex")
    engine=report.get("engine")
    need(isinstance(engine,dict) and engine.get("hash")==sha and engine.get("major")==4 and engine.get("minor")==8 and engine.get("build")=="custom_build","actual linked engine hash/build mismatch")
    need(report.get("driver")=="vulkan" and report.get("renderer")=="forward_plus" and isinstance(report.get("display"),str) and report["display"].strip() and report["display"].lower()!="headless","actual Vulkan Forward+ display required")
    device=report.get("native_device_name");vendor=report.get("native_device_vendor")
    need(isinstance(device,str) and device.strip() and isinstance(vendor,str) and vendor.strip(),"actual native RD adapter required")
    if software: need(any(x in device.lower() for x in ("llvmpipe","lavapipe")),"explicit software Vulkan required")
    need(report.get("passed") is True and report.get("failures")==[] and integer(report.get("checks"),"fixture checks")>0,"fixture failure or incomplete report")
    need(report.get("ok") is True and report.get("done") is True and report.get("frame_mode") is True and report.get("native_capture_kind")=="actual_global_rd_private_frame_transaction","completed native global RD frame capture kind required")
    frames=report.get("frames")
    need(isinstance(frames,list) and len(frames)==4,"exact four ordered frame records required")
    ctx=setup(report)
    rows=[audit_frame(row,ctx,i) for i,row in enumerate(frames)]
    a,b,c,d=rows
    need(a["after"]==b["before"] and b["after"]==c["before"] and b["before"]==d["before"],"actual consecutive/sibling committed prefix differs")
    need(c["push"]==d["push"] and c["fixture"]==d["fixture"] and c["status"]==d["status"],"retry/sibling actual input and status differ")
    need(c["after"]==d["after"] and c["trace"]==d["trace"] and c["cell_trace"]==d["cell_trace"],"retry differs from independent no-failed-frame sibling byte-for-byte")
    crossing=sum(x["totals"]["actual_nonzero_inward_crossings"] for x in rows[:3])
    need(crossing>0,"no real finite-margin nonzero physical inward Jv; boundary-only case insufficient")
    need(a["totals"]["actual_nonzero_inward_crossings"]>0,"initial actual inward-contact startup did not cross and physically clamp wall")
    need(a["totals"]["asymmetric_shared_contact"]>0,"actual distal inward contact with shared base free required")
    need(a["totals"]["wrong_clip_witness"]>0 and a["totals"]["wrong_local_witness"]>0,"actual native distinguishes both wrong solver counterfactuals")
    totals={k:sum(x["totals"][k] for x in rows) for k in rows[0]["totals"]}
    maxerrs={k:max(x["max_errors"][k] for x in rows) for k in rows[0]["max_errors"]}
    public_rows=[{k:v for k,v in x.items() if k not in ("before","after","fixture","push","status","trace","cell_trace")} for x in rows]
    return {"mode":"actual_native_four_cell_independent_raw_audit","passed":True,"engine_sha":sha,
            "device_name":device,"native_solver_source_git_blob":SOURCE_SHA,"verified_frames":4,"verified_commits":3,"verified_late_gpu_refusals":1,
            "verified_exact_retry_sibling":True,"verified_steps":sum(x["completed"] for x in rows),
            "totals_including_sibling":totals,"max_errors":maxerrs,"frames":public_rows,
            "scope":"Actual generated four-cell degree-four shared global compliance staged frame, static axis plane, physical diagonal M projection only; not native production skin link, curved-pad acceptance, fidelity or GPU performance."}


def load_strict(path):
    need(path.stat().st_size<=16*1024*1024,"oversized frame report")
    def pairs(xs):
        result={}
        for k,v in xs:
            need(k not in result,"duplicate JSON key")
            result[k]=v
        return result
    def constant(x): raise Refused("nonfinite JSON constant "+x)
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs,parse_constant=constant)


def negative_selftests():
    # Never build any positive actual-shaped record. Each report here omits
    # setup/raw frame state and is deliberately refused at the identity gate.
    count=0
    def reject(fn,label):
        nonlocal count
        try: fn()
        except (Refused, ValueError, TypeError, KeyError, struct.error): count+=1;return
        raise RuntimeError("invalid control admitted: "+label)
    fake="0123456789abcdef0123456789abcdef01234567"
    root={"mode":"actual_native_vulkan_four_cell_frame_transaction","engine":{"hash":fake,"major":4,"minor":8,"build":"custom_build"},"driver":"vulkan","renderer":"forward_plus","display":"X11","native_device_name":"llvmpipe unit-only","native_device_vendor":"unit-only","passed":True,"failures":[],"checks":1,"ok":True,"done":True,"frame_mode":True,"native_capture_kind":"actual_global_rd_private_frame_transaction","frames":[]}
    for label,change in [
        ("empty",None),("schema mode",{"mode":"schema_only"}),("stock engine",{"engine":dict(root["engine"],build="official")}),
        ("hash mismatch",{"engine":dict(root["engine"],hash="f"*40)}),("headless",{"display":"headless"}),("OpenGL",{"driver":"opengl3"}),
        ("mobile",{"renderer":"mobile"}),("missing device",{"native_device_name":""}),("hardware when software requested",{"native_device_name":"RX unit"}),
        ("failed fixture",{"passed":False}),("errors",{"failures":["unit"]}),("no frames",{}),("one frame",{"frames":[{}]}),("missing setup",{"frames":[{}, {}, {}, {}]})]:
        data={} if change is None else dict(root,**change)
        reject(lambda data=data:audit(data,fake,True),label)
    # Adversarial unit calls, not native GPU records or fake frame evidence.
    for label,fn in [
        ("bad hex",lambda:raw({"r":"zz"},"r",1)),
        ("truncated hex",lambda:raw({"r":"00"},"r",2)),
        ("nonfinite float",lambda:f32buf(bytes.fromhex("0000c07f"),1)),
        ("bad ID",lambda:ident(42,"owner")),
        ("incorrect snapshot keys",lambda:parse_banks({"before":{}},"before")),
        ("wrong noncontact Jv",lambda:velocity_component(0.,.2,.2,1e-10,-.1,.1,0.004)),
        ("free velocity altered",lambda:velocity_component(0.,.2,.19,-.00004,-.1,.1,0.004)),
        ("wrong inward upper sign",lambda:velocity_component(.1,.2,0.,.0008,-.1,.1,0.004)),
        ("inward upper not clamped",lambda:velocity_component(.1,.2,.1,-.0004,-.1,.1,0.004)),
        ("outward from upper incorrectly blocked",lambda:velocity_component(.1,-.2,0.,.0008,-.1,.1,0.004)),
        ("wrong lower impulse magnitude",lambda:velocity_component(-.1,-.2,0.,.0001,-.1,.1,0.004)),
        ("nonpositive dense matrix",lambda:box_reference(-np.eye(4),np.zeros(4),np.full(4,-1.),np.ones(4))),
    ]:
        if label=="nonpositive dense matrix":
            try: fn()
            except np.linalg.LinAlgError:count+=1
            else: raise RuntimeError("non-SPD dense matrix admitted")
        else: reject(fn,label)
    # Ordinary algebra-only witness, not an actual native record.
    r=box_reference(np.array([[2.,.6],[.6,1.]]),np.array([1.5,0.]),np.array([-2.,-2.]),np.array([1.,2.]))
    near(r,np.array([1.,.3]),1e-12,"dense independent coupled arithmetic control")

    # Negative-only topology controls: old one-cell counts and layouts cannot
    # validate the new fixture. No constructed positive GPU report.
    reject(lambda:parse_banks({"before":{k:"00"*n for k,n in dict(BANK_SIZES,motion=256).items()}},"before"),"one-cell motion bank length")
    reject(lambda:raw({"cell_trace_hex":"a5"*384},"cell_trace_hex",400),"missing pressure lanes")
    reject(lambda:velocity_component(.001,.05,0.,-.05*(1/INV),-.1,.001,4/INV),"degree-four shared-node impulse with quarter mass")
    G=np.array([[4.,2.,2.,1.],[2.,4.,1.,2.],[2.,1.,4.,2.],[1.,2.,2.,4.]])*35000*H*H/36
    d2=np.array([1,2,1,1,2,1]);D=np.diag(d2/INV*2240)
    S=np.zeros((6,6)); W=np.zeros_like(S)
    for ids in ([0,1,3,4],[1,2,4,5]):
        S[np.ix_(ids,ids)]+=G
        W[np.ix_(ids,ids)]+=np.linalg.inv(np.eye(4)*INV/2240+.5*np.linalg.inv(G))
    K=np.linalg.inv(np.linalg.inv(D)+.5*np.linalg.inv(S))
    need(abs(K[0,2])>.1 and W[0,2]==0.,"ordinary global-vs-local algebra witness")
    M=np.diag(d2/INV)
    A=M*(1+.0028*20)+.0028*(.0028+.012)*K
    target=np.full(6,.001); hi=np.ones(6);hi[[2,5]]=.0005
    ref=box_reference(A,target,-np.ones(6),hi)
    wrong=np.minimum(target,hi)
    need(np.max(np.abs(ref-wrong))>1e-6,"ordinary global QP differs from clip")

    reject(lambda:parse_banks({"before":{k:"00"*n for k,n in dict(BANK_SIZES,forces=192).items()}},"before"),"two-cell force bank length")
    reject(lambda:raw({"cell_trace_hex":"a5"*200},"cell_trace_hex",400),"old two-cell trace stride")
    need(np.array_equal(DEG,np.array([1,1,2,2,1,1,2,2,4,4,2,2,1,1,2,2,1,1])),"four-cell center and edge incidence")
    need(len(np.where(DEG==4)[0])==2,"unique center base and upper")
    S4=np.zeros((9,9));W4=np.zeros_like(S4)
    for ids in CELL_BASE:
        S4[np.ix_(ids,ids)]+=G
        W4[np.ix_(ids,ids)]+=np.linalg.inv(np.eye(4)*INV/2240+.5*np.linalg.inv(G))
    D4=np.diag(DEG[BASE]/INV*2240)
    K4=np.linalg.inv(np.linalg.inv(D4)+.5*np.linalg.inv(S4))
    need(abs(K4[0,2])>1e-3 and W4[0,2]==0.,"actual four-cell topology arithmetic global coupling")
    need(np.linalg.eigvalsh(K4).min()>0 and D4[4,4]==4*D4[0,0],"four-cell SPD and center structural mass")
    return {"mode":"negative_controls_only","passed":True,"explicit_refusals":count,
            "ordinary_dense_arithmetic_controls":4,"actual_native_frames":0,"actual_native_dispatches":0}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",nargs="?",type=Path)
    p.add_argument("--engine-sha")
    p.add_argument("--require-software",action="store_true")
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    try:
        if args.self_test:
            need(args.report is None and args.engine_sha is None,"self-test takes no actual frame report")
            result=negative_selftests()
        else:
            need(args.report is not None and args.engine_sha is not None,"actual report and independently pinned engine SHA required")
            result=audit(load_strict(args.report),args.engine_sha,args.require_software)
        print(json.dumps(result,sort_keys=True,indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, OverflowError, struct.error, np.linalg.LinAlgError) as e:
        print(json.dumps({"mode":"native_frame_audit_refused","passed":False,"reason":str(e)},sort_keys=True))
        return 1


if __name__=="__main__":
    raise SystemExit(main())


