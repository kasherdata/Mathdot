extends SceneTree
# Times the functions the fork changes. Run it on both builds and compare.
func time(label: String, repeats: int, f: Callable) -> void:
	var best := INF
	for i in repeats:
		var t := Time.get_ticks_usec()
		f.call()
		best = minf(best, (Time.get_ticks_usec() - t) / 1000.0)
	print("%-34s %9.3f ms" % [label, best])

func _init() -> void:
	seed(1)
	for n: int in [9, 100, 1000, 8000]:
		var p := PackedVector2Array()
		for i in n:
			p.append(Vector2(randf(), randf()))
		time("delaunay %d points" % n, 3, func() -> void: Geometry2D.triangulate_delaunay(p))
	var img := Image.create_empty(1024, 1024, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.2, 0.4, 0.6))
	for size: int in [256, 700, 2048]:
		time("cubic 1024 to %d" % size, 2, func() -> void: (img.duplicate() as Image).resize(size, size, Image.INTERPOLATE_CUBIC))
	time("mipmaps 1024", 3, func() -> void: (img.duplicate() as Image).generate_mipmaps())
	if Engine.get_version_info().has("major") and img.get_method_argument_count("generate_mipmaps") == 4:
		time("mipmaps 1024, linear light", 3, func() -> void: (img.duplicate() as Image).call("generate_mipmaps", false, false, 0.5, true))
	var noise := FastNoiseLite.new()
	time("noise 512", 2, func() -> void: noise.get_image(537, 537))
	time("seamless noise 512", 2, func() -> void: noise.get_seamless_image(512, 512, false, false, 0.05))
	for kind: String in ["still", "spin", "wander"]:
		time("optimize 20,000 keys, " + kind, 1, func() -> void: rotation_track(kind).optimize())
	var a := Vector3(0, 0, 0); var b := Vector3(1, 0.2, 0); var c := Vector3(0, 1, 1); var d := Vector3(1, -1, 0.5)
	time("100,000 closest segment points", 3, func() -> void:
		for i in 100000:
			Geometry3D.get_closest_points_between_segments(a, b, c, d))
	time("100,000 ray against triangle", 3, func() -> void:
		for i in 100000:
			Geometry3D.ray_intersects_triangle(a, b, c, d, b))
	quit()

func rotation_track(kind: String) -> Animation:
	var a := Animation.new()
	a.length = 1000
	a.add_track(Animation.TYPE_ROTATION_3D)
	var q := Quaternion.IDENTITY
	for i in 20000:
		a.rotation_track_insert_key(0, i / 30.0, q)
		if kind == "spin":
			q = (Quaternion(Vector3.UP, 0.02) * q).normalized()
		elif kind == "wander":
			q = (Quaternion(Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)).normalized(), 0.05) * q).normalized()
	return a
