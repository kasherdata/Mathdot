#!/usr/bin/env python3
'''Declared dimensionless material parameter sensitivity, neutral elastomer only.
No calibration to native or film: three predetermined powers of two from G=700.
Compare ordinary near-incompressible models with fixed K/G=50 and fixed K=35kPa.
'''
import json,sys
from neutral_static_reference import Specimen
for n in [3,4]:
 for G in [700.,350.,175.]:
  for K in sorted({50*G,35000.}):
   case={'n':n,'G_Pa':G,'K_Pa':K,'radius_m':.1,'density_kg_m3':1000.,'anchor_dimensionless':.2,'slip_per_axis_R':.5,'scope':'declared neutral mechanical material sensitivity; not fit to any external film'}
   try:
    s=Specimen(n,.1,.2,K/G);case.update(s.solve('facing_down',G,1000.,.5,True,False,True))
   except Exception as e:case['failure']=str(e)
   print(json.dumps(case,allow_nan=False),flush=True)
