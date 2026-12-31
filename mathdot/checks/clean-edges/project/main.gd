extends Node3D
## Things that are hard to smooth, and all of them move: a runner with a sword and hair, a fence of
## thin bars, ropes, striped cloth, leaves in the wind, floor tiles, shiny balls and embers.
## Everything is made here by script. run.py starts it; by hand:
##   godot --fixed-fps 60 --path project -- cam=above aa=taa out=FOLDER
## cam: above = an action RPG's camera that runs along, stand = the same place but the camera
##   stands still, talk = close to a head that turns while the camera glides, turn = at eye height,
##   turning fast, with a sky, flat = above without perspective
## aa: none, fxaa, smaa, msaa2, msaa4, msaa8, taa, fsr2, or several joined with +
## truth=N: N x N pictures of each moment, each moved by a part of a pixel; run.py adds them up
## mask=1: a flat color for each kind of thing
## size=1920x1080, warm=24, frames=8 (the pictures that are saved, raw RGB), seconds=6 (GPU time)
## set:NAME=VALUE changes a project setting that is read while running.

const AT := 1.0 # Seconds at the first saved picture.
const KINDS := ["floor", "thin", "plants", "hero", "hair", "shiny", "embers"]

var a := {}
var view := SubViewport.new()
var camera := Camera3D.new()
var runner := Node3D.new()
var head := Node3D.new()
var blade := Node3D.new()
var legs: Array[Node3D] = []
var embers: Array[Node3D] = []
var rng := RandomNumberGenerator.new()


func value(key: String, otherwise: String) -> String:
	return a.get(key, otherwise)


