import json,math
from pathlib import Path
R=json.load(open('native-before.json'));S=json.load(open('native-interior.json'));assert len(R)==12 and len(S['interior'])==8 and len(S['domain'])==6
rows=[];native_parity=0.;max_bad=0.;max_ordinary=0.;max_formula_rel=0.;inside_domain_mis=0
for group,rr,key_name in [('before',R,'key_start'),('interior',S['interior'],'key_middle'),('direct_domain',S['domain'],'first')]:
 for r in rr:
  key=r[key_name];span=r['span'];near=[];outside=[];at=[];peak=0.;formula_error=0.;live='direct_domain'!=group
  for x in r['trace']:
   t=x['time'];v=x['direct'];assert x['finite'] and math.isfinite(v)
   if live:native_parity=max(native_parity,abs(v-x['playing_value']));assert v==x['playing_value']
   # CMP_EPSILON relative to query itself with a minimum absolute epsilon.
   eps=max(1e-5,1e-5*abs(t));isclose=abs(t-key)<eps
   if t<key:
    if isclose:
     near.append(v);peak=max(peak,abs(v));inside_domain_mis+=live
     # For left stationary time x=D*u^3 and linear y, ten bisections
     # for negative t leave [0,1/1024], secant extrapolates t*1024^2/D.
     prediction=(t-key)/span*(1024**2 if r['family']=='left_stationary' else 1)
     formula_error=max(formula_error,abs(v-prediction)/max(abs(prediction),1e-15))
     assert abs(v-prediction)<max(1e-6,abs(prediction)*2e-6),(group,r,x,prediction)
    else:outside.append(v);assert v==0
   elif t==key:at.append(v);assert v==0
  assert near and outside and at
  if live:
   if r['family']=='left_stationary':max_bad=max(max_bad,peak);assert peak>1.
   else:max_ordinary=max(max_ordinary,peak);assert peak<.001
  max_formula_rel=max(max_formula_rel,formula_error)
  row={'group':group,'family':r['family'],'key':key,'span':span,'pre_near_count':len(near),'outside_count':len(outside),'near_min':min(near),'exact_key':at[0],'formula_max_relative_error':formula_error};rows.append(row);print(row)
print('PASS actual playback pre-key defect; native direct/playback max',native_parity,'live approximate-selected prekey samples',inside_domain_mis,'max stationary/ordinary',max_bad,max_ordinary,'analytic legacy amplification relative discrepancy',max_formula_rel)
Path('results-prekey.json').write_text(json.dumps(rows,separators=(',',':')))
