extends Node3D
## Mirror floor drawn with hardware ray tracing. Options after "--": out=folder rays=0/1 truth=1 things=400 detail=64 bodies=0 all=1 shadow=0 moves=1 seconds=4 flat=1
## truth=1 draws no rays and no floor, but looks from the mirrored place below it: turned over, that is what the mirror has to show.

const SUN := Vector3(0.45, 0.8, 0.35)
const MirrorRays := preload("res://rays.gd")
var o := {"out": "", "rays": "1", "truth": "0", "things": "400", "detail": "64", "bodies": "0", "all": "0", "shadow": "1", "moves": "0", "seconds": "4", "flat": "0"}
var rays: MirrorRays
var movers: Array = []
var times := {}
var frames: Array[float] = []
var start := 0
var warm := 40
var count := 0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.get_slice("=", 1)
	var truth: bool = o.truth == "1"
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.35, 0.5, 0.7)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, 1, 1)
	env.ambient_light_energy = 0.3
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_specular = 0.0
	sun.shadow_enabled = o.shadow == "1"
	sun.directional_shadow_max_distance = 80.0
	add_child(sun)
	sun.look_at_from_position(SUN * 10.0, Vector3.ZERO)
	var camera := Camera3D.new()
	camera.fov = 40.0
	add_child(camera)
	var eye := Vector3(0, 5, 14)
	var aim := Vector3(0, 0.3, 0)
	if truth:
		eye.y = -eye.y
		aim.y = -aim.y
	camera.look_at_from_position(eye, aim)

	var detail := int(o.detail)
	var ball := SphereMesh.new()
	ball.radial_segments = detail
	ball.rings = detail / 2
	var ring := TorusMesh.new()
	ring.inner_radius = 0.25
	ring.outer_radius = 0.5
	ring.rings = detail
	ring.ring_segments = detail / 2
	var post := CapsuleMesh.new()
	post.radius = 0.25
	post.height = 1.7
	post.radial_segments = detail
	post.rings = detail / 4
	var kinds: Array[Mesh] = [ball, ring, post, BoxMesh.new()]
	rays = MirrorRays.new()
	for m in kinds:
		var a := m.surface_get_arrays(0) if m is ArrayMesh else (m as PrimitiveMesh).get_mesh_arrays()
		rays.meshes.append({"vertices": a[Mesh.ARRAY_VERTEX], "normals": a[Mesh.ARRAY_NORMAL], "indices": a[Mesh.ARRAY_INDEX]})
	var random := RandomNumberGenerator.new()
	random.seed = 7
	for i in int(o.things):
		var k := i % 4
		var far := 2.0 + 28.0 * sqrt(random.randf()) if i > 11 else 1.5 + 0.25 * i
		var angle := random.randf() * TAU
		var place := Transform3D(Basis.from_euler(Vector3(random.randf() if k != 2 else 0.0, random.randf() * TAU, 0)), Vector3(sin(angle) * far, 0.9 + random.randf() * 0.8, cos(angle) * far - 4.0))
		var color := Color.from_hsv(random.randf(), 0.7, 0.85).srgb_to_linear()
		var node := MeshInstance3D.new()
		node.mesh = kinds[k]
		var paint := StandardMaterial3D.new()
		paint.albedo_color = color.linear_to_srgb()
		paint.roughness = 1.0
		paint.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		node.material_override = paint
		node.transform = place
		add_child(node)
		var thing := {"mesh": k, "transform": place, "color": color, "moves": o.moves == "1" and i % 4 == 0}
		rays.things.append(thing)
		if thing.moves:
			movers.append([node, thing, place.origin.y])
	if not truth:
		var floor_node := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(80, 80)
		floor_node.mesh = plane
		var polished := StandardMaterial3D.new()
		polished.albedo_color = Color(0.2, 0.2, 0.2)
		polished.roughness = 0.0
		polished.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		floor_node.material_override = polished
		floor_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(floor_node)
	rays.sun = SUN.normalized()
	rays.ambient = Color(0.3, 0.3, 0.3)
	rays.background = env.background_color.srgb_to_linear()
	rays.everywhere = o.all == "1"
	rays.flat = o.flat == "1"
	rays.shadow_rays = o.shadow == "1"
	rays.rebuilt_bodies = int(o.bodies)
	if o.rays == "1" and not truth:
		var effects := Compositor.new()
		effects.compositor_effects = [rays]
		camera.compositor = effects
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


func _process(_delta: float) -> void:
	count += 1
	if rays.error != "":
		print("ERROR ", rays.error)
		get_tree().quit(1)
		return
	for m: Array in movers:
		m[1].transform.origin.y = m[2] + 0.3 * sin(count * 0.03 + m[2] * 9.0)
		m[0].transform = m[1].transform
	if count < warm:
		return
	if count == warm:
		start = Time.get_ticks_msec()
	var device := RenderingServer.get_rendering_device()
	var names := {}
	for i in device.get_captured_timestamps_count():
		names[device.get_captured_timestamp_name(i)] = device.get_captured_timestamp_gpu_time(i)
	for pair: Array in [["bodies", "rays bodies", "rays list"], ["list", "rays list", "rays trace"], ["trace", "rays trace", "rays end"]]:
		if names.has(pair[1]) and names.has(pair[2]):
			times.get_or_add(pair[0], []).append((names[pair[2]] - names[pair[1]]) / 1000000.0)
	frames.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	if Time.get_ticks_msec() - start > float(o.seconds) * 1000.0:
		_finish()


func _finish() -> void:
	set_process(false)
	await RenderingServer.frame_post_draw
	if o.out != "":
		get_viewport().get_texture().get_image().save_png(o.out)
	var line := "%s %s triangles=%d frames=%d" % [RenderingServer.get_current_rendering_driver_name(), RenderingServer.get_video_adapter_name(), rays.triangles, frames.size()]
	times["whole picture"] = frames
	for k: String in times:
		var a: Array = times[k].duplicate()
		a.sort()
		line += "  %s %.3f (%.3f to %.3f)" % [k, a[a.size() / 2], a[int(a.size() * 0.05)], a[int(a.size() * 0.95)]]
	print("RESULT ", o, " ", line)
	get_tree().quit()
