extends Node3D
## Exact fixed-cap CPU FEM recorded positions, no native simulation, no interpolation.
const BASE_TRACE:="res://trace_f64.bin"
const BASE_META:="res://trace.json"
const WIDTH:=1218
const COUNT:=252
const N:=405
const FACES:=512
var meta:Dictionary
var data:FileAccess
var pad:MeshInstance3D
var plate:MeshInstance3D
var camera:Camera3D
var stamp:Label
var body_material:StandardMaterial3D
var faces:PackedInt32Array
var cap:PackedInt32Array
var rest:PackedVector3Array
var max_upload_error:=0.0
var max_cap_delta:=0.0
var max_penetration:=0.0
var written:Array=[]
func need(ok:bool,message:String)->bool:
	if not ok:
		push_error("CPU_FEM_PLAYBACK_REFUSED "+message)
		get_tree().quit(2)
	return ok
func v3(v:Array)->Vector3:
	# Proper rotation from CPU (x,y,z) to Godot (x,z,-y); preserves handedness.
	return Vector3(float(v[0]),float(v[2]),-float(v[1]))
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==1 and args[0] in ["check","side","close"],"expected -- check|side|close"):return
	var mode:=args[0]
	meta=JSON.parse_string(FileAccess.get_file_as_string(BASE_META))
	data=FileAccess.open(BASE_TRACE,FileAccess.READ)
	if not need(data!=null and meta.get("scope","").begins_with("CPU FEM playback") and meta["frame_count"]==COUNT and meta["vertex_count"]==N and meta["face_count"]==FACES and meta["record_width"]==WIDTH,"trace header"):return
	if not need(data.get_length()==COUNT*WIDTH*8 and FileAccess.get_sha256(BASE_TRACE)==meta["packed_sha256"],"packed bytes/hash"):return
	data.big_endian=false
	for f in meta["boundary"]:
		if not need(f.size()==3,"face"):return
		for i in [0,2,1]:faces.append(int(f[i])) # Godot clockwise outward
	for v in meta["rest_positions"]:rest.append(v3(v))
	for i in meta["cap"]:cap.append(int(i))
	if not need(rest.size()==N and cap.size()==81 and faces.size()==FACES*3,"mesh/cap size"):return
	if mode!="check":
		if not need(Engine.get_version_info()["hash"]=="6b1d9928daae3867beddb1110a99468b4b09cf34" and Engine.get_version_info()["build"]=="official","exact official stock Godot required"):return
		if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","actual displayed native Forward+ required"):return
		setup_scene(mode)
	var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if mode!="check":
		if not need(not output.is_empty() and output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK and DirAccess.get_files_at(output).is_empty(),"fresh absolute output"):return
	for i in COUNT:
		var step:=data.get_double()
		var t:=data.get_double()
		var h:=data.get_double()
		if not need(step==i+1 and absf(t-step/60.0)<1e-12 and h>=.04-1e-10 and h<=.067+1e-10,"frame identity"):return
		var verts:=PackedVector3Array()
		for j in N:
			var x:=data.get_double()
			var y:=data.get_double()
			var z:=data.get_double()
			var v:=Vector3(x,z,-y)
			if not need(v.is_finite(),"nonfinite vertex"):return
			max_upload_error=maxf(max_upload_error,maxf(absf(v.x-x),maxf(absf(v.y-z),absf(v.z+y))))
			max_penetration=maxf(max_penetration,z-h)
			verts.append(v)
		for j in cap:max_cap_delta=maxf(max_cap_delta,verts[j].distance_to(rest[j]))
		var mesh:=mesh_from_positions(verts)
		if not need(mesh!=null,"boundary mesh"):return
		var arrays:=mesh.surface_get_arrays(0)
		var stored:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		if not need(stored==verts,"uploaded vertex readback changed"):return
		if mode!="check":
			pad.mesh=mesh
			# No movement invented: lower face exactly y = original CPU plate_bottom_z.
			plate.position.y=h+.01
			stamp.text="OFFICIAL GODOT 4.8   |   CPU FEM PLAYBACK   |   %s view   |   step %03d / %03d   |   t = %.3f s   |   plate bottom %.1f mm\nRecorded 60 Hz positions, not engine simulation or real-time speed"%[mode,i+1,COUNT,t,h*1000.0]
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im:=get_viewport().get_texture().get_image()
			var name:="frame_%04d.png"%i
			var path:=output.path_join(name)
			if not need(im!=null and not im.is_empty() and im.get_size()==Vector2i(960,540) and not FileAccess.file_exists(path) and im.save_png(path)==OK,"actual viewport frame"):return
			written.append({"source_step":int(step),"time_s":t,"plate_bottom_m":h,"filename":name,"sha256":FileAccess.get_sha256(path)})
	if not need(data.get_position()==data.get_length() and max_upload_error<=1e-8 and max_cap_delta==0 and max_penetration<=1e-12,"numeric playback identity"):return
	if mode!="check":
		var result:={"scope":"CPU FEM recorded position playback, actual official stock Godot 4.8 viewport images only; not linked Mathdot solver, real-time performance or interpolated animation","engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"camera_mode":mode,"camera_position":[camera.position.x,camera.position.y,camera.position.z],"camera_size":camera.size,"frame_count":COUNT,"fps":60,"dimensions":[960,540],"packed_sha256":meta["packed_sha256"],"max_coordinate_upload_error_m":max_upload_error,"max_cap_delta_m":max_cap_delta,"max_wrong_side_m":max_penetration,"frames":written}
		var out:=FileAccess.open(output.path_join("motion.json"),FileAccess.WRITE)
		if not need(out!=null,"write manifest"):return
		out.store_string(JSON.stringify(result,"\t"));out.close()
	print("CPU_FEM_PLAYBACK_CHECK mode=",mode," frames=",COUNT," vertices=",N," coordinate_error=",max_upload_error," cap_delta=",max_cap_delta," penetration=",max_penetration)
	get_tree().quit(0)
func mesh_from_positions(verts:PackedVector3Array)->ArrayMesh:
	var normals:=PackedVector3Array()
	normals.resize(N)
	for i in range(0,faces.size(),3):
		var a:=faces[i];var b:=faces[i+1];var c:=faces[i+2]
		var n:=(verts[c]-verts[a]).cross(verts[b]-verts[a]) # outward; Godot clockwise
		if not n.is_finite() or n.length_squared()<1e-16:return null
		normals[a]+=n;normals[b]+=n;normals[c]+=n
	for i in N:
		if normals[i].length_squared()>0:normals[i]=normals[i].normalized()
	var arrays:Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_INDEX]=faces
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh
func matte(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=c
	m.roughness=.78
	return m
func box(dim:Vector3,pos:Vector3,mat:StandardMaterial3D)->MeshInstance3D:
	var node:=MeshInstance3D.new()
	var b:=BoxMesh.new();b.size=dim
	node.mesh=b;node.position=pos;node.material_override=mat
	add_child(node);return node
func setup_scene(mode:String):
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR;env.background_color=Color(.075,.082,.09)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(.85,.85,.85);env.ambient_light_energy=.42
	var world:=WorldEnvironment.new();world.environment=env;add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-40,0);sun.light_energy=.9;sun.shadow_enabled=true;add_child(sun)
	var fill:=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-25,135,0);fill.light_energy=.30;add_child(fill)
	pad=MeshInstance3D.new();pad.material_override=matte(Color(.60,.60,.60));add_child(pad)
	# Fixed cap is the physical boundary condition; this finite visual mount
	# marks the exact y=0 plane. Its dimensions are illustrative, not solved.
	box(Vector3(.17,.02,.17),Vector3(0,-.01,0),matte(Color(.29,.29,.29)))
	# Actual full finite rigid plate dimensions; CPU xy bounds [-.125,.125].
	plate=box(Vector3(.25,.02,.25),Vector3(0,.077,0),matte(Color(.42,.42,.42)))
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.205 if mode=="side" else .23
	camera.near=.01;camera.far=3;add_child(camera)
	camera.position=Vector3(.42,.035,0) if mode=="side" else Vector3(.34,.072,.32)
	camera.look_at(Vector3(0,.035,0));camera.current=true
	var layer:=CanvasLayer.new();add_child(layer)
	stamp=Label.new();stamp.position=Vector2(14,8)
	stamp.add_theme_font_size_override("font_size",16)
	stamp.add_theme_color_override("font_color",Color.WHITE)
	layer.add_child(stamp)
