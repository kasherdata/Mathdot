extends SceneTree
const ANCHOR := Vector3(0.3282850674645881,-0.3247597903736583,0.8869949227792842)
const RIGHT := Vector3(0.7032794192004101,0.7109135380122773,0.0)
const UP_ANCHOR := Vector3(-0.6305766987519476,0.6238052741259276,0.46177917554148284)
const MODES := ["glossy","metal-glossy","artist-fit","native-refract","simple-refract","dynamic","mask"]
const SIZES := [4,8,16,32,64,128,256]
var meta: ImageTexture
var hdr: ImageTexture
var root3d: Node3D
var gem: MeshInstance3D
var camera: Camera3D
var world_env: Environment
func _initialize() -> void:
	call_deferred("_start")
func env_mean(style: int) -> Vector3:
	var p := 30.0 if style == 0 else 14.0
	var q := 110.0 if style == 0 else 22.0
	return Vector3(.1,.12,.15)+Vector3(7.4,7.1,6.4)/(2.0*(p+1.0))+Vector3(3.4,3.9,4.7)/(2.0*(q+1.0))+Vector3(.48,1.5,2.7)/36.0
func make_hdr(style: int) -> ImageTexture:
	var img := Image.create(1024,512,false,Image.FORMAT_RGBF)
	var axes := [Vector3(-.8,-.4,1).normalized(),Vector3(.98,-.2,.48).normalized(),Vector3(-.2,1,.18).normalized()]
	var powers := [30.0 if style==0 else 14.0,110.0 if style==0 else 22.0,17.0]
	var colors := [Vector3(7.4,7.1,6.4),Vector3(3.4,3.9,4.7),Vector3(.48,1.5,2.7)]
	for j in 512:
		var phi := (float(j)+.5)*PI/512.0
		for i in 1024:
			var theta := (float(i)+.5)*TAU/1024.0
			# Native Godot sky uses atan(x,-z) wrapped [0,2pi).
			var d := Vector3(sin(theta)*sin(phi),cos(phi),-cos(theta)*sin(phi))
			var c := Vector3(.10,.12,.15)
			for k in 3:
				c += colors[k]*pow(maxf(0.0,d.dot(axes[k])),powers[k])
			img.set_pixel(i,j,Color(minf(c.x,12.5),minf(c.y,12.5),minf(c.z,12.5)))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
func load_meta() -> bool:
	var raw := FileAccess.get_file_as_bytes("res://metadata-rgba32f.raw")
	if raw.size()!=1048576:
		push_error("missing exact Tao metadata payload")
		return false
	var img := Image.create_from_data(256,256,false,Image.FORMAT_RGBAF,raw)
	if img.is_empty() or img.get_data()!=raw or img.has_mipmaps():
		push_error("metadata Image readback mismatch")
		return false
	var hits := 0
	var bad := 0
	for y in 256:
		for x in 256:
			var c := img.get_pixel(x,y)
			if c.r<0.0:
				continue
			hits+=1
			if c.r>65535.0 or c.b<0.0 or c.b>65535.0 or c.r!=floor(c.r) or c.b!=floor(c.b) or c.g<0.0 or c.a<0.0 or c.g+c.a>1.00000012:
				bad+=1
	if hits!=26334 or bad!=0:
		push_error("metadata numerical validity mismatch: %s hits %s bad" % [hits,bad])
		return false
	meta=ImageTexture.create_from_image(img)
	print("META exact CPU image readback: ",raw.size()," bytes, ",hits," valid, ",bad," bad, format ",img.get_format(),", mips ",img.has_mipmaps())
	return meta!=null
func mesh_cut() -> ArrayMesh:
	var data: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://cut.json"))
	var p:=PackedVector3Array()
	var n:=PackedVector3Array()
	for x in data.positions: p.append(Vector3(x[0],x[1],x[2]))
	for x in data.normals: n.append(Vector3(x[0],x[1],x[2]))
	var a:Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=p
	a[Mesh.ARRAY_NORMAL]=n
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return mesh
func standard(mode: String) -> StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=Color(.65,.78,.93)
	m.roughness=.055
	m.metallic=.05
	m.metallic_specular=1.0
	if mode=="metal-glossy":
		m.albedo_color=Color(.77,.87,.96)
		m.metallic=.82
		m.roughness=.045
	elif mode=="native-refract":
		m.albedo_color=Color(.70,.84,.95,.42)
		m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		m.refraction_enabled=true
		m.refraction_scale=.025
	elif mode=="mask":
		m.albedo_color=Color.WHITE
		m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	return m
func sky_style(style:int) -> void:
	hdr=make_hdr(style)
	var sky:=Sky.new()
	var mat:=PanoramaSkyMaterial.new()
	mat.panorama=hdr
	sky.sky_material=mat
	world_env.sky=sky
