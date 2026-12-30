import os;M=''+os.getcwd()+'/m/';O=''+os.getcwd()+'/shots/';os.makedirs(O,exist_ok=True);L=[]
for k,f in(('a','fluted_panel.dense'),('b','fluted_panel.dot128'),('c','fluted_panel.godot256')):
 for w in(0,1):L.append(f'{M}{f}.bin {O}p_{k}{w}.png panel {w}')
L.append(f'flat {O}p_d0.png panel 0')
for s,v in(('column_straight_flutes','column'),('flutes_with_round_ends','front'),('bricks','front'),('carved_rosette','front'),('roof_staggered_tiles','front')):
 for k in('dense','dot2048','godot2304' if 'column' in s else 'godot2048'):L.append(f'{M}{s}.{k}.bin {O}{s}.{k[:3]}.png {v} 0')
open('godot/jobs.txt','w').write('\n'.join(L))
