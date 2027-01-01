@tool
class_name MathdotHairGuide
extends Node3D
## Explicit opt-in authoring preview. Supports curves and regular UV-row hair cards.
const Solver=preload("res://addons/mathdot_hair_motion/chain_solver.gd")
@export var enabled:=false
@export var source_surface:=0
@export_range(3,32,1) var segment_count:=13
@export_range(0.005,0.15,0.005) var card_width:=0.035
@export var card_material: Material
@export var round_strand:=false
@export var wind:=Vector3.ZERO
## Optional static rest-card range, off by default. Not a seamless LOD.
@export_range(0,100,1) var simulation_distance:=0.0
@export var gravity:=Vector3(0,-9.81,0)
@export_range(1,100,1) var shape_strength:=16.0
@export var capsules: Array[Dictionary]=[
	{"a":Vector3(0,.095,0),"b":Vector3(0,.145,0),"radius":.14},
	{"a":Vector3(0,-.15,0),"b":Vector3(0,.035,0),"radius":.085},
	{"a":Vector3(-.22,-.265,0),"b":Vector3(.22,-.265,0),"radius":.105}]
@export var guide_points:=PackedVector3Array()
@export_tool_button("Extract guide from selected parent","Path3D") var setup_action=extract
@export_multiline var last_report:="No guide"
var solver=Solver.new()
var display: MeshInstance3D
var distant:=false

static func extract_uv_card(mesh: Mesh,surface: int) -> PackedVector3Array:
	if mesh==null or surface<0 or surface>=mesh.get_surface_count(): return PackedVector3Array()
	var arrays:=mesh.surface_get_arrays(surface)
	var p: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	if arrays[Mesh.ARRAY_TEX_UV]==null:return PackedVector3Array()
	var uv:PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
	if p.size()!=uv.size():return PackedVector3Array()
	var rows:Dictionary={}
	for i in p.size():
		var key:=roundi(uv[i].y*10000)
		if not rows.has(key): rows[key]={"sum":Vector3.ZERO,"seen":{},"count":0}
		# Deduplicate repeated mesh vertices in indexed/non-indexed triangles.
		var point_id:=str(p[i])
		if not rows[key].seen.has(point_id):
			rows[key].sum+=p[i]
			rows[key].seen[point_id]=true
			rows[key].count+=1
	var keys:=rows.keys()
	keys.sort()
	if keys.size()<3 or keys.size()>128:return PackedVector3Array()
	var out:=PackedVector3Array()
	for k in keys:
		if rows[k].count<2:return PackedVector3Array()
		out.append(rows[k].sum/rows[k].count)
	return out

func extract() -> void:
	var src:=get_parent()
	var points:=PackedVector3Array()
	if src is Path3D and src.curve and src.curve.get_baked_length()>0.001:
		var length: float=src.curve.get_baked_length()
		for i in range(segment_count+1):
			points.append(src.curve.sample_baked(length*float(i)/segment_count,true))
	elif src is MeshInstance3D:
		points=extract_uv_card(src.mesh,source_surface)
	else:
		last_report="Select a Path3D or an authored root-to-tip UV-row card."
		return
	if points.size()<3:
		last_report="Refused: need regular distinct rows or a nonempty curve."
		return
	guide_points=points
	last_report="Extracted %s guide points; set capsule proxies, width and material."%points.size()

func _ready() -> void:
	# The editor button only extracts source data; simulation is game opt-in.
	if Engine.is_editor_hint() or not enabled:return
	if guide_points.size()<3:
		extract()
	if not solver.initialize(guide_points,global_transform,capsules):
		push_warning("Hair guide invalid; source left untouched.")
		return
	solver.collision_radius=card_width*.5
	display=MeshInstance3D.new()
	display.name="AnimatedRibbon"
	display.material_override=card_material
	add_child(display)
	_update_mesh()

func _exit_tree() -> void:
	# Source mesh remains unchanged; designer can hide it explicitly if the card
	# was extracted for replacement. Generated preview node belongs to this node.
	pass

func _process(delta: float) -> void:
	if Engine.is_editor_hint() or not enabled or display==null:return
	if not global_transform.basis.get_scale().is_equal_approx(Vector3.ONE) or global_transform.basis.determinant()<=0:
		return
	var camera:=get_viewport().get_camera_3d()
	if simulation_distance>0 and camera and camera.global_position.distance_to(global_position)>simulation_distance:
		if not distant:
			solver.reset(global_transform)
			_update_mesh()
			distant=true
		return
	if distant:
		solver.reset(global_transform)
		distant=false
	solver.wind=wind; solver.gravity=gravity; solver.guide_strength=shape_strength
	solver.advance(delta,global_transform)
	_update_mesh()

func _update_mesh() -> void:
	var local:=PackedVector3Array()
	var inv:=global_transform.affine_inverse()
	for p in solver.x:local.append(inv*p)
	var vertices:=PackedVector3Array()
	var uv:=PackedVector2Array()
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides:=PackedVector3Array()
	var ups:=PackedVector3Array()
	var transport:=Vector3.RIGHT
	for i in local.size():
		var tangent:Vector3=(local[mini(i+1,local.size()-1)]-local[maxi(0,i-1)]).normalized()
		# Parallel-transport the preceding transverse vector. Avoid abrupt axis flips.
		var side:=transport-tangent*transport.dot(tangent)
		if side.length_squared()<1e-8:
			var ref:=Vector3.FORWARD if absf(tangent.z)<.9 else Vector3.UP
			side=ref-tangent*ref.dot(tangent)
		transport=side.normalized()
		var taper:=lerpf(1.0,.30,pow(float(i)/maxf(1,local.size()-1),2))
		sides.append(transport*card_width*.5*taper)
		ups.append(tangent.cross(transport).normalized()*card_width*.5*taper)
	if round_strand:
		for i in range(local.size()-1):
			for j in 6:
				var a:=TAU*float(j)/6
				var b:=TAU*float(j+1)/6
				var p0:=local[i]+sides[i]*cos(a)+ups[i]*sin(a)
				var p1:=local[i]+sides[i]*cos(b)+ups[i]*sin(b)
				var q0:=local[i+1]+sides[i+1]*cos(a)+ups[i+1]*sin(a)
				var q1:=local[i+1]+sides[i+1]*cos(b)+ups[i+1]*sin(b)
				vertices.append_array(PackedVector3Array([p0,q1,p1,p0,q0,q1]))
				var v0:=float(i)/(local.size()-1)
				var v1:=float(i+1)/(local.size()-1)
				uv.append_array(PackedVector2Array([Vector2(float(j)/6,v0),Vector2(float(j+1)/6,v1),Vector2(float(j+1)/6,v0),Vector2(float(j)/6,v0),Vector2(float(j)/6,v1),Vector2(float(j+1)/6,v1)]))
	else:
		for i in range(local.size()-1):
			var v0:=float(i)/(local.size()-1)
			var v1:=float(i+1)/(local.size()-1)
			vertices.append_array(PackedVector3Array([local[i]-sides[i],local[i]+sides[i],local[i+1]+sides[i+1],local[i]-sides[i],local[i+1]+sides[i+1],local[i+1]-sides[i+1]]))
			uv.append_array(PackedVector2Array([Vector2(0,v0),Vector2(1,v0),Vector2(1,v1),Vector2(0,v0),Vector2(1,v1),Vector2(0,v1)]))
	for i in vertices.size():
		st.set_uv(uv[i])
		st.add_vertex(vertices[i])
	st.generate_normals()
	st.generate_tangents()
	display.mesh=st.commit()
