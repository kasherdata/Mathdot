extends SceneTree
const DATA = "res://generated/"
const NATIVE = "res://native/"
const MODES = ["fine", "raw-low", "repair-low", "raw-high", "repair-high", "macro"]
const VISUAL_MODES = ["fine", "raw-low", "repair-low", "raw-high", "repair-high", "normal", "pom65", "pom130"]
var failures: Array[String] = []
var results: Array = []
func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		push_error(label)
func _initialize() -> void:
	call_deferred("_start")
func read_chart(m: int, mode: String, chart: int) -> Dictionary:
	var f := FileAccess.open(DATA + "%d-%s-%d.meshbin" % [m, mode, chart], FileAccess.READ)
	if f == null:
		return {}
	var magic := f.get_buffer(4).get_string_from_ascii()
	var ver := f.get_32()
	var vc := f.get_32()
	var ic := f.get_32()
	var ngrid := f.get_32()
	var bc := f.get_32()
	if magic != "COLM" or ver != 1 or vc < 3 or vc > 1000000 or ic < 3 or ic > 3000000 or ic % 3 != 0 or bc != 4 * ngrid or f.get_length() != 24 + vc * 64 + ic * 4 + (bc + 2 * (ngrid + 1)) * 4:
		return {}
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var tangent := PackedFloat32Array()
	var custom := PackedFloat32Array()
	var idx := PackedInt32Array()
	p.resize(vc)
	n.resize(vc)
	uv.resize(vc)
	tangent.resize(vc * 4)
	custom.resize(vc * 4)
	idx.resize(ic)
	for i in vc:
		p[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
		n[i] = Vector3(f.get_float(), f.get_float(), f.get_float())
		uv[i] = Vector2(f.get_float(), f.get_float())
		for j in 4:
			tangent[i * 4 + j] = f.get_float()
		for j in 4:
			custom[i * 4 + j] = f.get_float()
	for i in range(0, ic, 3):
		var a := f.get_32()
		var b := f.get_32()
		var c := f.get_32()
		if a >= vc or b >= vc or c >= vc:
			return {}
		idx[i] = a
		idx[i+1] = c
		idx[i+2] = b
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = p
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TANGENT] = tangent
	arr[Mesh.ARRAY_CUSTOM0] = custom
	arr[Mesh.ARRAY_INDEX] = idx
	return {"arrays": arr, "vc": vc, "ic": ic}
func combine(sources: Array) -> Array:
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array()
	arr[Mesh.ARRAY_NORMAL] = PackedVector3Array()
	arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array()
	arr[Mesh.ARRAY_TANGENT] = PackedFloat32Array()
	arr[Mesh.ARRAY_CUSTOM0] = PackedFloat32Array()
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array()
	var offset := 0
	for src in sources:
		for j in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TANGENT, Mesh.ARRAY_CUSTOM0]:
			var b = arr[j]
			b.append_array(src.arrays[j])
			arr[j] = b
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var old: PackedInt32Array = src.arrays[Mesh.ARRAY_INDEX]
		for i in old:
			idx.append(i + offset)
		arr[Mesh.ARRAY_INDEX] = idx
		offset += int(src.vc)
	return arr
func subchart(arr: Array, vo: int, io: int, vc: int, ic: int) -> Array:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	for j in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV]:
		a[j] = arr[j].slice(vo, vo + vc)
	for j in [Mesh.ARRAY_TANGENT, Mesh.ARRAY_CUSTOM0]:
		a[j] = arr[j].slice(4 * vo, 4 * (vo + vc))
	var ids: PackedInt32Array = arr[Mesh.ARRAY_INDEX].slice(io, io + ic)
	for i in ids.size():
		ids[i] -= vo
	a[Mesh.ARRAY_INDEX] = ids
	return a
func write_readback(path: String, a: Array) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	check(f != null, "readback file")
	if f == null:
		return
	var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var t: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
	var c: PackedFloat32Array = a[Mesh.ARRAY_CUSTOM0]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	f.store_buffer("CNAT".to_ascii_buffer())
	f.store_32(1)
	f.store_32(p.size())
	f.store_32(idx.size())
	for i in p.size():
		f.store_float(p[i].x)
		f.store_float(p[i].y)
		f.store_float(p[i].z)
		f.store_float(n[i].x)
		f.store_float(n[i].y)
		f.store_float(n[i].z)
		f.store_float(uv[i].x)
		f.store_float(uv[i].y)
		for j in 4:
			f.store_float(t[i*4+j])
		for j in 4:
			f.store_float(c[i*4+j])
	for i in idx:
		f.store_32(i)
