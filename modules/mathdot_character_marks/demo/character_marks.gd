extends Node
## Add as sibling/child of an explicitly prepared MeshInstance3D.
## Worker jobs only touch immutable CPU arrays/pose snapshots, never scene objects.
signal mark_result(request_id: int, accepted: bool, reason: String)
enum Kind { MUD, DUST, WATER, SOOT, BLOOD }
const MAX_SPLASHES := 12
const MAX_PENDING := 8
const MAX_COMMITS_PER_FRAME := 4
static var _commit_frame := -1
static var _commit_count := 0
static var _commit_start_usec := 0
const REF_GEOMETRY := preload("geometry_reference.gd")
const DATA := preload("character_mark_data.gd")
const OVERLAY := preload("character_marks_overlay.gdshader")
@export var dry_half_life := 5.0
## Seconds until mud and blood are half dried: mud turns pale, blood brown and dull.
@export var fresh_half_life := 20.0
## Per surface, 0 (skin, metal: water beads) to 1 (cloth: water darkens it).
## Missing entries count as 1, or as 0 where the material uses skin scattering.
@export var surface_absorbency := PackedFloat32Array()
## Surfaces the overlay must leave out, such as hair cards with their own shader.
## Cut-out and transparent StandardMaterial3D surfaces are left out by themselves.
@export var overlay_skip_surfaces := PackedInt32Array()
var last_error := ""
var _target: MeshInstance3D
var _data: Resource
var _geometry: Object
var _materials: Array[ShaderMaterial] = []
var _whole_override := false
var _overlay: ShaderMaterial
var _original_overlay: Material
var _absorb_texture: ImageTexture
var _original_override: Material
var _original_surfaces: Array[Material] = []
var _owned_overrides: Array[ShaderMaterial] = []
var _marks: Array[Dictionary] = []
var _wet: PackedByteArray
var _wet_texture: ImageTexture
var _wet_width := 1
var _wet_height := 1
var _wet_strength := 0.0
var _metres := 1.0
var _queue: Array[Dictionary] = []
var _job_id := -1
var _job_box := {}
var _generation := 0
var _next_id := 1
var _elapsed := 0.0

func _ready() -> void:
	set_process(_job_id >= 0 or not _queue.is_empty() or _has_drying())

func _reject(reason: String) -> int:
	last_error = reason
	return -1

func _uses_marks(material: Material) -> bool:
	if not material is ShaderMaterial:
		return false
	var shader := (material as ShaderMaterial).shader
	if shader == null:
		return false
	var names := {}
	for entry in shader.get_shader_uniform_list():
		names[entry.name] = true
	for uniform_name in ["md_cm_count","md_cm_center","md_cm_x","md_cm_y","md_cm_z","md_cm_wet_map","md_cm_absorb_map","md_cm_metres","md_cm_wet_width","md_cm_wet_strength"]:
		if not names.has(uniform_name):
			return false
	return true

