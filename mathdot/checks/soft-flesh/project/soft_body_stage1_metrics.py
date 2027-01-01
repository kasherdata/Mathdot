#!/usr/bin/env python3
"""Soft body fixes Stage 1: evaluate actual native cage display-motion readback."""
import argparse
import json
import math
from pathlib import Path
import numpy as np

EPS = .001


def load_case(folder):
    m = json.loads((folder / 'manifest.json').read_text())
    rows = json.loads((folder / 'frames.json').read_text())
    assert m['schema'] == 'soft-body-stage1-v1' and m['native_display_readback'] and m['complete'] and m['failures'] == 0
    assert len(rows) == m['frames'] == 5 * m['fps'] + 1 and len(m['probes']) == m['pads']
    assert all(r['observed_frame'] == k and abs(r['observed_time'] - k/m['fps']) < 1e-7 for k,r in enumerate(rows))
    n = m['cage_count']
    points = np.fromfile(folder / 'cage_points.f32',dtype='<f4').reshape(n,3).astype(np.float64)
    raw = folder / 'moves.f32'
    assert raw.stat().st_size == len(rows)*n*12
    moves = np.memmap(raw,dtype='<f4',mode='r',shape=(len(rows),n,3))
    assert np.isfinite(points).all()
    spacing = float(m['fine'] if m['fine'] > 0 else m['native_initial']['cell_size'])
    assert spacing > 0
    return m,rows,points,moves,spacing


def follow(query,points,h):
    """Same normalized 27 quadratic weights as MathdotFleshBody::follow/gap.py.
    Double CPU reconstruction, not exact renderer quantized weights or refined skin.
    """
    lo = points.min(axis=0)
    ids = np.rint((points-lo)/h).astype(np.int64)
    assert np.max(np.abs((points-lo)-h*ids)) < max(1e-5,h*1e-3), 'unexpected cage grid'
    table = {tuple(x):i for i,x in enumerate(ids)}
    assert len(table)==len(points), 'duplicate cage grid key'
    at = (query-lo)/h
    base = np.floor(at+.5).astype(np.int64)
    d = at-base
    w = np.stack([.5*(.5-d)**2,.75-d*d,.5*(.5+d)**2],axis=1)
    inds = np.zeros((len(query),27),np.int64)
    vals = np.zeros((len(query),27),np.float64)
    for j in range(27):
        x,y,z = j//9,j//3%3,j%3
        keys = base + np.array([x-1,y-1,z-1])
        for i,k in enumerate(keys):
            idx=table.get(tuple(k))
            if idx is not None:
                inds[i,j]=idx; vals[i,j]=w[i,x,0]*w[i,y,1]*w[i,z,2]
    total=vals.sum(axis=1)
    valid=total>=.05
    vals=np.divide(vals,total[:,None],out=np.zeros_like(vals),where=valid[:,None])
    return inds,vals,int((~valid).sum())


def signed_volume_centroid(p,faces,origin):
    q=p-origin
    a,b,c=q[faces[:,0]],q[faces[:,1]],q[faces[:,2]]
    vol=np.einsum('ij,ij->i',a,np.cross(b,c))/6
    total=float(vol.sum())
    centroid=origin+(np.sum((a+b+c)*vol[:,None],axis=0)/(4*total)) if abs(total)>1e-15 else np.full(3,np.nan)
    return total,centroid


def edges_of(faces):
    e=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);e.sort(axis=1)
    return np.unique(e,axis=0)


def clip_poly(poly,axis,limit,sign):
    # sign*(coord-limit)>=0, exact triangle-plane clipping in represented linear proxy.
    result=[]
    if not len(poly):return result
    prev=poly[-1];pd=sign*(prev[axis]-limit)
    for cur in poly:
        cd=sign*(cur[axis]-limit)
        if (pd>=0)!=(cd>=0):result.append(prev+(cur-prev)*(pd/(pd-cd)))
        if cd>=0:result.append(cur)
        prev,pd=cur,cd
    return result


def first_rest(trace,fps,end,threshold=.001):
    # Predeclared strict diagnostic threshold: max local proxy vertex speed
    # below 1mm/s for half a second; null means no sustained rest observed.
    n=math.ceil(.5*fps)
    for k in range(math.ceil(end*fps),len(trace)-n+1):
        if all(x.get('max_proxy_speed_m_s',float('inf'))<threshold for x in trace[k:k+n]):
            return k/fps-end
    return None


