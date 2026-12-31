
extends SceneTree

# Trusted, isolated imported-GLB export. Never run project/game nodes in tree.
const OUT := "res://qa_export"
const NODE_TYPES := ["Node3D", "MeshInstance3D", "Skeleton3D", "AnimationPlayer"]
const RESOURCE_TYPES := ["ArrayMesh", "Skin", "Animation", "AnimationLibrary", "StandardMaterial3D", "Image", "ImageTexture", "CompressedTexture2D", "Texture2D"]
var phase := "request"
var detached: Node
var seen_resources: Dictionary = {}
var seen_dependencies: Dictionary = {}
var checks := 0

func _initialize() -> void:
	call_deferred("_run")

func _refuse() -> Dictionary:
	return {"status":"REFUSED", "phase":phase}

func _number(x: Variant, limit: float) -> bool:
	return (typeof(x)==TYPE_INT or typeof(x)==TYPE_FLOAT) and is_finite(float(x)) and absf(float(x))<=limit

func _integer(x: Variant, lo: int, hi: int) -> bool:
	return hi>=lo and _number(x,maxf(absf(float(lo)),absf(float(hi)))) and float(x)==floor(float(x)) and int(x)>=lo and int(x)<=hi

func _local(p: Variant) -> bool:
	return typeof(p)==TYPE_STRING and p.begins_with("res://") and not ".." in p

func _proper(b: Basis) -> bool:
	const EPS := 1e-5
	return b.is_finite() and absf(b.x.length_squared()-1.0)<=EPS and absf(b.y.length_squared()-1.0)<=EPS and absf(b.z.length_squared()-1.0)<=EPS and absf(b.x.dot(b.y))<=EPS and absf(b.x.dot(b.z))<=EPS and absf(b.y.dot(b.z))<=EPS and absf(b.determinant()-1.0)<=EPS

func _flat(t: Transform3D) -> Array:
	return [t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x,t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y,t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z]

func _finite_transform(t: Transform3D) -> bool:
	for x in _flat(t):
		if not _number(x,1e4):
			return false
	return true

func _near(a: Transform3D,b: Transform3D) -> bool:
	var x = _flat(a)
	var y = _flat(b)
	for i in 12:
		if not _number(x[i],1e4) or not _number(y[i],1e4) or absf(x[i]-y[i])>1e-5:
			return false
	return true

func _dependency_ok(path: String, top: bool) -> bool:
	if not _local(path):
		return false
	if seen_dependencies.has(path):
		return true
	if seen_dependencies.size()>=256:
		return false
	var typ = ResourceLoader.get_resource_type(path)
	if (top and typ!="PackedScene") or (not top and typ not in RESOURCE_TYPES):
		return false
	seen_dependencies[path]=true
	for dep in ResourceLoader.get_dependencies(path):
		var d = String(dep)
		if "::" in d:
			var parts = d.split("::")
			if parts.size()!=3 or parts[1]!="" or not _local(parts[2]):
				return false
			var uid = ResourceUID.text_to_id(parts[0])
			# Refuse ambiguous UID resolution rather than blindly trusting fallback paths.
			if not ResourceUID.has_id(uid) or ResourceUID.get_id_path(uid)!=parts[2]:
				return false
			d=parts[2]
		if not _dependency_ok(d,false):
			return false
	return true