func attach(target: MeshInstance3D, prepared: Resource, allow_script_reference := false) -> bool:
	if _target != null:
		_reject("Receiver already attached; use one receiver per mesh.")
		return false
	if not is_instance_valid(target) or not prepared is DATA or prepared.mesh == null or target.mesh != prepared.mesh or prepared.rest.is_empty():
		_reject("Assign the prepared ArrayMesh before attaching.")
		return false
	if prepared.rest.size() > 250000 or prepared.bones.size()!=prepared.rest.size()*8 or prepared.weights.size()!=prepared.rest.size()*8:
		_reject("Invalid prepared arrays.")
		return false
	var copies := {}
	var overrides: Array[ShaderMaterial] = []
	var whole_override := target.material_override != null
	var surfaces: int = 1 if whole_override else target.mesh.get_surface_count()
	# Materials with the include draw the marks themselves. If any surface lacks
	# it, one overlay draws them over all surfaces and no material is touched.
	var all_opted := true
	for s in surfaces:
		if not _uses_marks(target.material_override if whole_override else target.get_active_material(s)):
			all_opted = false
	if not all_opted:
		surfaces = 0
	for s in surfaces:
		var original := target.material_override if whole_override else target.get_active_material(s)
		var key := original.get_instance_id()
		if not copies.has(key):
			copies[key] = original.duplicate(false)
		overrides.append(copies[key])
	var helper: Object
	if ClassDB.class_exists("MathdotCharacterMarkGeometry"):
		helper = ClassDB.instantiate("MathdotCharacterMarkGeometry")
	elif allow_script_reference:
		helper = REF_GEOMETRY.new()
	else:
		_reject("Native MathdotCharacterMarkGeometry unavailable.")
		return false
	# All checks above precede material mutation; source resource stays untouched.
	_target = target
	_data = prepared
	_geometry = helper
	_whole_override = whole_override
	_original_override = target.material_override
	_owned_overrides = overrides
	if not whole_override:
		for s in surfaces:
			_original_surfaces.append(target.get_surface_override_material(s))
	for s in surfaces:
		if whole_override:
			target.material_override = overrides[s]
		else:
			target.set_surface_override_material(s, overrides[s])
	for value in copies.values():
		_materials.append(value)
	if not all_opted:
		_overlay = ShaderMaterial.new()
		_overlay.shader = OVERLAY
		_original_overlay = target.material_overlay
		_overlay.next_pass = _original_overlay
		_materials.append(_overlay)
	_wet_width = mini(1024,prepared.rest.size())
	_wet_height = ceili(float(prepared.rest.size())/float(_wet_width))
	_wet.resize(prepared.rest.size())
	var bytes := PackedByteArray()
	bytes.resize(_wet_width*_wet_height)
	_elapsed = float(target.get_instance_id() % 997) / 997.0 * 0.125
	_wet_texture = ImageTexture.create_from_image(Image.create_from_data(_wet_width,_wet_height,false,Image.FORMAT_R8,bytes))
	var absorb := _surface_bytes(target, whole_override, not all_opted)
	absorb.resize(_wet_width*_wet_height)
	_absorb_texture = ImageTexture.create_from_image(Image.create_from_data(_wet_width,_wet_height,false,Image.FORMAT_R8,absorb))
	for m in _materials:
		m.set_shader_parameter("md_cm_wet_map",_wet_texture)
		m.set_shader_parameter("md_cm_absorb_map",_absorb_texture)
		m.set_shader_parameter("md_cm_wet_width",_wet_width)
	_publish()
	last_error = ""
	return true

# One byte per vertex: 0 leaves it out of the overlay, 1 to 255 is absorbency.
func _surface_bytes(target: MeshInstance3D, whole_override: bool, overlay: bool) -> PackedByteArray:
	var bytes := PackedByteArray()
	for s in target.mesh.get_surface_count():
		var material := target.material_override if whole_override else target.get_active_material(s)
		var standard := material as BaseMaterial3D
		var absorbency := 1.0
		if s < surface_absorbency.size():
			absorbency = clampf(surface_absorbency[s], 0.0, 1.0)
		elif standard != null and standard.subsurf_scatter_enabled and standard.subsurf_scatter_skin_mode:
			absorbency = 0.0
		var value := maxi(1, roundi(absorbency * 255.0))
		if overlay and (overlay_skip_surfaces.has(s) or (standard != null and standard.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED)):
			value = 0
		var part := PackedByteArray()
		part.resize(target.mesh.surface_get_array_len(s))
		part.fill(value)
		bytes.append_array(part)
	return bytes

# The overlay is only in place while there is something to draw.
func _show_overlay() -> void:
	if _overlay == null or not is_instance_valid(_target):
		return
	var wanted := not _marks.is_empty() or _wet_strength > 0.0
	if wanted and _target.material_overlay == _original_overlay:
		_target.material_overlay = _overlay
	elif not wanted and _target.material_overlay == _overlay:
		_target.material_overlay = _original_overlay

