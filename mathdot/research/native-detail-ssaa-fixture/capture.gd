extends SceneTree
# All meshes, materials, paths are independently authored. No external resources.
var v: SubViewport
var stage: Node3D
var camera: Camera3D
var medal: Node3D
var orb: MeshInstance3D
var key: OmniLight3D
var frame_count: int = 16
var bench: bool = false
var warm: int = 24
var width: int = 640
var height: int = 360
var mode: String = "one"
var output: String = ""
var material_gold: StandardMaterial3D
var material_blue: StandardMaterial3D
var material_floor: StandardMaterial3D
var face_tris: int = 0
var tube_tris: int = 0

func _initialize() -> void:
	call_deferred("run")

func mat(c: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metallic
	m.roughness = roughness
	return m

func mesh_node(parent: Node3D, mesh: Mesh, material: Material, p: Vector3) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	parent.add_child(instance)
	instance.position = p
	return instance

func relief(r: float, a: float) -> float:
	var rim: float = 0.027 * exp(-pow((r-0.83)/0.035,2.0))
	var wave: float = 0.011 * sin(95.0*r+8.0*sin(9.0*a))*sin(17.0*a) * smoothstep(0.14,0.3,r) * (1.0-smoothstep(0.7,0.81,r))
	return 0.02 + rim + wave + 0.015 * exp(-pow((r-0.36)/0.06,2.0))

func relief_position(r: float, a: float) -> Vector3:
	return Vector3(r*cos(a),r*sin(a),relief(r,a))

func face_vertex(r: float, a: float) -> Dictionary:
	var p := relief_position(r,a)
	var dr := relief_position(r+0.0001,a)-relief_position(r-0.0001,a)
	var da := relief_position(r,a+0.0001)-relief_position(r,a-0.0001)
	var n := dr.cross(da).normalized() if r>0.00001 else Vector3(0,0,1)
	return {"p":p,"n":n}

func push_vertex(st: SurfaceTool, r: float, a: float) -> void:
	var d := face_vertex(r,a)
	st.set_normal(d.n)
	st.set_uv(Vector2(0.5+0.5*r*cos(a)/0.89,0.5+0.5*r*sin(a)/0.89))
	st.add_vertex(d.p)

func enamel_texture() -> ImageTexture:
	var im := Image.create_empty(512,512,false,Image.FORMAT_RGBA8)
	for y in range(512):
		for x in range(512):
			var u:float=(float(x)+0.5)/512.0
			var w:float=(float(y)+0.5)/512.0
			var wave:float=0.5+0.5*sin(TAU*(39.0*u+7.0*sin(TAU*4.0*w)))*sin(TAU*(32.0*w+3.0*sin(TAU*5.0*u)))
			var micro:float=0.82+0.18*cos(TAU*(117.0*u+99.0*w))
			im.set_pixel(x,y,Color(0.70+0.28*wave,0.78+0.20*wave,0.90+0.10*wave)*Color(micro,micro,micro,1.0))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)

func build_face() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: int = 112
	var arcs: int = 384
	for j in range(rings):
		var r0: float = 0.89*float(j)/rings
		var r1: float = 0.89*float(j+1)/rings
		for i in range(arcs):
			var a0: float = TAU*float(i)/arcs
			var a1: float = TAU*float(i+1)/arcs
			# Godot front faces are clockwise, looking from +Z.
			push_vertex(st,r0,a0)
			push_vertex(st,r1,a1)
			push_vertex(st,r1,a0)
			face_tris += 1
			if j>0:
				push_vertex(st,r0,a0)
				push_vertex(st,r0,a1)
				push_vertex(st,r1,a1)
				face_tris += 1
	mesh_node(medal,st.commit(),material_blue,Vector3.ZERO)

