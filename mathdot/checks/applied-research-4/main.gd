extends Node3D
## Scenes for the fourth batch. Arguments after "--":
##   case=tree|forest|far     a swaying tree, 200 of them, or leaves, grass and a fence that go into the distance
##   mode=shader|cpu|rest     tree: moved by the shader piece, by the processor, or not at all
##   mode=godot|mathdot|plain|true   far: how the mipmaps are made. "true" has none, for a large window that is made smaller later
##   out=picture.png          save a picture and quit
##   movie=120                save that many pictures, 1/30 second apart, as picture_000.png and so on
##   time=600                 instead, measure that many frames and print the graphics and processor time

const Reference := preload("res://trees_data.gd")
var args := {"case": "tree", "mode": "shader", "out": "", "time": "0", "movie": "0", "frames": "90"}
var _camera := Camera3D.new()
var _sway: MathdotTreeSway
var _winds := PackedVector3Array()
var _cpu_usec := 0


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	add_child(_camera)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.62, 0.74, 0.88)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.6, 0.65, 0.75)
	environment.ambient_light_energy = 0.5
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-42, -50, 0)
	add_child(light)
	if args.case == "far":
		_build_far()
	else:
		_build_trees(200 if args.case == "forest" else 1)
	if int(args.time) > 0:
		_measure(int(args.time))
		return
	if int(args.movie) > 0:
		await _film(int(args.movie))
		return
	for i in int(args.frames) if args.case != "far" else 6:
		_advance(1.0 / 60.0)
	if args.mode == "cpu":
		_move_on_processor()
	for i in 6:
		await RenderingServer.frame_post_draw
	if args.case == "far" and args.mode != "true":
		# The same view, moved by parts of a pixel, as a slowly moving camera would.
		for shift in 16:
			_camera.position = Vector3(fposmod(shift * 0.7549, 1), fposmod(shift * 0.5698, 1), 500) * 0.01
			for i in 3:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(args.out.replace(".png", "_%d.png" % shift))
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()


func _film(count: int) -> void:
	_camera.look_at_from_position(Vector3(0, 3.6, 5.6), Vector3(0.35, 3.5, 0))
	var gusts := MathdotSway.new()
	gusts.size = 5.0
	gusts.pull = 1.6
	gusts.seed = 5
	for i in count:
		for half in 2:
			_sway.advance([Vector3(6, 0, 1) + gusts.advance(1.0 / 60.0) + Vector3(16, 0, 5) * exp(-pow((i - 45) / 9.0, 2))], 1.0 / 60.0)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(args.out.replace(".png", "_%03d.png" % i))
	get_tree().quit()


func _advance(delta: float) -> void:
	if _sway and args.mode != "rest":
		_sway.advance(_winds, delta)


func _measure(count: int) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	for i in count + 200:
		var before := Time.get_ticks_usec()
		_advance(1.0 / 60.0)
		cpu.append((Time.get_ticks_usec() - before) / 1000.0)
		await RenderingServer.frame_post_draw
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	gpu = gpu.slice(200)
	cpu = cpu.slice(200)
	gpu.sort()
	cpu.sort()
	print("gpu_ms median %.4f advance_ms median %.4f case %s" % [gpu[count / 2], cpu[count / 2], args.case])
	get_tree().quit()


var _tree_mesh: ArrayMesh
var _tree_node: MeshInstance3D


func _build_trees(count: int) -> void:
	var tree := Reference.make()
	_sway = MathdotTreeSway.new()
	_sway.bend = 0.012
	_sway.tree_count = count
	assert(_sway.build(tree.parents, tree.starts, tree.ends, tree.radii, tree.leaves) == OK)
	for i in count:
		_winds.push_back(Vector3(9, 0, 3).rotated(Vector3.UP, i * 0.01) * (0.7 + 0.3 * sin(i)))
	_tree_mesh = _make_mesh(tree)
	var material := ShaderMaterial.new()
	var shader := Shader.new()
	var moved: bool = args.mode == "shader"
	if moved:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://out"))
		ResourceSaver.save(MathdotShaders.get_include("swaying_tree"), "res://out/swaying_tree.gdshaderinc")
	shader.code = "\n".join([
		"shader_type spatial;",
		"render_mode cull_disabled;",
		"#include \"res://out/swaying_tree.gdshaderinc\"" if moved else "",
		"uniform sampler2D sway : filter_nearest, repeat_disable;",
		"void vertex() {",
		"	mathdot_sway_tree(sway, INSTANCE_ID, CUSTOM0.xy, VERTEX, NORMAL, TANGENT);" if moved else "",
		"}",
		"void fragment() { ALBEDO = COLOR.rgb; ROUGHNESS = 0.9; }",
	])
	material.shader = shader
	material.set_shader_parameter("sway", _sway.get_texture())
	if count == 1:
		_tree_node = MeshInstance3D.new()
		_tree_node.mesh = _tree_mesh
		_tree_node.material_override = material
		_tree_node.extra_cull_margin = 5
		add_child(_tree_node)
		_camera.look_at_from_position(Vector3(0, 3.0, 8.2), Vector3(0.3, 3.0, 0))
	else:
		var copies := MultiMesh.new()
		copies.transform_format = MultiMesh.TRANSFORM_3D
		copies.mesh = _tree_mesh
		copies.instance_count = count
		for i in count:
			copies.set_instance_transform(i, Transform3D(Basis(), Vector3((i % 20 - 9.5) * 2.5, 0, -(i / 20) * 4.0)))
		var node := MultiMeshInstance3D.new()
		node.multimesh = copies
		node.material_override = material
		node.extra_cull_margin = 5
		add_child(node)
		_camera.look_at_from_position(Vector3(0, 7, 16), Vector3(0, 2, -8))


