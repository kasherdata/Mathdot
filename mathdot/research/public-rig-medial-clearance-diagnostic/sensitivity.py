"""Hypothetical medial-reposition sensitivity on actual authored glTF animation tracks.
No retarget/refit, not intended quality correction; original animation is the author baseline.
"""
import sys,json,numpy as np
from pathlib import Path
from glb import Model
from audit import inspect
def descendants(m,node):
 out={node}
 for c in m.nodes[node].get('children',[]):out|=descendants(m,c)
 return out
def run(path,info,out=None):
 m=Model(path);scale=info['scale'];nodes={x['node']:x for x in info['joints'] if x['kind']=='section accepted'};B=m.bind_local()
 W=m.W;v0=m.skinning(m.globals(B))
 E=np.unique(np.sort(np.concatenate([m.F[:,[0,1]],m.F[:,[1,2]],m.F[:,[2,0]]]),axis=1),axis=0)
 edge0=np.linalg.norm(m.V[E[:,0]]-m.V[E[:,1]],axis=1);valid=edge0>scale*1e-6
 E=E[valid];edge0=edge0[valid]
 allrows=[];best=None;bestdata=None
 for ix,a in enumerate(m.j['animations']):
  name=a.get('name') or 'animation_%d'%ix;t0,t1=m.times(ix);times=np.linspace(t0,t1,15)
  Ls=[m.animation(ix,t) for t in times];OR=[m.skinning(m.globals(L)) for L in Ls]
  for node,row in nodes.items():
   sub=descendants(m,node);ids=[m.jmap[n] for n in sub if n in m.jmap];influence=np.sum(np.where(np.isin(m.J,ids),W,0),axis=1);mask=influence>.1
   for method in ['area','bbox','med']:
    delta=scale*np.array(row['section'][method]);G,IB=m.corrected(B,node,delta);rest=m.skinning(G,IB)
    resterr=np.max(np.linalg.norm(rest-v0,axis=1))/scale
    # Original bind joints other than modified pivot must remain unchanged.
    de=np.linalg.norm(G[m.joints,:3,3]-m.bind[:,:3,3],axis=1)/scale
    affected_other=np.max(np.delete(de,m.jmap[node]))
    if resterr>5e-6 or affected_other>5e-6:raise AssertionError(('rest change',row['name'],resterr,affected_other))
    rms=[];ar=[];mm=[];stretch=[];extra=[]
    for t,L,O in zip(times,Ls,OR):
     G,IB=m.corrected(L,node,delta);Q=m.skinning(G,IB);diff=np.linalg.norm(Q-O,axis=1)/scale
     rms.append(float(np.sqrt(np.mean(diff**2))));ar.append(float(np.sqrt(np.mean(diff[mask]**2))) if mask.any() else 0.);mm.append(float(diff.max()))
     s0=np.linalg.norm(O[E[:,0]]-O[E[:,1]],axis=1)/edge0;s1=np.linalg.norm(Q[E[:,0]]-Q[E[:,1]],axis=1)/edge0
     stretch.append(float(np.quantile(abs(s1-s0),.95)));extra.append(int(np.sum((s1>1.35)&(s0<=1.35))))
     if method=='med' and (best is None or ar[-1]>best):
      best=ar[-1];bestdata={'model':Path(path).stem,'animation':name,'time':float(t),'node':row['name'],'nodeid':node,'delta':delta.tolist(),'source_scale':scale,'source_positions':O.tolist(),'repositioned':Q.tolist(),'faces':m.F.tolist(),'diff':diff.tolist(),'affected':mask.tolist(),'joint_orig':m.globals(L)[node,:3,3].tolist(),'joint_shift':G[node,:3,3].tolist()}
    res={'model':Path(path).stem,'anim':name,'joint':row['name'],'method':method,'dist_shift_permil':float(np.linalg.norm(delta)/scale*1000),'resterr_permil':resterr*1000,'other_joint_rest_err_permil':affected_other*1000,'affected_vertices':int(mask.sum()),'max_global_rms_permil':1000*max(rms),'max_aff_rms_permil':1000*max(ar),'max_vertex_permil':1000*max(mm),'p95_stretch_delta_max':max(stretch),'new_edges_gt1_35_peak':max(extra)}
    print('SENSITIVITY',json.dumps(res),flush=True);allrows.append(res)
 # Select strongest affected-RMS *medial* hypothetical, intentionally not cherry-picked improvement.
 print('VISUAL_MAX_CHANGE',Path(path).stem,bestdata['animation'],bestdata['node'],bestdata['time'],'affected RMS per mille',1000*best)
 if out is not None:
  bd=dict(bestdata);np.savez_compressed(Path(out)/(Path(path).stem+'_visual.npz'),source=np.array(bd['source_positions']),modified=np.array(bd['repositioned']),faces=np.array(bd['faces']),diff=np.array(bd['diff']),affected=np.array(bd['affected']),joint_orig=np.array(bd['joint_orig']),joint_shift=np.array(bd['joint_shift']),scale=bd['source_scale'],node=bd['node'],anim=bd['animation'],time=bd['time'])
 return allrows
if __name__=='__main__':
 # args: prior report JSON or "-", outputdir or "-", GLB paths
 report=sys.argv[1];out=None if sys.argv[2]=='-' else sys.argv[2];paths=sys.argv[3:]
 if out is not None:Path(out).mkdir(exist_ok=True)
 data=json.loads(Path(report).read_text()) if report!='-' else [inspect(Model(p),Path(p).stem) for p in paths];results=[]
 for p,g in zip(paths,data):results+=run(p,g,out)
 print('SENSITIVITY_JSON '+json.dumps(results))
