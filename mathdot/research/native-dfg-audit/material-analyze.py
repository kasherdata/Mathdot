from pathlib import Path
import struct,json,math,statistics,hashlib,sys
p=Path(sys.argv[1]);refs=Path(sys.argv[2])
truth=struct.unpack('<32768d',(refs/'reference-centered64.bin').read_bytes());old=struct.unpack('<256d',(refs/'reference-extra-top64.bin').read_bytes())+truth[:-256]
raw={k:struct.unpack('<32768e',(refs/(k+'.bin')).read_bytes()) for k in ['baseline','clamp_old','centered','clamp','stable','stable8192']}
def inv(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def model(A,B,f0):return (1+f0*(1/B-1))*((1-f0)*A+f0*B)
def load(tag):
 f=p/(tag+'.log');b=f.read_bytes();s=b.decode('utf-16') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else b.decode('utf-8-sig');j=json.loads([x for x in s.splitlines() if x.startswith('DFG_MAT=')][-1][8:]);return j,s
def hash(tag):return hashlib.sha256((p/tag/'matrix.png').read_bytes()).hexdigest()
out={}
for prefix,modes in [('center',['metal','dielectric','white','toon','unlit']),('safe',['metal','dielectric','white','toon','unlit'])]:
 for mode in modes:
    a_tag=f'center-{mode}-off' if prefix=='center' else f'safe-off-{mode}';b_tag=f'center-{mode}-on' if prefix=='center' else f'safe-on-{mode}';
    if not (p/(b_tag+'.log')).exists():continue
    a,alog=load(a_tag);b,blog=load(b_tag);q=[abs(round(x*255)-round(y*255)) for u,v in zip(a['records'],b['records']) for x,y in zip(u['rgb'],v['rgb'])]
    row={'hash_equal':hash(a_tag)==hash(b_tag),'max_delta_code':max(q),'changed_channels':sum(x>0 for x in q),'mean_delta_code':sum(q)/len(q),'diag':[line for s in [alog,blog] for line in s.splitlines() if 'ERROR' in line or 'WARNING' in line],'off_hash':hash(a_tag),'on_hash':hash(b_tag),'off_enabled':a['enabled'],'on_enabled':b['enabled'],'off_median_gpu':statistics.median(a['gpu_ms']),'on_median_gpu':statistics.median(b['gpu_ms'])}
    if mode in ['metal','dielectric']:
      white_tag=f'center-white-off' if prefix=='center' else 'safe-off-white';white,_=load(white_tag)
      f0s=[.2,.5,.8] if mode=='metal' else [.04]*3
      def metric(rows,table):
       es=[];worst=None
       for rec,w in zip(rows,white['records']):
        i=(rec['y']*128+rec['x'])*2;A,B=table[i:i+2]; scale=inv(w['rgb'][0])
        for k,v in enumerate(rec['rgb']):
         e=abs(inv(v)-scale*model(A,B,f0s[k]));es.append(e)
         if worst is None or e>worst['error']:worst={'x':rec['x'],'y':rec['y'],'channel':k,'error':e}
       return {'mean':statistics.mean(es),'max':max(es),'worst':worst}
      row['off_vs_legacy_truth']=metric(a['records'],old);row['on_vs_legacy_truth']=metric(b['records'],old)
      row['off_vs_native_baseline']=metric(a['records'],raw['baseline']);row['on_vs_own_native_variant']=metric(b['records'],raw['centered'] if prefix=='center' else raw['clamp_old'])
      row['off_vs_corrected_true']=metric(a['records'],truth);row['on_vs_corrected_true']=metric(b['records'],truth)
      if prefix=='safe':
       row['baseline_off_parity']=hash(f'baseline-{mode}')==hash(a_tag)
    out[prefix+'-'+mode]=row
print(json.dumps(out))
