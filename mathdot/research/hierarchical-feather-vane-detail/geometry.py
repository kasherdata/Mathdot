"""Independent synthetic decorative pennaceous feather geometry.
Authored, no real animal measurements or optical nanostructure.
"""
import math,numpy as np
L=.092;Y0=-.014;Y1=.092;XMAX=.027
def bow(x,y):
 t=np.clip(y/L,0,1)
 return .0035*t*t+.0018*np.sin(np.pi*t)+.0019*(x/.024)**2+.0013*(x/.024)*np.sin(np.pi*t)
def center(y):return .0028*math.sin(math.pi*y/L)*y/L
def width(t,side):
 return .0225*(math.sin(math.pi*min(1,max(0,t)))**.72)*(1-.30*t)*(1 if side>0 else .78)
palette=[(.027,.013,.006),(.055,.025,.010),(.09,.044,.018),(.17,.071,.023),(.30,.14,.040),(.43,.23,.075),(.56,.36,.14),(.70,.48,.23),(.35,.21,.09),(.10,.055,.025),(.22,.12,.045),(.48,.30,.13)]
def shade(t,across,rand):
 v=math.sin(2*math.pi*(5.5*t+.25*across+.13*math.sin(13*t)))
 # irregular broad dark bands, brighter inner chestnut, finer cream margins
 if v<-.30:i=0 if rand<.45 else 1 if rand<.85 else 2
 else:
  tone=.38+.47*across+.18*rand+.10*math.sin(17*t)
  i=min(7,max(3,int(3+4*tone)))
 return i
def make(seed=2485):
 rng=np.random.default_rng(seed);barbs=[];ules=[];quill=[]
 # Rachis extends below vane.
 ys=np.linspace(Y0,.091,80);pts=[(center(y) if y>=0 else 0,y,bow(0,y)+.0003) for y in ys];r=[.00085*(1-.92*((y-Y0)/(Y1-Y0)))**1.3+.000035 for y in ys];quill.append((pts,r,10,'shaft'))
 for side in [-1,1]:
  for j in range(205):
   t=.075+.87*j/204; y=t*L+float(rng.normal(0,.00006));cx=center(y)
   w=width(t,side)*float(rng.uniform(.95,1.035))
   # Natural distal break in a few barb tips.
   if rng.random()<.045:w*=rng.uniform(.76,.94)
   # Barbs sweep upward, increasingly toward tip.
   rise=(.60+.45*t)*w
   a=float(rng.uniform(.00005,.00017));bend=float(rng.uniform(-.00014,.00016))
   def P(u):
    xx=cx+side*w*(u+.10*u*(1-u));yy=y+rise*(.63*u+.37*u*u)
    zz=bow(xx,yy)+a*math.sin(math.pi*u)+bend*u*u+.00012
    return np.array((xx,yy,zz))
   # Near tip cap extent to avoid overrun.
   if y+rise>L:rise=max(.0001,L-y)
   us=np.linspace(0,1,22);p=[tuple(P(u)) for u in us]
   radius=float(rng.uniform(.000067,.000100));rr=[radius*(1-.80*u)**.8 for u in us]
   color=shade(t,.50,float(rng.random()));barbs.append((p,rr,color,'barb'))
   # Barbules extend on alternate sides of barb; bridge inter-barb gaps.
   # Discrete spacing/pitch are macro-visible model choices, not measured.
   n=max(4,int(w/.00043))
   for k in range(1,n):
    u=min(.98,(k+.13*rng.uniform(-1,1))/n);q=P(u); tangent=(P(min(1,u+.015))-P(max(0,u-.015)));tangent/=np.linalg.norm(tangent)
    N=np.array((0.,0.,1.));per=np.cross(N,tangent);per/=np.linalg.norm(per)
    for sign in [-1,1]:
     if rng.random()<.055:continue
     ll=float(rng.uniform(.00029,.00057))*(.7+.3*(1-u))
     v=sign*per*.85+tangent*.47
     tip=q+ll*v;mid=q+.60*ll*v+N*float(rng.uniform(.000018,.000050))
     tip[2]=bow(tip[0],tip[1])+.00013+float(rng.uniform(-.000025,.00005))
     # Splayed branch tapered, tiny flattened fiber.
     rad=float(rng.uniform(.000023,.000038));co=min(11,max(0,color+(1 if rng.random()<.18 else 0)))
     ules.append(([tuple(q),tuple(mid),tuple(tip)],[rad,rad*.78,rad*.12],co,'barbule'))
 return quill,barbs,ules
