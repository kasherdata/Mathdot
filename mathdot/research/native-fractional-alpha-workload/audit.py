from pathlib import Path
from PIL import Image
from collections import Counter
import sys, json, struct, math
root=Path(sys.argv[1]); d=Path(sys.argv[2])
bad=('adult','nsfw','intimate','nude','sex_scene')
def eligible(p):
 if p.suffix.lower() not in ('.png','.webp','.tga','.jpg','.jpeg','.bmp') or any(v in str(p).lower() for v in bad): return False
 return True
def shape(w,h):
 return 4<=w<=4096 and 4<=h<=4096 and not (w&(w-1) or h&(h-1))
def binary_hist(hh):
 return len(hh)==256 and hh[0]>0 and hh[255]>0 and sum(hh[1:255])==0
if sys.argv[3]=='prepare':
 rows=[]
 for p in sorted(root.rglob('*')):
  if not eligible(p): continue
  with Image.open(p) as im:
   w,h=im.size
   if not shape(w,h) or 'A' not in im.getbands(): continue
   # Only the exact binary RGB icons/links, not a model or material palette.
   if not all(b in im.getbands() and binary_hist(im.getchannel(b).histogram()) for b in 'RGB'): continue
   alpha=im.getchannel('A')
   if binary_hist(alpha.histogram()): continue
   i=len(rows); (d/f'{i}.alpha').write_bytes(alpha.tobytes())
   rows.append({'id':i,'w':w,'h':h})
 (d/'manifest.json').write_text(json.dumps(rows))
 print(json.dumps({'fractional_icon_inputs':len(rows)})); sys.exit()
def half_num(bits):
 e=bits>>10; f=bits&1023
 return f if e==0 else (1024+f)<<(e-1)
def exact_half(s,den):
 ans=struct.unpack('<H',struct.pack('<e',s/den))[0]
 cand=range(max(0,ans-1),min(0x3c00,ans+1)+1)
 return min(cand,key=lambda z:(abs((s<<24)-den*half_num(z)),z&1))
def reduce_sum(vals,w,h):
 nw=max(w//2,1); nh=max(h//2,1); sx=2 if w>1 else 1; sy=2 if h>1 else 1
 return [sum(vals[(y*sy+dy)*w+x*sx+dx] for dy in range(sy) for dx in range(sx)) for y in range(nh) for x in range(nw)],nw,nh,sx*sy
def levels():
 return {'n':0,'candidate_vs_rh':[0,0,0],'candidate_vs_r8':[0,0,0],'sse':[0.,0.,0.],'max':[0.,0.,0.],'mae':[0.,0.,0.]}
def compare(stats,s,den,c,orig_h,orig_8):
 # exact normalized errors on common denominator den * 255 * 2^24
 ce=abs((s<<24)-den*half_num(c))
 he=abs((s<<24)-den*half_num(orig_h))
 e8=abs(s*255-den*orig_8)
 stats['n']+=1
 stats['candidate_vs_rh'][0 if ce<he else (1 if ce==he else 2)]+=1
 stats['candidate_vs_r8'][0 if ce*255<e8*(1<<24) else (1 if ce*255==e8*(1<<24) else 2)]+=1
 es=(ce/(den*(1<<24)),he/(den*(1<<24)),e8/(den*255))
 for j,e in enumerate(es):
  stats['sse'][j]+=e*e; stats['mae'][j]+=e; stats['max'][j]=max(stats['max'][j],e)
def summarize(s):
 n=s['n']; return {k:v for k,v in s.items() if k not in ('sse','mae')}|{'rmse':[math.sqrt(x/n) for x in s['sse']],'mae':[x/n for x in s['mae']]}
base=levels(); mips=levels(); per=[]
for item in json.loads((d/'manifest.json').read_text()):
 i=item['id']; w=item['w']; h=item['h']; vals=list((d/f'{i}.alpha').read_bytes()); orig8=(d/f'{i}.r8').read_bytes(); orig16=list(struct.unpack('<'+'H'*(len((d/f'{i}.rh').read_bytes())//2),(d/f'{i}.rh').read_bytes()))
 offset=0; denom=255; lev=0; one=levels()
 while True:
  for k,s in enumerate(vals):
   c=exact_half(s,denom); compare(base if lev==0 else mips,s,denom,c,orig16[offset+k],orig8[offset+k])
   if lev>0: compare(one,s,denom,c,orig16[offset+k],orig8[offset+k])
  offset+=len(vals)
  if w==h==1: break
  vals,w,h,n=reduce_sum(vals,w,h); denom*=n; lev+=1
 assert offset==len(orig8)==len(orig16)
 per.append(summarize(one))
r={'order':['exact_half','native_recursive_RH','native_recursive_R8'],'counts_order':['candidate_better','equal','worse'],'input_count':len(per),'base':summarize(base),'reduced_mips':summarize(mips),'per_input':per}
(d/'anonymous_results.json').write_text(json.dumps(r,indent=2))
print(json.dumps({k:v for k,v in r.items() if k!='per_input'}))

