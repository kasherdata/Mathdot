"""Strong ordinary bilinear multi-view atlas control and near-matched mesh bytes."""
import json,time
import numpy as np
from pathlib import Path
import run as r
from author import shape
ROOT=Path(__file__).parent
def filtered(A,V,L,d,n,aa,shadow):
 N=n*aa;eye,ray,rr,uu,f=r.pcam(V,d,N);t=-d/(ray@V);p=eye+ray*t[:,None];rgb=np.zeros((len(ray),3));cov=np.zeros(len(ray));dep=np.zeros(len(ray));now=time.perf_counter()
 for k,w in r.nodes(V):
  if w<=0:continue
  s=A['dirs'][k];sx,sy=r.frame(s);M=A['n'];x=(p@sx/r.SPAN+.5)*M-.5;y=(.5-p@sy/r.SPAN)*M-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=x-ix;fy=y-iy
  for dx,dy,wt in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
   i=ix+dx;j=iy+dy;Q=A['a'][k,np.clip(j,0,M-1),np.clip(i,0,M-1),0];ok=(i>=0)&(i<M)&(j>=0)&(j<M)&(Q[:,8]!=65535)&(wt>0)
   wi=w*wt[ok];zz=Q[ok,0];P=sx*((i[ok]+.5)/M*r.SPAN-r.SPAN/2)[:,None]+sy*(r.SPAN/2-(j[ok]+.5)/M*r.SPAN)[:,None]+s*zz[:,None]
   # Strong separately relit bilinear four-tap area proxy, angular alpha/visibility blend.
   rgb[ok]+=r.shade(P,Q[ok],-ray[ok],L,shadow,A)*wi[:,None];cov[ok]+=wi;dep[ok]+=t[ok]*wi
 rgb+=r.BG*(1-np.clip(cov,0,1))[:,None]
 return r.finish(rgb,cov,dep,n,aa,{'seconds_CPU':time.perf_counter()-now,'maximum_sample_proxy':12*len(ray)})
def main():
 data=json.loads((ROOT/'results/results.json').read_text())
 for k in (0,2):
  a,ids,m=shape(k);assert r.lib.set_mesh(k,a.ctypes.data,ids.ctypes.data,len(a))>0
 atlases=[r.atlas(N,1) for N in (44,96,192)];allq={};prev={}
 for i,p in enumerate(data['sequence']):
  a,e,d,la,le=p;V=r.direction(a,e);L=r.direction(la,le);ref=r.capture_mesh(2,V,L,d,96,2,True);low=r.capture_mesh(0,V,L,d,96,2,True)
  rows={'low_curve':low}
  for A in atlases:
   rows[str(A['n'])+'_bilinear']=filtered(A,V,L,d,96,2,True)
  for A in atlases[::2]:
   rows[str(A['n'])+'_parallax']=r.ordinary(A,V,L,d,96,2,True,True)
  z={}
  for k,im in rows.items():
   delta=r.tone(im[0])-r.tone(ref[0]);z[k]={'metric':r.metric(im,ref),'motion_RMS':float(np.sqrt(np.mean((delta-prev[k])**2))) if k in prev else None,'stats':im[3]};prev[k]=delta
  allq[str(i)]=z;print('frame',i,[(k,round(v['metric']['rgb_RMS'],4)) for k,v in z.items()],flush=True)
 summary={}
 for k in allq['0']:
  z=[x[k] for x in allq.values()];summary[k]={'mean_rgb_RMS':float(np.mean([p['metric']['rgb_RMS'] for p in z])),'mean_IoU':float(np.mean([p['metric']['coverage_IoU'] for p in z])),'mean_motion':float(np.mean([p['motion_RMS'] for p in z if p['motion_RMS']!=None]))}
 out={'atlas_bytes':{A['n']:A['bytes'] for A in atlases},'summary':summary,'frames':allq}
 (ROOT/'results/filtered-baseline.json').write_text(json.dumps(out,indent=2));print('SUMMARY',summary)
if __name__=='__main__':main()
