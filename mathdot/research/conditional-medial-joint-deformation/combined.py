"""Combine actual synthetic sleeve cross-sections with bone placement diagnostics.
Only declared single planar hinge/cross-section authoring; no anatomical inference.
"""
import numpy as np,math
import deform as d
from medial import center,area_centroid
def main():
 for kind,adeg in [('elbow',90),('shoulder',75)]:
  s,_,P0=d.rest(kind);w,_,_=d.config(kind);a=np.deg2rad(adeg)
  for style in ['symmetric','one-sided']:
   P=P0.copy()
   if style=='one-sided':
    ang=np.arctan2(P[:,:,2],P[:,:,1]);g=np.exp(3.2*(np.cos(ang)-1))
    P[:,:,1]+=.20*np.max(P[:,:,1],axis=1)[:,None]*g*np.exp(-(s[:,None]/.12)**2)
   med=[];area=[];bbox=[];gate=[]
   for i in np.where(abs(s)<.7*w)[0][::4]:
    p=P[i,:,1:];c,r,rat,dim=center(p);ac,_=area_centroid(p);b=(p.min(0)+p.max(0))/2
    area.append(ac);bbox.append(b)
    good=c is not None and dim<.45*r and np.linalg.norm(c-ac)<.12*np.min(p.max(0)-p.min(0))/2
    gate.append(good)
    if good:med.append(c)
   if not med:print('COMBINED REFUSE',kind,style);continue
   # Explicitly authored core at y=0; median of section estimates only if majority agree.
   if sum(gate)<.65*len(gate):print('COMBINED REFUSE majority',kind,style,sum(gate),len(gate));continue
   es={'authored_core':0.,'near_surface':.70*P[:,:,1].max(),'median_area':np.median(area,axis=0)[0],'median_bbox':np.median(bbox,axis=0)[0],'median_medial':np.median(med,axis=0)[0]}
   R,T,disc=d.reference(P,s,w,a)
   if R is None:print('REFUSE reference',kind,style,disc);continue
   for label,off in es.items():
    for m in ['dqs','hermite5']:
     Q,ok,det=d.pose(P,s,w,a,T,m,off);v=d.measures(P,Q,R,s,w)
     print('COMBINED',kind,style,'sections',sum(gate),len(gate),label,'offset_mm',round(off*1000,4),m,ok,'rms_mm',round(v['rms_mm'],4),'vol_pct',round(v['vol_pct'],4))
if __name__=='__main__':main()
