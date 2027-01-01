"""Supplemental cut-cell conditioning and tangency audit; no solver changes."""
import json,time
from targeted_cut_witness import clipped_lumps, R, CENTERS, RHO, KS, AREA
floor=1e-9
results=[]
start=time.perf_counter()
for h in (.0252,.0126,.0084,.0063):
 for shift in ((0.,0.,0.),(.37*h,.21*h,0.)):
  for cen in CENTERS:
   A,V,inf=clipped_lumps(cen,h,shift,16)
   assert inf['refused'] is None
   m={k:RHO*V[k+(0,)] for k in A}
   tiny=[k for k,v in m.items() if v<floor]
   results.append({'h':h,'shift':shift,'center':cen,'area_nodes':len(A),'tiny_nodes':len(tiny),
    'tiny_area_fraction':sum(A[k] for k in tiny)/AREA,'tiny_mass_kg':sum(m[k] for k in tiny),
    'would_be_floor_mass_kg':sum(max(m[k],floor)-m[k] for k in tiny),
    'max_mass_floor_factor':max([floor/m[k] for k in tiny],default=1.)})
# Force exact x=R cell boundary with zero-area tangent cell, uncertainty guard.
h=.0252;sx=R-2*h
_,_,tangent=clipped_lumps((0.,0.),h,(sx,0.,0.),16)
assert tangent['refused'] is not None
# Positive narrow cell just inside exact tangent; even at 1e-7 m width
# either certify all strict mask or safely refuse numerical uncertainty.
_,_,thin=clipped_lumps((0.,0.),h,(sx-1e-7,0.,0.),16)
print(json.dumps({'scope':'cut-cell diagnostic only; tiny masses and boundary tangent, not engine',
 'existing_mass_floor_kg':floor,'cases':results,'exact_tangent':tangent,'thin_cell_1e-7m':thin,
 'seconds':time.perf_counter()-start},indent=2,allow_nan=False))
