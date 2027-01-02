extends Node3D
## Exact side compression source replay. One CPU-solved right pad, reflected left only.
const META:="res://trace.json"
const WIDTH:=1218
const N:=405
const FACES:=512
var meta:Dictionary
var right_pad:MeshInstance3D
var left_pad:MeshInstance3D
var right_plate:MeshInstance3D
var left_plate:MeshInstance3D
var camera:Camera3D
var stamp:Label
var faces_right:PackedInt32Array
var faces_left:PackedInt32Array
var cap:PackedInt32Array
var rest:PackedVector3Array
func need(ok:bool,message:String)->bool:
	if not ok:
		push_error("SIDE_CPU_FEM_PLAYBACK_REFUSED "+message)
		get_tree().quit(2)
	return ok
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	if not need(args.size()==1 and args[0] in ["check","strong","weak"],"expected -- check|strong|weak"):return
	var mode:=args[0]
	meta=JSON.parse_string(FileAccess.get_file_as_string(META))
	if not need(meta["record_width"]==WIDTH and meta["vertex_count"]==N and meta["face_count"]==FACES and meta["fps"]==60,"source schema"):return
	for v in meta["rest_positions"]:rest.append(Vector3(v[0],v[1],v[2]))
	for f in meta["boundary"]:
		# Source rotation (x,y,z)->(x,z,-y) preserves orientation. Godot uses
		# clockwise front face; reflection on left reverses winding again.
		for i in [0,2,1]:faces_right.append(int(f[i]))
		for i in [0,1,2]:faces_left.append(int(f[i]))
	for i in meta["cap"]:cap.append(int(i))
	if not need(rest.size()==N and faces_right.size()==FACES*3 and faces_left.size()==FACES*3 and cap.size()==81,"source geometry"):return
	if mode!="check":
		if not need(Engine.get_version_info()["hash"]=="6b1d9928daae3867beddb1110a99468b4b09cf34" and Engine.get_version_info()["build"]=="official","pinned official Godot 4.8"):return
		if not need(RenderingServer.get_current_rendering_method()=="forward_plus" and RenderingServer.get_current_rendering_driver_name()=="vulkan" and DisplayServer.get_name().to_lower()!="headless","displayed Forward+ Vulkan"):return
		setup_scene()
	var output:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if mode!="check":
		if not need(not output.is_empty() and output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output)==OK and DirAccess.get_files_at(output).is_empty(),"fresh output"):return
	var keys:Array=["strong","weak"] if mode=="check" else [mode]
	for key in keys:
		if not await replay_case(key,mode!="check",output):return
	get_tree().quit(0)