func mesh_path(m: int, mode: String, layout: String, compress: bool = false) -> String:
	return NATIVE + "%d-%s-%s%s.res" % [m, mode, layout, "-compressed" if compress else ""]
func create_mesh(m: int, mode: String, layout: String, compress: bool) -> void:
	var sources: Array = []
	for c in 4:
		var src := read_chart(m, mode, c)
		check(not src.is_empty(), "source chart")
		if src.is_empty():
			return
		sources.append(src)
	var mesh := ArrayMesh.new()
	var flags: int = Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if compress:
		flags |= Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
	if layout == "joined":
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, combine(sources), [], {}, flags)
	else:
		for src in sources:
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, src.arrays, [], {}, flags)
	var expected_surfaces := 1 if layout == "joined" else 4
	check(mesh.get_surface_count() == expected_surfaces, "surface count")
	if mesh.get_surface_count() != expected_surfaces:
		return
	var first: Array = []
	for s in expected_surfaces:
		first.append(mesh.surface_get_arrays(s))
	var path := mesh_path(m, mode, layout, compress)
	check(ResourceSaver.save(mesh, path) == OK, "save " + path)
	var loaded := ResourceLoader.load(path, "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	check(loaded != null and loaded.get_surface_count() == expected_surfaces, "reload " + path)
	if loaded == null or loaded.get_surface_count() != expected_surfaces:
		return
	var read: Array = []
	for s in expected_surfaces:
		var a := loaded.surface_get_arrays(s)
		for j in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TANGENT, Mesh.ARRAY_CUSTOM0, Mesh.ARRAY_INDEX]:
			check(a[j] == first[s][j], "native save/reload parity " + path + " attr " + str(j))
		read.append(a)
	var vo := 0
	var io := 0
	var max_pos := 0.0
	var max_normal_deg := 0.0
	var max_uv := 0.0
	var max_tangent_deg := 0.0
	var sign_errors := 0
	var exact_pos := true
	var exact_attr := true
	for c in 4:
		var src: Dictionary = sources[c]
		var a: Array = subchart(read[0], vo, io, src.vc, src.ic) if layout == "joined" else read[c]
		vo += int(src.vc)
		io += int(src.ic)
		var sa: Array = src.arrays
		check(a[Mesh.ARRAY_VERTEX].size() == src.vc and a[Mesh.ARRAY_INDEX].size() == src.ic, "chart count")
		check(a[Mesh.ARRAY_INDEX] == sa[Mesh.ARRAY_INDEX], "source index exact")
		check(a[Mesh.ARRAY_CUSTOM0].size() == 4 * src.vc, "custom attr count")
		exact_pos = exact_pos and a[Mesh.ARRAY_VERTEX] == sa[Mesh.ARRAY_VERTEX]
		exact_attr = exact_attr and a[Mesh.ARRAY_CUSTOM0] == sa[Mesh.ARRAY_CUSTOM0]
		var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var t: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
		var sn: PackedVector3Array = sa[Mesh.ARRAY_NORMAL]
		var sp: PackedVector3Array = sa[Mesh.ARRAY_VERTEX]
		var su: PackedVector2Array = sa[Mesh.ARRAY_TEX_UV]
		var st: PackedFloat32Array = sa[Mesh.ARRAY_TANGENT]
		for i in p.size():
			max_pos = maxf(max_pos, p[i].distance_to(sp[i]))
			max_uv = maxf(max_uv, uv[i].distance_to(su[i]))
			max_normal_deg = maxf(max_normal_deg, rad_to_deg(acos(clampf(n[i].normalized().dot(sn[i].normalized()), -1.0, 1.0))))
			var t0 := Vector3(t[4*i], t[4*i+1], t[4*i+2])
			var t1 := Vector3(st[4*i], st[4*i+1], st[4*i+2])
			max_tangent_deg = maxf(max_tangent_deg, rad_to_deg(acos(clampf(t0.normalized().dot(t1.normalized()), -1.0, 1.0))))
			if signf(t[4*i+3]) != signf(st[4*i+3]):
				sign_errors += 1
		write_readback(path + ".chart%d.readback" % c, a)
	check(exact_attr, "custom attributes exact")
	check(sign_errors == 0, "tangent sign")
	if not compress:
		check(exact_pos, "uncompressed source positions exact")
	var f := FileAccess.open(path, FileAccess.READ)
	results.append({"motif":m,"mode":mode,"layout":layout,"compressed":compress,"surface_count":expected_surfaces,"vertices":vo,"indices":io,"triangles":io/3,"resource_bytes":f.get_length(),"source_pos_exact":exact_pos,"source_custom_exact":exact_attr,"source_index_exact":true,"max_position_delta":max_pos,"max_uv_delta":max_uv,"max_normal_deg":max_normal_deg,"max_tangent_deg":max_tangent_deg,"tangent_sign_errors":sign_errors})
	print("MESH ", results.back())

