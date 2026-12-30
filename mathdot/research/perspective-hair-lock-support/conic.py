import numpy as np,json
from study import *
from guard import bez,split
def interval(a,b,c,D,e,f):
 # Centered quadratic avoids cancelling the off-axis projected center.
 assert D>np.hypot(e,f)
 h=a/D;B=b-h*e;C=c-h*f;A=D*D-e*e-f*f;g=B*e+C*f;k=B*B+C*C
 if k==0:return h,h
 sq=np.hypot(g,np.sqrt(A*k));q=-g-np.copysign(sq,g)
 x=q/A;y=-k/q
 return h+min(x,y),h+max(x,y)
def boxes(cp,eye,B):
 c=(cp[:,0]-eye)@B;u=cp[:,1]@B;v=cp[:,2]@B
 zmin=np.min(c[:,2]-np.hypot(u[:,2],v[:,2]))
 if zmin<=.08:return None
 ell=[];para=[];rad=[]
 for j in range(2):
  bounds=[interval(a,b,d,D,e,f)for a,b,d,D,e,f in zip(c[:,j],u[:,j],v[:,j],c[:,2],u[:,2],v[:,2])]
  ell.append([min(a for a,b in bounds),max(b for a,b in bounds)])
  corners=np.array([c+i*u+j*v for i in [-1,1]for j in [-1,1]])
  if corners[:,:,2].min()<=.08:return None
  ratios=corners[:,:,j]/corners[:,:,2];para.append([ratios.min(),ratios.max()])
  # separate coordinate range / depth, exact ellipse axis-aligned bounding box before perspective.
  low=c[:,j]-np.hypot(u[:,j],v[:,j]);high=c[:,j]+np.hypot(u[:,j],v[:,j]);zl=c[:,2]-np.hypot(u[:,2],v[:,2]);zh=c[:,2]+np.hypot(u[:,2],v[:,2])
  m=np.stack([low/zl,low/zh,high/zl,high/zh])
  rad.append([m.min(),m.max()])
 return np.array(ell)*FOCAL,np.array(para)*FOCAL,np.array(rad)*FOCAL
def area(b):return float(np.prod(b[:,1]-b[:,0]))
def pieces(cp,l):
 if not l:return [cp]
 a,b=split(cp);return pieces(a,l-1)+pieces(b,l-1)
def run():
 for k in ['smooth','curl','cross']:
  for typ in ['main','near']:
   for t in np.linspace(0,1,5):
    for j in range(5):
     q=make(k,j,t)
     for ci in [0,1,2]:
      if typ=='main':eye,B=camera(ci,t)
      else:
       center=q(np.array([.45]))[0,0];az=.4+.5*t+ci*PI/3;eye=center+np.array([.22*np.cos(az),.22*np.sin(az),.04]);Z=unit(center-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
      for a,b in zip(KNOT[:-1],KNOT[1:]):
       cp=bez(q,a,b)
       for l in [0,1,2]:
        for i,C in enumerate(pieces(cp,l)):
         box=boxes(C,eye,B)
         if box is None:
          print(json.dumps(dict(k=k,typ=typ,t=t,j=j,ci=ci,a=a,l=l,i=i,refused=True)));continue
         E,P,R=box
         x,y=np.meshgrid(np.linspace(a+(b-a)*i/2**l,a+(b-a)*(i+1)/2**l,17),np.arange(128)*2*PI/128,indexing='ij')
         p=proj(analytic(q,x,y)[0],eye,B).reshape(-1,2);ref=np.stack([p.min(0),p.max(0)],1)
         assert np.all(ref[:,0]>=E[:,0]-1e-9) and np.all(ref[:,1]<=E[:,1]+1e-9)
         assert np.all(E[:,0]>=P[:,0]-1e-9) and np.all(E[:,1]<=P[:,1]+1e-9)
         print(json.dumps(dict(k=k,typ=typ,t=t,j=j,ci=ci,a=a,l=l,i=i,refused=False,ellipse=area(E),parallelogram=area(P),axis_box=area(R),sampled=area(ref))))
if __name__=='__main__':run()