func tube(r: float, center: Vector3, start: float, sweep: float, thickness: float) -> void:
	# Actual swept 3D circular arc, not alpha/billboard.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = maxi(12,ceili(abs(sweep)*r*80))
	var m: int = 10
	for i in range(n):
		for j in range(m):
			for ij in [Vector2i(i,j),Vector2i(i+1,j+1),Vector2i(i+1,j),Vector2i(i,j),Vector2i(i,j+1),Vector2i(i+1,j+1)]:
				var a: float = start+sweep*float(ij.x)/n
				var b: float = TAU*float(ij.y)/m
				var q := Vector3(cos(a),sin(a),0)
				var normal: Vector3 = q*cos(b)+Vector3(0,0,1)*sin(b)
				st.set_normal(normal)
				st.add_vertex(r*q+thickness*normal+center)
			tube_tris += 2
	mesh_node(medal,st.commit(),material_gold,Vector3.ZERO)

func build() -> void:
	v = SubViewport.new()
	v.size = Vector2i(width,height)
	v.own_world_3d = true
	v.render_target_update_mode = SubViewport.UPDATE_DISABLED
	v.use_hdr_2d = false
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale = 1.0
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	match mode:
		"taa": v.use_taa = true
		"msaa4": v.msaa_3d = Viewport.MSAA_4X
		"msaa8": v.msaa_3d = Viewport.MSAA_8X
		"smaa": v.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
		"native2": v.scaling_3d_scale = 2.0
		"native2_taa":
			v.scaling_3d_scale = 2.0
			v.use_taa = true
		"msaa8_taa":
			v.msaa_3d = Viewport.MSAA_8X
			v.use_taa = true
		"ssaa2_taa":
			v.size *= 2
			v.use_taa = true
		"ssaa2": v.size *= 2
		"ssaa4": v.size *= 4
		"ref8": v.size *= 8
		"one": pass
		_: assert(false,"unknown mode")
	root.add_child(v)
	stage = Node3D.new()
	v.add_child(stage)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.04,0.05,0.075)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.67,0.76,0.92)
	env.ambient_light_energy = 0.65
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	world.environment = env
	stage.add_child(world)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.45
	camera.near = 0.05
	camera.far = 20
	stage.add_child(camera)
	camera.position = Vector3(0,0,4.0)
	camera.current = true
	material_gold = mat(Color(0.91,0.62,0.18),0.83,0.22)
	material_blue = mat(Color(0.07,0.25,0.41),0.32,0.27)
	material_blue.albedo_texture = enamel_texture()
	material_blue.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	material_floor = mat(Color(0.18,0.21,0.25),0.08,0.68)
	var back := BoxMesh.new()
	back.size = Vector3(7,5,0.1)
	mesh_node(stage,back,material_floor,Vector3(0,0,-0.22))
	var stripe := BoxMesh.new()
	stripe.size = Vector3(0.012,4.0,0.008)
	var stripe_mat := mat(Color(0.24,0.28,0.32),0.0,0.7)
	for i in range(-35,36):
		mesh_node(stage,stripe,stripe_mat,Vector3(float(i)*0.075,0,-0.164))
	medal = Node3D.new()
	stage.add_child(medal)
	medal.position = Vector3(-0.32,0,0)
	build_face()
	var bead := SphereMesh.new()
	bead.radius=0.021
	bead.height=0.042
	bead.radial_segments=18
	bead.rings=9
	for i in range(42):
		var a:float=TAU*float(i)/42
		mesh_node(medal,bead,material_gold,Vector3(0.82*cos(a),0.82*sin(a),0.085))
	tube(0.90,Vector3(0,0,0.07),0,TAU,0.009)
	tube(0.76,Vector3(0,0,0.07),0,TAU,0.004)
	tube(0.35,Vector3(0,0,0.066),0,TAU,0.0035)
	for i in range(12):
		var a:float=TAU*float(i)/12
		tube(0.25,Vector3(0.47*cos(a),0.47*sin(a),0.062),a-1.2,2.4,0.0015+0.0004*(i%4))
		tube(0.12,Vector3(0.58*cos(a+0.13),0.58*sin(a+0.13),0.065),a,2.8,0.0018)
	var sphere := SphereMesh.new()
	sphere.radius = 0.23
	sphere.height = 0.46
	sphere.radial_segments = 64
	sphere.rings = 32
	orb = mesh_node(stage,sphere,mat(Color(0.65,0.87,0.94),0.77,0.085),Vector3(0.78,-0.12,0.11))
	key = OmniLight3D.new()
	key.light_energy = 4.5
	key.light_color = Color(1.0,0.86,0.62)
	key.omni_range = 6.0
	stage.add_child(key)
	var fill := OmniLight3D.new()
	fill.position = Vector3(0.8,1.3,2.1)
	fill.light_energy = 2.9
	fill.light_color = Color(0.64,0.78,1.0)
	fill.omni_range = 6.0
	stage.add_child(fill)

