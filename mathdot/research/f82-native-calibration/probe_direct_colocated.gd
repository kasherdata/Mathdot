extends SceneTree

const ANGLES = [0.05, 1.0/7.0, 0.25, 0.5, 0.75, 1.0]
const ROUGHNESS = [0.15, 0.3, 0.55, 0.8, 1.0]
var cam: Camera3D
var sun: DirectionalLight3D
var direct_node: MeshInstance3D
var geometry_probe: ShaderMaterial
var mats: Dictionary = {}
var positions: Dictionary = {}
var ramp_positions: Array[Vector3] = []
var shader_cache: Dictionary = {}
var mode: String
var data: Dictionary
var checks: Array = []
var viewport_rid: RID

func _initialize() -> void:
	call_deferred("run")

func shader_for(kind: String, enabled: bool) -> Shader:
	var key := kind + str(enabled) + mode
	if shader_cache.has(key):
		return shader_cache[key]
	var sh := Shader.new()
	var render := "cull_disabled,diffuse_lambert,specular_schlick_ggx"
	if kind == "toon":
		render = "cull_disabled,diffuse_toon,specular_schlick_ggx"
	if kind == "disabled":
		render = "cull_disabled,diffuse_lambert,specular_disabled"
	if kind == "vertex":
		render += ",vertex_lighting"
	if kind == "unlit":
		render = "cull_disabled,unshaded"
	if mode == "direct" or mode.begins_with("timing-direct"):
		render += ",ambient_light_disabled"
	var body := "ALBEDO=base; METALLIC=mt; SPECULAR=.5; ROUGHNESS=rough; vec3 v=normalize(VIEW); vec3 t=normalize(cross(vec3(0.,1.,0.),v)); NORMAL=normalize(v*nv+t*sqrt(max(0.,1.-nv*nv)));"
	if kind == "unlit":
		body = "ALBEDO=base;"
	if kind == "coat":
		body += "CLEARCOAT=.6; CLEARCOAT_ROUGHNESS=.4;"
	if enabled:
		if kind == "conditional":
			body += "if (write_edge) { METAL_F82=edge; }"
		else:
			body += "METAL_F82=edge;"
	sh.code = "shader_type spatial; render_mode "+render+"; uniform vec3 base; uniform vec3 edge; uniform float mt=1.; uniform float nv=.5; uniform float rough=.55; uniform bool write_edge=false; void fragment(){"+body+"}"
	shader_cache[key] = sh
	return sh

func color_v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

func add_tile(id: String, i: int, kind: String, enabled: bool, base: Vector3, edge: Vector3, metallic: float) -> void:
	var m := ShaderMaterial.new()
	m.shader = shader_for(kind, enabled)
	m.set_shader_parameter("base", base)
	m.set_shader_parameter("edge", edge)
	m.set_shader_parameter("mt", metallic)

	mats[id] = m
	if mode == "direct":
		# Orthographic projection does not imply constant VIEW in this
		# renderer. All direct samples use one exact mesh/transform/pixel.
		if direct_node == null:
			direct_node = MeshInstance3D.new()
			var shared_quad := QuadMesh.new()
			shared_quad.size = Vector2(1.23, 0.94)
			direct_node.mesh = shared_quad
			direct_node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			direct_node.position = Vector3.ZERO
			direct_node.material_override = m
			root.add_child(direct_node)
		positions[id] = Vector3.ZERO
		return
	var node := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(1.23, 0.94)
	node.mesh = quad
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.material_override = m
	var col := i % 7
	var row := floori(float(i) / 7.0)
	node.position = Vector3((float(col)-3.0)*1.48, 2.45-float(row)*1.18, 0.0)
	root.add_child(node)
	positions[id] = node.position

func pair(id: String, i: int, kind: String, base: Vector3, edge: Vector3, metallic: float) -> int:
	add_tile(id+"_off", i, kind, false, base, edge, metallic)
	add_tile(id+"_on", i+1, kind, true, base, edge, metallic)
	return i+2

func add_ramp() -> void:
	var sh := Shader.new()
	sh.code = "shader_type spatial; render_mode unshaded,cull_disabled; uniform vec3 base; void fragment(){ALBEDO=base;}"
	for i in range(6):
		var node := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(.6,.27)
		node.mesh=q
		var m := ShaderMaterial.new()
		m.shader=sh
		m.set_shader_parameter("base",Vector3.ONE*float(i)/5.0)
		node.material_override=m
		node.position=Vector3(-3.0+float(i)*1.2,-3.4,0)
		root.add_child(node)
		ramp_positions.append(node.position)

