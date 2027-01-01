## Mathdot rope assembly: solver, event-driven anchors, contact sensors, LODs and payload.
## No per-frame callback on a sleeping assembly.
extends Node3D
signal rejected(reason: String)
const Reference = preload("res://rope_reference.gd")
class AnchorWatcher extends Node3D:
	signal moved
	func _ready() -> void:
		set_notify_transform(true)
	func _notification(what: int) -> void:
		if what == NOTIFICATION_TRANSFORM_CHANGED and is_inside_tree():
			moved.emit()

# Shared render queue; costly mesh publication is budgeted across active ropes.
# Queue sleeps when empty. Physics results and payload transforms are immediate.
class DrawQueue extends Node:
	var jobs: Array[WeakRef]=[]
	func _ready()->void:
		set_process(not jobs.is_empty())
	func enqueue(receiver:Node)->void:
		jobs.append(weakref(receiver))
		set_process(true)
	func _process(_dt:float)->void:
		var start:=Time.get_ticks_usec()
		var count:=0
		while not jobs.is_empty() and count<4 and (count==0 or Time.get_ticks_usec()-start<750):
			var receiver: Variant=jobs.pop_front().get_ref()
			if is_instance_valid(receiver) and receiver.is_inside_tree():
				receiver._draw_now()
				count+=1
		if jobs.is_empty():
			set_process(false)
static var queue: DrawQueue

@export var anchor_start:NodePath
@export var anchor_end:NodePath
@export var payload:NodePath
@export_range(.05,100.0,.01) var rope_length:=3.0
@export_range(4,32,2) var segments:=16
@export_range(.005,.3,.001) var radius:=.025
@export var chain:=false
@export var both_ends:=false
@export var local_end:=Vector3(2,0,0)
@export var material:Material
@export_range(2.0,100.0,.5) var lod_distance:=18.0
@export_flags_3d_physics var contact_mask:=0
@export var automatic:=true
var solver: Node3D
var last_error:=""
var _watchers: Array[AnchorWatcher]=[]
var _start: Node3D
var _end: Node3D
var _payload: Node3D
var _payload_scale:=Vector3.ONE
var _pending:=false
var _anchor_pending:=false
var _draw_tick:=0
var _sensors: Array[CollisionShape3D]=[]
var _area: Area3D
var _high: GeometryInstance3D
var _low: GeometryInstance3D
var _high_m: MultiMesh
var _low_m: MultiMesh
var _draws:=0

func _error(msg:String)->bool:
	last_error=msg
	rejected.emit(msg)
	return false
func _ready()->void:
	# Call start() explicitly after setting authored options, to avoid early
	# scene-load dependencies. This permits safe reuse in scene factories.
	pass
func start(reference_only:bool=false)->bool:
	if is_instance_valid(solver):
		return _error("Already started; free/recreate the assembly to change topology.")
	if not is_inside_tree():
		return _error("Add the rope to the scene tree first.")
	if reference_only:
		solver=Reference.new()
	elif ClassDB.class_exists("MathdotRope3D"):
		solver=ClassDB.instantiate("MathdotRope3D")
	else:
		return _error("MathdotRope3D missing; reference mode is for testing only.")
	_start=get_node_or_null(anchor_start) as Node3D if not anchor_start.is_empty() else self
	_end=get_node_or_null(anchor_end) as Node3D if not anchor_end.is_empty() else null
	_payload=get_node_or_null(payload) as Node3D if not payload.is_empty() else null
	if not is_instance_valid(_start) or (not anchor_end.is_empty() and not is_instance_valid(_end)) or (not payload.is_empty() and not is_instance_valid(_payload)):
		solver.free()
		solver=null
		return _error("Invalid anchor or payload NodePath.")
	if is_instance_valid(_payload) and (_payload==_start or _payload==_end or _payload.is_ancestor_of(_start) or (is_instance_valid(_end) and _payload.is_ancestor_of(_end))):
		solver.free()
		solver=null
		return _error("Payload must not also drive an anchor.")
	if not is_finite(radius) or radius<=0 or radius>1:
		solver.free()
		solver=null
		return _error("Invalid radius.")
	add_child(solver)
	solver.set_automatic(automatic)
	if not solver.configure(_start.global_position,_end.global_position if _end else to_global(local_end),both_ends,rope_length,segments):
		solver.queue_free()
		solver=null
		return _error("Invalid rope length, segment count or endpoint.")
	if _payload:
		_payload_scale=_payload.global_basis.get_scale()
	_watch(_start)
	if _end and both_ends and _end!=_start:
		_watch(_end)
	elif both_ends and _start!=self:
		_watch(self)
	if not is_instance_valid(queue) or (queue.is_inside_tree() and queue.get_tree()!=get_tree()):
		queue=DrawQueue.new()
		get_tree().root.call_deferred("add_child",queue)
	_make_renderers()
	if contact_mask!=0:
		_make_sensors()
	solver.points_changed.connect(_changed)
	_draw_now()
	_update_payload()
	return true
