import bpy
import sys, json, math
from collections import defaultdict, deque
from pathlib import Path
from mathutils import Vector

if '--' not in sys.argv or len(sys.argv[sys.argv.index('--')+1:]) != 1:
    raise SystemExit('usage: blender -b --factory-startup --python-exit-code 1 --python fixture.py -- OUTPUT.json')
out = Path(sys.argv[-1])
P, R, E, I = [], [], [], {}
def node(name, p, radius, parent=None):
    assert name not in I and all(r > 0 for r in radius)
    idx = len(P); I[name] = idx; P.append(tuple(p)); R.append(tuple(radius))
    if parent is not None: E.append((I[parent], idx))

# Blender coordinates: +Z up, +Y forward, +X fixture-left. All dimensions metres.
# Intentionally stylized full-body opaque shop mannequin, not a scan.
node('pelvis', (0,0,.91), (.142,.092))
node('waist', (0,0,1.05), (.122,.080), 'pelvis')
node('rib', (0,0,1.20), (.169,.101), 'waist')
node('chest', (0,0,1.34), (.185,.103), 'rib')
node('shoulder_hub', (0,0,1.43), (.125,.086), 'chest')
node('neck_base', (0,0,1.49), (.060,.059), 'shoulder_hub')
node('neck_top', (0,0,1.55), (.055,.054), 'neck_base')
node('head_lower', (0,.006,1.60), (.080,.075), 'neck_top')
node('head_center', (0,.008,1.67), (.090,.079), 'head_lower')
node('head_cap', (0,.008,1.73), (.064,.062), 'head_center')
for side,s in [('L',1),('R',-1)]:
    def limb(n,x,y,z,rad,parent):
        node(side+'_'+n,(s*x,y,z),rad,parent if parent in ('pelvis','shoulder_hub') else side+'_'+parent)
    limb('shoulder',.205,0,1.407,(.068,.066),'shoulder_hub')
    limb('upperarm_mid',.285,0,1.33,(.064,.059),'shoulder')
    limb('elbow',.376,.008,1.235,(.048,.047),'upperarm_mid')
    limb('forearm_mid',.446,.014,1.164,(.050,.046),'elbow')
    limb('wrist',.535,.020,1.073,(.029,.030),'forearm_mid')
    limb('hand_mid',.582,.023,1.025,(.039,.025),'wrist')
    limb('hand_tip',.623,.024,.985,(.029,.018),'hand_mid')
    limb('hip',.132,0,.875,(.084,.084),'pelvis')
    limb('thigh_mid',.135,-.004,.700,(.080,.078),'hip')
    limb('knee',.140,.014,.485,(.053,.052),'thigh_mid')
    limb('calf_mid',.143,-.015,.320,(.066,.063),'knee')
    limb('ankle',.145,0,.130,(.039,.039),'calf_mid')
    limb('ball',.145,.100,.071,(.044,.032),'ankle')
    limb('toe',.145,.170,.065,(.038,.028),'ball')

base = bpy.data.meshes.new('OriginalOpaqueMannequinGraph')
base.from_pydata(P,E,[]); base.update()
obj = bpy.data.objects.new('OriginalOpaqueMannequin',base)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
skin = obj.modifiers.new('FixtureSkin','SKIN')
bpy.context.view_layer.update()
if len(base.skin_vertices) != 1 or len(base.skin_vertices[0].data) != len(P):
    raise RuntimeError('Skin vertex layer not initialized; stop, inspect installed Blender version')
for i,radius in enumerate(R):
    data = base.skin_vertices[0].data[i]
    data.radius = radius; data.use_root = (i == I['pelvis'])
base.update(); obj.update_tag(); bpy.context.view_layer.update()
sub = obj.modifiers.new('FixtureSubdiv','SUBSURF')
sub.subdivision_type='CATMULL_CLARK'

def mesh_at(level):
    sub.levels=level; bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg)
    m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        verts=[tuple(float(c) for c in v.co) for v in m.vertices]
        faces=[tuple(int(k) for k in tri.vertices) for tri in m.loop_triangles]
        return verts,faces
    finally: ev.to_mesh_clear()

selected=None
counts=[]
for level in (1,2,3):
    v,f=mesh_at(level); counts.append((level,len(v),len(f)))
    if 4000 <= len(f) <= 8000:
        selected=(level,v,f); break
if selected is None:
    raise RuntimeError(f'No subdivision meets 4–8k triangle target: {counts}; adjust graph or target explicitly, do not pad/decimate silently')
level,v,f=selected
# Remove only evaluated vertices referenced by no triangle (Skin branch helper
# vertices can remain loose). This exact index remap does not weld, move, fill,
# smooth, or remove any geometric triangle, and is explicitly reported.
used_ids=sorted({k for face in f for k in face})
removed_unused=len(v)-len(used_ids)
remap={old:i for i,old in enumerate(used_ids)}
v=[v[i] for i in used_ids]
f=[tuple(remap[k] for k in face) for face in f]
print("FIXTURE_UNUSED_REMOVED",removed_unused,"raw_counts",counts)
# Validate original evaluated topology; make orientation consistent or refuse.
assert v and f and all(len(p)==3 and all(math.isfinite(c) for c in p) for p in v)
assert len(set(v)) == len(v), 'coincident indexed vertices: do not silently weld'
edge=defaultdict(list)
link=defaultdict(lambda:defaultdict(set))
used=set(); seen_faces=set()
for i,(a,b,c) in enumerate(f):
    assert len({a,b,c})==3 and 0<=min(a,b,c)<=max(a,b,c)<len(v)
    key=tuple(sorted((a,b,c)))
    assert key not in seen_faces, 'duplicate face'; seen_faces.add(key)
    used.update((a,b,c))
    pa,pb,pc=map(Vector,(v[a],v[b],v[c]))
    assert (pb-pa).cross(pc-pa).length_squared>1e-16, 'degenerate face'
    for x,y in ((a,b),(b,c),(c,a)):
        edge[(min(x,y),max(x,y))].append((i,1 if x<y else -1))
    for x,y,z in ((a,b,c),(b,c,a),(c,a,b)):
        assert z not in link[x][y], 'duplicate vertex link edge'
        link[x][y].add(z); link[x][z].add(y)