func pose(t:int) -> void:
	var phase:float = float(t)
	camera.position = Vector3(phase*0.0035,0.015*sin(phase*0.17),4.0)
	medal.position = Vector3(-0.32+0.004*sin(phase*0.31),0.008*sin(phase*0.26),0)
	medal.rotation = Vector3(0.025*sin(phase*0.19),0.032*sin(phase*0.22),0.012*sin(phase*0.24))
	orb.position = Vector3(0.78-0.055*phase,-0.12+0.075*sin(phase*0.37),0.22)
	key.position = Vector3(-0.32+0.095*phase,0.64*cos(phase*0.23),1.2)

func draw_one() -> void:
	v.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=",false,1)
		if pair.size()!=2: continue
		match pair[0]:
			"mode": mode=pair[1]
			"out": output=pair[1]
			"width": width=int(pair[1])
			"height": height=int(pair[1])
			"frames": frame_count=int(pair[1])
			"bench": bench=pair[1]=="1"
	if output.is_empty() or width<64 or height<64 or width>1920 or height>1080 or frame_count<2 or frame_count>32:
		push_error("Bad fixture arguments"); quit(2); return
	if mode not in ["one","taa","msaa4","msaa8","smaa","native2","native2_taa","msaa8_taa","ssaa2","ssaa2_taa","ssaa4","ref8"]:
		push_error("Unknown mode"); quit(2); return
	if RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Use explicit --rendering-method forward_plus"); quit(2); return
	var rc := DirAccess.make_dir_recursive_absolute(output)
	if rc!=OK:
		push_error("Cannot create output directory"); quit(2); return
	build()
	pose(0)
	if bench:
		RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
	for i in range(warm):
		await draw_one()
	print("SSAA_FIXTURE ",JSON.stringify({"mode":mode,"size":[v.size.x,v.size.y],"scale":v.scaling_3d_scale,"msaa":v.msaa_3d,"taa":v.use_taa,"face_triangles":face_tris,"tube_triangles":tube_tris,"rendering_method":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"adapter":RenderingServer.get_video_adapter_name(),"adapter_vendor":RenderingServer.get_video_adapter_vendor(),"adapter_api":RenderingServer.get_video_adapter_api_version(),"version":Engine.get_version_info()}))
	if bench:
		for j in range(160):
			pose(j%frame_count)
			await draw_one()
			print("BENCH ",j," ",RenderingServer.viewport_get_measured_render_time_gpu(v.get_viewport_rid())," ",RenderingServer.viewport_get_measured_render_time_cpu(v.get_viewport_rid()))
		print("SSAA_FIXTURE_DONE ",frame_count)
		quit(); return
	for i in range(frame_count):
		pose(i)
		await draw_one()
		var img := v.get_texture().get_image()
		if img==null or img.is_empty() or img.get_size()!=v.size:
			push_error("Invalid capture frame"); quit(3); return
		if img.get_format() not in [Image.FORMAT_RGB8,Image.FORMAT_RGBA8]:
			push_error("Expected ordinary 8-bit display capture, refusing unknown transfer")
			quit(3); return
		var name := output.path_join("%03d.png"%i)
		var status := img.save_png(name)
		if status!=OK:
			push_error("save_png failed"); quit(3); return
		print("CAPTURE ",i," ",img.get_size()," format=",img.get_format())
	print("SSAA_FIXTURE_DONE ",frame_count)
	quit()
