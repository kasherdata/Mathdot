"""Independent ordered moving light/camera sequence, fixed mesh quality tier."""
import os,sys,json, numpy as np
root=os.path.dirname(__file__);src=open(root+'/render_v3.py').read().split('records=[]')[0];exec(src)
from author_v3 import build,grid,meshopt,local_repair
rows=[]
for m,target in [(0,65138),(1,62412)]:
 lib.set_motif(m);fine=build(grid(512),m);base=build(grid(96),m,0);native,_=meshopt(fine,target,m,mo);local,a=local_repair(native);assert not a['unresolved']
 for k,mesh in [(0,base),(2,fine),(6,local)]:
  x=triangles(mesh);ids=np.zeros(len(x),np.int32);assert lib.set_mesh(k,x.ctypes.data,ids.ctypes.data,len(x))>0
 assert lib.make_top(768)==0
 prev={};rec=[]
 for i,t in enumerate(np.linspace(0,1,8)):
  p=(16+8*np.sin(2*np.pi*t),1.05+.17*t,.2+5.6*t,.23+.07*np.sin(2*np.pi*t),-.43+.18*t)
  ims={k:render(k,p,N) for k in (1,2,5,12)};row={}
  for k in (1,2,12):
   de=display(ims[k][0])-display(ims[5][0]);met=metric(ims[k],ims[5]);met['motion_residual_RMS']=None if k not in prev else float(np.sqrt(np.mean((de-prev[k])**2)));prev[k]=de;row[k]=met
  rec.append(row);print(m,i,[(k,round(v['rgb_RMS'],5)) for k,v in row.items()],flush=True)
 rows.append({'motif':m,'frames':rec});json.dump(rows,open(out+'/motion.json','w'),indent=2)
