# Frozen candidate only: no pose or topology changes. Diagnostic output; exact QA required.
# Reproduce with Blender 4.3.2; eight slots, unchanged pinned fixtures.
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=3 or args[2] not in ('4','8'):
    raise SystemExit('usage: blender -b --factory-startup --python-exit-code 1 --python bind.py -- INPUT.json OUTPUT.json 4|8')
source,out=map(Path,args[:2]); max_slots=int(args[2]); assert max_slots==8, 'frozen candidate measured only with 8 slots'; data=json.loads(source.read_text())
assert data['schema'] in ('original_opaque_neutral_mannequin_v1','original_opaque_mannequin_variation_v1')
# World axis conversion, determinant +1. Blender uses CCW triangles.
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1))); Ci=C.inverted()
def gv(p): return [float(p[0]),float(p[2]),float(-p[1])]
def bv(p): return Vector((p[0],-p[2],p[1]))
def gm(m): return [[float(x) for x in row] for row in C@m@Ci]
V=[bv(p) for p in data['vertices']]
F=[(a,c,b) for a,b,c in data['triangles_clockwise']]
B=data['bones']; names=[b['name'] for b in B]; byname={n:i for i,n in enumerate(names)}
assert len(names)==len(byname)==21 and len(V)>0 and 4000<=len(F)<=8000
assert len(set(tuple(p) for p in V))==len(V)
assert all(all(math.isfinite(x) for x in p) for p in V)
for p in F: assert len(set(p))==3 and min(p)>=0 and max(p)<len(V)

mesh=bpy.data.meshes.new('OpaqueNeutralMannequin'); mesh.from_pydata(V,[],F); mesh.update()
obj=bpy.data.objects.new('OpaqueNeutralMannequin',mesh); bpy.context.collection.objects.link(obj)
mat=bpy.data.materials.new('OpaqueGraphiteBodysuit'); mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.10,.16,.21,1); bs.inputs['Roughness'].default_value=.72; bs.inputs['Alpha'].default_value=1
obj.data.materials.append(mat)
for poly in mesh.polygons: poly.use_smooth=True
armdata=bpy.data.armatures.new('Original21BoneFixture'); arm=bpy.data.objects.new('Original21BoneFixture',armdata); bpy.context.collection.objects.link(arm)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
for b in B:
    eb=armdata.edit_bones.new(b['name']); eb.head=bv(b['head']); eb.tail=bv(b['tail']); eb.use_deform=True
    assert (eb.tail-eb.head).length>.001
    if b['parent'] is not None: eb.parent=armdata.edit_bones[b['parent']]; eb.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
# Ordinary Blender heat solver; if it cannot bind, stop rather than replace with nearest bone.
obj.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
status=bpy.ops.object.parent_set(type='ARMATURE_AUTO')
assert 'FINISHED' in status, f'Automatic heat binding failed: {status}'
mods=[m for m in obj.modifiers if m.type=='ARMATURE' and m.object==arm]
assert len(mods)==1,'Expected one armature modifier'
mod=mods[0]; mod.use_vertex_groups=True; mod.use_bone_envelopes=False; mod.use_deform_preserve_volume=True
bpy.context.view_layer.update()
assert all(abs(float(m[i][j])-(1 if i==j else 0))<1e-7 for m in (obj.matrix_world,arm.matrix_world) for i in range(4) for j in range(4)), 'Unexpected object transform'
assert set(g.name for g in obj.vertex_groups)==set(names), 'Unexpected automatic group map'
index_to_slot={g.index:byname[g.name] for g in obj.vertex_groups}
raw=[]; dropped=[]; raw_sums=[]; prebind=[]
for vert in obj.data.vertices:
    w=[(index_to_slot[g.group],float(g.weight)) for g in vert.groups]
    assert all(math.isfinite(a) and a>=0 for _,a in w)
    w=[(i,a) for i,a in w if a>0]; total=math.fsum(a for _,a in w)
    assert total>1e-8, f'unweighted automatic heat vertex {vert.index}'
    w=sorted(w,key=lambda z:(-z[1],z[0])); keep=w[:max_slots]
    lost=math.fsum(a for _,a in w[max_slots:])/total
    dropped.append(lost); raw_sums.append(total); prebind.append(len(w))
    ksum=math.fsum(a for _,a in keep); raw.append([(i,a/ksum) for i,a in keep])
