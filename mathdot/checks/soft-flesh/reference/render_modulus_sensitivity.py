#!/usr/bin/env python3
'''Recompute actual neutral static FEM meshes at two declared material values.
Render numerical reference geometry only, not native engine or a matched shader.
'''
import json,numpy as np
from PIL import Image,ImageDraw
from neutral_static_reference import Specimen
from reference_geometry_sheets import render,W,H
out=Image.new('RGB',(2*W,H+28),'#222222');d=ImageDraw.Draw(out);d.text((8,5),'INDEPENDENT FEM - fixed bulk 35 kPa; same support and load; not native engine',fill='white');metrics=[]
for j,G in enumerate([700.,175.]):
 s=Specimen(4,.1,.2,35000/G);r=s.solve('facing_down',G,1000.,.5,True,False,True);r['G_Pa']=G;metrics.append(r);arr={'local':np.array([s.last_solution]),'surface':s.surface,'time':np.array([2.8])};np.savez_compressed(f'modulus-sensitivity/n4-G{int(G)}-K35000-static.npz',local=arr['local'],surface=s.surface,time=arr['time'],rest=s.p,tets=s.t)
 im=render(arr,0,f'G={G:g}Pa; hang ratio {r["hanging_ratio"]:.3f}',.1,False);out.paste(im,(j*W,28))
out.save('modulus-sensitivity/reference-modulus-geometry.png');print(json.dumps(metrics,allow_nan=False))
