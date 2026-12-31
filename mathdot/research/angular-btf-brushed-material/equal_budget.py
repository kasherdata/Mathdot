"""Strong equal-byte conventional 128² maps shaded before box filtering, against actual 64²/4Spp directional capture."""
from pathlib import Path
import json, numpy as np
import experiment as e
from author import mesh
ROOT=Path(__file__).parent
def down(a):
 return a.reshape(len(a)//2,2,len(a)//2,2,3).mean((1,3))
def main():
 r=json.loads((ROOT/'results/results.json').read_text());assert r['n']==64 and r['AA']==4
 a,ids=mesh();assert e.lib.set_mesh(2,a.ctypes.data,ids.ctypes.data,len(a))>0
 M=e.maps(128,1).astype(np.float16);A=M.astype(np.float32)
 gs=[0,.15,.4,1,2,4];scores=[]
 # Independently sample deterministic training subset only, never heldout.
 train=[(V,L) for i,(V,L) in enumerate(e.directions('ordinary')) if i%23==0]
 refs=[e.capture(V,L,64,2)[0] for V,L in train]
 for g in gs:scores.append(float(np.mean([e.metric(down(e.pbr(A,V,L,g)),R)[0] for (V,L),R in zip(train,refs)])))
 g=gs[int(np.argmin(scores))];prev=None;stats=[];panels=[];meta=[]
 for i,z in enumerate(r['heldout']):
  V=np.array(z['V']);L=np.array(z['L']);R,_=e.capture(V,L,64,2);P=down(e.pbr(A,V,L,g));d=e.tone(P)-e.tone(R)
  mot=float(np.sqrt(np.mean((d-prev[1])**2))) if prev and prev[0]==z['group'] else None
  prev=(z['group'],d);stats.append({'group':z['group'],'metrics':e.metric(P,R),'motion':mot})
  if i in (6,15,23):
   N=256;ref,_=e.capture(V,L,N,2);p=e.sample_image(e.pbr(A,V,L,g),N)
   # Published main panels already show genuine 256² analytic PBR; here show equal-budget map only.
   panels.append([p,ref]);meta.append({'i':i,'group':z['group'],'metrics':e.metric(p,ref)})
 summ={}
 for grp in ('all','glint','grazing','general'):
  q=[z for z in stats if grp=='all' or z['group']==grp];m=[z['motion'] for z in q if z['motion'] is not None]
  summ[grp]={'RMS':float(np.mean([z['metrics'][0] for z in q])),'p99':float(np.mean([z['metrics'][1] for z in q])),'linear_RMS':float(np.mean([z['metrics'][2] for z in q])),'motion_RMS':float(np.mean(m)) if m else None}
 e.sheet(panels,['Equal-budget 128² PBR','Actual fine geometry'],[z['group']+' '+str(z['i']) for z in meta],ROOT/'results/equal-budget.jpg',256,'Same bytes: higher-resolution normal PBR | CPU diffuse/specular per subpixel')
 out={'map_bytes':M.nbytes,'train_gain_scores':scores,'chosen_gain':g,'n':len(stats),'statistics':summ,'highres':meta,'heldout':stats}
 (ROOT/'results/equal-budget.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:out[k] for k in ('map_bytes','chosen_gain','statistics')},indent=2))
if __name__=='__main__':main()
