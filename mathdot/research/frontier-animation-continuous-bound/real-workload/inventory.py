from pathlib import Path
import json,struct,collections,math,sys
root=Path(sys.argv[1])
ct=collections.Counter(); keys=collections.Counter(); shapes=collections.Counter(); files=0
for p in root.rglob('*.glb'):
 if any(b in str(p).lower() for b in ('adult','nsfw','intimate','nude','sex_scene')): continue
 try:
  with p.open('rb') as f:
   h=f.read(12)
   if len(h)!=12 or h[:4]!=b'glTF': continue
   size,typ=struct.unpack('<II',f.read(8))
   if typ!=0x4e4f534a or size>64*1024*1024: continue
   obj=json.loads(f.read(size))
  files+=1
  anims=obj.get('animations',[]); acc=obj.get('accessors',[])
  if anims: ct['models_with_animations']+=1
  for a in anims:
   ct['animations']+=1
   samp=a.get('samplers',[]); chans=a.get('channels',[])
   ends=[]
   for s in samp:
    inp=acc[s['input']]
    if inp.get('min') and inp.get('max'): ends.append((float(inp['min'][0]),float(inp['max'][0])))
   if not ends: ct['missing_animation_span']+=1; continue
   t0=min(t[0] for t in ends); t1=max(t[1] for t in ends)
   for c in chans:
    path=c.get('target',{}).get('path','unknown'); s=samp[c['sampler']]; inp=acc[s['input']]; interp=s.get('interpolation','LINEAR')
    ct['channels']+=1; shapes[(path,interp)]+=1; keys[(path,interp)]+=int(inp.get('count',0))
    if path=='rotation' and interp=='LINEAR':
     ct['linear_rotation_tracks']+=1; n=inp.get('count',0)
     ct['linear_rotation_single_key']+=int(n==1); ct['linear_rotation_3plus']+=int(n>=3)
     if inp.get('min') and inp.get('max'):
      ct['rotation_tracks_with_span']+=1
      if abs(float(inp['min'][0])-t0)>1e-6 or abs(float(inp['max'][0])-t1)>1e-6: ct['rotation_tracks_not_full_animation_span']+=1
 except Exception as e: ct['parse_errors']+=1
print(json.dumps({'glbs_parsed':files,'counts':ct,'channel_counts':{':'.join(k):v for k,v in shapes.items()},'key_counts':{':'.join(k):v for k,v in keys.items()}},sort_keys=True))