func _make_mesh(tree: Dictionary) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var places := PackedFloat32Array()
	for b: int in tree.parents.size():
		var start: Vector3 = tree.starts[b]
		var end: Vector3 = tree.ends[b]
		var side := (end - start).normalized().cross(Vector3(0.3, 0.5, 0.81)).normalized()
		var other := (end - start).normalized().cross(side)
		var before: float = tree.radii[tree.parents[b]] if tree.parents[b] >= 0 else tree.radii[b]
		if start != (tree.ends[tree.parents[b]] if tree.parents[b] >= 0 else start) or before > tree.radii[b] * 1.6:
			before = tree.radii[b]
		for ring in 6:
			for s in 10:
				for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
					var angle := (s + corner.x) * TAU / 10
					var along := (ring + corner.y) / 6
					var out: Vector3 = side * cos(angle) + other * sin(angle)
					vertices.push_back(start.lerp(end, along) + out * lerpf(before, tree.radii[b], along))
					normals.push_back(out)
					colors.push_back(Color(0.42, 0.29, 0.19))
					places.append_array([b, along])
		# Leaves, each attached at one place, so that it stays in one piece.
		seed(b)
		for leaf in int(tree.leaves[b] * 900):
			var along := randf_range(0.2, 1.0)
			var out := Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)).normalized()
			var at := start.lerp(end, along) + out * randf_range(0.02, 0.3)
			var u := out.cross(Vector3(0.2, 0.9, 0.4)).normalized() * 0.055
			var v := out.cross(u) * 1.6
			for corner: Vector3 in [-u - v, u - v, u + v, -u - v, u + v, -u + v]:
				vertices.push_back(at + corner)
				normals.push_back(out)
				colors.push_back(Color(0.25, 0.45, 0.13).lightened(randf() * 0.05))
				places.append_array([b, along])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_CUSTOM0] = places
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh


## The same as the shader, on the processor, from the branches alone.
func _move_on_processor() -> void:
	var tree := Reference.make()
	var own := _sway.get_branch_transforms()
	var arrays := _tree_mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var places: PackedFloat32Array = arrays[Mesh.ARRAY_CUSTOM0]
	for i in vertices.size():
		var branch := int(places[i * 2])
		var along := places[i * 2 + 1]
		var weight := along * (2.0 - along)
		# In this tree, every branch grows from the end of its parent.
		var before: Transform3D = own[tree.parents[branch]] if tree.parents[branch] >= 0 else Transform3D()
		normals[i] = (before.basis * normals[i]).lerp(own[branch].basis * normals[i], weight).normalized()
		vertices[i] = (before * vertices[i]).lerp(own[branch] * vertices[i], weight)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	_tree_node.mesh = mesh


func _cutout(kind: String) -> StandardMaterial3D:
	var image := Image.create_empty(256, 256, false, Image.FORMAT_RGBA8)
	var color: Color = {"wire": Color(0.2, 0.2, 0.22), "leaves": Color(0.16, 0.36, 0.1), "grass": Color(0.3, 0.45, 0.12)}[kind]
	for y in 256:
		for x in 256:
			var alpha := 0.0
			if kind == "wire":
				alpha = 1.6 - minf(absf(fposmod(x + y, 32) - 16), absf(fposmod(x - y, 32) - 16))
			elif kind == "leaves":
				var p := Vector2(fposmod(x + (y / 32) * 16, 32) - 16, fposmod(y, 32) - 16).rotated(0.6 + 0.4 * (x / 32 % 3))
				alpha = (1.0 - p.x * p.x / 190.0 - p.y * p.y / 28.0) * 4.0
			else:
				alpha = (1.6 - absf(x % 16 - 7.5 + 2.0 * sin(y * 0.03))) * 1.0
			image.set_pixel(x, y, Color(color, clampf(alpha, 0, 1)))
	if args.mode != "true":
		ProjectSettings.set_setting("rendering/mathdot/match_filtered_cutout_area", args.mode == "mathdot")
		image.generate_mipmaps(false, args.mode != "plain", 0.5)
	var material := StandardMaterial3D.new()
	material.albedo_texture = ImageTexture.create_from_image(image)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	material.alpha_scissor_threshold = 0.5
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR if args.mode == "true" else BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return material


## Three rows of screens, each half as large on the picture as the one before. All show the same number of repeats.
func _build_far() -> void:
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.size = 5.4
	_camera.position.z = 5
	var row := 0
	for kind: String in ["leaves", "grass", "wire"]:
		var material := _cutout(kind)
		material.uv1_scale = Vector3(2, 2, 2)
		var x := -4.6
		for size: float in [1.6, 0.8 * 1.6, 0.6 * 1.6, 0.42 * 1.6, 0.3 * 1.6, 0.21 * 1.6, 0.15 * 1.6, 0.11 * 1.6]:
			var quad := QuadMesh.new()
			quad.size = Vector2(size, size)
			var node := MeshInstance3D.new()
			node.mesh = quad
			node.material_override = material
			node.position = Vector3(x + size / 2, 1.8 - row * 1.8, 0)
			node.rotation.z = 0.12
			x += size + 0.35
			add_child(node)
		row += 1
