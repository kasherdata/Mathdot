import sys, struct, json, random
from pathlib import Path
d=Path(sys.argv[1]);rng=random.Random(632)
def half_units(z):
 return (z&1023) if z<1024 else (1024+(z&1023))<<((z>>10)-1)
def half(sum_,den):
 target=sum_<<24;lo=0;hi=0x3c00
 while hi-lo>1:
  m=(lo+hi)//2
  if half_units(m)*den<=target: lo=m
  else: hi=m
 return min((lo,hi),key=lambda z:(abs(half_units(z)*den-target),z&1))
def chain(vals,w,h):
 den=255;out=bytearray()
 while True:
  z=[half(s,den) for s in vals];out.extend(struct.pack('<'+'H'*len(z),*z))
  if w==h==1: return out
  nw=max(1,w//2);nh=max(1,h//2);sx=2 if w>1 else 1;sy=2 if h>1 else 1
  vals=[sum(vals[(y*sy+dy)*w+x*sx+dx] for dy in range(sy) for dx in range(sx)) for y in range(nh) for x in range(nw)]
  w,h=nw,nh;den*=sx*sy
rows=[]
def case(w,h,b,expected,kind):
 i=len(rows);(d/f'{i}.raw').write_bytes(b);(d/f'{i}.rh').write_bytes(expected);rows.append({'id':i,'w':w,'h':h,'kind':kind,'texels':len(expected)//2})
for w,h in [(1,1),(256,1),(1,256),(1,4096),(4096,1),(8,32),(32,8),(64,64),(256,64),(64,256)]:
 for kind in ('constant','gradient','sparse','random'):
  b=bytes(128 if kind=='constant' else i%256 if kind=='gradient' else (1 if i%257==0 else 0) if kind=='sparse' else rng.randrange(256) for i in range(w*h))
  case(w,h,b,chain(list(b),w,h),kind)
for kind,amp in [('all255',255),('impulse1',1),('impulse255',255)]:
 w=h=4096
 b=bytes([255])*(w*h) if kind=='all255' else bytes([amp])+bytes(w*h-1)
 expected=bytearray();den=255;z=w
 while True:
  n=z*z;one=struct.pack('<H',0x3c00 if kind=='all255' else half(amp,den));rest=b'\x00\x3c' if kind=='all255' else b'\x00\x00'
  expected.extend(one+rest*(n-1))
  if z==1: break
  z//=2;den*=4
 case(w,h,b,expected,kind)
(d/'manifest.json').write_text(json.dumps(rows));print(json.dumps({'cases':len(rows),'texels':sum(z['texels'] for z in rows)}))