func _safe_value(v: Variant, depth: int) -> bool:
	# Audit stored resources before creating nodes. Trusted import remains a prerequisite;
	# this is not a sandbox against executing malicious resource loaders at load time.
	checks+=1
	if checks>200000 or depth>16:
		return false
	if v==null:
		return true
	if typeof(v)==TYPE_OBJECT:
		if not v is Resource or v.get_script()!=null or v.get_class() not in RESOURCE_TYPES:
			return false
		var id=v.get_instance_id()
		if seen_resources.has(id):
			return true
		if seen_resources.size()>=512:
			return false
		seen_resources[id]=true
		for p in v.get_property_list():
			if int(p.usage)&PROPERTY_USAGE_STORAGE:
				if not _safe_value(v.get(p.name),depth+1):
					return false
		return true
	if typeof(v)==TYPE_ARRAY:
		if v.size()>20000:
			return false
		for x in v:
			if not _safe_value(x,depth+1):
				return false
	elif typeof(v)==TYPE_DICTIONARY:
		if v.size()>20000:
			return false
		for k in v:
			if not _safe_value(k,depth+1) or not _safe_value(v[k],depth+1):
				return false
	elif typeof(v) in [TYPE_CALLABLE,TYPE_SIGNAL,TYPE_RID]:
		return false
	return true

func _state_safe(state: SceneState) -> bool:
	if state==null or state.get_node_count()<1 or state.get_node_count()>512 or state.get_connection_count()!=0:
		return false
	for i in state.get_node_count():
		if String(state.get_node_type(i)) not in NODE_TYPES or state.get_node_instance(i)!=null or not state.get_node_instance_placeholder(i).is_empty():
			return false
		for j in state.get_node_property_count(i):
			var key=String(state.get_node_property_name(i,j))
			var value=state.get_node_property_value(i,j)
			if (key=="script" and value!=null) or not _safe_value(value,0):
				return false
	return true

func _nodes_safe(node: Node) -> bool:
	if node.get_script()!=null or node.get_class() not in NODE_TYPES:
		return false
	for child in node.get_children(true):
		if not _nodes_safe(child):
			return false
	return true

func _local_transform(n: Node3D) -> Dictionary:
	# Detached nodes cannot use get_global_transform safely. Compose local ancestors.
	var t=Transform3D.IDENTITY
	var cur: Node=n
	while cur!=null:
		if not cur is Node3D or cur.top_level or not _finite_transform(cur.transform):
			return {}
		t=cur.transform*t
		cur=cur.get_parent()
	return {"transform":t}

func _mesh_scope(mesh: ArrayMesh, binds: int) -> bool:
	if mesh.get_blend_shape_count()!=0 or mesh.get_surface_count()<1 or mesh.get_surface_count()>16:
		return false
	var total:=0
	for i in mesh.get_surface_count():
		var f=mesh.surface_get_format(i)
		if mesh.surface_get_primitive_type(i)!=Mesh.PRIMITIVE_TRIANGLES or (f&Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) or (f&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES):
			return false
		var a=mesh.surface_get_arrays(i)
		var p=a[Mesh.ARRAY_VERTEX]
		var b=a[Mesh.ARRAY_BONES]
		var w=a[Mesh.ARRAY_WEIGHTS]
		if not p is PackedVector3Array or not b is PackedInt32Array or not w is PackedFloat32Array or p.size()==0 or b.size()!=4*p.size() or w.size()!=b.size():
			return false
		total+=p.size()
		if total>100000:
			return false
		for k in b.size():
			if b[k]<0 or b[k]>=binds or not _number(w[k],1.0) or w[k]<0:
				return false
	return true

func _same_mesh(a: ArrayMesh,b: ArrayMesh) -> bool:
	if a.get_surface_count()!=b.get_surface_count() or a.get_blend_shape_count()!=b.get_blend_shape_count():
		return false
	for i in a.get_surface_count():
		if a.surface_get_format(i)!=b.surface_get_format(i) or a.surface_get_primitive_type(i)!=b.surface_get_primitive_type(i) or a.surface_get_arrays(i)!=b.surface_get_arrays(i):
			return false
	return true

func _same_skin(a: Skin,b: Skin) -> bool:
	if a.get_bind_count()!=b.get_bind_count():
		return false
	for i in a.get_bind_count():
		if a.get_bind_name(i)!=b.get_bind_name(i) or a.get_bind_bone(i)!=b.get_bind_bone(i) or a.get_bind_pose(i)!=b.get_bind_pose(i):
			return false
	return true

