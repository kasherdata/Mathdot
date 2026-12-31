"""Predefined +50% authored world-space mesh budget quality tier, both motifs/all views."""
import os,sys,json,numpy as np
root=os.path.dirname(__file__);exec(open(root+'/render_v2.py').read().split('rows=[]')[0])
from author_v2 import chart,seam_bank,N,simplify,local_repair,audit,check_seams
rows=[]
for m in [0,1]:
 lib.set_motif(m);seams=seam_bank(m,N);fine=[chart(k,m,N,seams=seams) for k in range(4)];fixed=[];records=[]
 for k,x in enumerate(fine):
  raw,err=simplify(x,24576,mo);local,rep=local_repair(raw,k);fixed.append(local);records.append({'chart':k,'repair':rep,'audit':audit(local,k,N,True)})
  print('HIGH_CHART',m,k,rep,flush=True)
 for k,g in [(2,fixed),(5,fine)]:
  a=tri_concat(g);ids=np.zeros(len(a),np.int32);assert lib.set_mesh(k,a.ctypes.data,ids.ctypes.data,len(a))>0
 rec={'motif':m,'triangle_count':sum(len(x[1]) for x in fixed),'records':records,'seams':check_seams(fixed,N),'close':[],'motion':[]}
 for j,p in enumerate(views):
  q={k:render(k,p,N) for k in (2,5)};row=metric(q[2],q[5]);rec['close'].append(row)
  Image.fromarray(np.uint8(np.clip(display(q[2][0])*255+.5,0,255))).save(f'{out}/{m}-{j}-high.png')
  print('HIGH_VIEW',m,j,row['rgb_RMS'],flush=True)
 prev=None
 for i,t in enumerate(np.linspace(0,1,8)):
  p=(8+6*np.sin(2*np.pi*t),.86+.20*t,.25+5.2*t,.785,.35+1.55*t);q={k:render(k,p,96) for k in (2,5)};row=metric(q[2],q[5]);de=display(q[2][0])-display(q[5][0]);row['motion_error_delta_RMS']=None if prev is None else float(np.sqrt(np.mean((de-prev)**2)));prev=de;rec['motion'].append(row)
  print('HIGH_MOTION',m,i,row['rgb_RMS'],flush=True)
 rows.append(rec);json.dump(rows,open(out+'/high-results.json','w'),indent=2)
