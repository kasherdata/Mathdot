"""Original opaque mannequin variants. Positive height-dependent scaling, not an anatomical scan.
The C++ geometric audit is separate; the morph itself does not certify triangle clearance.
"""
import json,math,sys
from pathlib import Path
root=Path(__file__).parent
src=json.loads((root/'neutral_mannequin.json').read_text())
vs=src['vertices'];fs=src['triangles_clockwise']
lo=min(v[1] for v in vs); hi=max(v[1] for v in vs); span=hi-lo
# x/z scale controls at ground, knee, hip, waist, chest, shoulder, neck, head.
# Named body shapes are intentionally approximate authored variations, not biometric labels.
specs={
 "A_base":(span,[(0,1,1),(1,1,1)]),
 "B_tall_lean":(1.88,[(0,1,1),(.25,.95,.95),(.51,.90,.90),(.61,.86,.86),(.74,.88,.88),(.82,.93,.93),(.90,.98,.98),(1,1,1)]),
 "C_short_broad":(1.58,[(0,1.04,1.04),(.25,1.07,1.07),(.51,1.10,1.10),(.61,1.18,1.18),(.74,1.15,1.15),(.82,1.10,1.10),(.90,1.02,1.02),(1,1.01,1.01)]),
 "D_upper_broad":(1.77,[(0,1,1),(.25,1,1),(.51,1,1),(.61,.98,.98),(.74,1.20,1.14),(.82,1.17,1.12),(.90,1.03,1.03),(1,1,1)]),
 "E_fuller_mid":(1.69,[(0,1,1),(.25,1.04,1.04),(.51,1.22,1.22),(.61,1.22,1.22),(.74,1.05,1.08),(.82,.95,1),(.90,1,1),(1,1,1)])}
def scales(t,profile):
    if t<=profile[0][0]: return profile[0][1:]
    if t>=profile[-1][0]: return profile[-1][1:]
    for (a,x,z),(b,u,v) in zip(profile,profile[1:]):
        if a<=t<=b:
            r=(t-a)/(b-a);r=r*r*(3-2*r)
            return (x+(u-x)*r,z+(v-z)*r)
    raise AssertionError(t)
for name,(height,profile) in specs.items():
    def deform(p):
        x,y,z=p;t=(y-lo)/span; sx,sz=scales(t,profile)
        return [x*sx,t*height,z*sz]  # align base plantar plane to y=0
    v=[deform(p) for p in vs]
    bones=[dict(b,head=deform(b['head']),tail=deform(b['tail'])) for b in src['bones']]
    d=dict(schema='original_opaque_mannequin_variation_v1',name=name,vertices=v,triangles_clockwise=fs,bones=bones,morph_profile=profile,requested_height=height,skin_weights=None,shape_certified=False,pose_certified=False)
    (root/(name+'.json')).write_text(json.dumps(d,allow_nan=False,sort_keys=True,separators=(',',':'))+'\n')
    with (root/(name+'.txt')).open('w') as f:
        print(len(v),len(fs),file=f)
        for row in v: print(*row,file=f)
        for row in fs: print(*row,file=f)
    dims=[max(p[k] for p in v)-min(p[k] for p in v) for k in range(3)]
    print(name,dims)
