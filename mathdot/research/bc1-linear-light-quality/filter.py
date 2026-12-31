import json,random,math
native=json.load(open("native.json"))["rows"];decoded=json.load(open("decoded.json"))
def L(v):
 x=v/255.;return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def srgb(x):return 12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
def texture(f,mode):
 t=[[None]*32 for _ in range(16)]
 for k in range(32):
  i=f*32+k; block=native[i]["input"] if mode<0 else decoded[i][mode]
  for j,c in enumerate(block):t[(k//8)*4+j//4][(k%8)*4+j%4]=tuple(map(L,c))
 return t
def sample(t,x,y):
 i=math.floor(x);j=math.floor(y);a=x-i;b=y-j
 return tuple((1-a)*(1-b)*t[j%16][i%32][k]+a*(1-b)*t[j%16][(i+1)%32][k]+(1-a)*b*t[(j+1)%16][i%32][k]+a*b*t[(j+1)%16][(i+1)%32][k] for k in range(3))
def error(a,b):return sum((x-y)**2 for x,y in zip(a,b))
def display(c,exposure,illum):return tuple(srgb((x*exposure*i)/(1+x*exposure*i)) for x,i in zip(c,illum))
rng=random.Random(100293);out=[]
for f in range(8):
 ref=texture(f,-1);modes=[texture(f,m) for m in range(5)];rows=[]
 for m in range(5):
  rows.append({"linear_sse":0.,"linear_max":0.,"motion_sse":0.,"display_sse":0.,"display_max":0.})
 for k in range(4096):
  x=rng.random()*32;y=rng.random()*16;dx=.317;dy=-.213;ref0=sample(ref,x,y);ref1=sample(ref,x+dx,y+dy)
  for m,t in enumerate(modes):
   p=sample(t,x,y);q=sample(t,x+dx,y+dy);r=rows[m];e=error(p,ref0);r["linear_sse"]+=e;r["linear_max"]=max(r["linear_max"],e);r["motion_sse"]+=error(tuple(q[i]-p[i] for i in range(3)),tuple(ref1[i]-ref0[i] for i in range(3)))
   for exposure,illum in [(0.5,(1,1,1)),(2,(1,.8,.6)),(5,(.65,.85,1))]:
    v=error(display(p,exposure,illum),display(ref0,exposure,illum));r["display_sse"]+=v;r["display_max"]=max(r["display_max"],v)
 out.append({"family":f,"metrics":rows})
print(json.dumps(out,indent=2))

