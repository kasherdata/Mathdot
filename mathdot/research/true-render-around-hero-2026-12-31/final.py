from comp import *
import os
E1=dict(day=.5,night=1.6,hall=1.4)
def g(n): return exr(f'out/{n}.exr')*10
m=mask('play'); sel=m>.5; M=m[...,None]
def st(a,c,e):
    d=rgb8diff(tone(a,e),tone(c,e))[sel]; return round(float(d.mean()),2), round(100*float((d>20).mean()),1), round(100*float((d>40).mean()),1)
for s,vs in dict(day=['gd_soft','gd_sharp'],night=['gn_noshadow','gn_sharp'],hall=['gh_sharp']).items():
    c=exr(f'out/cyc2_{s}.exr'); 
    for v in vs:
        if os.path.exists(f'out/{v}.exr'): print(s,v,'mean diff, %>20, %>40',st(g(v),c,E1[s]))
    if os.path.exists(f'out/cyc2spp_{s}.exr'): print(s,'2spp',st(exr(f'out/cyc2spp_{s}.exr'),c,E1[s]))
    if s!='day' : pass
C=(680,300,1240,840)
def cr(a,e): x0,y0,x1,y1=C; return tone(a[y0:y1,x0:x1],e)
if os.path.exists('out/gh_sharp.exr'):
    c=exr('out/cyc2_hall.exr'); h=g('gh_sharp'); save(np.vstack([np.hstack([cr(h,1.4),cr(c,1.4)]),np.hstack([cr(h*(1-M)+c*M,1.4),np.repeat((m[300:840,680:1240,None]*255).astype('u1'),3,2)])]),'out/v.jpg',95)
