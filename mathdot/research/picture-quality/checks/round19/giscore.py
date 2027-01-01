import numpy as np
# normals of the ball in the orthographic picture
c=np.array([3,1.6,5.]);z=c/np.linalg.norm(c);x=np.cross([0,1,0],z);x/=np.linalg.norm(x);y=np.cross(z,x)
p=((np.arange(256)+.5)/256-.5)*2.2;X,Yy=np.meshgrid(p,-p);r=X*X+Yy*Yy;m=r<.92;N=X[m][:,None]*x+Yy[m][:,None]*y+np.sqrt(1-r[m])[:,None]*z
L=lambda n:np.fromfile('/tmp/m19/o/gi_%s.f'%n,np.float32).reshape(256,256)[m]
for s in('white','above','side','glow','patch','floor'):
    t=L(s+'_t') if s!='floor' else 1.0*(1-N[:,1])/2
    f=lambda a:'brightness %.2fx, error %.1f%%, after matching brightness %.1f%%'%(a.mean()/t.mean(),100*np.sqrt(np.mean((a-t)**2))/t.mean(),100*np.sqrt(np.mean((a*t.mean()/a.mean()-t)**2))/t.mean())
    print(s.ljust(6),'| today',f(L(s+'_old')),'| new',f(L(s+'_new')),'| truth mean %.3f'%t.mean())
