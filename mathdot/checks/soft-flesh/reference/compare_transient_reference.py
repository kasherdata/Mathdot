#!/usr/bin/env python3
"""Time/mesh comparison and sampled-boundary audit for generic elastomer fixtures.

No time alignment fitting, no candidate-native claim, no exact global proof.
Uses recorded nodal arrays and disjoint-index SAT at each sampled frame.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np


def compare(a,b,axis):
    A=np.array([r['centroid_delta_m'] for r in a['rows']])
    B=np.array([r['centroid_delta_m'] for r in b['rows']])
    A=np.vstack((np.zeros((1,3)),A)); B=np.vstack((np.zeros((1,3)),B))
    ar=a['internal_rate'];br=b['internal_rate'];rate=math.gcd(ar,br)
    n=math.floor(min(a['duration'],b['duration'])*rate)
    aa=A[np.arange(n+1)*(ar//rate)];bb=B[np.arange(n+1)*(br//rate)]
    t=np.arange(n+1)/rate
    end=1. if a['scene']=='sudden_stop' else 3.12 if a['scene']=='release' else 4.2
    mask=t>=end
    err=np.linalg.norm(aa-bb,axis=1)*1000
    def summary(d):
        post=[r for r in d['rows'] if r['t']>=end]
        q=np.array([r['centroid_delta_m'][axis] for r in post])*1000
        positive=int(np.argmax(q));negative=int(np.argmin(q))
        peaks=[]
        for i in range(1,len(q)-1):
            if ((q[i]>q[i-1] and q[i]>=q[i+1]) or (q[i]<q[i-1] and q[i]<=q[i+1])) and abs(q[i])>=.2:
                peaks.append([float(post[i]['t']),float(q[i])])
        return {'n':d['n'],'rate':d['internal_rate'],'method':d.get('method','be'),
                'positive_peak_mm':float(q[positive]),'positive_peak_time_s':post[positive]['t'],
                'negative_peak_mm':float(q[negative]),'negative_peak_time_s':post[negative]['t'],
                'extrema_over_point2mm':peaks,'rest_after_motion_s':d['rest_after_motion_s'],
                'max_volume_error':d['max_volume_error'],'max_displacement_mm':1000*d['max_displacement_m'],
                'nonconverged_steps':d['nonconverged_steps']}
    return {'scene':a['scene'],'common_rate':rate,'common_time_samples':n+1,
            'centroid_vector_rms_mm':float(np.sqrt(np.mean(err**2))),
            'centroid_vector_max_mm':float(err.max()),
            'post_end_rms_mm':float(np.sqrt(np.mean(err[mask]**2))) if np.any(mask) else None,
            'A':summary(a),'B':summary(b),'scope':'common sample times only; no shifted fitting'}


def disjoint_pairs(faces):
    i,j=np.triu_indices(len(faces),1)
    shared=np.any(faces[i,:,None]==faces[j,None,:],axis=(1,2))
    return i[~shared],j[~shared]


def batched_boundary(x,faces,pairs,tol=1e-9):
    tri=x[faces];lo=tri.min(axis=1);hi=tri.max(axis=1)
    e=np.roll(tri,-1,axis=1)-tri;n=np.cross(e[:,0],e[:,1])
    ia,ib=pairs
    ok=np.all(lo[ia]<=hi[ib]+tol,axis=1)&np.all(lo[ib]<=hi[ia]+tol,axis=1)
    ia=ia[ok];ib=ib[ok]
    if not len(ia):return 0,0,int(np.sum(np.linalg.norm(n,axis=1)<1e-13))
    A=tri[ia];B=tri[ib];ea=e[ia];eb=e[ib];na=n[ia];nb=n[ib]
    axes=np.concatenate([na[:,None],nb[:,None],
                         np.cross(ea[:,:,None,:],eb[:,None,:,:]).reshape(-1,9,3),
                         np.cross(na[:,None,:],ea),np.cross(nb[:,None,:],eb)],axis=1)
    norms=np.linalg.norm(axes,axis=-1);valid=norms>1e-13
    axes/=np.where(valid,norms,1.)[:,:,None]
    ap=np.einsum('nki,nji->nkj',A,axes);bp=np.einsum('nki,nji->nkj',B,axes)
    gap=np.maximum(ap.min(axis=1),bp.min(axis=1))-np.minimum(ap.max(axis=1),bp.max(axis=1))
    sep=np.any((gap>tol)&valid,axis=1)
    return len(ia),int(np.sum(~sep)),int(np.sum(np.linalg.norm(n,axis=1)<1e-13))


def audit(path):
    d=np.load(path,allow_pickle=False)
    f=d['surface'];xs=d['local'];time=d['time'];p=d['rest'];tets=d['tets']
    dm=np.transpose(p[tets[:,1:]]-p[tets[:,0,None]],(0,2,1))
    inv=np.linalg.inv(dm);rest_vol=np.linalg.det(dm)/6
    assert np.all(rest_vol>0)
    rest_centers=p[tets].mean(axis=1)
    rest_centroid=np.average(rest_centers,axis=0,weights=rest_vol)
    pairs=disjoint_pairs(f)
    maxcand=0;minJ=float('inf');contact_frames=[];degenerate_frames=[];centroids=[]
    for i,x in enumerate(xs):
        a,b,c=batched_boundary(x,f,pairs)
        maxcand=max(maxcand,a)
        if b:contact_frames.append([i,float(time[i]),b])
        if c:degenerate_frames.append([i,float(time[i]),c])
        F=np.transpose(x[tets[:,1:]]-x[tets[:,0,None]],(0,2,1))@inv
        J=np.linalg.det(F);minJ=min(minJ,float(J.min()))
        centers=x[tets].mean(axis=1)
        material=np.average(centers,axis=0,weights=rest_vol)-rest_centroid
        volume=np.average(centers,axis=0,weights=rest_vol*J)-rest_centroid
        centroids.append({'time':float(time[i]),'material_delta_R':material.tolist(),'volume_delta_R':volume.tolist(),
                          'difference_R':float(np.linalg.norm(material-volume))})
    return {'frames_including_initial':len(xs),'duration':float(time[-1]),
            'max_aabb_candidate_pairs':maxcand,'minimum_J':minJ,
            'nonadjacent_possible_contact_frames':len(contact_frames),
            'first_possible_contact_frames':contact_frames[:20],
            'degenerate_frames':len(degenerate_frames),'first_degenerate_frames':degenerate_frames[:20],
            'max_material_volume_centroid_difference_R':max(x['difference_R'] for x in centroids),
            'centroid_series_dimensionless':centroids,
            'scope':'numerical SAT per saved discrete state, excludes pairs sharing vertices; not continuous CCD or exact injectivity'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('compare');c.add_argument('a',type=Path);c.add_argument('b',type=Path);c.add_argument('--axis',type=int,choices=[0,1,2],default=2)
    a=sub.add_parser('audit');a.add_argument('trajectory',type=Path)
    args=p.parse_args()
    if args.mode=='compare':r=compare(json.loads(args.a.read_text()),json.loads(args.b.read_text()),args.axis)
    else:r=audit(args.trajectory)
    print(json.dumps(r,indent=2,allow_nan=False))

if __name__=='__main__':main()