func uses_overlay() -> bool:
	return _overlay != null

func _snapshot() -> Dictionary:
	if not is_instance_valid(_target):
		return {}
	var pose := []
	var skin_ref := _target.get_skin_reference()
	if skin_ref != null:
		var skin:Skin=skin_ref.get_skin()
		var count:=skin.get_bind_count()
		if count>512:
			return {}
		var rid := skin_ref.get_skeleton()
		if rid.is_valid() and RenderingServer.skeleton_get_bone_count(rid)==count:
			for i in count:
				pose.append(RenderingServer.skeleton_bone_get_transform(rid,i))
		elif DisplayServer.get_name()=="headless":
			# Dummy renderer does not store skin matrices. CPU equivalent for
			# the headless fixture only; a modifier can temporarily change poses.
			var skeleton:Skeleton3D=_target.get_node_or_null(_target.skeleton)
			if skeleton==null:
				return {}
			for child in skeleton.get_children():
				if child is SkeletonModifier3D and child.active:
					return {}
			for i in count:
				var bind_name:=skin.get_bind_name(i)
				var bone:=skeleton.find_bone(bind_name) if bind_name!=StringName() else skin.get_bind_bone(i)
				if bone<0 or bone>=skeleton.get_bone_count():
					return {}
				pose.append(skeleton.get_bone_global_pose(bone)*skin.get_bind_pose(i).scaled(skeleton.get_bone_skin_scale(bone)))
		else:
			return {}
	return {"pose":pose,"world":_target.global_transform}

func _submit(request: Dictionary) -> int:
	if not is_instance_valid(_target):
		return _reject("Attach a mesh first.")
	if _queue.size()+int(_job_id>=0)>=MAX_PENDING:
		return _reject("Character mark queue full; retry on mark_result.")
	var snap := _snapshot()
	if snap.is_empty():
		return _reject("Invalid or unavailable current skeleton pose.")
	request.merge(snap)
	request.id = _next_id
	request.generation = _generation
	_next_id += 1
	_queue.append(request)
	set_process(true)
	last_error = ""
	return request.id

## World point/direction at impact. Direction points toward the struck surface.
## Returns positive request ID; -1 is immediate refusal with last_error.
func add_splash(point:Vector3,radius:float,direction:Vector3,kind:int,strength:=1.0)->int:
	if not point.is_finite() or not direction.is_finite() or direction.length_squared()<1e-10 or not is_finite(radius) or radius<=0 or radius>10 or kind<0 or kind>4 or not is_finite(strength) or strength<=0 or strength>1:
		return _reject("Invalid splash parameters.")
	return _submit({"type":"splash","point":point,"radius":radius,"direction":direction,"kind":kind,"strength":strength})

## Current world-space height, captured with the current skinning pose.
## Sub-vertex linearly interpolated wetness follows subsequent animation.
func soak_below(height:float)->int:
	if not is_finite(height):
		return _reject("Water height must be finite.")
	return _submit({"type":"soak","height":height})

func wash(amount:=1.0)->bool:
	if not is_finite(amount) or amount<0 or amount>1:
		_reject("Wash amount must be in [0,1].")
		return false
	_generation+=1
	for r in _queue:
		mark_result.emit(r.id,false,"Cancelled by wash.")
	_queue.clear()
	for r in _marks:
		r.strength *= (1.0-amount)
	_wet_strength *= 1.0-amount
	_prune()
	_publish()
	return true

func dry(amount:float)->bool:
	if not is_finite(amount) or amount<0 or amount>1:
		_reject("Dry amount must be in [0,1].")
		return false
	for r in _marks:
		if r.kind == Kind.WATER:
			r.strength *= (1.0-amount)
		r.fresh *= 1.0-amount
	_wet_strength *= 1.0-amount
	_prune()
	_publish()
	return true

func get_stamp_count()->int:
	return _marks.size()

func get_stamp(index:int)->Dictionary:
	if index<0 or index>=_marks.size():
		return {}
	return _marks[index].duplicate()