def nearest_vertex(A,B):
    # Upper bound on nearest surface distance, not exact triangle clearance.
    best=float('inf')
    for a in np.array_split(A,max(1,math.ceil(len(A)/128))):
        d=np.sum((a[:,None,:]-B[None,:,:])**2,axis=2)
        best=min(best,float(d.min()))
    return math.sqrt(best)


def run(folder,lag):
    m,rows,points,moves,h=load_case(folder)
    pads=[setup_pad(p,points,h) for p in m['probes']]
    last=[None]*len(pads);traces=[[] for _ in pads];pair_trace=[]
    fps=m['fps'];keys={0,round(1*fps),round(1.3*fps),round(2.0*fps),round(2.8*fps),round(3.0*fps),round(3.12*fps),round(4.2*fps),5*fps}
    for k,row in enumerate(rows):
        raw=np.asarray(moves[k],dtype=np.float64);assert np.isfinite(raw).all(),f'nonfinite frame{k}'
        state=rows[max(0,k-lag)]
        vv=[]
        for i,p in enumerate(pads):
            v=p['p']+np.einsum('nk,nki->ni',p['w'],raw[p['which']]);vv.append(v)
            met=metric(p,v,state,m,last[i]);last[i]=v
            met['observed_frame']=k;met['observed_time']=row['observed_time'];met['assumed_state_time']=state['observed_time']
            traces[i].append(met)
        if len(vv)==2:
            L=vv[0][:pads[0]['cap']];R=vv[1][:pads[1]['cap']]
            row2={'observed_frame':k,'projected_lateral_gap_m':float(R[:,0].min()-L[:,0].max())}
            if k in keys:row2['nearest_dome_vertex_distance_m_upper_bound']=nearest_vertex(L,R)
            pair_trace.append(row2)
    end=1.0 if m['scenario'] in ('sudden_stop','teleport') else 3.12 if m['scenario']=='release' else 0.0 if m['scenario']=='standing' else 4.2
    summaries=[]
    for i,p in enumerate(pads):
        trace=traces[i];valid=[f for f in trace if 'invalid_volume' not in f]
        if not valid:raise ValueError('all probe volumes degenerate')
        summary={'center_x_m':float(p['origin'][0]),'rest_signed_volume_m3':p['volume'],
                 'uncovered_probe_vertices':p['unsupported'],'invalid_volume_frames':len(trace)-len(valid),
                 'volume_min_ratio':min(x['volume_ratio'] for x in valid),'volume_max_ratio':max(x['volume_ratio'] for x in valid),
                 'negative_signed_volume_frames':sum(x['volume_ratio']<=0 for x in valid),
                 'peak_centroid_shift_m':max(x['centroid_shift_norm_m'] for x in valid),
                 'peak_hanging_ratio':max(x['hanging_ratio'] for x in valid),
                 'peak_stretch_p95':max(x['stretch_p95'] for x in valid),
                 'peak_stretch_mean_top5pct':max(x['stretch_mean_top5pct'] for x in valid),
                 'peak_stretch_max':max(x['stretch_max'] for x in valid),
                 'peak_dome_displacement_m':max(x['dome_max_displacement_m'] for x in valid),
                 'peak_dome_normal_reversal_count_proxy':max(x['dome_normal_reversal_count_proxy'] for x in valid),
                 'peak_cap_abs_z_m':max(max(abs(x['cap_z_min_m']),abs(x['cap_z_max_m'])) for x in valid),
                 'rest_after_motion_end_s':first_rest(trace,fps,end),'rest_speed_threshold_m_s':.001,'rest_sustained_seconds':.5,
                 'rest_after_motion_end_5mm_s':first_rest(trace,fps,end,.005),
                 'key_frames':[trace[k] for k in sorted(keys)]}
        summaries.append(summary)
    perf={'max_cells_x_steps':max(r['cells']*r['steps']+r['touch_cells']*r['touch_steps'] for r in rows),
          'max_moving_cells_x_steps':max(r['moving_cells']*r['steps']+r['touch_cells_awake']*r['touch_steps'] for r in rows),
          'median_cpu_dispatch_msec':float(np.median([r['frame_msec_cpu'] for r in rows]))}
    result={'schema':'soft-body-stage1-metrics-v1','observed_native_display_readback':True,
            'scope':'CPU reconstructed pad partition; signed volume/cap and surface proxy, not exact rendered vertices or certified self-intersection-free physical volume',
            'async_time':'No source frame tag; state is approximated by requested lag. Static late hold preferred. Dynamic timings provisional.',
            'lag_frames_assumed':lag,'scenario':m['scenario'],'radius':m['radius'],'fps':fps,'weight':m['weight'],'pad_soft_weight':m['pad_soft_weight'],
            'body_fat':m['body_fat'],'cell':m['cell'],'fine':m['fine'],'plate_thickness':m['plate_thickness'],'grid_spacing_m':h,
            'support_overlap_indices':len(pads[0]['support']&pads[1]['support']) if len(pads)==2 else 0,
            'support_overlap_scope':'nonzero quadratic readback interpolation indices shared by pad probes; not proof of joined physical cells',
            'performance_proxy':perf,'pad_summaries':summaries,'per_pad_series':traces,'pair_series':pair_trace,
            'acceptance':'baseline evidence only; no reference agreement or actual solver repair claim'}
    path=folder/('metrics.json' if lag==0 else f'metrics_lag{lag}.json')
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('SOFT_BODY_STAGE1_METRICS',m['scenario'],len(rows),'frames',len(pads),'pads',f'lag={lag}',f'support_overlap={result["support_overlap_indices"]}')
    for s in summaries:print('volume',s['volume_min_ratio'],s['volume_max_ratio'],'centroid',s['peak_centroid_shift_m'],'p95/top5',s['peak_stretch_p95'],s['peak_stretch_mean_top5pct'],'rest',s['rest_after_motion_end_s'])


