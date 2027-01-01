#!/usr/bin/env python3
'''Read exact Stage1 diagnostic point records to check geometric eligibility.
Calculation from old recorded data, not new native dispatch or verification
of unrecorded pre-lean hold. Neutral plane normal in skeleton rest space.
'''
import base64,gzip,json,struct,sys,numpy as np
from pathlib import Path
DT=np.dtype([('rest','<f4',(3,)),('outside','<f4'),('bones','<u2',(4,)),('weights','<u2',(4,)),('inverse_mass','<f4'),('hold','<f4'),('skip','<u4'),('near','<u4')])
if __name__=='__main__':
 base=Path(sys.argv[1]);out={}
 for name in ['lean75','lean75-strong','lean75-single','facing-down-large']:
  d=json.load(gzip.open(base/name/'snapshot.json.gz','rt'));s=d['snapshot'];fixture=d['fixture'];n=struct.unpack_from('<I',base64.b64decode(s['push']))[0];a=np.frombuffer(base64.b64decode(s['body']['points']),dtype=DT)[:n];p=a['rest']@np.array(s['front_rows']);R=fixture['radius'];band=.0126 # exact fixed coarse cell .0252 in these four cases
  cases=[]
  for cx in fixture['centers_x']:
   geom=(p[:,2]>=-2.52e-8)&(p[:,2]<=band)&(((p[:,0]-cx)**2+p[:,1]**2)<=(R-band)**2);h=(a['hold']>0)&(a['hold']<400000);sw=np.sum(a['weights']*(a['bones']==1),axis=1)/65535;sel=geom&h&(sw>0)
   cases.append({'center_x':cx,'geometry_moving':int(geom.sum()),'old_held_with_soft_weight':int(sel.sum()),'mean_pad_weight':float(sw[sel].mean()) if sel.any() else None,'selected_ids':np.flatnonzero(sel).tolist()})
  out[name]={'moving_points':n,'scope':'old snapshot geometry and encoded total hold only, reduction actual depends on pre-lean base and part coefficients','pads':cases}
 print(json.dumps(out,indent=2))
