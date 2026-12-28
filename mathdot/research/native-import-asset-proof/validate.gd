extends SceneTree
var checks := 0
var failures := 0
func expect(ok: bool, label: String) -> void:
	checks += 1
	print(label, ": ", "PASS" if ok else "FAIL")
	if not ok:
		failures += 1
func find(n: Node, klass: String) -> Node:
	if n.is_class(klass):
		return n
	for c in n.get_children():
		var f = find(c, klass)
		if f != null:
			return f
	return null
func _initialize() -> void:
	var n: Node
	if OS.get_cmdline_user_args().has("--imported"):
		var packed = ResourceLoader.load("res://fixture.glb", "PackedScene", ResourceLoader.CACHE_MODE_IGNORE)
		expect(packed is PackedScene, "editor-imported native PackedScene")
		if packed is PackedScene:
			n = packed.instantiate()
	else:
		var state := GLTFState.new()
		var doc := GLTFDocument.new()
		var bytes := FileAccess.get_file_as_bytes("res://fixture.glb")
		var err := doc.append_from_buffer(bytes, "", state)
		expect(err == OK, "native GLTFDocument importer")
		if err != OK:
			quit(1)
			return
		n = doc.generate_scene(state)
	expect(n != null, "native scene generation")
	if n == null:
		quit(1)
		return
	var mesh_node = find(n, "MeshInstance3D")
	var skeleton = find(n, "Skeleton3D")
	var player = find(n, "AnimationPlayer")
	expect(mesh_node != null, "mesh instance")
	if mesh_node != null:
		var mesh: Mesh = mesh_node.mesh
		expect(mesh != null and mesh.get_surface_count() == 1, "one mesh surface")
		if mesh != null and mesh.get_surface_count() == 1:
			var arr = mesh.surface_get_arrays(0)
			expect(arr[Mesh.ARRAY_VERTEX].size() == 3 and arr[Mesh.ARRAY_INDEX].size() == 3, "three vertices and indices")
			expect(arr[Mesh.ARRAY_TEX_UV].size() == 3, "UVs")
			var w = arr[Mesh.ARRAY_WEIGHTS]
			var b = arr[Mesh.ARRAY_BONES]
			var valid: bool = w.size() == 12 and b.size() == 12
			for k in range(0, w.size(), 4):
				valid = valid and abs(w[k]+w[k+1]+w[k+2]+w[k+3]-1.0)<0.00001
				for j in range(4):
					valid = valid and b[k+j] == 0 and w[k+j]>=0.0
			expect(valid, "native bone and weight arrays")
			var m = mesh.surface_get_material(0)
			expect(m is StandardMaterial3D and is_equal_approx(m.roughness,0.5), "native material roughness")
			if m is StandardMaterial3D:
				var im = m.albedo_texture.get_image() if m.albedo_texture else null
				expect(im != null and im.get_width() == 2 and im.get_height() == 2, "embedded PNG decoded")
				if im:
					expect(im.get_pixel(0,0).r > 0.9 and im.get_pixel(0,0).g < 0.1, "texture red pixel")
		expect(mesh_node.skin != null and mesh_node.skin.get_bind_count() == 1, "native skin bind")
	expect(skeleton != null and skeleton.get_bone_count() == 1, "one native bone")
	if skeleton:
		expect(skeleton.get_bone_name(0) == "RootJoint", "joint name")
	expect(player != null, "animation player")
	if player:
		var names = player.get_animation_list()
		print("Animations: ", names)
		expect(names.has("Rise"), "named animation")
		if names.has("Rise"):
			var anim = player.get_animation("Rise")
			expect(abs(anim.length-1.0) < 0.0001, "animation duration")
			print("tracks: ",anim.get_track_count())
			var ok := false
			for i in range(anim.get_track_count()):
				if anim.track_get_type(i) == Animation.TYPE_POSITION_3D:
					var p: Vector3 = anim.position_track_interpolate(i, 0.5)
					print("midpoint: ",p)
					ok = ok or abs(p.y-0.5) < 0.0001
			expect(ok, "native animation halfway interpolation")
	n.free()
	print("NATIVE_GLTF_CASES=",checks," FAILURES=",failures)
	quit(0 if failures == 0 else 1)