func _same_clip(a: Animation,b: Animation,paths: bool) -> bool:
	if a.length!=b.length or a.loop_mode!=b.loop_mode or a.step!=b.step or a.get_track_count()!=b.get_track_count():
		return false
	for i in a.get_track_count():
		if a.track_is_compressed(i) or b.track_is_compressed(i) or a.track_get_type(i)!=b.track_get_type(i) or a.track_is_enabled(i)!=b.track_is_enabled(i) or a.track_get_interpolation_type(i)!=b.track_get_interpolation_type(i) or a.track_get_interpolation_loop_wrap(i)!=b.track_get_interpolation_loop_wrap(i) or a.track_get_key_count(i)!=b.track_get_key_count(i) or (paths and a.track_get_path(i)!=b.track_get_path(i)):
			return false
		for k in a.track_get_key_count(i):
			if a.track_get_key_time(i,k)!=b.track_get_key_time(i,k) or a.track_get_key_value(i,k)!=b.track_get_key_value(i,k) or a.track_get_key_transition(i,k)!=b.track_get_key_transition(i,k):
				return false
	return true

func _clip_copy(anim: Animation, anim_root: Node, skel: Skeleton3D) -> Animation:
	if anim==null or anim.get_script()!=null or not _number(anim.length,3600.0) or anim.length<=0 or anim.get_track_count()<1 or anim.get_track_count()>skel.get_bone_count()*3:
		return null
	for i in anim.get_track_count():
		if anim.track_is_compressed(i):
			return null
		var typ=anim.track_get_type(i)
		if typ!=Animation.TYPE_POSITION_3D and typ!=Animation.TYPE_ROTATION_3D and typ!=Animation.TYPE_SCALE_3D:
			return null
		var p=anim.track_get_path(i)
		if p.is_absolute() or p.get_subname_count()!=1 or skel.find_bone(p.get_subname(0))<0:
			return null
		var names=String(p.get_concatenated_names())
		var target=anim_root if names.is_empty() else anim_root.get_node_or_null(NodePath(names))
		if target!=skel or anim.track_get_key_count(i)<1 or anim.track_get_key_count(i)>4096:
			return null
		for k in anim.track_get_key_count(i):
			var time=anim.track_get_key_time(i,k)
			var value=anim.track_get_key_value(i,k)
			if not _number(time,anim.length) or time<0:
				return null
			if typ==Animation.TYPE_ROTATION_3D:
				if not value is Quaternion or not value.is_finite() or not value.is_normalized():
					return null
			elif not value is Vector3 or not value.is_finite() or not _number(value.x,1e4) or not _number(value.y,1e4) or not _number(value.z,1e4):
				return null
	var copy=anim.duplicate(true) as Animation
	if copy==null or not _same_clip(anim,copy,true):
		return null
	for i in copy.get_track_count():
		var p=copy.track_get_path(i)
		copy.track_set_path(i,NodePath("ExportRig:"+String(p.get_subname(0))))
	if not _same_clip(anim,copy,false):
		return null
	return copy

func _run() -> void:
	var result=_work()
	if is_instance_valid(detached):
		detached.free()
		detached=null
	if not result is Dictionary:
		result=_refuse()
	RenderingServer.force_sync()
	print(JSON.stringify(result))
	quit(0 if result.get("status")=="OK" else 2)

