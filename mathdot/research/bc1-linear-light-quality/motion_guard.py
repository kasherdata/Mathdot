import json,math,collections
src=json.load(open("cheap.json"))["rows"];decoded=json.load(open("cheap_decoded.json"))
W,H=32,16
def L(v):
 x=v/255.;return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def hat(x):return max(0.,1-abs(x))
def kernel(delta):
 out={}
 for j in range(-3,4):
  knots=sorted(set([-1.,0.,1.,j-delta-1,j-delta,j-delta+1]))
  s=0.
  for a,b in zip(knots,knots[1:]):
   if b<=-1 or a>=1:continue
   mid=(a+b)/2;half=(b-a)/2
   for sign in [-1,1]:
    x=mid+sign*half/math.sqrt(3)
    s+=half*hat(x)*hat(x+delta-j)
  if s>1e-15:out[j]=s
 return out
K0=kernel(0.);KX=kernel(.317);KY=kernel(-.213)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def corr(e,kx,ky):
 s=0.
 for y in range(H):
  for x in range(W):
   a=e[y*W+x]
   for dy,wy in ky.items():
    for dx,wx in kx.items():
     s+=wx*wy*dot(a,e[((y+dy)%H)*W+(x+dx)%W])
 return s
def metric(e):
 s=corr(e,K0,K0);c=corr(e,KX,KY)
 return (s,2*(s-c))
def error_block(f,k,m):
 i=f*32+k
 return [tuple(L(b)-L(a) for a,b in zip(s,t)) for s,t in zip(src[i]["input"],decoded[i][m])]
def set_block(e,k,v):
 for i,x in enumerate(v):e[((k//8)*4+i//4)*W+(k%8)*4+i%4]=x
def field(f,m):
 e=[(0.,0.,0.)]*(W*H)
 for k in range(32):set_block(e,k,error_block(f,k,m))
 return e
def sample(e,x,y):
 i=math.floor(x);j=math.floor(y);a=x-i;b=y-j
 p=e[j%H*W+i%W];q=e[j%H*W+(i+1)%W];r=e[(j+1)%H*W+i%W];s=e[(j+1)%H*W+(i+1)%W]
 return tuple((1-a)*(1-b)*p[k]+a*(1-b)*q[k]+(1-a)*b*r[k]+a*b*s[k] for k in range(3))
def quadrature(e):
 E=M=0.
 # All translated knots: dx=.317, dy=-.213
 for i in range(W):
  for j in range(H):
   for a,b in [(0.,1-.317),(1-.317,1.)]:
    for c,d in [(0.,.213),(.213,1.)]:
     for u in [-1,1]:
      for v in [-1,1]:
       x=i+(a+b)/2+u*(b-a)/(2*math.sqrt(3));y=j+(c+d)/2+v*(d-c)/(2*math.sqrt(3));w=(b-a)*(d-c)/4
       p=sample(e,x,y);q=sample(e,x+.317,y-.213)
       E+=w*dot(p,p);z=tuple(q[k]-p[k] for k in range(3));M+=w*dot(z,z)
 return E,M
out={"kernels":[K0,KX,KY],"families":[],"mismatches":0,"invalid_guards":0}
for f in range(8):
 allm=[metric(field(f,m)) for m in range(5)]
 e=field(f,0);cur=allm[0];selected=[]
 for k in range(32):
  m=src[f*32+k]["metrics"]
  # Strict per-texel dual encoded + linear SSE/max native guard.
  if not (m[3][1]<m[0][1] and all(a<=b+1e-14 for a,b in zip(m[3],m[0]))):continue
  old=error_block(f,k,0);new=error_block(f,k,3);set_block(e,k,new);trial=metric(e)
  if trial[0]<=cur[0] and trial[1]<=cur[1]:
   selected.append(k);cur=trial
  else:set_block(e,k,old)
 for v,exp in [(field(f,0),allm[0]),(e,cur)]:
  q=quadrature(v)
  if max(abs(a-b) for a,b in zip(q,exp))>1e-8:out["mismatches"]+=1
 if cur[0]>allm[0][0] or cur[1]>allm[0][1]:out["invalid_guards"]+=1
 out["families"].append({"family":f,"metrics":allm,"guarded":cur,"selected":selected})
print(json.dumps(out,indent=2))