func texture(m: int, name: String, normal: bool = false) -> ImageTexture:
	var image := Image.load_from_file(DATA + "%d-%s.png" % [m, name])
	check(image != null and image.get_width() == 2048 and image.get_height() == 1024, "texture " + name)
	if image == null:
		return null
	image.generate_mipmaps(normal)
	return ImageTexture.create_from_image(image)

func make_material(m: int, mode: String) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = texture(m, "albedo")
	mat.metallic = 1.0
	mat.metallic_texture = texture(m, "metallic")
	mat.roughness = 1.0
	mat.roughness_texture = texture(m, "roughness")
	mat.texture_repeat = true
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if mode in ["normal", "pom65", "pom130"]:
		mat.normal_enabled = true
		mat.normal_texture = texture(m, "normal", true)
	if mode in ["pom65", "pom130"]:
		mat.heightmap_enabled = true
		mat.heightmap_deep_parallax = true
		mat.heightmap_min_layers = 32
		mat.heightmap_max_layers = 64
		mat.heightmap_scale = 0.65 if mode == "pom65" else 1.30
		mat.heightmap_texture = texture(m, "height")
	return mat

func make_scene(m: int, mode: String, layout: String) -> Node3D:
	var mesh_mode := "macro" if mode in ["normal", "pom65", "pom130"] else mode
	var mesh := ResourceLoader.load(mesh_path(m, mesh_mode, layout), "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
	check(mesh != null, "scene mesh")
	var scene := Node3D.new()
	scene.name = "InlayFixture"
	var object := MeshInstance3D.new()
	object.name = "Inlay"
	object.mesh = mesh
	object.material_override = make_material(m, mode)
	scene.add_child(object)
	object.owner = scene
	var world := WorldEnvironment.new()
	world.name = "Environment"
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.026, 0.031, 0.041)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.25, 0.30, 0.35)
	e.ambient_light_energy = 0.45
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.30, 0.37, 0.48)
	sky_mat.sky_horizon_color = Color(0.58, 0.51, 0.43)
	sky_mat.ground_bottom_color = Color(0.08, 0.10, 0.14)
	sky_mat.ground_horizon_color = Color(0.32, 0.34, 0.38)
	sky.sky_material = sky_mat
	e.sky = sky
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = e
	scene.add_child(world)
	world.owner = scene
	for i in 2:
		var light := DirectionalLight3D.new()
		light.name = "Light%d" % i
		light.light_energy = 2.6 if i == 0 else 1.2
		light.light_color = Color(1.0, 0.88, 0.74) if i == 0 else Color(0.69, 0.83, 1.0)
		light.shadow_enabled = true
		scene.add_child(light)
		light.owner = scene
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.05
	camera.far = 15.0
	scene.add_child(camera)
	camera.owner = scene
	return scene

func pose(scene: Node3D, frame: int, close: bool = false) -> Dictionary:
	var e: float
	var span: float
	var ph: float
	var pan: float
	var az: float
	if close:
		var states := [[14.0, 1.58, 0.8, -100.0, 0.785], [8.0, 0.82, 1.12, 0.785, 1.85], [15.0, 0.57, 0.2, 0.785, 0.48]]
		var q: Array = states[frame]
		e = q[0]
		span = q[1]
		ph = q[2]
		pan = q[3]
		az = q[4]
	else:
		var t := float(frame) / 7.0
		e = 8.0 + 6.0 * sin(TAU * t)
		span = 0.86 + 0.20 * t
		ph = 0.25 + 5.2 * t
		pan = 0.785
		az = 0.35 + 1.55 * t
	var r := deg_to_rad(e)
	var v := Vector3(cos(r)*cos(az), cos(r)*sin(az), sin(r))
	var target := Vector3.ZERO if pan < -10.0 else Vector3(0.65*cos(pan), 0.65*sin(pan), 0.02)
	var camera := scene.get_node("Camera") as Camera3D
	camera.position = target + v * 4.0
	camera.look_at(target, Vector3(0, 0, 1))
	camera.size = span
	camera.current = true
	var a := Vector3(cos(ph), sin(ph), 0.35).normalized()
	var b := Vector3(cos(ph+2.2), sin(ph+2.2), 0.60).normalized()
	(scene.get_node("Light0") as DirectionalLight3D).look_at_from_position(Vector3.ZERO, -a, Vector3.UP)
	(scene.get_node("Light1") as DirectionalLight3D).look_at_from_position(Vector3.ZERO, -b, Vector3.UP)
	return {"frame": frame, "close": close, "camera": str(camera.position), "span": span, "light0": str(a), "light1": str(b)}