assert max(dropped)<=.02, f'automatic binding top{max_slots} lost mass {max(dropped):.8f} > .02; refuse'
# Frozen ordinary normalized weight diffusion, five synchronous sweeps.
neighbors=[set() for _ in V]
for a,b,c in F:
    neighbors[a].update((b,c)); neighbors[b].update((a,c)); neighbors[c].update((a,b))
dense=[[0.]*len(names) for _ in V]
for i,row in enumerate(raw):
    for j,w in row: dense[i][j]=w
for sweep in range(5):
    dense=[[.5*dense[i][j]+.5*sum(dense[k][j] for k in neighbors[i])/len(neighbors[i]) for j in range(len(names))] for i in range(len(V))]
raw=[]; diffusion_drop=[]
for vec in dense:
    top=sorted(enumerate(vec),key=lambda t:(-t[1],t[0]))[:max_slots]
    z=sum(w for j,w in top); diffusion_drop.append(1-z)
    raw.append([(j,w/z) for j,w in top if w>0])
print("DIFFUSE_LOST_MAX",max(diffusion_drop),flush=True)
assert max(dropped)<=.02 and max(diffusion_drop)<=.02
all_indices=list(range(len(V)))
for g in obj.vertex_groups: g.remove(all_indices)
for k,weights in enumerate(raw):
    for i,a in weights: obj.vertex_groups[names[i]].add([k],a,'REPLACE')
# Re-read actual Blender float32 weights, normalize exactly for export and replay.
W=[]; J=[]; applied_sums=[]
for vert in obj.data.vertices:
    w=[(index_to_slot[g.group],float(g.weight)) for g in vert.groups if g.weight>0]
    w=sorted(w,key=lambda z:(-z[1],z[0])); total=math.fsum(a for _,a in w)
    assert 0<len(w)<=max_slots and total>0 and abs(total-1)<2e-6
    applied_sums.append(total)
    J.append([i for i,_ in w]+[0]*(max_slots-len(w)))
    W.append([a/total for _,a in w]+[0.0]*(max_slots-len(w)))
# Ordinary Blender default corrective smooth after preserve-volume armature.
# Freeze default values before looking at any pose outcome; no per-pose retuning.
smooth=obj.modifiers.new("OrdinaryCorrectiveSmooth","CORRECTIVE_SMOOTH")
print("CORRECTIVE_SMOOTH_DEFAULT",smooth.factor,smooth.iterations,smooth.scale,smooth.rest_source,smooth.smooth_type,smooth.use_pin_boundary,smooth.use_only_smooth,flush=True)
bpy.context.view_layer.update()
rest=[armdata.bones[n].matrix_local.copy() for n in names]; invrest=[m.inverted() for m in rest]
rest_local=[(rest[byname[b['parent']]].inverted()@rest[i]) if b['parent'] is not None else rest[i] for i,b in enumerate(B)]
for i,b in enumerate(B):
    assert (rest[i].translation-bv(b['head'])).length<1e-6
    assert max(abs(float((rest[i]@invrest[i])[r][c])-(1 if r==c else 0)) for r in range(4) for c in range(4))<1e-5