func replay_case(key:String,capture:bool,output:String)->bool:
	var case:Dictionary=meta["cases"][key]
	var count:int=case["source_frame_count"]
	var path:="res://"+key+".bin"
	var data:=FileAccess.open(path,FileAccess.READ)
	if not need(data!=null and count==(252 if key=="strong" else 960) and data.get_length()==count*WIDTH*8 and FileAccess.get_sha256(path)==case["packed_sha256"],"data identity"):return false
	var center:float=case["center_m"]
	var slip:float=case["cap_slip_per_axis_m"]
	var max_upload_error:=0.0
	var max_wrong:=0.0
	var max_slip:=0.0
	var max_cap_plane:=0.0
	var max_normal_mirror_error:=0.0
	var written:Array=[]
	data.big_endian=false
	for i in count:
		var step:=data.get_double();var t:=data.get_double();var side:=data.get_double()
		if not need(step==i+1 and absf(t-step/60)<1e-12 and side>=.0676-1e-12 and side<=.1372+1e-12,"source time/plates"):return false
		var rv:=PackedVector3Array();var lv:=PackedVector3Array()
		for j in N:
			var x:=data.get_double();var y:=data.get_double();var z:=data.get_double()
			var world_x:=x+center
			var v:=Vector3(world_x,z,-y)
			var mirror:=Vector3(-v.x,v.y,v.z)
			if not need(v.is_finite() and mirror.is_finite(),"finite reflected vertex"):return false
			max_upload_error=maxf(max_upload_error,maxf(absf(v.x-world_x),maxf(absf(v.y-z),absf(v.z+y))))
			max_wrong=maxf(max_wrong,maxf(-world_x,maxf(world_x-side,maxf(absf(y)-.125,maxf(-z,z-.125)))))
			if j in cap:
				max_slip=maxf(max_slip,maxf(absf(x-rest[j].x),absf(y-rest[j].y)))
				max_cap_plane=maxf(max_cap_plane,absf(z))
			rv.append(v);lv.append(mirror)
		var rm:=mesh_from_positions(rv,faces_right)
		var lm:=mesh_from_positions(lv,faces_left)
		if not need(rm!=null and lm!=null and rm.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]==rv and lm.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]==lv,"reflected mesh surface readback"):return false
		# Correct mirror normals after opposite winding, including both owner skins.
		var rn:PackedVector3Array=rm.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
		var ln:PackedVector3Array=lm.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
		for j in N:
			max_normal_mirror_error=maxf(max_normal_mirror_error,ln[j].distance_to(Vector3(-rn[j].x,rn[j].y,rn[j].z)))
			if not need(max_normal_mirror_error<2e-4,"mirror normal/winding "+str(max_normal_mirror_error)):return false
		if capture:
			right_pad.mesh=rm;left_pad.mesh=lm
			right_plate.position.x=side+.01;left_plate.position.x=-side-.01
			var title:="STRONG (8.0) | dome stretch fails" if key=="strong" else "WEAK (0.2) | cap edge stretch fails; slow settling"
			stamp.text="OFFICIAL GODOT 4.8 | CPU FEM MIRRORED REPLAY | %s\nStep %03d / %03d | %.3f s | plate inner x +/- %.1f mm | skin max %.3f x\nAlternative 1.10R per-axis slide (not 0.50R) | right solved, left reflected | not native physics"%[title,i+1,count,t,side*1000,float(case["frame_skin_edge_max"][i])]
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im:=get_viewport().get_texture().get_image()
			var name:="frame_%04d.png"%i;var file:=output.path_join(name)
			if not need(im!=null and not im.is_empty() and im.get_size()==Vector2i(960,540) and not FileAccess.file_exists(file) and im.save_png(file)==OK,"actual viewport frame"):return false
			written.append({"source_step":int(step),"time_s":t,"plate_side_m":side,"filename":name,"sha256":FileAccess.get_sha256(file)})
	if not need(data.get_position()==data.get_length() and max_upload_error<=1e-8 and max_cap_plane==0 and max_wrong<=1e-12 and max_slip<=slip+1e-8,"source coordinate/constraint identity"):return false
	if capture:
		var result:={"scope":"official stock Godot 4.8 actual CPU FEM mirrored replay, no native Mathdot physics or real-time FPS","engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"display":DisplayServer.get_name(),"case":key,"anchor":case["anchor"],"slip_per_axis_m":slip,"packed_sha256":case["packed_sha256"],"fps":60,"frame_count":count,"dimensions":[960,540],"camera_position":[camera.position.x,camera.position.y,camera.position.z],"camera_size":camera.size,"camera_target":[0,.05,0],"max_upload_error_m":max_upload_error,"max_mirror_normal_readback_error":max_normal_mirror_error,"max_cap_plane_m":max_cap_plane,"max_wrong_side_m":max_wrong,"max_per_axis_slide_m":max_slip,"frames":written}
		var f:=FileAccess.open(output.path_join("motion.json"),FileAccess.WRITE)
		if not need(f!=null,"manifest write"):return false
		f.store_string(JSON.stringify(result,"\t"));f.close()
	print("SIDE_CPU_FEM_PLAYBACK_CHECK case=",key," frames=",count," two_pads=",N*2," upload_error=",max_upload_error," cap_plane=",max_cap_plane," wrong_side=",max_wrong," slide=",max_slip," normal_mirror_error=",max_normal_mirror_error)
	return true
func mesh_from_positions(verts:PackedVector3Array,faces:PackedInt32Array)->ArrayMesh:
	var normals:=PackedVector3Array();normals.resize(N)
	for i in range(0,faces.size(),3):
		var a:=faces[i];var b:=faces[i+1];var c:=faces[i+2]
		var n:=(verts[c]-verts[a]).cross(verts[b]-verts[a])
		if not n.is_finite() or n.length_squared()<1e-16:return null
		normals[a]+=n;normals[b]+=n;normals[c]+=n
	for i in N:
		if normals[i].length_squared()>0:normals[i]=normals[i].normalized()
	var arrays:Array=[];arrays.resize(Mesh.ARRAY_MAX);arrays[Mesh.ARRAY_VERTEX]=verts;arrays[Mesh.ARRAY_NORMAL]=normals;arrays[Mesh.ARRAY_INDEX]=faces
	var m:=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays);return m
func matte(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=c;m.roughness=.78;return m
func box(size:Vector3,pos:Vector3,material:StandardMaterial3D)->MeshInstance3D:
	var n:=MeshInstance3D.new();var b:=BoxMesh.new();b.size=size;n.mesh=b;n.position=pos;n.material_override=material;add_child(n);return n
func setup_scene():
	var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.075,.082,.09)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.85,.85,.85);env.ambient_light_energy=.42
	var world:=WorldEnvironment.new();world.environment=env;add_child(world)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35,-40,0);sun.light_energy=.9;sun.shadow_enabled=true;add_child(sun)
	var fill:=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-25,135,0);fill.light_energy=.3;add_child(fill)
	var mat:=matte(Color(.60,.60,.60))
	right_pad=MeshInstance3D.new();right_pad.material_override=mat;add_child(right_pad)
	left_pad=MeshInstance3D.new();left_pad.material_override=mat;add_child(left_pad)
	# Actual source holder XY bounds ±.25; only illustrative thickness below plane.
	box(Vector3(.5,.01,.5),Vector3(0,-.005,0),matte(Color(.29,.29,.29)))
	var pm:=matte(Color(.42,.42,.42))
	# Exact finite plates: x thickness .02; source y ±.125; source z 0...125.
	right_plate=box(Vector3(.02,.125,.25),Vector3(.1472,.0625,0),pm)
	left_plate=box(Vector3(.02,.125,.25),Vector3(-.1472,.0625,0),pm)
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=.32;camera.near=.01;camera.far=3;add_child(camera)
	# Zero horizontal camera yaw means solid plates do not obscure the pad gap.
	camera.position=Vector3(0,.17,.48);camera.look_at(Vector3(0,.05,0));camera.current=true
	var layer:=CanvasLayer.new();add_child(layer)
	stamp=Label.new();stamp.position=Vector2(14,8);stamp.add_theme_font_size_override("font_size",15);stamp.add_theme_color_override("font_color",Color.WHITE);layer.add_child(stamp)