func save_scene(m: int, mode: String, layout: String) -> void:
	var scene := make_scene(m, mode, layout)
	var pack := PackedScene.new()
	check(pack.pack(scene) == OK, "pack scene")
	var path := NATIVE + "%d-%s-%s.scn" % [m, mode, layout]
	check(ResourceSaver.save(pack, path) == OK, "save scene " + path)
	scene.free()
	var reloaded := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	check(reloaded != null, "reload scene " + path)
	if reloaded == null:
		return
	var live := reloaded.instantiate() as Node3D
	get_root().add_child(live)
	check(live.get_node_or_null("Inlay") is MeshInstance3D and live.get_node_or_null("Camera") is Camera3D, "node paths")
	for i in 3:
		pose(live, i, true)
	for i in 8:
		pose(live, i, false)
	print("SCENE ", m, " ", mode, " ", layout, " 11 poses")
	get_root().remove_child(live)
	live.free()

func write_json(path: String, value: Variant) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(value, "\t"))

func _start() -> void:
	var args := OS.get_cmdline_user_args()
	var action: String = args[0] if not args.is_empty() else "build"
	if action == "build":
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(NATIVE))
		for m in 2:
			for mode in MODES:
				for layout in ["seg", "joined"]:
					create_mesh(m, mode, layout, false)
					create_mesh(m, mode, layout, true)
			for mode in VISUAL_MODES:
				save_scene(m, mode, "seg")
			for mode in ["repair-low", "repair-high"]:
				save_scene(m, mode, "joined")
		write_json(NATIVE + "native-results.json", {"godot": Engine.get_version_info(), "records": results, "failures": failures})
		print("NATIVE_RESULT records=", results.size(), " failures=", failures.size())
		quit(0 if failures.is_empty() else 1)
	elif action in ["capture", "mask", "seam-mask"]:
		if args.size() < 4 or DisplayServer.get_name() == "headless":
			push_error("capture needs graphical display and motif mode output path")
			quit(2)
			return
		var m := int(args[1])
		var mode: String = args[2]
		var out: String = args[3]
		var layout: String = args[4] if args.size() > 4 else "seg"
		if m < 0 or m > 1 or mode not in VISUAL_MODES or layout not in ["seg", "joined"] or (layout == "joined" and mode not in ["repair-low", "repair-high"]):
			quit(2)
			return
		DirAccess.make_dir_recursive_absolute(out)
		var pack := ResourceLoader.load(NATIVE + "%d-%s-%s.scn" % [m, mode, layout], "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		if pack == null:
			quit(2)
			return
		var scene := pack.instantiate() as Node3D
		get_root().add_child(scene)
		if action in ["mask", "seam-mask"]:
			if action == "mask":
				var flat := StandardMaterial3D.new()
				flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				flat.albedo_color = Color.WHITE
				(scene.get_node("Inlay") as MeshInstance3D).material_override = flat
			else:
				var shader := Shader.new()
				shader.code = "shader_type spatial; render_mode unshaded, cull_back; varying vec3 wpos; void vertex(){ wpos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; } void fragment(){ ALBEDO=vec3(1.0-step(0.012,abs(abs(wpos.x)-abs(wpos.y)))); }"
				var sm := ShaderMaterial.new()
				sm.shader = shader
				(scene.get_node("Inlay") as MeshInstance3D).material_override = sm
			var env := (scene.get_node("Environment") as WorldEnvironment).environment
			env.background_mode = Environment.BG_COLOR
			env.background_color = Color.BLACK
			env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			(scene.get_node("Light0") as DirectionalLight3D).visible = false
			(scene.get_node("Light1") as DirectionalLight3D).visible = false
		var poses: Array = []
		for close in [true, false]:
			for i in (3 if close else 8):
				poses.append(pose(scene, i, close))
				# settle state, native capture only on graphical device
				for j in 4:
					await process_frame
					await RenderingServer.frame_post_draw
				var img := get_root().get_texture().get_image()
				var name := "close" if close else "motion"
				check(img != null and img.save_png(out.path_join("%d-%s-%s-%s-%d%s.png" % [m, mode, layout, name, i, "-mask" if action == "mask" else ("-seam" if action == "seam-mask" else "")])) == OK, "capture")
		write_json(out.path_join("%d-%s-%s-poses%s.json" % [m, mode, layout, "-mask" if action == "mask" else ("-seam" if action == "seam-mask" else "")]), poses)
		quit(0 if failures.is_empty() else 1)
	else:
		quit(2)
