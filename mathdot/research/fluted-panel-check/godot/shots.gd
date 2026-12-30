extends SceneTree
# One picture per mesh. Arguments: file with lines "mesh out view wire"
var cam: Camera3D
var root3: Node3D
func load_mesh(path: String, wire: bool) -> ArrayMesh:
	var b := FileAccess.get_file_as_bytes(path)
	var h := b.slice(0, 8).to_int32_array(); var nv := h[0]; var nt := h[1]; var o := 8
	var p := b.slice(o, o + nv * 12).to_vector3_array(); o += nv * 12
	var n := b.slice(o, o + nv * 12).to_vector3_array(); o += nv * 20
	var ix := b.slice(o, o + nt * 12).to_int32_array()
	var a := []; a.resize(Mesh.ARRAY_MAX); var m := ArrayMesh.new()
	if wire:
		var l := PackedVector3Array()
		for i in range(0, ix.size(), 3):
			for e in 3: l.append(p[ix[i + e]] + n[ix[i + e]] * 0.0015); l.append(p[ix[i + (e + 1) % 3]] + n[ix[i + (e + 1) % 3]] * 0.0015)
		a[Mesh.ARRAY_VERTEX] = l; m.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, a); return m
	for i in range(0, ix.size(), 3):
		var t := ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t
	a[Mesh.ARRAY_VERTEX] = p; a[Mesh.ARRAY_NORMAL] = n; a[Mesh.ARRAY_INDEX] = ix
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return m
func _initialize() -> void:
	root3 = Node3D.new(); root.add_child(root3)
	cam = Camera3D.new(); root3.add_child(cam)
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 6.0; sun.light_energy = 1.5; root3.add_child(sun)
	sun.look_at_from_position(Vector3(-1.6, 1.5, 1.0), Vector3.ZERO)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.16, 0.2, 0.27)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.6, 0.7, 0.9); e.ambient_light_energy = 0.35; e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = e; root3.add_child(we); root.msaa_3d = Viewport.MSAA_4X
	var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.82, 0.74, 0.62); mat.roughness = 0.55
	var wm := StandardMaterial3D.new(); wm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; wm.albedo_color = Color(0.05, 0.1, 0.35)
	for line in FileAccess.get_file_as_string("res://jobs.txt").strip_edges().split("\n"):
		var j := line.split(" "); var hold := Node3D.new(); root3.add_child(hold); var mi := MeshInstance3D.new(); hold.add_child(mi)
		if j[0] == "flat":
			var q := QuadMesh.new(); q.size = Vector2(1, 1); mi.mesh = q; mi.position = Vector3(0.5, 0.5, 0.025); var fm := mat.duplicate() as StandardMaterial3D
			fm.normal_enabled = true; fm.normal_texture = ImageTexture.create_from_image(Image.load_from_file("res://normal.png"))
			fm.heightmap_enabled = true; fm.heightmap_texture = ImageTexture.create_from_image(Image.load_from_file("res://height.png")); fm.heightmap_deep_parallax = true; fm.heightmap_min_layers = 32; fm.heightmap_max_layers = 64; fm.heightmap_scale = 2.5
			mi.material_override = fm
		else:
			mi.mesh = load_mesh(j[0], false); mi.material_override = mat
			if j[3] == "1":
				var w := MeshInstance3D.new(); w.mesh = load_mesh(j[0], true); w.material_override = wm; w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; hold.add_child(w)
		cam.fov = 35.0
		if j[2] == "panel": cam.look_at_from_position(Vector3(0.28, 1.62, 0.95), Vector3(0.5, 0.62, 0.0))
		elif j[2] == "front": cam.look_at_from_position(Vector3(-0.1, 0.75, 1.75), Vector3(0.5, 0.5, 0.0))
		elif j[2] == "column": hold.rotation.x = -PI / 2.0; cam.look_at_from_position(Vector3(0.0, 1.0, 2.15), Vector3(0, 0.6, 0))
		for i in 4: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(j[1]); hold.free()
	quit()
