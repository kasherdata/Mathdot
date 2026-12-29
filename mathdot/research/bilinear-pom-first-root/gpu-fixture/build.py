import json,math,random
import numpy as np
N=128;layers=6
rng=random.Random(78113)
rows=[]
def add(l,x,y,dx,dy,num,use,legal,name):
 values=[x,y,dx,dy,l,num,1 if use else 0,1 if legal else 0]
 rows.append(dict(input=[float(np.float32(v)) for v in values],family=name))
for l in range(4):
 for j in range(48):
  z=rng.random();scale=rng.uniform(.005,.16);s=N*scale*math.sqrt(1-z*z);a=rng.uniform(0,2*math.pi)
  dx,dy=s*math.cos(a),s*math.sin(a);x=rng.uniform(-.5,N-.5);y=rng.uniform(-.5,N-.5)
  use=abs(dx)+abs(dy)>16 and l in (0,2)
  add(l,x,y,dx,dy,64-56*z,use,True,'ordinary_or_highfreq')
# Deliberate wrap and both signs at integer seams, zero axes and starting exact texel centers.
for l in [0,1,2,3]:
 for x,y,dx,dy in [(-.5,127.9,12,-5),(127.8,-.2,18,3),(0,0,-5,0),(127,127,0,13),(7,2,0,0),(128,0,-3,-2),(0,0,4,4)]:
  add(l,x,y,dx,dy,37,abs(dx)+abs(dy)>16 and l in (0,2),True,'seam_boundary')
# True tangent on R16F source, near-tangent/diagonal controls in both formats.
for x,y,dx,dy in [(-.5,-.5,2,2),(-.50002,-.5,2,2),(-.49998,-.5,2,2),(-.5,-.50001,2,2),(-.5,-.5,2,2.00001),(-.5,-.5,2,1.99999)]:
 add(4,x,y,dx,dy,17.3,False,True,'tangent_controls')
# Stale/inverted metadata layer 5 intentionally wrong, host revision mismatch; unsupported clamp flag same refusal.
for l in [5,0,2]:
 add(l,0,0,24,0,32,True,False,'metadata_or_sampler_refusal')
json.dump({'size':N,'layers':layers,'rows':rows},open('pre-fixture.json','w'),separators=(',',':'))
print(len(rows))
