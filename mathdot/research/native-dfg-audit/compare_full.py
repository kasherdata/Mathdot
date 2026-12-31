import struct,hashlib,math,json,statistics,sys
from pathlib import Path
p=Path(sys.argv[1]);names=['baseline','centered','centered8192','clamp','stable','stable_old','stable8192','clamp_old']
ref=struct.unpack('<32768d',(p/'reference-centered64.bin').read_bytes())
extra=struct.unpack('<256d',(p/'reference-extra-top64.bin').read_bytes());old=extra+ref[:-256]
def half(v):return struct.unpack('<e',struct.pack('<e',v))[0]
def metric(a,b):
    e=[abs(x-y) for x,y in zip(a,b)];i=max(range(len(e)),key=e.__getitem__);return {'max':e[i],'mae':statistics.mean(e),'rms':math.sqrt(sum(x*x for x in e)/len(e)),'over1e-3':sum(x>.001 for x in e),'over1e-2':sum(x>.01 for x in e),'worst':{'x':(i//2)%128,'y':(i//2)//128,'channel':i%2,'actual':a[i],'expected':b[i]},'exact_half_channels':sum(x==half(y) for x,y in zip(a,b)),'exact_half_texels':sum(a[i]==half(b[i]) and a[i+1]==half(b[i+1]) for i in range(0,len(a),2))}
d={};raw={}
for name in names:
    b=(p/(name+'.bin')).read_bytes();assert len(b)==65536
    a=struct.unpack('<32768e',b);assert all(math.isfinite(x) and x>=0 for x in a);raw[name]=a
    own=old if name in ['baseline','stable_old','clamp_old'] else ref
    d[name]={'sha256':hashlib.sha256(b).hexdigest(),'own':metric(a,own),'intended':metric(a,ref),'smooth_last8':metric(a[-8*256:],own[-8*256:]),'B_zero_or_nan':sum(not math.isfinite(x) or x<=0 for x in a[1::2]),'A_gt_B':sum(a[i]>a[i+1] for i in range(0,len(a),2))}
for test,base in [('clamp_old','baseline'),('stable_old','baseline'),('stable','centered'),('clamp','centered'),('stable8192','centered8192'),('stable','baseline'),('stable8192','baseline')]:
    oracle=old if test in ['stable_old','clamp_old'] and base=='baseline' else ref
    e1=[max(abs(raw[test][i]-oracle[i]),abs(raw[test][i+1]-oracle[i+1])) for i in range(0,len(ref),2)]
    e2=[max(abs(raw[base][i]-oracle[i]),abs(raw[base][i+1]-oracle[i+1])) for i in range(0,len(ref),2)]
    d[f'{test}_vs_{base}']={'better':sum(x<y for x,y in zip(e1,e2)),'equal':sum(x==y for x,y in zip(e1,e2)),'worse':sum(x>y for x,y in zip(e1,e2))}
d['reference_shift']=metric(old,ref)
(p/'full-comparison.json').write_text(json.dumps(d,indent=2))
print(json.dumps(d))
