extends SceneTree
const MODES = ["glossy", "metal-glossy", "native-refract-low", "native-refract-high", "simple-refract", "mask"]
const PIXELS = [4.0, 8.0, 16.0, 24.0, 32.0]
var gems: Array[MeshInstance3D] = []
var props: Array[Node3D] = []
var world_env: Environment
var key: DirectionalLight3D
var fill: DirectionalLight3D
var camera: Camera3D
var hdr: ImageTexture
var root3d: Node3D
func _initialize() -> void:
	call_deferred("_start")
func make_hdr() -> ImageTexture:
	var img := Image.create(512, 256, false, Image.FORMAT_RGBF)
	var axes := [Vector3(-0.8,-0.4,1).normalized(), Vector3(0.98,-0.2,0.48).normalized(), Vector3(-0.2,1,0.18).normalized()]
	var powers := [30.0,110.0,17.0]
	var colors := [Vector3(7.4,7.1,6.4), Vector3(3.4,3.9,4.7), Vector3(0.48,1.5,2.7)]
	for j in 256:
		var phi := (float(j)+0.5)*PI/256.0
		for i in 512:
			var theta := ((float(i)+0.5)/512.0-0.5)*TAU
			var d := Vector3(sin(theta)*sin(phi),cos(phi),cos(theta)*sin(phi))
			var c := Vector3(0.10,0.12,0.15)
			for k in 3:
				c += colors[k]*pow(maxf(0.0,d.dot(axes[k])),powers[k])
			img.set_pixel(i,j,Color(c.x,c.y,c.z))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
