"""Targeted clipped-grid Q1 area/volume integration for neutral hemisphere.

Every strict positive cut cell is explicitly found via distance to its box.
Circle breakpoints partition each xy cell into strips and vertical-height
bands. The z hat integral is analytic, x/y use mapped Gauss-Legendre.
Refuse ambiguous tangency, support outside holder, missing/extraneous exact
support masks and positive-area/zero-mass samples; no general geometry claim.
"""
import itertools,json,math,time
from collections import defaultdict
import numpy as np
from numpy.polynomial.legendre import leggauss
from planar_column_witness import (
    R,CENTERS,HOLDER_R,HOLDER_DEPTH,RHO,Q_HYPOTHETICAL,HOLD,KS,AREA,VOLUME,
    TOL,l1_common,xy_world,projection_tests,column_lumps
)
GEOM_TOL=1e-12*R**2
SUM_REL_MAX=1e-5
NODE_L1_MAX=1e-4

def gap_to_interval(c,l,r):
    return max(l-c,0.,c-r)

def in_cell_radius_2(cen,x0,x1,y0,y1):
    return gap_to_interval(cen[0],x0,x1)**2+gap_to_interval(cen[1],y0,y1)**2

def clipped_lumps(cen,h,shift,n):
    cx,cy=cen; sx,sy=shift[:2]
    nz=math.ceil(R/h)
    heights=np.arange(nz)*h
    radii=np.sqrt(np.maximum(0.,R*R-heights**2))
    nodes,w=leggauss(n)
    al=defaultdict(float);vl=defaultdict(float);expected_a=set();expected_v=set()
    samples=0;positive_cells=0;positive_voxels=0
    for i in range(math.floor((cx-R-sx)/h),math.floor((cx+R-sx)/h)+1):
      x0=sx+i*h;x1=x0+h
      for j in range(math.floor((cy-R-sy)/h),math.floor((cy+R-sy)/h)+1):
        y0=sy+j*h;y1=y0+h
        mind2=in_cell_radius_2(cen,x0,x1,y0,y1)
        if abs(mind2-R*R)<=GEOM_TOL:
            return None,None,{'refused':'near-tangent area cut geometry is numerically ambiguous'}
        if mind2>=R*R:continue
        positive_cells+=1
        offsets=list(itertools.product((0,1),repeat=2))
        expected_a.update((i+a,j+b) for a,b in offsets)
        # Strict positive volume voxels. No z shift, so z=k*h.
        levels=[]
        for k,z0 in enumerate(heights):
            gap2=mind2+z0*z0-R*R
            if abs(gap2)<=GEOM_TOL:
                return None,None,{'refused':'near-tangent volume cut geometry is numerically ambiguous'}
            if gap2<0:
                levels.append(k);positive_voxels+=1
                expected_v.update((i+a,j+b,k+c) for a,b,c in itertools.product((0,1),repeat=3))
        # Subdivide x at the boundary-circle and each vertical band-circle's
        # extrema and intersections with y bounds (top/bottom of cell).
        xl=max(x0,cx-R);xr=min(x1,cx+R)
        xb=[xl,xr]
        for rr in radii[levels]:
            roots=[cx-rr,cx+rr]
            for yy in (y0,y1):
                if abs(yy-cy)<rr:
                    root=math.sqrt(max(0.,rr*rr-(yy-cy)**2))
                    roots.extend((cx-root,cx+root))
            xb.extend(x for x in roots if xl<x<xr)
        xb=sorted(set(xb))
        XX=[];YY=[];WW=[]
        for l,r in zip(xb,xb[1:]):
            if r<=l:continue
            for x,wx in zip((l+r)/2+(r-l)/2*nodes,(r-l)/2*w):
                dx=x-cx
                outer2=R*R-dx*dx
                if outer2<=0:continue
                outer=math.sqrt(outer2)
                yl=max(y0,cy-outer);yr=min(y1,cy+outer)
                if yr<=yl:continue
                yb=[yl,yr]
                for rr in radii[levels]:
                    inner2=rr*rr-dx*dx
                    if inner2>0:
                        d=math.sqrt(inner2)
                        yb.extend(y for y in (cy-d,cy+d) if yl<y<yr)
                yb=sorted(set(yb))
                for a,b in zip(yb,yb[1:]):
                    if b<=a:continue
                    ys=(a+b)/2+(b-a)/2*nodes
                    yw=wx*(b-a)/2*w
                    XX.extend([x]*len(ys));YY.extend(ys);WW.extend(yw)
        if not XX:return None,None,{'refused':'positive cut cell not sampled'}
        x=np.asarray(XX);y=np.asarray(YY);weight=np.asarray(WW);samples+=len(x)
        uf=(x-x0)/h;vf=(y-y0)/h
        # Reject any shape weight outside physical reference cell (tolerate
        # roundoff at boundaries but never assign exterior samples).
        if not (np.all(uf>=-1e-13) and np.all(uf<=1+1e-13) and np.all(vf>=-1e-13) and np.all(vf<=1+1e-13)):
            return None,None,{'refused':'quadrature escaped cell'}
        uf=np.clip(uf,0.,1.);vf=np.clip(vf,0.,1.)
        H2=R*R-(x-cx)**2-(y-cy)**2
        if np.any(H2< -GEOM_TOL):
            return None,None,{'refused':'quadrature escaped analytic hemisphere'}
        H=np.sqrt(np.maximum(H2,0.))
        if np.any(H<=0.):return None,None,{'refused':'zero-height positive quadrature sample'}
        for aa,bb in offsets:
            ww=weight*(uf if aa else 1-uf)*(vf if bb else 1-vf)
            vkey=(i+aa,j+bb);val=float(ww.sum())
            if val>0:al[vkey]+=val
            for k in levels:
                L=np.clip(H-k*h,0,h);up=L*L/(2*h);low=L-up
                for off,fn in ((0,low),(1,up)):
                    vol=float(np.dot(ww,fn))
                    if vol>0:vl[vkey+(k+off,)]+=vol
    missing_a=len(expected_a-al.keys());extra_a=len(al.keys()-expected_a)
    missing_v=len(expected_v-vl.keys());extra_v=len(vl.keys()-expected_v)
    info={'refused':None,'sample_count':samples,'positive_area_cells':positive_cells,'positive_volume_voxels':positive_voxels,
          'area_nodes_expected':len(expected_a),'volume_nodes_expected':len(expected_v),
          'missing_a':missing_a,'extra_a':extra_a,'missing_v':missing_v,'extra_v':extra_v,
          'near_tangent_squared_tolerance_m2':GEOM_TOL}
    if missing_a or extra_a or missing_v or extra_v:
        info['refused']='exact support mask mismatch'
        return None,None,info
    return dict(al),dict(vl),info

