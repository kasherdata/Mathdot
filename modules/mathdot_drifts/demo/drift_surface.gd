@tool
extends Node3D
class_name MathdotDriftSurface3D

@export var source_path: NodePath
@export_range(1,128,1) var nx := 96
@export_range(1,128,1) var nz := 80
@export_range(.08,4,.01) var spacing := .125
@export var minimum_y := -.01
@export var maximum_y := 1.0
@export_enum("Snow","Sand","Ash","Leaves") var material_kind := 0
@export_range(.01,2,.01) var max_depth := .65
@export var enabled := false
@export_range(0.0,2.0,.01) var catchment_gain:=1.0
@export_range(0.0,.5,.01) var catchment_irregularity:=0.0
@export_range(0.0,1.0,.001) var precipitation := 0.0
@export_range(0.0,1.0,.001) var melt := 0.0
@export_range(0.0,20.0,.01) var blow := 0.0
@export var wind := Vector2.ZERO
@export_range(0.0,20.0,.01) var slide := 2.0
@export_range(0.0,3.0,.01) var repose := .65
@export_range(0.0,1.0,.01) var wind_move := .09
@export_range(.05,.25,.01) var tick := .2
@export_storage var baked: Dictionary
@export_tool_button("Apply material preset") var preset_button := apply_material_preset
@export_tool_button("Bake static support and cover") var bake_button := bake_editor

var depth := PackedFloat64Array()
var pending: Array[Dictionary] = []
var last_result: Dictionary
var last_error := ""
var mesh_node: MeshInstance3D
var material: ShaderMaterial
var conditions_tex: ImageTexture
var previous_tex: ImageTexture
var next_tex: ImageTexture
var upload_image: Image
var _blend := 1.0
var _job := -1
var _worker_result: Dictionary
var _solver: RefCounted
var _elapsed := 0.0
var _volume := 0.0
var _mutex := Mutex.new()

func apply_material_preset()->void:
	match clampi(material_kind,0,3):
		0: repose=.65;slide=2.;wind_move=.09;max_depth=.65
		1: repose=.60;slide=4.;wind_move=.22;max_depth=.65
		2: repose=.42;slide=3.;wind_move=.28;max_depth=.20
		3: repose=.85;slide=1.;wind_move=.16;max_depth=.35

func _ready() -> void:
	set_process(false)
	if Engine.is_editor_hint():
		return
	mesh_node=get_node_or_null("DriftMesh") as MeshInstance3D
	if not baked.is_empty() and mesh_node!=null:
		depth.resize(baked.nx*baked.nz)
		_setup_textures()
		if enabled:
			start_simulation()

func _scan(n: Node, out: PackedVector3Array) -> PackedVector3Array:
	if n == self or n.name=="DriftMesh":
		return out
	if n is MeshInstance3D and n.mesh!=null:
		if n.skin!=null:
			last_error="Skinned receiver unsupported."
			return out
		var t: Transform3D=global_transform.affine_inverse()*n.global_transform
		for s in n.mesh.get_surface_count():
			var arr: Array=n.mesh.surface_get_arrays(s)
			if arr.size()!=Mesh.ARRAY_MAX or arr[Mesh.ARRAY_VERTEX]==null:
				last_error="Mesh receiver surface unavailable."
				return out
			if n.mesh is ArrayMesh and n.mesh.surface_get_primitive_type(s)!=Mesh.PRIMITIVE_TRIANGLES:
				last_error="Mesh receiver must contain triangle surfaces."
				return out
			var vertices: PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array=arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			if idx.is_empty():
				if vertices.size()%3:
					last_error="Invalid triangle array."
					return out
				for v in vertices:
					out.append(t*v)
			else:
				if idx.size()%3:
					last_error="Invalid triangle indices."
					return out
				for i in idx:
					if i<0 or i>=vertices.size():
						last_error="Index out of range."
						return out
					out.append(t*vertices[i])
			if out.size()>750000:
				last_error="Selected receiver triangle cap exceeded."
				return out
	for child in n.get_children():
		out=_scan(child,out)
		if not last_error.is_empty():return out
	return out