func _watch(anchor:Node3D)->void:
	var w:=AnchorWatcher.new()
	anchor.add_child(w)
	w.moved.connect(_anchor_changed)
	_watchers.append(w)
func _anchor_changed()->void:
	if not _anchor_pending:
		_anchor_pending=true
		_update_anchors.call_deferred()
func _update_anchors()->void:
	_anchor_pending=false
	if not is_instance_valid(solver) or not is_instance_valid(_start) or (not anchor_end.is_empty() and not is_instance_valid(_end)):
		return
	if not solver.set_anchor_positions(_start.global_position,_end.global_position if _end else to_global(local_end)):
		_error("Anchor update rejected.")
func _exit_tree()->void:
	for w in _watchers:
		if is_instance_valid(w):
			w.queue_free()
	_watchers.clear()
	if is_instance_valid(queue) and queue.jobs.is_empty():
		queue.set_process(false)
func wind(acceleration:Vector3)->bool:
	return true if is_instance_valid(solver) and solver.set_wind(acceleration) else _error("Rope not started, invalid wind or worker command queue full.")
func bump(point:Vector3,velocity:Vector3)->bool:
	return true if is_instance_valid(solver) and solver.apply_impulse(point,velocity) else _error("Rope not started, invalid impulse or worker command queue full.")
func _changed()->void:
	_update_payload()
	_draw_tick+=1
	# Render publication limited to 30 Hz at default physics rate, except final sleep.
	if _draw_tick%2==0 or solver.is_sleeping():
		if not _pending:
			_pending=true
			queue.enqueue(self)
func _update_payload()->void:
	if not is_instance_valid(_payload):
		return
	var points:PackedVector3Array=solver.get_points()
	if points.size()<2:
		return
	var up:Vector3=(points[-2]-points[-1]).normalized()
	if up.length_squared()<1e-8:
		up=Vector3.UP
	var axis:=Vector3.FORWARD if absf(up.dot(Vector3.FORWARD))<.99 else Vector3.RIGHT
	var x_axis:=up.cross(axis).normalized()
	var z_axis:=x_axis.cross(up).normalized()
	_payload.global_transform=Transform3D(Basis(x_axis,up,z_axis)*Basis.from_scale(_payload_scale),points[-1])
func _make_renderers()->void:
	if chain:
		_high=MultiMeshInstance3D.new()
		_low=MultiMeshInstance3D.new()
		_high_m=MultiMesh.new()
		_low_m=MultiMesh.new()
		_high_m.transform_format=MultiMesh.TRANSFORM_3D
		_low_m.transform_format=MultiMesh.TRANSFORM_3D
		_high_m.mesh=_link_mesh(12,6)
		_low_m.mesh=_link_mesh(8,4)
		var count:int=solver.get_points().size()-1
		_high_m.instance_count=count
		_low_m.instance_count=(count+1)/2
		_high.multimesh=_high_m
		_low.multimesh=_low_m
	else:
		_high=MeshInstance3D.new()
		_low=MeshInstance3D.new()
	for instance in [_high,_low]:
		add_child(instance)
		instance.top_level=true
		instance.global_transform=Transform3D.IDENTITY
		instance.material_override=material
		instance.visibility_range_fade_mode=GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	_high.visibility_range_end=lod_distance
	_high.visibility_range_end_margin=3.0
	_low.visibility_range_begin=lod_distance
	_low.visibility_range_begin_margin=3.0
