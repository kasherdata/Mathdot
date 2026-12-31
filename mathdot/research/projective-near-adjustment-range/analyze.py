import json,struct,math
from fractions import Fraction
from collections import defaultdict
def unpack(x):return struct.unpack('<f',struct.pack('<I',x))[0]
def bits(x):
 try:return struct.unpack('<I',struct.pack('<f',x))[0]
 except OverflowError:return 0xff800000 if x<0 else 0x7f800000
def exact_round(q):
 b=bits(float(q))
 if not math.isfinite(unpack(b)):return b
 opts=[x for x in (b-1,b,b+1) if 0<=x<2**32 and math.isfinite(unpack(x))]
 return min(opts,key=lambda x:(abs(Fraction(unpack(x))-q),x&1))
r=json.load(open('receipt.json'));s=defaultdict(lambda:defaultdict(int));examples={}
for c in r['rows']:
 f=c['fam'];z=s[f];z['n']+=1
 a,b,n=[unpack(x) for x in [c['input'][10],c['input'][14],c['new']]]
 old=[unpack(c['old'][i]) for i in (10,14)]
 if not all(map(math.isfinite,old)):z['all_old_nonfinite']+=1
 if not c['result']['accepted']:
  z['refused']+=1
  z['refused_changed']+=c['result']['matrix']!=c['old']
  continue
 z['eligible']+=1;z['changed']+=c['result']['changed'];z['infinite_far']+=a==-1.
 A,B,N=map(Fraction,[a,b,n]);K=A+1;D=B-N*K
 assert D<0 and B<0 and N>0
 target=[exact_round(-(B+N*K)/D),exact_round(-2*N*B/D)]
 for name,vals in [('old',c['old']),('guarded',c['result']['matrix']),('direct',c['result']['direct']),('reciprocal',c['result']['reciprocal']),('homogeneous',c['result']['candidate'])]:
  src=[vals[i] for i in (10,14)]
  z[name+'_not_exact']+=src!=target
  z[name+'_nonfinite']+=not all(math.isfinite(unpack(x)) for x in src)
  z[name+'_other_changed']+=any(vals[i]!=c['input'][i] for i in range(16) if i not in (10,14))
 if c['result']['changed'] and f not in examples:
  examples[f]={'input':[a,b],'new':n,'old_bits':[c['old'][i] for i in (10,14)],'new_bits':[c['result']['matrix'][i] for i in (10,14)],'expected_bits':target}
print(json.dumps({'version':r['version'],'stats':s,'examples':examples},indent=2))
