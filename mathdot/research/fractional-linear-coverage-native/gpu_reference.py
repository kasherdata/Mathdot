from pathlib import Path
import sys,random,struct,json,math
d=Path(sys.argv[1]); mode=sys.argv[2]
def half_num(bits):
 e=bits>>10;f=bits&1023
 return f if e==0 else (1024+f)<<(e-1)
def exact_half(s,den):
 x=struct.unpack('<H',struct.pack('<e',s/den))[0]
 return min(range(max(0,x-1),min(0x3c00,x+1)+1),key=lambda z:(abs((s<<24)-den*half_num(z)),z&1))
def chain(vals,w,h):
 out=[];den=255
 while True:
  codes=[exact_half(s,den) for s in vals]
  out.append((w,h,codes))
  if w==h==1: return out
  nw=max(1,w//2);nh=max(1,h//2);sx=2 if w>1 else 1;sy=2 if h>1 else 1
  vals=[sum(vals[(y*sy+dy)*w+x*sx+dx] for dy in range(sy) for dx in range(sx)) for y in range(nh) for x in range(nw)]
  w,h=nw,nh;den*=sx*sy
def sample(c,u,v,l):
 l=max(0.,min(l,len(c)-1));lo=int(l);f=l-lo
 def bil(z):
  w,h,ar=z; x=(u-math.floor(u))*w-.5;y=(v-math.floor(v))*h-.5;i=math.floor(x);j=math.floor(y);a=x-i;b=y-j
  return sum(half_num(ar[((j+dy)%h)*w+((i+dx)%w)])/(1<<24)*wx*wy for dy,wy in [(0,1-b),(1,b)] for dx,wx in [(0,1-a),(1,a)])
 a=bil(c[lo]);return a if lo==len(c)-1 else a*(1-f)+bil(c[lo+1])*f
rng=random.Random(628)
if mode=='prepare':
 shapes=[(32,32),(16,64),(1,128),(128,8)]
 arrs=[bytes(rng.randrange(256) for _ in range(w*h)) for w,h in shapes]
 arrs[1]=bytes((x*13+y*7)%256 for y in range(64) for x in range(16))
 arrs[2]=bytes(1 if x%17==0 else 0 if x%3 else 80 for x in range(128))
 arrs[3]=bytes((x if (y+x)%2 else 255-x) for y in range(8) for x in range(128))
elif mode=='private':
 src=Path(sys.argv[3]);rows=json.loads((src/'manifest.json').read_text()); chosen=[0,3,9,10]
 shapes=[(rows[z]['w'],rows[z]['h']) for z in chosen];arrs=[(src/f"{rows[z]['id']}.alpha").read_bytes() for z in chosen]
elif mode=='analyze':
 expected=json.loads((d/'oracle.json').read_text()); data=(d/'class-shader-output.bin').read_bytes()
 assert len(data)==4096*6
 errs=[]; per=[[] for _ in range(4)]
 for i,(layer,p) in enumerate(expected):
  r,g,b=struct.unpack_from('<3e',data,i*6)
  errs.extend([abs(r-p),abs(g-p),abs(b-p)])
  per[layer].extend([abs(r-p),abs(g-p),abs(b-p)])
 assert all(math.isfinite(x) and x<=.001 for x in errs)
 print(json.dumps({'queries':len(expected),'max_abs':max(errs),'rmse':math.sqrt(sum(e*e for e in errs)/len(errs)),'per_mask_max':[max(e) for e in per]}));sys.exit()
else: raise ValueError('mode')
cs=[]
for i,((w,h),buf) in enumerate(zip(shapes,arrs)):
 cc=chain(list(buf),w,h);cs.append(cc)
 (d/f'base-r8-{i}.bin').write_bytes(buf)
 (d/f'manual-rh-{i}.bin').write_bytes(b''.join(struct.pack('<'+'H'*len(c),*c) for _,_,c in cc))
q=bytearray();oracle=[]
for i in range(4096):
 layer=i%4;u=rng.uniform(-1.25,2.25);v=rng.uniform(-1.25,2.25);lod=rng.uniform(-.5,len(cs[layer])+.5)
 b=struct.pack('<4f',u,v,lod,float(layer));q.extend(b);u,v,lod,layer2=struct.unpack('<4f',b);oracle.append([layer,sample(cs[layer],u,v,lod)])
(d/'query.bin').write_bytes(q);(d/'oracle.json').write_text(json.dumps(oracle));(d/'shapes.json').write_text(json.dumps(shapes))
print(json.dumps({'prepared':mode,'queries':len(oracle),'masks':len(shapes)}))