func _link_mesh(rings:int,sides:int)->ArrayMesh:
	# Oval torus elongated along local Y. Link geometry is generated once.
	var vertices:=PackedVector3Array()
	var normals:=PackedVector3Array()
	var idx:=PackedInt32Array()
	for i in rings+1:
		var angle:=TAU*i/rings
		var radial:=Vector3(cos(angle),sin(angle)*.56,0).normalized()
		var center:=Vector3(.29*cos(angle),.52*sin(angle),0)
		for j in sides+1:
			var theta:=TAU*j/sides
			var normal:=radial*cos(theta)+Vector3.BACK*sin(theta)
			vertices.append(center+normal*.09)
			normals.append(normal.normalized())
			if i<rings and j<sides:
				var k:=i*(sides+1)+j
				idx.append_array(PackedInt32Array([k,k+1,k+sides+1,k+1,k+sides+2,k+sides+1]))
	var arr:=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=vertices
	arr[Mesh.ARRAY_NORMAL]=normals
	arr[Mesh.ARRAY_INDEX]=idx
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
	return mesh
func _chain_draw(mm:MultiMesh,points:PackedVector3Array,step:int)->void:
	for i in mm.instance_count:
		var first:=i*step
		var last:=mini(first+step,points.size()-1)
		var delta:=points[last]-points[first]
		var len:=maxf(.0001,delta.length())
		var up:=delta/len
		if up.length_squared()<1e-8:
			up=Vector3.UP
		var axis:=Vector3.FORWARD if absf(up.dot(Vector3.FORWARD))<.99 else Vector3.RIGHT
		var x_axis:=up.cross(axis).normalized()
		var z_axis:=x_axis.cross(up).normalized()
		var orient:=Basis(x_axis,up,z_axis)
		if i%2:
			orient=orient.rotated(up,PI*.5)
		var width:=radius/.09
		mm.set_instance_transform(i,Transform3D(orient*Basis.from_scale(Vector3(width,len,width)),(points[first]+points[last])*.5))
func _make_sensors()->void:
	_area=Area3D.new()
	add_child(_area)
	_area.top_level=true
	_area.global_transform=Transform3D.IDENTITY
	_area.collision_layer=0
	_area.collision_mask=contact_mask
	_area.monitorable=false
	_area.body_entered.connect(_contact)
	for i in solver.get_points().size()-1:
		var sensor:=CollisionShape3D.new()
		sensor.shape=CapsuleShape3D.new()
		_area.add_child(sensor)
		_sensors.append(sensor)
func _contact(body:Node3D)->void:
	if not is_instance_valid(solver):
		return
	var v:=Vector3.ZERO
	if body is CharacterBody3D:
		v=body.velocity
	elif body is RigidBody3D:
		v=body.linear_velocity
	if v.length_squared()<.01:
		v=body.global_basis.z*.6
	bump(body.global_position,v.limit_length(8))
func _draw_now()->void:
	_pending=false
	if not is_instance_valid(solver):
		return
	var points:PackedVector3Array=solver.get_points()
	if chain:
		_chain_draw(_high_m,points,1)
		_chain_draw(_low_m,points,2)
	else:
		for spec in [[_high,10],[_low,5]]:
			var output:Dictionary=solver.tube_arrays(spec[1],radius,TAU*rope_length*1.4)
			if output.is_empty():
				_error("Tube generation rejected.")
				continue
			var mesh:=ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,output.arrays)
			spec[0].mesh=mesh
	for i in _sensors.size():
		var a:=points[i]
		var delta:=points[i+1]-a
		var up:=delta.normalized()
		if up.length_squared()<1e-8:
			up=Vector3.UP
		var axis:=Vector3.FORWARD if absf(up.dot(Vector3.FORWARD))<.99 else Vector3.RIGHT
		var x_axis:=up.cross(axis).normalized()
		var z_axis:=x_axis.cross(up).normalized()
		var s:CapsuleShape3D=_sensors[i].shape
		s.radius=maxf(radius,.04)
		s.height=maxf(s.radius*2,delta.length()+s.radius*2)
		_sensors[i].global_transform=Transform3D(Basis(x_axis,up,z_axis),a+delta*.5)
	_draws+=1