def contact_plane(p,dome,axis,plane,side,thickness,bounds):
    # side=+1 means outside positive plane; -1 means outside negative plane.
    signed=side*(p[:,axis]-plane)
    tri=p[dome];s=signed[dome]
    candidates=tri[(s.max(axis=1)>=-EPS)&(s.min(axis=1)<=EPS)]
    clipped=[]
    for poly in candidates:
        poly=clip_poly(poly,axis,plane-EPS,1)
        poly=clip_poly(poly,axis,plane+EPS,-1)
        for coord,lo,hi in bounds:
            poly=clip_poly(poly,coord,lo,1)
            poly=clip_poly(poly,coord,hi,-1)
        clipped.extend(poly)
    axes=[a for a in range(3) if a!=axis]
    width=(np.ptp(np.asarray(clipped),axis=0)[axes].tolist() if clipped else [0.,0.])
    within=np.ones(len(p),dtype=bool)
    for coord,lo,hi in bounds:
        within &= (p[:,coord]>=lo)&(p[:,coord]<=hi)
    local=signed[within]
    return {'normal_axis':axis,'side':side,'transverse_axes':axes,'slab_half_width_m':EPS,
            'transverse_width_m':width,'slab_candidate_triangles':len(candidates),
            'finite_plate_footprint':bounds,
            'penetration_max_m':max(0.,float(local.max())) if len(local) else 0.,
            'vertices_beyond_back':int(np.count_nonzero(local>thickness)),
            'vertices_behind_front':int(np.count_nonzero(local>EPS)),
            'vertices_outside_footprint_past_front':int(np.count_nonzero((~within)&(signed>EPS)))}


def capsule_contact(p,c,axis,r,half):
    rel=p-c
    t=np.clip(rel@axis,-half,half)
    d=np.linalg.norm(rel-t[:,None]*axis,axis=1)-r
    near=p[np.abs(d)<=EPS]
    return {'sampled_near_vertices':len(near),'axis_width_m':float(np.ptp((near-c)@axis)) if len(near) else 0.,
            'z_width_m':float(np.ptp(near[:,2])) if len(near) else 0.,'penetration_max_m':max(0.,float(-d.min()))}


def setup_pad(probe,points,h):
    p=np.asarray(probe['vertices'],np.float64);f=np.asarray(probe['faces'],np.int64);dome=f[:int(probe['dome_face_count'])]
    cx=float(probe['center']);origin=np.array([cx,0,0]);e=edges_of(dome)
    u=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);u.sort(axis=1)
    _,counts=np.unique(u,axis=0,return_counts=True);assert (counts==2).all(), 'open probe'
    vol,centroid=signed_volume_centroid(p,f,origin);assert vol>0 and np.isfinite(centroid).all()
    which,w,unsupported=follow(p,points,h)
    assert unsupported==0, 'probe has no reliable cage support'
    lens=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1);assert (lens>0).all()
    norms=np.cross(p[dome[:,1]]-p[dome[:,0]],p[dome[:,2]]-p[dome[:,0]])
    return dict(p=p,f=f,dome=dome,e=e,lens=lens,origin=origin,volume=vol,centroid=centroid,
                which=which,w=w,cap=int(probe['cap_vertex']),eq=int(probe['equator_start']),norms=norms,
                unsupported=unsupported,support=set(which[w>0].tolist()))


