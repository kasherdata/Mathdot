# measure.py GEO TRUTH DIRECT NAME... : light per region over the path tracer's, per color
from lib import *; import sys
o='/tmp/w/out/'
g=exr(o+sys.argv[1]+'.exr'); per=g[...,0]>.5; nz=g[...,1]-2; z=g[...,2]-2
t=exr(o+sys.argv[2]+'.exr'); d=exr(o+sys.argv[3]+'.exr').max(-1)
from PIL import ImageFilter
shade=np.array(Image.fromarray((d>.02).astype('u1')*255).filter(ImageFilter.MaxFilter(5)))==0
edge=np.array(Image.fromarray(per.astype('u1')*255).filter(ImageFilter.MinFilter(3)))>0
R={'people shade':edge&shade,'ground shade':(z<.15)&(nz>.9)&~per&shade,'walls shade':(z>.3)&(abs(nz)<.4)&~per&shade,'sunny':(d>.5)&(nz>.9)&(z<.15),'all':per|True}
print('%-16s'%'px',*['%s %d'%(k,v.sum()) for k,v in R.items()])
def chroma(c): return c[0]/c[2]
print('%-16s'%'truth',*['| %s %.3f r/b %.2f'%(k,t[v].mean(),chroma(t[v].mean(0))) for k,v in R.items()])
T=tone(t,.6).astype(int)
for n in sys.argv[4:]:
    a=exr(o+n+'.exr')*10 if not n[:2] in('c_','k_') else exr(o+n+'.exr')
    A=tone(a,.6).astype(int)
    print('%-16s'%n,*['| %s %.2f rgb %.2f %.2f %.2f r/b %.2f d%.1f'%((k,a[v].mean()/t[v].mean(),)+tuple(a[v].mean(0)/t[v].mean(0))+(chroma(a[v].mean(0)),abs(A-T)[v].mean())) for k,v in R.items()])