# Fixed, reproducible poses; axes are Blender-rest world coordinates,
# converted to the named bone's local basis. Entries compose in listed order.
X,Y,Z='X','Y','Z'
pose_defs=[
    ('rest_A',False,[]),
    ('walk_L',False,[('L_thigh',X,26),('R_thigh',X,-23),('L_calf',X,-14),('R_calf',X,-32),('L_foot',X,-7),('R_foot',X,17),('L_upperarm',X,-21),('R_upperarm',X,21),('L_forearm','F',15),('R_forearm','F',15)]),
    ('walk_R',False,[('R_thigh',X,26),('L_thigh',X,-23),('R_calf',X,-14),('L_calf',X,-32),('R_foot',X,-7),('L_foot',X,17),('R_upperarm',X,-21),('L_upperarm',X,21),('R_forearm','F',15),('L_forearm','F',15)]),
    ('arms_overhead',False,[('L_clavicle',Y,-10),('R_clavicle',Y,10),('L_upperarm',Y,-105),('R_upperarm',Y,105),('L_forearm','F',8),('R_forearm','F',8)]),
    ('arms_forward',False,[('L_upperarm',Z,55),('R_upperarm',Z,-55),('L_upperarm',X,45),('R_upperarm',X,45),('L_forearm','F',15),('R_forearm','F',15)]),
    ('elbow_flex',False,[('L_upperarm',X,16),('R_upperarm',X,16),('L_forearm','F',80),('R_forearm','F',80)]),
    ('lunge_L',False,[('L_thigh',X,52),('R_thigh',X,-25),('L_calf',X,-57),('R_calf',X,-31),('L_foot',X,5),('R_foot',X,24),('spine_lower',X,-12),('R_upperarm',X,35),('L_upperarm',X,-16)]),
    ('seated',False,[('L_thigh',X,78),('R_thigh',X,78),('L_calf',X,-86),('R_calf',X,-86),('L_foot',X,8),('R_foot',X,8),('L_upperarm',X,18),('R_upperarm',X,18),('L_forearm','F',65),('R_forearm','F',65)]),
    ('crossbody_twist',True,[('spine_upper',Z,28),('neck',Z,-10),('L_upperarm',Y,-35),('L_upperarm',Z,65),('L_upperarm',X,24),('L_forearm','F',62),('R_upperarm',X,-18),('R_forearm','F',28)]),
    ('deep_crouch',True,[('L_thigh',X,95),('R_thigh',X,95),('L_calf',X,-125),('R_calf',X,-125),('L_foot',X,30),('R_foot',X,30),('spine_lower',X,-28),('spine_upper',X,10),('neck',X,12),('L_upperarm',Z,30),('R_upperarm',Z,-30),('L_upperarm',X,45),('R_upperarm',X,45),('L_forearm','F',25),('R_forearm','F',25)])
]
assert len(pose_defs)==10 and sum(int(held) for _,held,_ in pose_defs)==2
axes={X:Vector((1,0,0)),Y:Vector((0,1,0)),Z:Vector((0,0,1))}
def set_pose(rotations):
    for p in arm.pose.bones:
        p.rotation_mode='QUATERNION'; p.location=(0,0,0); p.scale=(1,1,1); p.rotation_quaternion=(1,0,0,0)
    for name,axis,deg in rotations:
        i=byname[name]; p=arm.pose.bones[name]
        if axis=='F':
            d=bv(B[i]['tail'])-bv(B[i]['head']); a=d.normalized().cross(axes[Y])
            assert a.length>.1; a.normalize()
        else: a=axes[axis]
        local=(rest[i].to_3x3().inverted()@a).normalized()
        p.rotation_quaternion=Quaternion(local,math.radians(deg))@p.rotation_quaternion
        p.rotation_quaternion.normalize()
    arm.update_tag(); bpy.context.view_layer.update()

def det(a,b,c):
    return a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0])
def pose_screen(pos):
    # Early screen only. Blender BVH overlap isn't an exact predicate;
    # exclude shared-index pairs here and let Stage2 QA check adjacency separately.
    areas=[(pos[b]-pos[a]).cross(pos[c]-pos[a]).length_squared for a,b,c in F]
    vol=math.fsum(det(pos[a],pos[b],pos[c]) for a,b,c in F)/6
    bvh=BVHTree.FromPolygons(pos,F,all_triangles=True,epsilon=0.0)
    pairs=set()
    for i,j in bvh.overlap(bvh):
        if i!=j and not (set(F[i]) & set(F[j])): pairs.add((min(i,j),max(i,j)))
    return dict(positive_volume_m3=vol,min_double_area_squared=min(areas),nonadjacent_bvh_overlap_count=len(pairs),sample_candidate_pairs=[list(p) for p in sorted(pairs)[:16]],screen_pass=(vol>.002 and min(areas)>1e-16 and not pairs),exact_stage2_required=True)