func get_wet_bytes()->PackedByteArray:
	return _wet

func get_wet_strength()->float:
	return _wet_strength

func _launch() -> void:
	if _job_id>=0 or _queue.is_empty():
		return
	var r: Dictionary = _queue.pop_front()
	var helper := _geometry
	var rest: PackedVector3Array = _data.rest
	var bones: PackedInt32Array = _data.bones
	var weights: PackedFloat32Array = _data.weights
	var tris: PackedInt32Array = _data.triangles
	var prior := _wet
	var retained := _wet_strength
	var box := {"request":r}
	_job_box = box
	# No closure captures self, target nodes, materials or scene objects.
	_job_id = WorkerThreadPool.add_task(func():
		var posed: PackedVector3Array = helper.pose_vertices(rest,bones,weights,r.pose,r.world)
		if posed.is_empty():
			box["result"]={"ok":false,"error":"Pose snapshot could not skin the prepared mesh."}
		elif r.type=="splash":
			box["result"]=helper.splash(rest,posed,tris,r.point,r.direction,r.radius)
		else:
			var soaked: PackedByteArray = helper.soak(posed,r.height,prior,retained)
			box["result"]={"ok":not soaked.is_empty(),"wet":soaked,"error":"Soak refused."}
		, false, "Mathdot character marks")

func _finish() -> void:
	if _job_id<0 or not WorkerThreadPool.is_task_completed(_job_id):
		return
	var frame:=Engine.get_process_frames()
	if _commit_frame!=frame:
		_commit_frame=frame
		_commit_count=0
		_commit_start_usec=Time.get_ticks_usec()
	if _commit_count>=MAX_COMMITS_PER_FRAME or (_commit_count>0 and Time.get_ticks_usec()-_commit_start_usec>750):
		return
	_commit_count+=1
	WorkerThreadPool.wait_for_task_completion(_job_id)
	_job_id=-1
	var r:Dictionary=_job_box.request
	var result:Dictionary=_job_box.get("result",{"ok":false,"error":"Worker did not return."})
	_job_box={}
	if r.generation!=_generation:
		mark_result.emit(r.id,false,"Cancelled by wash.")
		return
	if not result.get("ok",false):
		last_error=result.get("error","Worker refused.")
		mark_result.emit(r.id,false,last_error)
		return
	if r.type=="splash":
		# Oldest mark is replaced at the explicit per-character cap.
		if _marks.size()>=MAX_SPLASHES:
			_marks.pop_front()
		result.kind=r.kind
		result.strength=r.strength
		result.fresh=1.0 if r.kind==Kind.MUD or r.kind==Kind.BLOOD else 0.0
		_metres=result.row_x.length()*r.radius
		_marks.append(result)
	else:
		_wet=result.wet
		_wet_strength=1.0
		var bytes:=_wet.duplicate()
		bytes.resize(_wet_width*_wet_height)
		_wet_texture.update(Image.create_from_data(_wet_width,_wet_height,false,Image.FORMAT_R8,bytes))
	_publish()
	mark_result.emit(r.id,true,"")

func _prune() -> void:
	for i in range(_marks.size()-1,-1,-1):
		if _marks[i].fresh<0.02:
			_marks[i].fresh=0.0
		if _marks[i].strength<1.0/255.0:
			_marks.remove_at(i)
	if _wet_strength<1.0/255.0:
		_wet_strength=0.0

func _has_drying()->bool:
	if _wet_strength>0:
		return true
	for r in _marks:
		if r.kind==Kind.WATER or r.fresh>0.0:
			return true
	return false