func bake_editor() -> void:
	if not Engine.is_editor_hint():return
	last_error=""
	if not ClassDB.class_exists("MathdotDriftField"):
		push_warning("Native module missing.")
		return
	var src=get_node_or_null(source_path)
	if src==null:
		push_warning("Select static receiver/occluder subtree.")
		return
	var tr:=_scan(src,PackedVector3Array())
	if not last_error.is_empty():
		push_warning(last_error)
		return
	var native=ClassDB.instantiate("MathdotDriftField")
	var data: Dictionary=native.bake(nx,nz,spacing,minimum_y,maximum_y,tr)
	if not data.ok:
		push_warning("Baking rejected; previous grid retained.")
		return
	for z in nz:
		for x in nx:
			var X:float=(x+.5)*spacing;var Z:float=(z+.5)*spacing
			data.catchment[z*nx+x]=clampf(catchment_gain+catchment_irregularity*.5*(sin(X*1.4+Z*.45)+sin(Z*1.7-X*.8)),0,3)
	install_baked(data,true)

func _cell(x:int,z:int)->int:
	return z*baked.nx+x

func _quad(vertices:PackedVector3Array,normals:PackedVector3Array,colors:PackedColorArray,uvs:PackedVector2Array,uv2s:PackedVector2Array,indices:PackedInt32Array,points:Array[Vector3],normal:Vector3,tops:Array[float],cx:int,cz:int) -> void:
	var offset:=vertices.size()
	var sz:=Vector2(baked.nx,baked.nz)
	for i in range(4):
		var p:=points[i]
		vertices.append(p)
		normals.append(normal)
		colors.append(Color(tops[i],0,0,1))
		uvs.append((Vector2(cx,cz)+Vector2(.5,.5))/sz)
		uv2s.append(Vector2(p.x,p.z)/float(baked.spacing)/sz)
	for index in [0,1,2,0,2,3]:indices.append(offset+index)

func make_mesh() -> ArrayMesh:
	var vertices:=PackedVector3Array()
	var normals:=PackedVector3Array()
	var colors:=PackedColorArray()
	var uvs:=PackedVector2Array()
	var uv2s:=PackedVector2Array()
	var indices:=PackedInt32Array()
	var step:float=baked.spacing
	for z in baked.nz:
		for x in baked.nx:
			var k:=_cell(x,z)
			if not baked.exposed[k]:continue
			var y:float=baked.base[k]+.0006
			var a:=Vector3(x*step,y,z*step)
			var b:=a+Vector3(step,0,0)
			var c:=a+Vector3(step,0,step)
			var d:=a+Vector3(0,0,step)
			_quad(vertices,normals,colors,uvs,uv2s,indices,[a,b,c,d],Vector3.UP,[1.,1.,1.,1.],x,z)
			var edges: Array = [[a,b,Vector2i(0,-1),Vector3.FORWARD],[b,c,Vector2i(1,0),Vector3.RIGHT],[c,d,Vector2i(0,1),Vector3.BACK],[d,a,Vector2i(-1,0),Vector3.LEFT]]
			for edge in edges:
				var npos:=Vector2i(x,z)+Vector2i(edge[2])
				var continuous:=false
				if npos.x>=0 and npos.x<baked.nx and npos.y>=0 and npos.y<baked.nz:
					var j:=_cell(npos.x,npos.y)
					continuous=baked.exposed[j]!=0 and absf(baked.base[j]-baked.base[k])<.002
				if not continuous:
					_quad(vertices,normals,colors,uvs,uv2s,indices,[edge[0],edge[1],edge[1],edge[0]],edge[3],[0.,0.,1.,1.],x,z)
	var mesh:=ArrayMesh.new()
	if vertices.is_empty():return mesh
	var arr:=[];arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=vertices
	arr[Mesh.ARRAY_NORMAL]=normals
	arr[Mesh.ARRAY_COLOR]=colors
	arr[Mesh.ARRAY_TEX_UV]=uvs
	arr[Mesh.ARRAY_TEX_UV2]=uv2s
	arr[Mesh.ARRAY_INDEX]=indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
	return mesh

