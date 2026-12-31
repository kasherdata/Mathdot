import numpy as np,json,sys
from scipy.spatial import ConvexHull
pts=[]
for rad,z,n,phase in [(.52,.36,8,np.pi/8),(.84,.16,8,0),(1.,0.,16,0),(.37,-.53,8,np.pi/8),(.025,-.83,8,0)]:
 for i in range(n):
  a=2*np.pi*i/n+phase;pts.append((rad*np.cos(a),rad*np.sin(a),z))
v=np.array(pts);h=ConvexHull(v);p=[];n=[]
for t,e in zip(h.simplices,h.equations):
 q=v[t];normal=e[:3]
 # Godot clockwise viewed from outward; explicit normals independent.
 if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),normal)>0:q=q[[0,2,1]]
 p.extend(q.tolist());n.extend([normal.tolist()]*3)
json.dump({'positions':p,'normals':n,'triangles':len(p)//3,'cut':'prior original authored high-IOR convex geometry'},open(sys.argv[1],'w'))
