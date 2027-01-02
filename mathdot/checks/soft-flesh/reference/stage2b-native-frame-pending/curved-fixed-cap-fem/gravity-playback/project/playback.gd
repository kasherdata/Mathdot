extends Node3D
## Stock official Godot visual replay of exact accepted N4 CPU FEM gravity traces.
const BASE_META:="res://trace.json"
const WIDTH:=1217
const COUNT:=120
const N:=405
const FACES:=512
const CASES:=["nh_lean","linear_lean","nh_inverted","linear_inverted"]
var meta:Dictionary
var pad:MeshInstance3D
var mounted:Node3D
var camera:Camera3D
var stamp:Label
var faces:PackedInt32Array
var cap:PackedInt32Array
var rest:PackedVector3Array
func need(ok:bool,message:String)->bool:
	if not ok:
		push_error("CPU_FEM_GRAVITY_PLAYBACK_REFUSED "+message)
		get_tree().quit(2)
	return ok
func v3(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==1 and (args[0]=="check" or args[0] in CASES),"expected -- check|nh_lean|linear_lean|nh_inverted|linear_inverted"):return
	var mode:=args[0]
	meta=JSON.parse_string(FileAccess.get_file_as_string(BASE_META))
	if not need(meta["frames_per_case"]==COUNT and meta["vertex_count"]==N and meta["face_count"]==FACES and meta["record_width"]==WIDTH,"trace schema"):return
	for f in meta["boundary"]:
		for i in [0,2,1]:faces.append(int(f[i])) # outward clockwise for Godot
	for v in meta["rest_positions"]:rest.append(v3(v))
	for i in meta["cap"]:cap.append(int(i))
	if not need(rest.size()==N and cap.size()==81 and faces.size()==FACES*3,"boundary size"):return
	if mode!="check":
		if not need(Engine.get_version_info()["hash"]=="6b1d9928daae3867beddb1110a99468b4b09cf34" and Engine.get_version_info()["build"]=="official","exact official stock Godot"):return
		if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","actual display Forward+ Vulkan mandatory"):return
		setup_scene()
	var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if mode!="check":
		if not need(not output.is_empty() and output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK and DirAccess.get_files_at(output).is_empty(),"fresh output"):return
	var keys:Array=CASES if mode=="check" else [mode]
	for key in keys:
		if not await replay_case(key,mode!="check",output):return
	get_tree().quit(0)
func display_rotation(key:String)->Basis:
	# Matrix maps source X/Y/Z to world, not an invented mount movement.
	# Tangential local +X gravity -> down, cap normal local +Z -> world +X.
	# Inverted local +Z gravity -> down, cap normal local +Z -> world -Y.
	if key.ends_with("_lean"):return Basis(Vector3.DOWN,Vector3(0,0,-1),Vector3.RIGHT)
	return Basis(Vector3.RIGHT,Vector3(0,0,1),Vector3.DOWN)