func install_baked(data:Dictionary, own:bool=false) -> bool:
	if _job>=0 or not data.has("ok") or not data.ok:return false
	baked=data.duplicate(true)
	mesh_node=get_node_or_null("DriftMesh") as MeshInstance3D
	if mesh_node==null:
		mesh_node=MeshInstance3D.new()
		mesh_node.name="DriftMesh"
		add_child(mesh_node)
		if own:mesh_node.owner=get_tree().edited_scene_root
	mesh_node.mesh=make_mesh()
	var min_y:=0.0
	var max_y:=0.0
	for k in baked.base.size():
		if baked.exposed[k]:
			min_y=minf(min_y,baked.base[k])
			max_y=maxf(max_y,baked.base[k])
	mesh_node.custom_aabb=AABB(Vector3(0,min_y-.01,0),Vector3(baked.nx*baked.spacing,max_y-min_y+2.1,baked.nz*baked.spacing))
	depth.resize(baked.nx*baked.nz);depth.fill(0);_volume=0.0
	_setup_textures()
	return true

func _depth_image(d:PackedFloat64Array)->Image:
	var values:=PackedFloat32Array(Array(d))
	return Image.create_from_data(baked.nx,baked.nz,false,Image.FORMAT_RF,values.to_byte_array())

func _setup_textures() -> void:
	var meta:=PackedFloat32Array();meta.resize(baked.base.size()*4)
	for i in baked.base.size():
		meta[i*4]=baked.base[i];meta[i*4+1]=baked.exposed[i];meta[i*4+2]=baked.present[i]
	conditions_tex=ImageTexture.create_from_image(Image.create_from_data(baked.nx,baked.nz,false,Image.FORMAT_RGBAF,meta.to_byte_array()))
	previous_tex=ImageTexture.create_from_image(_depth_image(depth))
	next_tex=ImageTexture.create_from_image(_depth_image(depth))
	material=ShaderMaterial.new();material.shader=preload("res://drift.gdshader")
	material.set_shader_parameter("conditions",conditions_tex)
	material.set_shader_parameter("previous_depth",previous_tex)
	material.set_shader_parameter("next_depth",next_tex)
	material.set_shader_parameter("spacing",float(baked.spacing))
	var tints: Array[Color]=[Color("#edf3fa"),Color("#c9a66f"),Color("#77746e"),Color("#9d6335")]
	var roughnesses: Array[float]=[.83,.96,.95,.98]
	material.set_shader_parameter("material_tint",tints[clampi(material_kind,0,3)])
	material.set_shader_parameter("roughness_value",roughnesses[clampi(material_kind,0,3)])
	material.set_shader_parameter("material_kind",material_kind)
	mesh_node.material_override=material

func apply_depth(next:PackedFloat64Array)->bool:
	if depth.size()!=next.size() or material==null or _blend<.99999:return false
	var volume:=0.0
	for k in next.size():
		if not is_finite(next[k]) or next[k]<0 or next[k]>max_depth+.000001 or (not baked.exposed[k] and next[k]!=0):return false
		volume+=next[k]
	_volume=volume*baked.spacing*baked.spacing
	# The previous texture is no longer sampled when a new update is accepted.
	return _upload_verified(next,PackedFloat32Array(Array(next)).to_byte_array())

func _upload_verified(next:PackedFloat64Array, bytes:PackedByteArray)->bool:
	if next.size()!=depth.size() or bytes.size()!=depth.size()*4:return false
	var old_tex:=previous_tex
	previous_tex=next_tex
	next_tex=old_tex
	upload_image=Image.create_from_data(baked.nx,baked.nz,false,Image.FORMAT_RF,bytes)
	next_tex.update(upload_image)
	depth=next
	_blend=0.0
	material.set_shader_parameter("previous_depth",previous_tex)
	material.set_shader_parameter("next_depth",next_tex)
	material.set_shader_parameter("interpolation",0.0)
	return true