func _work() -> Dictionary:
	for p in ProjectSettings.get_property_list():
		if String(p.name).begins_with("autoload/"):
			return _refuse()
	var args=OS.get_cmdline_user_args()
	if args.size()!=1 or not _local(args[0]) or not args[0].ends_with(".json") or DirAccess.dir_exists_absolute(ProjectSettings.globalize_path(OUT)):
		return _refuse()
	var f=FileAccess.open(args[0],FileAccess.READ)
	if f==null or f.get_length()<2 or f.get_length()>1024*1024:
		return _refuse()
	var m=JSON.parse_string(f.get_as_text())
	f.close()
	if not m is Dictionary or m.get("schema")!=1 or m.get("trusted_script_free_import")!=true or not _local(m.get("source")) or not m.source.ends_with(".glb") or typeof(m.get("mesh_node"))!=TYPE_STRING or typeof(m.get("animation_player_node"))!=TYPE_STRING or not m.get("clips") is Array:
		return _refuse()
	if not _integer(m.get("surface"),0,15) or not _integer(m.get("max_vertices"),1,256) or not _integer(m.get("budget"),2,128) or m.clips.size()<2 or m.clips.size()>16:
		return _refuse()
	if not _number(m.get("reference_abs_tolerance"),.001) or m.reference_abs_tolerance<0 or not _number(m.get("reference_rel_tolerance"),.001) or m.reference_rel_tolerance<0:
		return _refuse()
	phase="dependency"
	if not _dependency_ok(m.source,true):
		return _refuse()
	phase="scene_state"
	var scene=ResourceLoader.load(m.source,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE_DEEP) as PackedScene
	if scene==null or scene.get_script()!=null or not _state_safe(scene.get_state()):
		return _refuse()
	# No node enters the SceneTree; no ready/process/animation callbacks.
	detached=scene.instantiate(PackedScene.GEN_EDIT_STATE_DISABLED)
	if detached==null or not _nodes_safe(detached):
		return _refuse()
	phase="mesh_and_skin"
	var mp=NodePath(m.mesh_node)
	var ap=NodePath(m.animation_player_node)
	if mp.is_absolute() or ap.is_absolute():
		return _refuse()
	var inst=detached.get_node_or_null(mp) as MeshInstance3D
	var player=detached.get_node_or_null(ap) as AnimationPlayer
	if inst==null or player==null or inst.skeleton.is_absolute() or player.root_node.is_absolute() or not player.root_motion_track.is_empty():
		return _refuse()
	var skel=inst.get_node_or_null(inst.skeleton) as Skeleton3D
	var anim_root=player.get_node_or_null(player.root_node)
	var mesh=inst.mesh as ArrayMesh
	var skin=inst.skin
	if skel==null or anim_root==null or mesh==null or skin==null or skel.keep_volume or skel.show_rest_only or absf(skel.motion_scale-1.0)>1e-5 or skel.get_bone_count()<4 or skel.get_bone_count()>256 or skin.get_bind_count()<4 or skin.get_bind_count()>256:
		return _refuse()
	var mt=_local_transform(inst)
	var st=_local_transform(skel)
	if mt.is_empty() or st.is_empty() or not _near(mt.transform,st.transform) or not _mesh_scope(mesh,skin.get_bind_count()) or int(m.surface)>=mesh.get_surface_count():
		return _refuse()
	phase="rest_and_binds"
	var bones: Array=[]
	for i in skel.get_bone_count():
		var name=String(skel.get_bone_name(i))
		var parent=skel.get_bone_parent(i)
		var rest=skel.get_bone_rest(i)
		if name.is_empty() or ":" in name or "/" in name or parent>=i or not _finite_transform(rest) or not _proper(rest.basis) or not _near(rest,skel.get_bone_pose(i)) or not skel.get_bone_skin_scale(i).is_equal_approx(Vector3.ONE):
			return _refuse()
		bones.append({"name":name,"parent":parent,"rest":_flat(rest)})
	for i in skin.get_bind_count():
		var name=skin.get_bind_name(i)
		var bone=skel.find_bone(name) if name!=&"" else skin.get_bind_bone(i)
		if bone<0 or bone>=skel.get_bone_count() or not _finite_transform(skin.get_bind_pose(i)):
			return _refuse()
	phase="clip_selection"
	var copies: Array=[]
	var clips: Array=[]
	var names: Array=[]
	var ids: Array=[]
	var train:=0
	var held:=0
	for c in m.clips:
		if not c is Dictionary or typeof(c.get("name"))!=TYPE_STRING or c.name in names or c.get("split") not in ["train","heldout"] or not _integer(c.get("samples"),2,16) or not player.has_animation(c.name):
			return _refuse()
		names.append(c.name)
		var anim=player.get_animation(c.name)
		if anim.get_instance_id() in ids:
			return _refuse()
		ids.append(anim.get_instance_id())
		var copy=_clip_copy(anim,anim_root,skel)
		if copy==null:
			return _refuse()
		var out_path=OUT+"/clip_%d.res"%copies.size()
		clips.append({"resource":out_path,"split":c.split,"samples":int(c.samples)})
		copies.append(copy)
		if c.split=="train":
			train+=int(c.samples)
		else:
			held+=int(c.samples)
	if train<int(m.budget) or held<2 or train+held>128:
		return _refuse()
	var stripped=mesh.duplicate(true) as ArrayMesh
	var skin_copy=skin.duplicate(true) as Skin
	if stripped==null or skin_copy==null or stripped==mesh or skin_copy==skin:
		return _refuse()
	stripped.shadow_mesh=null
	for i in stripped.get_surface_count():
		stripped.surface_set_material(i,null)
	if not _same_mesh(mesh,stripped) or not _same_skin(skin,skin_copy):
		return _refuse()
	phase="export"
	if DirAccess.make_dir_absolute(ProjectSettings.globalize_path(OUT))!=OK:
		return _refuse()
	var mesh_path=OUT+"/mesh.res"
	var skin_path=OUT+"/skin.res"
	if ResourceSaver.save(stripped,mesh_path)!=OK or ResourceSaver.save(skin_copy,skin_path)!=OK:
		return _refuse()
	for i in copies.size():
		if ResourceSaver.save(copies[i],clips[i].resource)!=OK:
			return _refuse()
	phase="roundtrip"
	var reload_mesh=ResourceLoader.load(mesh_path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	var reload_skin=ResourceLoader.load(skin_path,"Skin",ResourceLoader.CACHE_MODE_IGNORE) as Skin
	if reload_mesh==null or reload_skin==null or not _same_mesh(mesh,reload_mesh) or not _same_skin(skin,reload_skin) or not ResourceLoader.get_dependencies(mesh_path).is_empty() or not ResourceLoader.get_dependencies(skin_path).is_empty():
		return _refuse()
	var hashes: Array=[]
	for i in copies.size():
		var path=clips[i].resource
		var roundtrip=ResourceLoader.load(path,"Animation",ResourceLoader.CACHE_MODE_IGNORE) as Animation
		if roundtrip==null or not _same_clip(copies[i],roundtrip,true) or not ResourceLoader.get_dependencies(path).is_empty():
			return _refuse()
		var fingerprint=FileAccess.get_sha256(path)
		if fingerprint.is_empty() or fingerprint in hashes:
			return _refuse()
		hashes.append(fingerprint)
	phase="manifest"
	var manifest={"schema":1,"trusted_builtin_exports":true,"source_mesh_skeleton_identity":true,"source_linear_skinning":true,"source_no_morph_or_modifiers":true,"source_skeleton_path":"ExportRig","mesh":mesh_path,"skin":skin_path,"bones":bones,"clips":clips,"surface":int(m.surface),"max_vertices":int(m.max_vertices),"budget":int(m.budget),"reference_abs_tolerance":m.reference_abs_tolerance,"reference_rel_tolerance":m.reference_rel_tolerance}
	for key in ["vertex_start","vertex_count"]:
		if m.has(key):
			manifest[key]=m[key]
	var out=FileAccess.open(OUT+"/manifest.json",FileAccess.WRITE)
	if out==null:
		return _refuse()
	var written=out.store_string(JSON.stringify(manifest))
	out.close()
	if not written:
		return _refuse()
	return {"status":"OK","bones":bones.size(),"bind_slots":skin.get_bind_count(),"surfaces":mesh.get_surface_count(),"train_poses":train,"heldout_poses":held,"clips":clips.size()}