def metric(pad,v,state,m,prev):
    a=pad;dome=a['dome'];disp=v-a['p']
    vol,c=signed_volume_centroid(v,a['f'],a['origin'])
    if not np.isfinite(c).all():return {'invalid_volume':True,'signed_volume_m3':vol}
    stretch=np.linalg.norm(v[a['e'][:,0]]-v[a['e'][:,1]],axis=1)/a['lens']
    n=max(1,math.ceil(.05*len(stretch)))
    top=np.partition(stretch,len(stretch)-n)[-n:]
    theta=math.radians(state['angle_deg']);g=np.array([0,-math.cos(theta),math.sin(theta)])
    hang=float(np.max((v-a['origin'])@g));rest_hang=float(np.max((a['p']-a['origin'])@g))
    cap=v[np.r_[np.arange(a['eq'],a['cap']),a['cap']]]
    norms=np.cross(v[dome[:,1]]-v[dome[:,0]],v[dome[:,2]]-v[dome[:,0]])
    speed=np.linalg.norm(v-prev,axis=1)*m['fps'] if prev is not None else np.zeros(len(v))
    surface=v[:a['cap']]
    result={'signed_volume_m3':vol,'volume_ratio':vol/a['volume'],'volume_centroid_m':c.tolist(),
            'centroid_shift_m':(c-a['centroid']).tolist(),'centroid_shift_norm_m':float(np.linalg.norm(c-a['centroid'])),
            'hanging_extent_m':hang,'rigid_hanging_extent_m':rest_hang,'hanging_ratio':hang/max(rest_hang,1e-12),
            'dome_max_displacement_m':float(np.linalg.norm(disp[:a['cap']],axis=1).max()),
            'dome_rms_displacement_m':float(np.sqrt(np.mean(np.sum(disp[:a['cap']]**2,axis=1)))),
            'stretch_p95':float(np.percentile(stretch,95)),'stretch_mean_top5pct':float(top.mean()),'stretch_max':float(stretch.max()),
            'dome_normal_reversal_count_proxy':int(np.count_nonzero(np.einsum('ij,ij->i',norms,a['norms'])<0)),
            'cap_z_min_m':float(cap[:,2].min()),'cap_z_max_m':float(cap[:,2].max()),
            'max_proxy_speed_m_s':float(speed.max()),'rms_proxy_speed_m_s':float(np.sqrt(np.mean(speed**2))),
            'dome_width_x_m':float(np.ptp(surface[:,0])),'dome_width_y_m':float(np.ptp(surface[:,1]))}
    # Contact is measured on probe dome only; the artificial cap is not sampled for contact.
    # Pass dome vertices without the interior cap, so penetration counts exclude it.
    rr=m['radius']
    if m['scenario']=='front_press':result['contact']=[contact_plane(surface,dome,2,state['front_z'],1,m['plate_thickness'],[(0,-3*rr,3*rr),(1,-2*rr,2*rr)])]
    elif m['scenario'] in ('side_press','release'):
        signs=(-1,1) if m['pads']==1 else ((-1,) if a['origin'][0]<0 else (1,))
        result['contact']=[contact_plane(surface,dome,0,s*state['side_x'],s,m['plate_thickness'],[(1,-2*rr,2*rr),(2,0,2*rr)]) for s in signs]
    elif m['scenario']=='cylinders':
        rr=m['radius'];ang=math.radians(20 if a['origin'][0]<=0 else -20)
        ax=np.array([math.cos(ang),math.sin(ang),0]);cent=np.array([a['origin'][0],state['cylinder_y'],.45*rr])
        result['contact']=[capsule_contact(surface,cent,ax,.42*rr,.58*rr)]
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path);ap.add_argument('--lag',type=int,choices=(0,1,2,3),default=0)
    args=ap.parse_args();run(args.folder,args.lag)