func set_blend(value:float)->void:
	_blend=clampf(value,0,1)
	material.set_shader_parameter("interpolation",_blend)

func start_simulation()->bool:
	if Engine.is_editor_hint() or material==null or not ClassDB.class_exists("MathdotDriftField"):
		last_error="Baked surface and linked Mathdot required."
		return false
	_solver=ClassDB.instantiate("MathdotDriftField")
	enabled=true
	_elapsed=tick
	set_process(true)
	return true

func queue_trench(world_position:Vector3,radius:float,amount:float,direction:Vector3=Vector3.ZERO,aspect:float=1.6)->bool:
	if not enabled or pending.size()>=64 or not is_finite(radius) or not is_finite(amount) or not is_finite(aspect) or aspect<1 or aspect>2.5 or radius<=0 or radius>2 or amount<0 or amount>2 or not world_position.is_finite() or not direction.is_finite():
		last_error="Invalid, disabled or full trench queue."
		return false
	var p:=to_local(world_position)
	var x:=floori(p.x/baked.spacing);var z:=floori(p.z/baked.spacing)
	if x<0 or x>=baked.nx or z<0 or z>=baked.nz:
		last_error="Trench outside field."
		return false
	var k:=_cell(x,z)
	if not baked.exposed[k] or absf(p.y-baked.base[k]-depth[k])>.75:
		last_error="Trench does not contact selected exposed layer."
		return false
	var d:=global_transform.basis.inverse()*direction
	pending.append({"position":Vector2(p.x,p.z),"radius":radius,"amount":amount,"direction":Vector2(d.x,d.z),"aspect":aspect})
	return true

func _compute(solver:RefCounted,grid:Dictionary,old:PackedFloat64Array,params:Dictionary,commands:Array[Dictionary])->void:
	var r:Dictionary=solver.update_field(grid,old,params,commands)
	if r.get("ok",false):r["rf_bytes"]=PackedFloat32Array(Array(r.depth)).to_byte_array()
	_mutex.lock();_worker_result=r;_mutex.unlock()

func _process(delta:float)->void:
	if not enabled:
		if _job>=0 and not WorkerThreadPool.is_task_completed(_job):return
		if _job>=0:
			WorkerThreadPool.wait_for_task_completion(_job);_job=-1
		last_error="Simulation disabled; pending commands retained; uncommitted worker result discarded."
		set_process(false)
		return
	if _blend<1:
		set_blend(minf(1.,_blend+delta/tick))
		if _blend<1:return
	if _job>=0:
		if not WorkerThreadPool.is_task_completed(_job):return
		WorkerThreadPool.wait_for_task_completion(_job);_job=-1
		_mutex.lock();var r:=_worker_result;_worker_result={};_mutex.unlock()
		last_result=r
		if r.get("ok",false):_volume=r.after
		_elapsed=tick
		if not r.get("ok",false) or not _upload_verified(r.get("depth",PackedFloat64Array()),r.get("rf_bytes",PackedByteArray())):
			last_error="Worker refused update; retained previous state."
			enabled=false
		return
	_elapsed+=delta
	if _elapsed<tick:return
	if precipitation<=0.0 and _volume<=0.0 and pending.is_empty():return
	_elapsed=0
	var params={"dt":tick,"precip":precipitation,"melt":melt,"blow":blow,"wind_x":wind.x,"wind_z":wind.y,"slide":slide,"repose":repose,"wind_move":wind_move,"max_depth":max_depth}
	var commands:=pending.duplicate(true);pending.clear()
	_job=WorkerThreadPool.add_task(_compute.bind(_solver,baked,depth,params,commands))

func _exit_tree()->void:
	# Bounded pure numeric job; join only when node is being removed, not per frame.
	if _job>=0:
		WorkerThreadPool.wait_for_task_completion(_job)
		_job=-1