func mesh_cut() -> ArrayMesh:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://cut.json"))
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	for x in data.positions:
		p.append(Vector3(x[0],x[1],x[2]))
	for x in data.normals:
		n.append(Vector3(x[0],x[1],x[2]))
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = p
	a[Mesh.ARRAY_NORMAL] = n
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return mesh
func standard(color: Color, metallic: float, rough: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = rough
	mat.metallic_specular = 1.0
	return mat
func material(mode: String) -> Material:
	if mode == "glossy":
		return standard(Color(0.52,0.72,0.88),0.05,0.055)
	if mode == "metal-glossy":
		return standard(Color(0.77,0.87,0.96),0.82,0.045)
	if mode in ["native-refract-low","native-refract-high"]:
		var m := standard(Color(0.70,0.84,0.95,0.42),0.08,0.045)
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.refraction_enabled = true
		m.refraction_scale = 0.025 if mode == "native-refract-low" else 0.07
		return m
	if mode == "simple-refract":
		var sm := ShaderMaterial.new()
		sm.shader = load("res://simple.gdshader")
		sm.set_shader_parameter("env_map",hdr)
		return sm
	var flat := standard(Color.WHITE,0.0,1.0)
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return flat
func box(pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	var o := MeshInstance3D.new()
	o.mesh = b
	o.material_override = mat
	root3d.add_child(o)
	o.position = pos
	props.append(o)
	return o
func make_scene(mode: String) -> void:
	root3d = Node3D.new()
	get_root().add_child(root3d)
	hdr = make_hdr()
	var sky := Sky.new()
	var sky_mat := PanoramaSkyMaterial.new()
	sky_mat.panorama = hdr
	sky.sky_material = sky_mat
	world_env = Environment.new()
	world_env.sky = sky
	world_env.background_mode = Environment.BG_COLOR
	world_env.background_color = Color(0.06,0.07,0.09)
	world_env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	world_env.ambient_light_energy = 0.65
	world_env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	world_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new()
	we.environment = world_env
	root3d.add_child(we)
	var backdrop := standard(Color(0.09,0.14,0.19),0.0,0.72)
	var cloth := standard(Color(0.12,0.20,0.27),0.0,0.8)
	var warm := standard(Color(0.23,0.17,0.09),0.45,0.45)
	var gold := standard(Color(0.78,0.44,0.14),0.94,0.23)
	box(Vector3(0,0,-0.22),Vector3(2.6,1.45,0.10),backdrop)
	box(Vector3(0,0,-0.145),Vector3(1.85,0.68,0.035),cloth)
	for i in range(-16,17):
		box(Vector3(i*0.055,0,-0.123),Vector3(0.008,0.64,0.006),warm)
	box(Vector3(0,-0.36,-0.1),Vector3(1.9,0.045,0.06),gold)
	box(Vector3(0,0.36,-0.1),Vector3(1.9,0.045,0.06),gold)
	# 720p 55deg vertical FOV, center distance 3 => conventional
	# perspective scale f_y=720/(2*tan(55/2)) px. Diameter
	# p*3/f_y = 1.74,3.47,6.94,10.4,13.9 cm for 4..32px.
	var focal := 720.0/(2.0*tan(deg_to_rad(55.0)*0.5))
	var mesh := mesh_cut()
	var mat := material(mode)
	for i in PIXELS.size():
		var s: float = PIXELS[i]*3.0/(2.0*focal)
		var pos := Vector3((float(i)-2.0)*0.38,0,0)
		var ring := TorusMesh.new()
		ring.inner_radius = 0.88
		ring.outer_radius = 1.16
		ring.rings = 16
		ring.ring_segments = 8
		var mount := MeshInstance3D.new()
		mount.mesh = ring
		mount.material_override = gold
		root3d.add_child(mount)
		mount.scale = Vector3.ONE*s
		mount.rotation.x = PI/2
		mount.position = pos + Vector3(0,0,-0.25*s)
		props.append(mount)
		var g := MeshInstance3D.new()
		g.mesh = mesh
		g.material_override = mat
		root3d.add_child(g)
		g.scale = Vector3.ONE*s
		g.position = pos
		gems.append(g)
	key = DirectionalLight3D.new()
	key.light_energy = 2.0
	key.light_color = Color(1,0.87,0.72)
	root3d.add_child(key)
	fill = DirectionalLight3D.new()
	fill.light_energy = 0.7
	fill.light_color = Color(0.65,0.80,1.0)
	root3d.add_child(fill)
	camera = Camera3D.new()
	camera.fov = 55
	camera.near = 0.05
	camera.far = 30
	root3d.add_child(camera)
	camera.current = true
	if mode == "mask":
		for o in props:
			o.visible = false
		key.visible = false
		fill.visible = false
		world_env.background_color = Color.BLACK
		world_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
func pose(frame: int) -> void:
	var t := float(frame)/3.0
	camera.position = Vector3(0.09*sin(TAU*t),0.04*sin(PI*t),3.0)
	camera.look_at(Vector3.ZERO,Vector3.UP)
	for i in PIXELS.size():
		gems[i].rotation = Vector3(0.12+0.30*t,0.08+0.48*t,0.19+0.5*t)
	var a := Vector3(-0.7+0.9*t,0.6,1.0).normalized()
	var b := Vector3(0.8,-0.25,0.65).normalized()
	key.look_at_from_position(Vector3.ZERO,-a,Vector3.UP)
	fill.look_at_from_position(Vector3.ZERO,-b,Vector3.UP)
	world_env.sky_rotation = Vector3(0,0.45*t,0)
	if gems[0].material_override is ShaderMaterial:
		(gems[0].material_override as ShaderMaterial).set_shader_parameter("env_rotation",0.45*t)
func _start() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if not args.is_empty() else "glossy"
	var out: String = args[1] if args.size()>1 else "res://captures"
	if mode not in MODES:
		quit(2)
		return
	make_scene(mode)
	print("DEVICE ",RenderingServer.get_video_adapter_name()," / ",RenderingServer.get_video_adapter_vendor()," / ",RenderingServer.get_video_adapter_api_version()," method ",RenderingServer.get_current_rendering_method())
	if DisplayServer.get_name()=="headless":
		get_root().size = Vector2i(1280,720)
		for frame in 4:
			pose(frame)
			var bounds: Array = []
			for g in gems:
				var a: Array = g.mesh.surface_get_arrays(0)
				var lo := Vector2(INF,INF)
				var hi := Vector2(-INF,-INF)
				for p in a[Mesh.ARRAY_VERTEX]:
					var q := camera.unproject_position(g.to_global(p))
					lo = lo.min(q)
					hi = hi.max(q)
				bounds.append({"extent_px":str(hi-lo),"center_px":str((hi+lo)/2.0)})
			print("PROJECTED native camera geometry only ",frame," ",bounds," viewport=",get_root().size)
		print("HEADLESS scene shaders parsed only, not rendered")
		quit(0)
		return
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	for frame in 4:
		pose(frame)
		for j in (12 if frame==0 else 5):
			await process_frame
			await RenderingServer.frame_post_draw
		var im := get_root().get_texture().get_image()
		if im == null or im.get_width()!=1280 or im.get_height()!=720:
			push_error("unexpected viewport capture size")
			quit(3)
			return
		var path := out.path_join("%s-%d.png" % [mode,frame])
		if im.save_png(path)!=OK:
			quit(3)
			return
		print("CAPTURE ",mode," ",frame," ",im.get_width(),"x",im.get_height())
	quit(0)