results=[]; failures=[]
for label,held,rotations in pose_defs:
    set_pose(rotations)
    pose=[arm.pose.bones[n].matrix.copy() for n in names]
    local=[(pose[byname[b['parent']]].inverted()@pose[i]) if b['parent'] is not None else pose[i] for i,b in enumerate(B)]
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); em=ev.to_mesh()
    try:
        assert len(em.vertices)==len(V) and len(em.polygons)==len(F)
        assert all(tuple(p.vertices)==f for p,f in zip(em.polygons,F)), 'evaluated topology changed'
        actual=[v.co.copy() for v in em.vertices]
    finally: ev.to_mesh_clear()
    assert all(all(math.isfinite(x) for x in p) for p in actual)
    skin=[p@ir for p,ir in zip(pose,invrest)]
    max_err=0.; sq=[]
    for idx,v in enumerate(V):
        contributions=[(skin[j]@v,w) for j,w in zip(J[idx],W[idx]) if w>0]
        guess=Vector(tuple(math.fsum(float(p[k])*w for p,w in contributions) for k in range(3)))
        err=(guess-actual[idx]).length; max_err=max(max_err,err); sq.append(err*err)
    rms=math.sqrt(math.fsum(sq)/len(sq))
    scr=pose_screen(actual)
    import hashlib,struct
    coord_bytes=b''.join(struct.pack('<fff',*gv(p)) for p in actual)
    weight_bytes=b''.join(struct.pack('<8i8f',*j,*w) for j,w in zip(J,W))
    pose_bytes=b''.join(struct.pack('<16f',*(v for r in gm(m) for v in r)) for m in pose)
    print("HASH","diffused",data["name"],label,scr['nonadjacent_bvh_overlap_count'],hashlib.sha256(coord_bytes).hexdigest(),hashlib.sha256(weight_bytes).hexdigest(),hashlib.sha256(pose_bytes).hexdigest(),flush=True)
    rest_err=max((a-b).length for a,b in zip(V,actual)) if label=='rest_A' else None
    replay_ok=(rest_err is None or rest_err<=1e-5) # only rest parity; posed LBS is a different method
    if not replay_ok or not scr['screen_pass']: failures.append(label)
    results.append(dict(name=label,withheld=held,rotations=[list(x) for x in rotations],pose_model_matrices=[gm(m) for m in pose],pose_parent_local_matrices=[gm(m) for m in local],positions=[gv(p) for p in actual],difference_from_linear_blend_max_m=max_err,difference_from_linear_blend_rms_m=rms,rest_drift_m=rest_err,rest_parity_control_pass=replay_ok,self_screen=scr))
    print(label,'withheld',held,'difference from LBS max',max_err,'BVH candidates',scr['nonadjacent_bvh_overlap_count'],'min double-area squared',scr['min_double_area_squared'],'volume',scr['positive_volume_m3'],flush=True)
import hashlib
result=dict(schema='original_neutral_mannequin_heat_diffused_preserve_volume_smooth_candidate_v1',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),blender_version=bpy.app.version_string,binding_method='Blender ARMATURE_AUTO heat; top-k normalization; five synchronous equal-neighbor Jacobi weight diffusion sweeps at lambda .5; top-k normalize again; Blender preserve-volume plus default corrective smooth. LBS comparison is method difference, not replay error.',slots=max_slots,bone_names=names,bone_parents=[(-1 if b['parent'] is None else byname[b['parent']]) for b in B],vertices=[gv(p) for p in V],triangles_clockwise=data['triangles_clockwise'],bind_model_matrices=[gm(m) for m in rest],inverse_bind_model_matrices=[gm(m) for m in invrest],bind_parent_local_matrices=[gm(m) for m in rest_local],joint_indices=J,joint_weights=W,raw_heat_positive_influences=prebind,raw_heat_weight_sum=raw_sums,dropped_mass=dropped,applied_float32_weight_sums=applied_sums,diffusion=dict(sweeps=5,lambda_=0.5,discarded_mass=diffusion_drop,max_discarded_mass=max(diffusion_drop)),weight_summary=dict(max_raw_influences=max(prebind),max_kept_influences=max(sum(w>0 for w in row) for row in W),max_dropped_mass=max(dropped),mean_dropped_mass=math.fsum(dropped)/len(dropped),max_applied_sum_drift=max(abs(s-1) for s in applied_sums)),poses=results,early_screen_failed_poses=failures,rest_parity_control_pass=all(p['rest_parity_control_pass'] for p in results),all_early_screens_pass=not failures,exact_stage2_pose_self_intersection_certified=False,garment_fit_certified=False)
out.write_text(json.dumps(result,allow_nan=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf8')
print('HEAT_BIND',result['weight_summary'],'early failures',failures,flush=True)
if failures: raise RuntimeError('Pose acceptance refused: '+','.join(failures)+'; output is diagnostic only; do not tune withheld fixtures')
print('HEAT_BIND_PRECHECK_OK; exact Stage2A pose geometry QA still required',flush=True)
