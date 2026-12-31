from pathlib import Path
import json,struct,collections,math,random,sys
root=Path(sys.argv[1]); dst=Path(sys.argv[2]); seed=20261228
rng=random.Random(seed); bins=[[],[],[],[],[]]; counts=[0]*5
bad=('adult','nsfw','intimate','nude','sex_scene')
def hdr(f):
 h=f.read(12)
 if len(h)!=12 or h[:4]!=b'glTF': raise ValueError()
 n,t=struct.unpack('<II',f.read(8))
 if t!=0x4e4f534a or n>64*1024*1024: raise ValueError()
 j=json.loads(f.read(n))
 size,t=struct.unpack('<II',f.read(8))
 if t!=0x004e4942: raise ValueError()
 return j,f.tell(),size
def binid(n):
 return 0 if n<=4 else 1 if n<=9 else 2 if n<=29 else 3 if n<=99 else 4
def ok_acc(a,kind):
 return a.get('componentType')==5126 and a.get('type')==kind and 'sparse' not in a and 'bufferView' in a
for p in sorted(root.rglob('*.glb')):
 if any(b in str(p).lower() for b in bad): continue
 try:
  with p.open('rb') as f: j,_,_=hdr(f)
  acc=j.get('accessors',[])
  for ai,a in enumerate(j.get('animations',[])):
   for ci,ch in enumerate(a.get('channels',[])):
    if ch.get('target',{}).get('path')!='rotation': continue
    s=a['samplers'][ch['sampler']]
    if s.get('interpolation','LINEAR')!='LINEAR': continue
    a0=acc[s['input']]; a1=acc[s['output']]; n=a0.get('count',0)
    if not 3<=n<=512 or a1.get('count')!=n or not ok_acc(a0,'SCALAR') or not ok_acc(a1,'VEC4'): continue
    k=binid(n); counts[k]+=1; row=(p,ai,ci,n)
    if len(bins[k])<300: bins[k].append(row)
    else:
     z=rng.randrange(counts[k])
     if z<300: bins[k][z]=row
 except (OSError,ValueError,KeyError,IndexError,struct.error): continue
def read_acc(f,j,base,binlen,index,dim):
 a=j['accessors'][index]; v=j['bufferViews'][a['bufferView']]
 if v.get('buffer',0)!=0: raise ValueError('buffer')
 n=a['count']; stride=v.get('byteStride',dim*4); off=v.get('byteOffset',0)+a.get('byteOffset',0); span=(n-1)*stride+dim*4
 if stride<dim*4 or off<0 or span<=0 or off+span>binlen: raise ValueError('span')
 f.seek(base+off); d=f.read(span)
 if len(d)!=span: raise ValueError('short')
 return [struct.unpack_from('<'+'f'*dim,d,k*stride) for k in range(n)]
rows=[]; reject=collections.Counter(); accepted_bins=[0]*5
for k,b in enumerate(bins):
 for p,ai,ci,n in b:
  try:
   with p.open('rb') as f:
    j,base,binlen=hdr(f); a=j['animations'][ai]; ch=a['channels'][ci]; s=a['samplers'][ch['sampler']]
    times=[x[0] for x in read_acc(f,j,base,binlen,s['input'],1)]
    qs=read_acc(f,j,base,binlen,s['output'],4)
   if not all(math.isfinite(x) for x in times) or any(y<=x for x,y in zip(times,times[1:])): reject['time']+=1; continue
   if any(not math.isfinite(x) for q in qs for x in q) or any(abs(sum(x*x for x in q)-1)>1e-3 for q in qs): reject['rotation']+=1; continue
   # Private local-only, remove original paths/clip/nodes/identities and shift first time to 0.
   rows.append({'id':len(rows),'bin':k,'times':[x-times[0] for x in times],'quaternions':qs})
   accepted_bins[k]+=1
  except (OSError,ValueError,KeyError,IndexError,struct.error): reject['extract']+=1
dst.write_text(json.dumps(rows,separators=(',',':')))
print(json.dumps({'candidate_counts':counts,'accepted_bins':accepted_bins,'rejections':reject,'tracks':len(rows),'keys':sum(len(r['times']) for r in rows),'seed':seed}))