func advance(delta:float)->void:
	if not is_finite(delta) or delta<0 or not is_finite(dry_half_life):
		return
	var f:=pow(0.5,delta/maxf(dry_half_life,0.05))
	var dried:=pow(0.5,delta/maxf(fresh_half_life,0.05)) if is_finite(fresh_half_life) else 1.0
	var changed_splash:=false
	for r in _marks:
		if r.kind==Kind.WATER:
			r.strength*=f
			changed_splash=true
		elif r.fresh>0.0:
			r.fresh*=dried
			changed_splash=true
	_wet_strength*=f
	_prune()
	if changed_splash:
		_publish()
	else:
		for m in _materials:
			m.set_shader_parameter("md_cm_wet_strength",_wet_strength)
		_show_overlay()

func _process(delta:float)->void:
	_finish()
	_launch()
	if _has_drying():
		_elapsed+=delta
		if _elapsed>=0.125:
			advance(_elapsed)
			_elapsed=0.0
	if _job_id<0 and _queue.is_empty() and not _has_drying():
		_elapsed=0.0
		set_process(false)

func _publish() -> void:
	var centers:=PackedVector4Array()
	var xs:=PackedVector4Array()
	var ys:=PackedVector4Array()
	var zs:=PackedVector4Array()
	centers.resize(MAX_SPLASHES)
	xs.resize(MAX_SPLASHES)
	ys.resize(MAX_SPLASHES)
	zs.resize(MAX_SPLASHES)
	for i in _marks.size():
		var r:=_marks[i]
		centers[i]=Vector4(r.center.x,r.center.y,r.center.z,r.strength)
		xs[i]=Vector4(r.row_x.x,r.row_x.y,r.row_x.z,r.kind)
		ys[i]=Vector4(r.row_y.x,r.row_y.y,r.row_y.z,r.fresh)
		zs[i]=Vector4(r.row_z.x,r.row_z.y,r.row_z.z,r.down)
	for m in _materials:
		m.set_shader_parameter("md_cm_center",centers)
		m.set_shader_parameter("md_cm_x",xs)
		m.set_shader_parameter("md_cm_y",ys)
		m.set_shader_parameter("md_cm_z",zs)
		m.set_shader_parameter("md_cm_count",_marks.size())
		m.set_shader_parameter("md_cm_wet_strength",_wet_strength)
		m.set_shader_parameter("md_cm_metres",_metres)
	_show_overlay()

# Reap discarded worker jobs asynchronously after the node goes away.
static func _reap(tree:SceneTree,id:int)->void:
	if WorkerThreadPool.is_task_completed(id):
		WorkerThreadPool.wait_for_task_completion(id)
	elif is_instance_valid(tree):
		tree.create_timer(0.02).timeout.connect(_reap.bind(tree,id),CONNECT_ONE_SHOT)

## Release this receiver without altering shared material resources. Restore
## only overrides it still owns; concurrent author changes remain untouched.
func detach()->void:
	_generation+=1
	for r in _queue:
		mark_result.emit(r.id,false,"Receiver detached.")
	_queue.clear()
	if _job_id>=0:
		var r:Dictionary=_job_box.request
		mark_result.emit(r.id,false,"Receiver detached.")
		_reap(get_tree(),_job_id)
		_job_id=-1
		_job_box={}
	if is_instance_valid(_target) and _target.is_inside_tree() and _target.mesh==_data.mesh:
		if _whole_override:
			if _target.material_override==_owned_overrides[0]:
				_target.material_override=_original_override
		else:
			for i in _owned_overrides.size():
				if _target.get_surface_override_material(i)==_owned_overrides[i]:
					_target.set_surface_override_material(i,_original_surfaces[i])
	if _overlay!=null and is_instance_valid(_target) and _target.material_overlay==_overlay:
		_target.material_overlay=_original_overlay
	_overlay=null
	_original_overlay=null
	_absorb_texture=null
	_target=null
	_data=null
	_geometry=null
	_materials.clear()
	_original_surfaces.clear()
	_owned_overrides.clear()
	_original_override=null
	_marks.clear()
	_wet.clear()
	_wet_texture=null
	_wet_strength=0.0
	set_process(false)

func _exit_tree()->void:
	if _target!=null or _job_id>=0:
		detach()
