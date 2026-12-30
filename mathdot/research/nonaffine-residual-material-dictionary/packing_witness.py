import numpy as np,json,struct
from witness import pack_fields,extract
rng=np.random.default_rng(1821)
total=0;maxerr=0.;alpha_reads=0
for s in (2,4):
 for D in (1,2,3,5,9):
  for kind in (0,1):
   for K in ((16,32,64) if kind==0 else (s*s,)):
    kb=int(np.log2(K))
    for b in (3,4,5):
     ka=(1<<(b-1))-1
     mask=sum(1<<int(c) for c in rng.choice(9,D,replace=False));channels=[c for c in range(9) if mask&(1<<c)]
     C=rng.integers(-127,128,(K,s*s,D) if kind==0 else (K,s*s),dtype=np.int16).astype(np.int8)
     T=np.concatenate(([0.],np.sort(rng.random(ka)))).astype('<f2')
     codes=rng.integers(0,K,512);amps=rng.integers(-ka,ka+1,(512,1 if kind==0 else D))
     records=[]
     for code,amp in zip(codes,amps):records.extend([(int(code),kb)]+[(int(q+ka),b) for q in amp])
     stream=pack_fields(records)
     blob=bytearray(rng.integers(0,256,12,dtype=np.uint8).tobytes());cb=len(blob)//4;blob.extend(C.tobytes());blob.extend(bytes((-len(blob))%4))
     tb=len(blob)//4;blob.extend(T.tobytes());blob.extend(bytes((-len(blob))%4));ss=len(blob)//4;blob.extend(stream)
     d=mask|(kind<<9)|((1 if s==4 else 0)<<10)|(kb<<11)|(b<<14)|(D<<17)
     desc=struct.pack('<4I',d,cb,tb,0);level_desc=struct.pack('<4I',ss,0,0,0)
     z,cbase,tbase,_=struct.unpack('<4I',desc);st,_,_,_=struct.unpack('<4I',level_desc);m=z&511;kind2=(z>>9)&1;s2=2<<((z>>10)&1);kb2=(z>>11)&7;b2=(z>>14)&7;D2=(z>>17)&15
     assert [m,kind2,s2,kb2,b2,D2]==[mask,kind,s,kb,b,D]
     for j in rng.integers(0,len(codes),128):
      for pix in [0,s*s-1,int(rng.integers(0,s*s))]:
       bo=int(j)*(kb2+b2*(1 if kind2==0 else D2));code=extract(blob[4*st:],bo,kb2)
       for ci,c in enumerate(channels):
        a=extract(blob[4*st:],bo+kb2+(0 if kind2==0 else ci*b2),b2)-ka
        # independent packed half lookup and signed byte lookup
        x=struct.unpack('<e',blob[4*tbase+2*abs(a):4*tbase+2*abs(a)+2])[0];amp=np.sign(a)*x
        qoff=(code*s2*s2+pix)*D2+ci if kind2==0 else code*s2*s2+pix
        val=struct.unpack('<b',blob[4*cbase+qoff:4*cbase+qoff+1])[0]/127*amp
        aa=amps[j,0 if kind==0 else ci];ref=(C[codes[j],pix,ci] if kind==0 else C[codes[j],pix]).astype(float)/127*np.sign(aa)*T[abs(aa)].astype(float)
        e=abs(val-ref);maxerr=max(maxerr,float(e));total+=1
for l in range(8):
 N=4**l;b=2*l+1;q=rng.integers(0,N+1,16384)
 pay=pack_fields([(int(x),b) for x in q])
 for i,x in enumerate(q):assert extract(pay,i*b,b)==x;alpha_reads+=1
assert maxerr<1e-12
print(json.dumps(dict(descriptor_channel_reads=total,max_abs=maxerr,exact_alpha_count_reads=alpha_reads)))