func sample(img: Image, p: Vector3) -> Array:
	var pt := cam.unproject_position(p)*(Vector2(img.get_size())/root.get_visible_rect().size)
	var chans := [[],[],[]]
	for dx in range(-2,3):
		for dy in range(-2,3):
			var c := img.get_pixel(roundi(pt.x)+dx,roundi(pt.y)+dy)
			chans[0].append(c.r)
			chans[1].append(c.g)
			chans[2].append(c.b)
	var out: Array = []
	for c in chans:
		c.sort()
		out.append(c[12])
	return out

func frames(n: int) -> void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw

func configure(c: float, r: float) -> void:
	for m in mats.values():
		m.set_shader_parameter("nv", c)
		m.set_shader_parameter("rough", r)
	if sun != null:
		# Camera +Z is V; incoming to surface is local +Z of directional lamp.
		var l := Vector3(2.0*c*sqrt(max(0.0,1.0-c*c)),0,2.0*c*c-1.0)
		sun.basis = Basis.looking_at(-l, Vector3.UP)

func snapshot(img: Image) -> Dictionary:
	var out := {}
	for id in positions:
		out[id] = sample(img, positions[id])
	return out

func max_difference(a: Dictionary, b: Dictionary) -> float:
	var delta := 0.0
	for id in a:
		for k in range(3):
			delta = max(delta,abs(float(a[id][k])-float(b[id][k])))
	return delta

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=2 or args[0]!="direct" or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("F82 requires visible/offscreen Vulkan Forward+, mode, output JSON path")
		quit(2)
		return
	mode=args[0]
	var file := FileAccess.open("res://reference.json",FileAccess.READ)
	if file==null:
		quit(2)
		return
	data=JSON.parse_string(file.get_as_text())
	file.close()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps=0
	root.use_hdr_2d=true
	root.use_taa=false
	root.use_debanding=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	RenderingServer.screen_space_roughness_limiter_set_active(false,.25,.18)
	var env := Environment.new()
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.glow_enabled=false
	if mode=="env" or mode.begins_with("timing-env"):
		env.background_mode=Environment.BG_SKY
		env.background_energy_multiplier=.5
		env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
		env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
		var sky:=Sky.new()
		var sm:=ShaderMaterial.new()
		var ss:=Shader.new()
		ss.code="shader_type sky;void sky(){COLOR=vec3(1.0);}"
		sm.shader=ss
		sky.sky_material=sm
		env.sky=sky
	else:
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color.BLACK
		env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
		env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
		sun=DirectionalLight3D.new()
		sun.shadow_enabled=false
		sun.light_energy=.002
		sun.light_specular=1.0
		root.add_child(sun)
	var we:=WorldEnvironment.new()
	we.environment=env
	root.add_child(we)
	cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect=Camera3D.KEEP_HEIGHT
	cam.size=8.0
	cam.position=Vector3(0,0,1000) if mode=="direct" else Vector3(0,0,5)
	if mode=="direct":
		cam.far=2000.0
	root.add_child(cam)
	cam.make_current()
	var std:=StandardMaterial3D.new()
	checks.append({"default_flag_off":not std.metallic_f82_enabled})
	std.metallic_f82_enabled=true
	std.metallic_f82_color=Color(.2,.5,.8)
	checks.append({"explicit_roundtrip":std.metallic_f82_enabled and std.metallic_f82_color.is_equal_approx(Color(.2,.5,.8))})
	var i:=0
	if mode.begins_with("timing"):
		for j in range(28):
			var mm: Dictionary=data.materials[j%data.materials.size()]
			add_tile("work"+str(j),j,"metal",mode.ends_with("-on"),color_v(mm.f0),color_v(mm.edge),1.0)
	else:
		i=pair("white",i,"metal",Vector3.ONE,Vector3.ONE,1.0)
		for mm in data.materials:
			i=pair(mm.name,i,"metal",color_v(mm.f0),color_v(mm.edge),1.0)
		var b:=Vector3(.3,.5,.7)
		var e:=Vector3(.7,.8,.9)
		i=pair("dielectric",i,"metal",b,e,0.0)
		i=pair("sentinel",i,"conditional",b,e,1.0)
		i=pair("toon",i,"toon",b,e,1.0)
		i=pair("unlit",i,"unlit",b,e,1.0)
		i=pair("disabled",i,"disabled",b,e,1.0)
		i=pair("coat",i,"coat",b,e,1.0)
		i=pair("vertex",i,"vertex",b,e,1.0)
		i=pair("mixed",i,"metal",b,e,.5)
		add_ramp()
	if mode=="direct":
		geometry_probe=ShaderMaterial.new()
		var geom_shader:=Shader.new()
		geom_shader.code="shader_type spatial; render_mode unshaded,cull_disabled; uniform float nv; uniform vec3 incoming; void fragment(){vec3 v=normalize(VIEW); vec3 t=normalize(cross(vec3(0.,1.,0.),v)); vec3 n=normalize(v*nv+t*sqrt(max(0.,1.-nv*nv))); vec3 l=normalize(incoming); vec3 h=normalize(l+v); ALBEDO=clamp(vec3(dot(l,h),dot(n,v),dot(n,l)),0.,1.);}"
		geometry_probe.shader=geom_shader
	viewport_rid=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport_rid,true)
	configure(.25,.55)
	await frames(120)
	if mode=="direct":
		# Warm every shader/material variant at the identical position.
		for id in mats:
			direct_node.material_override=mats[id]
			await frames(4)
		direct_node.material_override=mats.white_off
		await frames(8)
	var records:Array=[]
	var times:Array=[]
	var fmt:=-1
	if mode.begins_with("timing"):
		if sun!=null:
			sun.light_energy=.015
		await frames(120)
		for j in range(240):
			await frames(1)
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport_rid))
	else:
		for c in ANGLES:
			for r in ROUGHNESS:
				configure(c,r)
				if sun!=null:
					sun.light_energy=.002
				if mode=="direct":
					direct_node.material_override=mats.white_off
				await frames(8)
				var img:=root.get_texture().get_image()
				var w:float=sample(img,positions.white_off)[0]
				if sun!=null:
					for attempt in range(4):
						if w>=.08 and w<=.7:
							break
						sun.light_energy=clamp(sun.light_energy*.25/max(w,1e-7),1e-7,1000.)
						await frames(4)
						img=root.get_texture().get_image()
						w=sample(img,positions.white_off)[0]

				var second: Dictionary = {}
				var repeat_delta := 0.0
				var white_start: Array = []
				var white_end: Array = []
				var geometry_rgb: Array = []
				if mode=="direct":
					white_start=sample(img,Vector3.ZERO)
					# Light energy/camera/geometry must stay locked after white
					# calibration; do not tune separately for any material.
					for id in mats:
						direct_node.material_override=mats[id]
						await frames(4)
						var a:=sample(root.get_texture().get_image(),Vector3.ZERO)
						await frames(2)
						img=root.get_texture().get_image()
						var b:=sample(img,Vector3.ZERO)
						second[id]=b
						for k in range(3):
							repeat_delta=max(repeat_delta,abs(float(a[k])-float(b[k])))
					direct_node.material_override=mats.white_off
					await frames(4)
					img=root.get_texture().get_image()
					white_end=sample(img,Vector3.ZERO)
					for k in range(3):
						repeat_delta=max(repeat_delta,abs(float(white_start[k])-float(white_end[k])))
						repeat_delta=max(repeat_delta,abs(float(second.white_off[k])-float(white_end[k])))
					geometry_probe.set_shader_parameter("nv",c)
					geometry_probe.set_shader_parameter("incoming",sun.basis.z)
					direct_node.material_override=geometry_probe
					await frames(4)
					geometry_rgb=sample(root.get_texture().get_image(),Vector3.ZERO)
					direct_node.material_override=mats.white_off
					await frames(4)
					img=root.get_texture().get_image()
				else:
					# Environment setup and capture order unchanged.
					var first:=snapshot(img)
					await frames(4)
					img=root.get_texture().get_image()
					second=snapshot(img)
					repeat_delta=max_difference(first,second)
				var ramp:Array=[]
				for p in ramp_positions:
					ramp.append(sample(img,p))
				fmt=img.get_format()
				records.append({"v":c,"r":r,"rgb":second,"ramp":ramp,"repeat_delta":repeat_delta,"white_start":white_start,"white_end":white_end,"geometry_rgb":geometry_rgb,"light_energy":sun.light_energy if sun!=null else 0.0})
	var result={"mode":mode,"colocated_direct":mode=="direct","camera_distance":cam.position.z,"adapter":RenderingServer.get_video_adapter_name(),"format":fmt,"rendering":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"safe_dfg":ProjectSettings.get_setting("rendering/reflections/sky_reflections/mathdot_safe_dfg_radial",false),"warped_dfg":ProjectSettings.get_setting("rendering/reflections/sky_reflections/mathdot_warped_dfg",false),"checks":checks,"records":records,"gpu_ms":times}
	var output:=FileAccess.open(args[1],FileAccess.WRITE)
	if output==null:
		quit(2)
		return
	output.store_string(JSON.stringify(result))
	output.close()
	print("F82_NATIVE mode=",mode," records=",records.size()," timings=",times.size())
	quit(0)