def run(h,shift,holder=HOLDER_R,centers=CENTERS,orders=(8,16)):
    if shift[2]!=0:
        return {'refused':'unaligned plane'}
    if any(np.linalg.norm(np.asarray(a)-b)<=2*R for a,b in itertools.combinations(centers,2)):
        return {'refused':'touching/overlapping pad owners'}
    pads=[];area_sets=[];volume_sets=[]
    for cen in centers:
        a0,m0,lo=clipped_lumps(cen,h,shift,orders[0])
        a1,m1,hi=clipped_lumps(cen,h,shift,orders[1])
        if lo['refused'] or hi['refused']:
            return {'refused':'cut geometry or exact support check failed','lo':lo,'hi':hi}
        if any(np.linalg.norm(xy_world(k,h,shift))>holder+TOL for k in a1):
            return {'refused':'positive area node outside actual holder'}
        if any(m1.get(k+(0,),0.)<=0 for k in a1):
            return {'refused':'area without soft mass'}
        A=sum(a1.values());V=sum(m1.values())
        Aerr=A/AREA-1;Verr=V/VOLUME-1
        Aerrlo=sum(a0.values())/AREA-1;Verrlo=sum(m0.values())/VOLUME-1
        a_l1=l1_common(a0,a1,AREA);v_l1=l1_common(m0,m1,VOLUME)
        # Predeclared independent analytic-sum and low/high integrated nodal gates.
        if max(abs(Aerr),abs(Verr))>SUM_REL_MAX or max(a_l1,v_l1)>NODE_L1_MAX:
            return {'refused':'quadrature convergence gate','Aerr':Aerr,'Verr':Verr,'Aerrlo':Aerrlo,'Verrlo':Verrlo,
                    'area_l1':a_l1,'volume_l1':v_l1,'lo':lo,'hi':hi}
        Kold={k: HOLD*Q_HYPOTHETICAL*m1[k+(0,)]/(h*h) for k in a1}
        Kphys={k:KS*a for k,a in a1.items()}
        stiff=[]
        for alpha in (.1,.5,1.):
            ar=sum((1-alpha)*Kold[k]+alpha*Kphys[k] for k in a1)
            se=sum(1/(1/Kold[k]+alpha/Kphys[k]) for k in a1)
            stiff.append({'alpha':alpha,'old':sum(Kold.values()),'arithmetic':ar,'series':se,'limit':KS*AREA/alpha,
                          'series_rel_deficit':1-se/(KS*AREA/alpha)})
        pads.append({'area_rel_error':Aerr,'volume_rel_error':Verr,
                     'area_rel_error_low':Aerrlo,'volume_rel_error_low':Verrlo,'area_l1':a_l1,'volume_l1':v_l1,
                     'lo':lo,'hi':hi,'boundary_soft_mass_min_kg':RHO*min(m1[k+(0,)] for k in a1),
                     'max_Kphys_over_m_s2':max(Kphys[k]/(RHO*m1[k+(0,)]) for k in a1),
                     'pure_robin_K_N_m':KS*A,'translation_1mm_force':KS*A*.001,'translation_1mm_energy':.5*KS*A*1e-6,
                     'stiffness':stiff})
        area_sets.append(set(a1));volume_sets.append(set(m1))
    # Rigid holder has an explicit analytic disk, not an inferred voxel label.
    # Firm holder DOF owner ID differs at all coincident boundary coordinates.
    holder_keys=set.union(*area_sets)
    named={('firm',)+k+(0,) for k in holder_keys}
    for i,v in enumerate(volume_sets):named.update((f'soft_{i}',)+k for k in v)
    assert len(named)==len(holder_keys)+sum(map(len,volume_sets))
    return {'refused':None,'h':h,'shift':shift,'pads':pads,'named_owner_dofs':len(named),
            'firm_or_soft_same_coordinate_count':sum(map(len,area_sets)),
            'between_pad_same_coordinate_count':sum(len(a&b) for a,b in itertools.combinations(volume_sets,2)),
            'holder_mass_exact_kg_not_part_of_soft_solver':RHO*math.pi*holder**2*HOLDER_DEPTH}

if __name__=='__main__':
    start=time.perf_counter()
    result={'scope':'offline targeted cut-cell neutral witness, strict geometric mask in finite precision not directed rounding; no engine',
            'orders':[8,16],'sum_relative_gate':SUM_REL_MAX,'node_l1_gate':NODE_L1_MAX,'cases':[]}
    for h in (.0252,.0126,.0084,.0063):
        for shift in ((0.,0.,0.),(.37*h,.21*h,0.)):
            d=run(h,shift);d['h']=h;d['shift']=shift;result['cases'].append(d)
            print(h,shift,d['refused'],file=__import__('sys').stderr)
    result['controls']=[run(.0252,(0,0,.0126)),run(.0252,(0,0,0),centers=[(-.04,0),(.04,0)]),
                        run(.0252,(0,0,0),holder=.065,centers=[(0,0)])]
    assert all(x['refused'] for x in result['controls'])
    result['seconds']=time.perf_counter()-start
    print(json.dumps(result,indent=2,allow_nan=False))