func replay_case(key:String,capture:bool,output:String)->bool:
	var case:Dictionary=meta["cases"][key]
	var rot:=display_rotation(key)
	var Rrows:Array=case["source_to_world_rows"]
	for i in 3:
		for j in 3:
			if not need(rot[j][i]==float(Rrows[i][j]),"exact signed-permutation display basis"):return false
	if not need(rot.determinant()==1 and rot.is_equal_approx(rot.orthonormalized()) and (rot*v3(case["gravity_local_m_s2"])).is_equal_approx(Vector3.DOWN*9.81) and rot*Vector3(0,0,1)==v3(case["mount_normal_world"]),"display gravity/orientation"):return false
	if capture:mounted.basis=rot
	var path:="res://"+key+".bin"
	var data:=FileAccess.open(path,FileAccess.READ)
	if not need(data!=null and data.get_length()==COUNT*WIDTH*8 and FileAccess.get_sha256(path)==case["packed_sha256"],"packed data identity"):return false
	data.big_endian=false
	var max_upload_error:=0.0
	var max_cap_delta:=0.0
	var min_z:=0.0
	var written:Array=[]
	for i in COUNT:
		var step:=data.get_double();var t:=data.get_double()
		if not need(step==i+1 and absf(t-step/60)<1e-12,"frame source identity"):return false
		var verts:=PackedVector3Array()
		for j in N:
			var x:=data.get_double();var y:=data.get_double();var z:=data.get_double()
			var v:=Vector3(x,y,z)
			if not need(v.is_finite(),"finite vertex"):return false
			max_upload_error=maxf(max_upload_error,maxf(absf(v.x-x),maxf(absf(v.y-y),absf(v.z-z))))
			min_z=minf(min_z,z);verts.append(v)
		for j in cap:max_cap_delta=maxf(max_cap_delta,verts[j].distance_to(rest[j]))
		var mesh:=mesh_from_positions(verts)
		if not need(mesh!=null,"valid boundary triangles"):return false
		var stored:PackedVector3Array=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		if not need(stored==verts,"mesh upload readback"):return false
		if capture:
			pad.mesh=mesh
			var model_label:="NONLINEAR Neo-Hookean" if key.begins_with("nh_") else "LINEAR control"
			var load_label:="90 deg tangential gravity" if key.ends_with("_lean") else "inverted, outward normal gravity"
			stamp.text="OFFICIAL GODOT 4.8 | CPU FEM PLAYBACK | %s | %s\nSource step %03d / %03d | %.3f s | Gravity down | 60 Hz recorded samples, not engine simulation"%[model_label,load_label,i+1,COUNT,t]
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im:=get_viewport().get_texture().get_image()
			var name:="frame_%04d.png"%i
			var file:=output.path_join(name)
			if not need(im!=null and not im.is_empty() and im.get_size()==Vector2i(960,540) and not FileAccess.file_exists(file) and im.save_png(file)==OK,"actual viewport write"):return false
			written.append({"source_step":int(step),"time_s":t,"filename":name,"sha256":FileAccess.get_sha256(file)})
	if not need(data.get_position()==data.get_length() and max_upload_error<=1e-8 and max_cap_delta==0 and min_z>=0,"numeric identity"):return false
	if capture:
		var result:={"scope":"official stock Godot 4.8 actual CPU FEM recorded playback, not native Mathdot solver nor real-time performance","engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"case":key,"case_metadata":case,"fps":60,"frame_count":COUNT,"dimensions":[960,540],"camera_position":[camera.position.x,camera.position.y,camera.position.z],"camera_size":camera.size,"camera_target":[0,-.012,0],"max_upload_error_m":max_upload_error,"max_cap_delta_m":max_cap_delta,"min_local_z_m":min_z,"frames":written}
		var f:=FileAccess.open(output.path_join("motion.json"),FileAccess.WRITE)
		if not need(f!=null,"manifest write"):return false
		f.store_string(JSON.stringify(result,"\t"));f.close()
	print("CPU_FEM_GRAVITY_PLAYBACK_CHECK case=",key," frames=",COUNT," vertices=",N," coordinate_error=",max_upload_error," cap_delta=",max_cap_delta," min_z=",min_z)
	return true
func mesh_from_positions(verts:PackedVector3Array)->ArrayMesh:
	var normals:=PackedVector3Array();normals.resize(N)
	for i in range(0,faces.size(),3):
		var a:=faces[i];var b:=faces[i+1];var c:=faces[i+2]
		var n:=(verts[c]-verts[a]).cross(verts[b]-verts[a])
		if not n.is_finite() or n.length_squared()<1e-16:return null
		normals[a]+=n;normals[b]+=n;normals[c]+=n
	for i in N:
		if normals[i].length_squared()>0:normals[i]=normals[i].normalized()
	var arrays:Array=[];arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts;arrays[Mesh.ARRAY_NORMAL]=normals;arrays[Mesh.ARRAY_INDEX]=faces
	var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh
func matte(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=c;m.roughness=.78;return m
func setup_scene():
	var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.075,.082,.09)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.85,.85,.85);env.ambient_light_energy=.42
	var world:=WorldEnvironment.new();world.environment=env;add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-40,0);sun.light_energy=.9;sun.shadow_enabled=true;add_child(sun)
	var fill:=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-25,135,0);fill.light_energy=.3;add_child(fill)
	mounted=Node3D.new();add_child(mounted)
	pad=MeshInstance3D.new();pad.material_override=matte(Color(.60,.60,.60));mounted.add_child(pad)
	# Fixed cap plane z=0. Visual mount extends behind the exact physical plane.
	var mount:=MeshInstance3D.new()
	var b:=BoxMesh.new();b.size=Vector3(.17,.17,.02)
	mount.mesh=b;mount.position=Vector3(0,0,-.01);mount.material_override=matte(Color(.29,.29,.29));mounted.add_child(mount)
	# Same world camera, light, scale, and target for all four cases.
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.23
	camera.near=.01;camera.far=3;add_child(camera)
	camera.position=Vector3(.10,-.012,.47);camera.look_at(Vector3(0,-.012,0));camera.current=true
	var layer:=CanvasLayer.new();add_child(layer)
	stamp=Label.new();stamp.position=Vector2(14,8);stamp.add_theme_font_size_override("font_size",15);stamp.add_theme_color_override("font_color",Color.WHITE);layer.add_child(stamp)