assert len(used)==len(v), 'unused vertices'
assert all(len(inc)==2 for inc in edge.values()), 'boundary or non-manifold edge'
for x,adj in link.items():
    assert len(adj)>=3 and all(len(ns)==2 for ns in adj.values()), 'non-manifold vertex link'
    seen=set(); todo=[next(iter(adj))]
    while todo:
        y=todo.pop()
        if y in seen: continue
        seen.add(y); todo.extend(adj[y]-seen)
    assert len(seen)==len(adj), 'disconnected vertex link'
# Propagate compatible face windings across shared edges.
adj=defaultdict(list)
for inc in edge.values():
    (i,s),(j,t)=inc
    adj[i].append((j,s==t)); adj[j].append((i,s==t))
flip={0:False}; q=deque([0])
while q:
    i=q.popleft()
    for j,opposite in adj[i]:
        want=flip[i] ^ opposite
        if j in flip:
            assert flip[j]==want,'non-orientable mesh'
        else:
            flip[j]=want; q.append(j)
assert len(flip)==len(f),'multiple components'
f=[(a,c,b) if flip[i] else (a,b,c) for i,(a,b,c) in enumerate(f)]
# Use Python float64 coordinate arithmetic rather than mathutils float32 for volume.
def det(a,b,c):
    return a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0])
vol=math.fsum(det(v[a],v[b],v[c]) for a,b,c in f)/6
assert math.isfinite(vol) and abs(vol)>.002,'near zero or invalid volume'
if vol<0: f=[(a,c,b) for a,b,c in f]; vol=-vol
chi=len(v)-len(edge)+len(f)
assert chi==2, f'unexpected Euler characteristic {chi}'
mins=[min(p[i] for p in v) for i in range(3)]
maxs=[max(p[i] for p in v) for i in range(3)]
span=[b-a for a,b in zip(mins,maxs)]
assert .85<span[0]<1.5 and .11<span[1]<.55 and 1.50<span[2]<1.90, f'unexpected mannequin extents {span}'
bones=[]
def to_godot(p): return [p[0],p[2],-p[1]]
def bone(name,head,tail,parent):
    assert parent is None or any(b['name']==parent for b in bones)
    a,b=P[I[head]],P[I[tail]]
    assert sum((x-y)**2 for x,y in zip(a,b))>1e-8
    bones.append(dict(name=name,parent=parent,head=to_godot(a),tail=to_godot(b)))
bone('pelvis','pelvis','waist',None)
bone('spine_lower','waist','rib','pelvis')
bone('spine_upper','rib','shoulder_hub','spine_lower')
bone('neck','shoulder_hub','neck_top','spine_upper')
bone('head','neck_top','head_cap','neck')
for s in ('L','R'):
    def limb_bone(n,h,t,parent):
        bone(s+'_'+n,s+'_'+h,s+'_'+t,s+'_'+parent if parent not in ('pelvis','spine_upper') else parent)
    bone(s+'_clavicle','shoulder_hub',s+'_shoulder','spine_upper')
    limb_bone('upperarm','shoulder','elbow','clavicle')
    limb_bone('forearm','elbow','wrist','upperarm')
    limb_bone('hand','wrist','hand_tip','forearm')
    limb_bone('thigh','hip','knee','pelvis')
    limb_bone('calf','knee','ankle','thigh')
    limb_bone('foot','ankle','ball','calf')
    limb_bone('toe','ball','toe','foot')
assert len(bones)==21
# (x,z,-y) has determinant +1; reverse CCW triangles for Godot clockwise winding.
gv=[to_godot(p) for p in v]; gf=[[a,c,b] for a,b,c in f]
gvol=math.fsum(det(gv[a],gv[b],gv[c]) for a,b,c in gf)/6
assert abs(gvol+vol)<1e-10
result=dict(schema='original_opaque_neutral_mannequin_v1',blender_version=bpy.app.version_string,subdivision_level=level,vertices=gv,triangles_clockwise=gf,bones=bones,checks=dict(vertices=len(v),edges=len(edge),triangles=len(f),euler=chi,components=1,closed_orientable_vertex_manifold=True,negative_clockwise_volume_m3=gvol,blender_bounds_min=mins,blender_bounds_max=maxs,removed_unused_evaluated_vertices=removed_unused,structural_checks_only=True,self_intersection_certified=False,pose_certified=False))
out.write_text(json.dumps(result,allow_nan=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf8')
print('FIXTURE_STRUCTURAL_OK',len(v),len(f),'Euler',chi,'clockwise volume',gvol,'level',level)
