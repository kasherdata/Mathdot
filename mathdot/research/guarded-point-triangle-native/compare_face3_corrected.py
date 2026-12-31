from pathlib import Path
from fractions import Fraction as F
import struct,json,math,sys
from oracle import exact
def main(p,report):
 b=(p/'cases.bin').read_bytes();n=struct.unpack_from('<I',b)[0];meta=json.loads((p/'cases.json').read_text());raw=(p/'native.bin').read_bytes();obs=json.loads(Path(report).read_text())
 assert len(obs)==n and len(b)==4+48*n and len(raw)==8+32*n
 counts={'query_count':n,'accepted':0,'refused':0,'exact_bad':0,'feature_bad':0,'prior_nonfinite_points':0,'prior_nonfinite_now_accepted':0,'prior_nonfinite_now_refused':0,'feature_uncertain':0};groups={};bad=[]
 for i,(q,r,m,old) in enumerate(zip(struct.iter_unpack('<12f',b[4:]),obs,meta,struct.iter_unpack('<4d',raw[8:]))):
  d2,pt,label,*_=exact(q)
  nonfinite=not all(math.isfinite(x) for x in old[:3]);counts['prior_nonfinite_points']+=nonfinite
  g=groups.setdefault(m['family'],{'accepted':0,'refused':0,'count':0});g['count']+=1
  feature=r['feature'];expected={'face':'FACE','edge':'BOUNDARY','vertex':'BOUNDARY','degenerate':'DEGENERATE'}[label]
  if feature=='UNCERTAIN':counts['feature_uncertain']+=1
  elif feature!=expected:counts['feature_bad']+=1;bad.append([i,'feature',feature,expected])
  if not r['ok']:
   counts['refused']+=1;g['refused']+=1;counts['prior_nonfinite_now_refused']+=nonfinite
   if any(k in r for k in ['lo','hi','dl','dh']):bad.append([i,'partial interval'])
   continue
  counts['accepted']+=1;g['accepted']+=1;counts['prior_nonfinite_now_accepted']+=nonfinite
  exp=r['exp'];lo,hi,dl,dh=map(F.from_float,[r['lo'],r['hi'],r['dl'],r['dh']]);truth=d2/(F(2)**(2*exp))
  if not (0<=lo<=truth<=hi and 0<=dl<=dh and dl*dl<=truth<=dh*dh and dh-dl<=F.from_float(1e-11)+F.from_float(1e-8)*dl):
   counts['exact_bad']+=1;bad.append([i,'enclosure or tolerance'])
 print(json.dumps({'counts':counts,'groups':groups,'bad':bad},indent=2))
 if bad:raise SystemExit(1)
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
