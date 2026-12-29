"""Generate tiny authored planar affine-chart fixture, exact integer UNORM16 vertex weights.
No GPU. Python binary64 oracle only; JSON read by future standalone Godot RD runner."""
import math,json
from pathlib import Path
M=16; Q=65535
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,t):return [x*t for x in a]
def sub(a,b):return add(a,mul(b,-1))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):return math.sqrt(dot(a,a))
def unit(a):return mul(a,1/norm(a)) if norm(a)>1e-15 else [0,0,0]
def rotate(a,b,v):
 c,s,C,S=math.cos(a),math.sin(a),math.cos(b),math.sin(b)
 x,y,z=v;q=[c*x+s*z,y,-s*x+c*z]
 return [C*q[0]-S*q[1],S*q[0]+C*q[1],q[2]]
def bone(a,b,p,w,mirror=False):
 u=rotate(a,b,[1,0,0]);v=rotate(a,b,[0,1,0]);n=rotate(a,b,[0,0,1])
 if mirror:u=mul(u,-1)
 return dict(p=p,u=u,v=v,n=n,w=w)
def make(family,n):
 a=[Q//n]*n;a[-1]+=Q-sum(a);bs=[(i%3-1)*20 for i in range(n)];cs=[(i%4-1)*13 for i in range(n)];bs[-1]-=sum(bs);cs[-1]-=sum(cs)
 out=[]
 for i in range(n):
  if family=="rigid":ang=.2;az=.1;p=[.1,.2,.3];b=c=0
  else:
   ang=(i-(n-1)/2)*(.15 if family=="bend" else .3);az=(i%2-.5)*.2;p=[.08*i,.03*i,(i-(n-1)/2)*(.9 if family=="translate" else .15)];b=bs[i];c=cs[i]
  if family=="collapse":ang=0 if i%2==0 else math.pi;az=0;p=[0,0,0];b=c=0
  out.append(bone(ang,az,p,[a[i],b,c,0],family=="mirror"))
 while len(out)<8:out.append(bone(0,0,[0,0,0],[0,0,0,0]))
 return out
def shift_chart(bones,ix,iy):
 # Same global chart translated in local coordinates by integer grid increments.
 out=[]
 for q in bones:
  p=add(q["p"],add(mul(q["u"],ix/M),mul(q["v"],iy/M)))
  a,b,c,_=q["w"];out.append(dict(q,p=p,w=[a+b*ix+c*iy,b,c,0]))
 return out
def poly(bones):
 out=[[0,0,0] for _ in range(6)]
 for q in bones:
  p,u,v=q["p"],q["u"],q["v"];a,b,c,_=q["w"];a/=Q;b*=M/Q;c*=M/Q
  terms=[mul(p,a),add(mul(u,a),mul(p,b)),add(mul(v,a),mul(p,c)),mul(u,b),add(mul(v,b),mul(u,c)),mul(v,c)]
  out=[add(x,y) for x,y in zip(out,terms)]
 return out
def direct(bones,ix,iy,flag):
 x,y=ix/M,iy/M; pos=[0,0,0];u=[0,0,0];v=[0,0,0];n=[0,0,0];du=[0,0,0];dv=[0,0,0];ws=[]
 for q in bones:
  a,b,c,_=q["w"];w=a+b*ix+c*iy;ws.append(w)
  w=w/Q;g=add(q["p"],add(mul(q["u"],x),mul(q["v"],y)))
  pos=add(pos,mul(g,w));u=add(u,mul(q["u"],w));v=add(v,mul(q["v"],w));n=add(n,mul(q["n"],w))
  du=add(du,add(mul(q["u"],w),mul(g,b*M/Q)));dv=add(dv,add(mul(q["v"],w),mul(g,c*M/Q)))
 frozen=cross(u,v);det=dot(frozen,n);ordinary=unit(mul(frozen,-1 if det<0 else 1)) if norm(frozen)>1e-15 else unit(n)
 corrected=cross(du,dv);ok=flag==1 and -M<=ix<=M and -M<=iy<=M and all(0<=w<=Q for w in ws) and sum(ws)==Q and det>.05 and norm(corrected)>.05
 return dict(p=pos,ordinary=ordinary,normal=unit(corrected) if ok else ordinary,ok=ok,det=det,area=norm(corrected))
def eval_poly(C,ix,iy):
 x,y=ix/M,iy/M
 p=[sum(c[j]*w for c,w in zip(C,[1,x,y,x*x,x*y,y*y])) for j in range(3)]
 u=add(C[1],add(mul(C[3],2*x),mul(C[4],y)));v=add(C[2],add(mul(C[4],x),mul(C[5],2*y)))
 return p,unit(cross(u,v))
def generate():
 charts=[];points=[];expected=[];seams=[]
 def register(bones,label):
  idx=len(charts);charts.append(dict(label=label,bones=bones,poly=poly(bones)));return idx
 def point(chart,ix,iy,flag=1):
  idx=len(points);points.append([chart,ix,iy,flag]);expected.append(direct(charts[chart]["bones"],ix,iy,flag));return idx
 for n in (4,8):
  for fam in ("rigid","bend","translate","mirror","collapse"):
   b=make(fam,n);idx=register(b,f"{fam}{n}")
   for ix in (-16,-8,0,8,16):
    for iy in (-16,-8,0,8,16):point(idx,ix,iy)
   # Explicit unsupported authoring flags: no auto-detection or bypass of DQ/morph/non-affine data.
   for flag in (2,3,4,5):point(idx,0,0,flag)
   point(idx,17,0,1)
   if fam in ("bend","translate"):
    j=register(shift_chart(b,16,0),f"{fam}{n}_right")
    for iy in (-16,-8,0,8,16):
     seams.append([point(idx,16,iy),point(j,0,iy)])
 assert all(expected[a]["ok"] and expected[b]["ok"] and norm(sub(expected[a]["p"],expected[b]["p"]))<1e-12 and norm(sub(expected[a]["normal"],expected[b]["normal"]))<1e-12 for a,b in seams)
 for i,x in enumerate(expected):
  if x["ok"]:
   ch,ix,iy,_=points[i];pos,normal=eval_poly(charts[ch]["poly"],ix,iy)
   assert norm(sub(pos,x["p"]))<1e-12 and norm(sub(normal,x["normal"]))<1e-12
 assert any(x["ok"] for x in expected) and any(not x["ok"] for x in expected)
 assert all(x["ok"]==False for i,x in enumerate(expected) if points[i][3]!=1 or abs(points[i][1])>M)
 return dict(charts=charts,points=points,expected=expected,seams=seams)
if __name__=="__main__":
 d=generate();Path(__file__).with_name("fixture.json").write_text(json.dumps(d,separators=(",",":"))+"\n")
 print(json.dumps(dict(charts=len(d["charts"]),points=len(d["points"]),eligible=sum(x["ok"] for x in d["expected"]),seams=len(d["seams"]),max_ordinary_normal_error=max(norm(sub(x["ordinary"],x["normal"])) for x in d["expected"] if x["ok"]))))