func create_scene(style:int) -> void:
	root3d=Node3D.new()
	get_root().add_child(root3d)
	world_env=Environment.new()
	world_env.background_mode=Environment.BG_COLOR
	world_env.background_color=Color(.045,.055,.075)
	world_env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	world_env.ambient_light_energy=1.0
	world_env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	world_env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	sky_style(style)
	var we:=WorldEnvironment.new()
	we.environment=world_env
	root3d.add_child(we)
	gem=MeshInstance3D.new()
	gem.mesh=mesh_cut()
	root3d.add_child(gem)
	camera=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.near=.05
	camera.far=30.
	root3d.add_child(camera)
	camera.current=true
func camera_dir(off:float) -> Vector3:
	var theta:=.48+deg_to_rad(off)
	return Vector3(sin(theta)*cos(-.78),sin(theta)*sin(-.78),cos(theta))
func admitted(off:float,patch:int,_experimental:bool,authored_sky:bool) -> bool:
	# CPU selection: exact cut/orthographic/identity transform explicitly authored.
	# no automatic environmental classification.
	var max_deg:=.000001 # exact anchor only; experimental motion refused
	return authored_sky and patch>=128 and camera.projection==Camera3D.PROJECTION_ORTHOGONAL and gem.transform.is_equal_approx(Transform3D.IDENTITY) and absf(off)<=max_deg
func setup(mode:String,patch:int,off:float,style:int,experimental:bool,authored_sky:bool) -> void:
	var cv:=camera_dir(off)
	camera.position=cv*5.0
	camera.look_at(Vector3.ZERO,UP_ANCHOR)
	camera.size=720.0*2.6/float(patch)
	var chosen:=mode
	if mode=="dynamic" and not admitted(off,patch,experimental,authored_sky):
		chosen="glossy"
	if chosen=="dynamic":
		var m:=ShaderMaterial.new()
		m.shader=load("res://dynamic_exit.gdshader")
		m.set_shader_parameter("exit_meta",meta)
		m.set_shader_parameter("env_map",hdr)
		m.set_shader_parameter("env_mean",env_mean(style))
		m.set_shader_parameter("current_cam",cv)
		gem.material_override=m
	elif chosen=="simple-refract" or chosen=="artist-fit":
		var m:=ShaderMaterial.new()
		m.shader=load("res://artist_fit.gdshader" if chosen=="artist-fit" else "res://simple_refract.gdshader")
		m.set_shader_parameter("env_map",hdr)
		gem.material_override=m
	else:
		gem.material_override=standard(chosen)
	if chosen=="mask":
		world_env.background_color=Color.BLACK
		world_env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	var lo:=Vector2(INF,INF)
	var hi:=Vector2(-INF,-INF)
	var a:=gem.mesh.surface_get_arrays(0)
	for p in a[Mesh.ARRAY_VERTEX]:
		var q:=camera.unproject_position(p)
		lo=lo.min(q)
		hi=hi.max(q)
	print("SETUP ",JSON.stringify({"requested":mode,"chosen":chosen,"patch_px":patch,"actual_extent_px":str(hi-lo),"offset_deg":off,"style":style,"experimental":experimental,"authored_sky":authored_sky,"triangles":a[Mesh.ARRAY_VERTEX].size()/3}))
func _start() -> void:
	var args:=OS.get_cmdline_user_args()
	var mode: String=args[0] if args.size()>0 else "dynamic"
	var patch: int=int(args[1]) if args.size()>1 else 256
	var off:float=float(args[2]) if args.size()>2 else 0.0
	var style:int=int(args[3]) if args.size()>3 else 0
	var experimental:bool=args.size()>4 and args[4]=="experimental"
	var authored_sky:bool=not (args.size()>5 and args[5]=="unapproved")
	var out:String=args[6] if args.size()>6 else "res://captures"
	if mode not in MODES or patch not in SIZES or style not in [0,1]:
		quit(2)
		return
	if not load_meta():
		quit(3)
		return
	get_root().size=Vector2i(1280,720)
	create_scene(style)
	setup(mode,patch,off,style,experimental,authored_sky)
	print("DEVICE ",RenderingServer.get_video_adapter_name()," / ",RenderingServer.get_video_adapter_vendor()," / ",RenderingServer.get_video_adapter_api_version()," method ",RenderingServer.get_current_rendering_method())
	if DisplayServer.get_name()=="headless":
		# Actual dummy backend can verify scene and CPU Image, not GPU shader compilation.
		for j in 2: await process_frame
		print("HEADLESS native scene only, no raster result")
		quit(0)
		return
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	for i in 12:
		await process_frame
		await RenderingServer.frame_post_draw
	var im:=get_root().get_texture().get_image()
	if im==null or im.get_width()!=1280 or im.get_height()!=720:
		quit(4)
		return
	var path:=out.path_join("%s-%d-%.3f-%d-%s.png" % [mode,patch,off,style,str(experimental)])
	quit(0 if im.save_png(path)==OK else 5)