func paint(color: Color, rough := 0.7, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	return m


func add(parent: Node3D, kind: String, mesh: Mesh, at: Vector3, material: Material, turn := Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = at
	node.rotation = turn
	node.material_override = material
	if value("mask", "0") == "1":
		var flat := StandardMaterial3D.new()
		flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flat.albedo_color = Color(0.1 + 0.1 * KINDS.find(kind), 0, 0).linear_to_srgb()
		flat.cull_mode = BaseMaterial3D.CULL_DISABLED
		node.material_override = flat
	parent.add_child(node)
	return node


func box(x: float, y: float, z: float) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = Vector3(x, y, z)
	return m


func rod(radius: float, height: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.top_radius = radius
	m.bottom_radius = radius
	m.height = height
	m.radial_segments = 12
	return m


func ball(radius: float, height := 0.0) -> Mesh:
	if height > 0.0:
		var c := CapsuleMesh.new()
		c.radius = radius
		c.height = height
		return c
	var m := SphereMesh.new()
	m.radius = radius
	m.height = radius * 2.0
	return m


func picture(image: Image) -> ImageTexture:
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Stone tiles with dark joints and speckles.
func tiles() -> StandardMaterial3D:
	var image := Image.create(512, 512, false, Image.FORMAT_RGB8)
	for y in 512:
		for x in 512:
			var tone := 0.42 + 0.16 * float(hash(Vector2i(x / 128, y / 128)) % 100) / 100.0
			tone += 0.10 * (float(hash(Vector2i(x, y) * 3) % 100) / 100.0 - 0.5)
			if x % 128 < 4 or y % 128 < 4:
				tone = 0.16
			image.set_pixel(x, y, Color(tone, tone * 0.94, tone * 0.84))
	var m := paint(Color.WHITE, 0.85)
	m.albedo_texture = picture(image)
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * 0.5
	return m


func stripes() -> StandardMaterial3D:
	var image := Image.create(256, 8, false, Image.FORMAT_RGB8)
	for x in 256:
		image.fill_rect(Rect2i(x, 0, 1, 8), Color(0.75, 0.68, 0.55) if x / 16 % 2 == 0 else Color(0.55, 0.1, 0.08))
	var m := paint(Color.WHITE, 0.9)
	m.albedo_texture = picture(image)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## Leaves as cards with a cut-out picture that sway in the wind, as most games draw them.
func leaves(at: Vector3, radius: float, count: int) -> void:
	var image := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	image.fill(Color(0.2, 0.32, 0.1, 0.0))
	for i in 7:
		var middle := Vector2(24 + 13 * i, 64 + (22 if i % 2 == 0 else -22))
		for y in range(-22, 23):
			for x in range(-9, 10):
				if Vector2(x / 8.5, y / 21.0).length() < 1.0:
					image.set_pixelv(Vector2i(middle) + Vector2i(x, y), Color(0.22 + 0.02 * i, 0.4 + 0.015 * i, 0.12, 1.0) * (0.8 if absi(x) < 1 else 1.0) + Color(0, 0, 0, 0.2 if absi(x) < 1 else 0.0))
	image.fill_rect(Rect2i(8, 62, 104, 3), Color(0.25, 0.2, 0.1, 1.0))
	var material := ShaderMaterial.new()
	material.shader = load("res://leaves.gdshader")
	material.set_shader_parameter("leaf", picture(image))
	material.set_shader_parameter("flat_mask", value("mask", "0") == "1")
	material.set_shader_parameter("mask_tone", 0.1 + 0.1 * KINDS.find("plants"))
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in count:
		var d := Vector3(rng.randfn(), rng.randfn() * 0.7, rng.randfn()).normalized()
		var p := at + d * radius * pow(rng.randf(), 0.35)
		var x := Vector3(rng.randfn(), rng.randfn() * 0.4, rng.randfn()).normalized() * 0.2
		var y := x.cross(Vector3(rng.randfn(), rng.randfn(), rng.randfn())).normalized() * 0.2
		var n := (d + Vector3.UP * 0.5).normalized()
		for k: int in [0, 1, 2, 2, 1, 3]:
			var u := Vector2(k % 2, k / 2)
			tool.set_normal(n)
			tool.set_uv(u)
			tool.add_vertex(p + x * (u.x * 2.0 - 1.0) + y * (u.y * 2.0 - 1.0))
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = material
	view_root.add_child(node)


## The hair test's locks (mathdot/checks/hair), hung on this head.
func hair(parent: Node3D) -> void:
	var kit: Node3D = load("res://hair.gd").new()
	var cards: Array = kit.locks()
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var points: int = kit.POINTS
	for c in cards.size():
		var middle: PackedVector3Array = cards[c][0]
		for k in points:
			var x: Vector3 = cards[c][1][k]
			var along := (middle[mini(k + 1, points - 1)] - middle[maxi(k - 1, 0)]).normalized()
			var n := x.cross(along).normalized()
			if n.dot(Vector3(middle[k].x, 0.0, middle[k].z)) < 0.0:
				n = -n
			for s in 2:
				tool.set_normal(n)
				tool.set_tangent(Plane(x, 1.0 if n.cross(x).dot(along) > 0.0 else -1.0))
				tool.set_uv(Vector2((c % 4 + 0.002 + s * 0.996) / 4.0, float(k) / (points - 1)))
				tool.add_vertex(middle[k] + x * (s - 0.5) * kit.WIDTH)
			if k > 0:
				var q: int = (c * points + k) * 2 - 2
				for i: int in [0, 2, 1, 1, 2, 3]:
					tool.add_index(q + i)
	var cache := "%s/strands.png" % value("cache", "user:/")
	var image: Image = Image.load_from_file(cache) if FileAccess.file_exists(cache) else kit.strand_picture()
	if not FileAccess.file_exists(cache):
		image.save_png(cache)
	kit.free()
	var material := ShaderMaterial.new()
	material.shader = load("res://%s.gdshader" % value("hair", "hair_new"))
	material.set_shader_parameter("strands", picture(image))
	material.set_shader_parameter("tone", Color(0.42, 0.25, 0.15))
	if value("truth", "0") != "0":
		material.set_shader_parameter("hash_scale", 0.05) # Finer dots than the parts of a pixel, so that they average out.
	add(parent, "hair", tool.commit(), Vector3.ZERO, material)


func build() -> void:
	rng.seed = 5
	var stone := tiles()
	add(view_root, "floor", box(80, 1, 40), Vector3(0, -0.5, 0), stone)
	for i in 5:
		add(view_root, "floor", box(4.6, 0.9, 0.4), Vector3(-12.0 + i * 5.2, 0.45, -5.2), stone)
	# A fence of thin bars, with a rail on top.
	for i in 90:
		add(view_root, "thin", rod(0.012, 1.1), Vector3(-9.0 + i * 0.14, 0.55, 1.3), paint(Color(0.07, 0.07, 0.08), 0.4, 0.6))
	add(view_root, "thin", box(12.6, 0.03, 0.03), Vector3(-2.77, 1.1, 1.3), paint(Color(0.07, 0.07, 0.08), 0.4, 0.6))
	# Posts with ropes between them.
	for i in 6:
		add(view_root, "thin", rod(0.05, 3.0), Vector3(-10.0 + i * 3.0, 1.5, -2.6), paint(Color(0.45, 0.3, 0.18)))
		for k in 3:
			add(view_root, "thin", rod(0.008, 3.0), Vector3(-8.5 + i * 3.0, 2.9 - k * 0.3, -2.6), paint(Color(0.8, 0.75, 0.6)), Vector3(0, 0, PI / 2 + 0.04 * (k - 1)))
	var cloth := PlaneMesh.new()
	cloth.size = Vector2(3.0, 1.8)
	add(view_root, "floor", cloth, Vector3(3.2, 2.2, -3.2), stripes(), Vector3(0.35, 0.0, 0.0))
	for i in 7:
		add(view_root, "shiny", ball(0.16), Vector3(-6.0 + i * 1.7, 0.16, 2.3), paint(Color(0.9, 0.68, 0.3), 0.12 + 0.03 * i, 1.0))
	for i in 9:
		add(view_root, "shiny", box(0.5, 0.35, 0.35), Vector3(-7.0 + i * 1.6, 0.175, -1.7), paint(Color(0.35, 0.4, 0.5), 0.25), Vector3(0, i * 0.7, 0))
	leaves(Vector3(-3.4, 1.6, -3.7), 1.3, 900)
	leaves(Vector3(2.0, 0.5, 3.1), 0.7, 260)
	add(view_root, "plants", rod(0.08, 1.6), Vector3(-3.4, 0.7, -3.7), paint(Color(0.3, 0.22, 0.15)))

	var red := paint(Color(0.6, 0.12, 0.1))
	add(runner, "hero", ball(0.2, 0.8), Vector3(0, 1.15, 0), red)
	for i in 2:
		var leg := Node3D.new()
		leg.position = Vector3(0, 0.82, 0.1 if i == 0 else -0.1)
		add(leg, "hero", ball(0.075, 0.82), Vector3(0, -0.4, 0), paint(Color(0.16, 0.16, 0.24)))
		runner.add_child(leg)
		legs.append(leg)
	blade.position = Vector3(0.1, 1.25, 0.28)
	add(blade, "hero", box(1.05, 0.05, 0.012), Vector3(0.8, 0, 0), paint(Color(0.85, 0.88, 0.95), 0.25, 1.0))
	runner.add_child(blade)
	head.position = Vector3(0.0, 1.72, 0.0)
	var egg := ball(0.5)
	add(head, "hero", egg, Vector3.ZERO, paint(Color(0.62, 0.43, 0.34), 0.6)).scale = Vector3(0.078, 0.105, 0.095) * 2.0
	hair(head)
	runner.add_child(head)
	view_root.add_child(runner)

	var glow := paint(Color(1.0, 0.45, 0.12))
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.albedo_color = Color(4.0, 1.6, 0.4)
	for i in 40:
		embers.append(add(view_root, "embers", ball(0.018), Vector3.ZERO, glow))


var view_root := Node3D.new()


## Everything that moves, at a time. The leaves move by the engine's own TIME.
func pose(t: float) -> void:
	var talk := value("cam", "above") == "talk"
	var speed := 5.0 if not talk else 0.0
	runner.position = Vector3(speed * (t - AT) - 1.2, 0, 0)
	for i in 2:
		legs[i].rotation.z = sin(t * 11.0 + i * PI) * (0.8 if not talk else 0.0)
	blade.rotation = Vector3(0, 0, 0.6 - (t - AT) * (16.0 if not talk else 0.0))
	head.rotation = Vector3(0, PI * 0.5 + (t - AT) * (0.5 if talk else 0.0), 0) if not talk else Vector3(0, 0.3 + (t - AT) * 0.7, 0)
	for i in embers.size():
		var u := fposmod(t * 0.7 + i * 0.137, 1.0)
		embers[i].position = Vector3(0.7 + 0.5 * sin(i * 1.9 + u * 3.0), 0.2 + u * 2.4, 0.9 + 0.5 * cos(i * 2.7 + u * 2.0))
	match value("cam", "above"):
		"talk":
			var target := runner.position + head.position + Vector3(0, -0.04, 0)
			camera.fov = 28
			camera.look_at_from_position(target + Vector3(0.35 + 0.12 * (t - AT), 0.12, 1.15), target)
		"stand":
			camera.fov = 40
			camera.look_at_from_position(Vector3(-1.0, 9.9, 9.9), Vector3(-1.0, 0.0, 0.0))
		"turn":
			camera.fov = 60
			camera.look_at_from_position(Vector3(0.5, 1.6, 7.0), Vector3(0.5, 1.8, 0.0))
			camera.rotate_y((t - AT) * 1.2)
		"flat":
			camera.projection = Camera3D.PROJECTION_ORTHOGONAL
			camera.size = 10.0
			camera.look_at_from_position(runner.position + Vector3(0, 9.9, 9.9), runner.position)
		_:
			camera.fov = 40
			camera.look_at_from_position(runner.position + Vector3(0, 9.9, 9.9), runner.position)


func smooth() -> void:
	for way in value("aa", "none").split("+"):
		match way:
			"fxaa": view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
			"smaa": view.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
			"msaa2": view.msaa_3d = Viewport.MSAA_2X
			"msaa4": view.msaa_3d = Viewport.MSAA_4X
			"msaa8": view.msaa_3d = Viewport.MSAA_8X
			"taa": view.use_taa = true
			"fsr2":
				view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
				view.fsr_sharpness = float(value("sharp", "2.0"))


func save(name_: String) -> void:
	var image := view.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	var file := FileAccess.open("%s/%s.rgb" % [a.out, name_], FileAccess.WRITE)
	file.store_buffer(image.get_data())
	file.close()


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		if kv.size() == 2:
			a[kv[0]] = kv[1]
			if kv[0].begins_with("set:"):
				ProjectSettings.set_setting(kv[0].substr(4), str_to_var(kv[1]))
	var size := value("size", "1920x1080").split("x")
	view.size = Vector2i(int(size[0]), int(size[1]))
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.own_world_3d = true
	view.positional_shadow_atlas_size = 2048
	add_child(view)
	view.add_child(view_root)
	build()
	smooth()

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.5, 0.58, 0.7)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.68, 0.82)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_AGX if value("mask", "0") == "0" and value("plain", "0") == "0" else Environment.TONE_MAPPER_LINEAR
	if value("cam", "above") == "turn":
		var sky := FastNoiseLite.new()
		sky.frequency = 0.02
		var clouds := NoiseTexture2D.new()
		clouds.noise = sky
		clouds.seamless = true
		clouds.width = 2048
		var air := PanoramaSkyMaterial.new()
		air.panorama = clouds
		env.sky = Sky.new()
		env.sky.sky_material = air
		env.background_mode = Environment.BG_SKY
		await clouds.changed
	var world := WorldEnvironment.new()
	world.environment = env
	view_root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 35, 0)
	sun.light_energy = 2.2
	sun.shadow_enabled = value("mask", "0") == "0"
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 30.0 if value("cam", "above") != "talk" else 6.0
	view_root.add_child(sun)
	for i in 4:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(-7.0 + i * 3.6, 2.4, 2.6)
		lamp.light_color = Color(1.0, 0.72, 0.4)
		lamp.light_energy = 2.5
		lamp.omni_range = 5.0
		view_root.add_child(lamp)
	camera.near = 0.05
	camera.far = 80.0
	view_root.add_child(camera)

	var warm := int(value("warm", "24"))
	var frames := int(value("frames", "8"))
	var parts := int(value("truth", "0"))
	if value("cam", "above") == "talk":
		add_wall()
	for i in warm + frames:
		# In truth mode the time stands still while the parts of a pixel are drawn.
		Engine.time_scale = 1.0
		pose(AT + (i - warm) / 60.0)
		if parts > 0 and i >= warm:
			view.texture_mipmap_bias = -log(parts) / log(2.0)
			for k in parts * parts:
				# Also by whole pixels, which run.py takes back: noise that sticks to the screen averages out.
				var part := Vector2((k % parts + 0.5) / parts - 0.5, (k / parts + 0.5) / parts - 0.5) + Vector2(k * 5 % 17, k * 3 % 13)
				shift(part)
				await RenderingServer.frame_post_draw
				Engine.time_scale = 0.0
				save("%03d_%03d" % [i - warm, k])
		else:
			await RenderingServer.frame_post_draw
			if a.has("out") and i >= warm:
				save("%03d" % (i - warm))
	if a.has("shot"):
		view.get_texture().get_image().save_png(a.shot)
	if a.has("seconds"):
		await measure(float(a.seconds))
	get_tree().quit()


func add_wall() -> void:
	add(view_root, "floor", box(6, 3, 0.2), Vector3(-1.2, 1.5, -1.6), tiles())


## Moves the picture by a part of a pixel, without moving the eye.
func shift(part: Vector2) -> void:
	if camera.projection == Camera3D.PROJECTION_ORTHOGONAL:
		camera.h_offset = part.x * camera.size / view.size.y
		camera.v_offset = part.y * camera.size / view.size.y
		return
	var high := 2.0 * camera.near * tan(deg_to_rad(camera.fov) * 0.5)
	var pixel := high / view.size.y
	camera.set_frustum(high, part * pixel, camera.near, camera.far)


## Prints the middle GPU time of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var id := view.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(id, true)
	var times: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 2.0) * 1000.0)
	var i := 0
	while Time.get_ticks_msec() < end:
		i += 1
		pose(AT + fmod(i / 60.0, 1.0))
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(id))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), aa %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("aa", "none")])
