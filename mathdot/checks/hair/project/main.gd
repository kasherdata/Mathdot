extends Node3D
## Hair made of cards on a plain head, all made by script. Usage:
##   godot --path project -- mode=new out=x.png [cam=near]
## mode: godot = Godot's anisotropic highlight, kajiya = the usual hair shader
## that games write themselves, new = Mathdot's hair, material = the same with a
## StandardMaterial3D and no shader of its own.
## Other keys: cam=near, talk or game, light=front, side or back, hair=black,
## brown or blond, frames=24, move=0.002 (camera), seconds=6 (print GPU time),
## tangents=0 (a mesh without them), taa=0, film=folder (save the last 30 frames), export=folder (for the path tracer).

const CAMS := {
	"near": [Vector3(0.35, 0.12, 0.62), Vector3(0.0, -0.03, 0.0), 26.0],
	"talk": [Vector3(1.2, 0.5, 2.1), Vector3(0.0, -0.05, 0.0), 26.0],
	"game": [Vector3(7.2, 9.9, 7.2), Vector3(0.0, 0.0, 0.0), 40.0],
}
const COLORS := {
	"black": Color(0.13, 0.10, 0.09),
	"brown": Color(0.42, 0.25, 0.15),
	"blond": Color(0.80, 0.62, 0.38),
}
const LIGHTS := {"front": Vector3(-35, 15, 0), "side": Vector3(-30, 95, 0), "back": Vector3(-25, -155, 0), "none": Vector3()}
const SKY := Color(0.42, 0.45, 0.5)
const STRANDS := 48 # On each card.
const POINTS := 14 # Along each strand.
const WIDTH := 0.021 # Of a card, in meters.
const THICK := 0.00022 # Of a strand; real ones are a third of that, but five times as many.

var a := {}


func value(key: String, fallback: String) -> String:
	return a.get(key, fallback)


## Where the head is: an egg.
func outside(p: Vector3, more: float) -> Vector3:
	var r := Vector3(0.078, 0.105, 0.095)
	var k := (p / r).length()
	return p * (1.0 + more / p.length()) / k if k < 1.0 + more / 0.09 else p


## The middle line of each card and its way across.
func locks() -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var all := []
	for layer in 3:
		for i in 190:
			# Roots spread evenly over the top and back of the head.
			var y := 1.0 - 1.05 * (i + rng.randf()) / 190.0
			var angle := i * 2.399963 + layer
			var d := Vector3(cos(angle) * sqrt(maxf(1.0 - y * y, 0.0)), y, sin(angle) * sqrt(maxf(1.0 - y * y, 0.0)))
			if d.z > 0.45 and d.y < 0.72:
				continue # The face.
			var lift := 0.003 + 0.0045 * layer + 0.003 * rng.randf()
			var p := outside(d * 0.05, lift)
			# Parted in the middle, and combed to the sides and back.
			var fall := Vector3(signf(d.x) * 0.9 + rng.randfn() * 0.08, -0.35, -0.35 + rng.randfn() * 0.1).normalized()
			var middle := PackedVector3Array()
			var across := PackedVector3Array()
			var length := 0.24 + 0.05 * rng.randf()
			var wave := rng.randf() * TAU
			for k in POINTS:
				middle.append(p)
				var n := Vector3(p.x, p.y * 0.4, p.z).normalized()
				var free := p.y < -0.01 and (p / Vector3(0.078, 0.105, 0.095)).length() > 0.98
				var along := fall if free else (fall - n * fall.dot(n)).normalized()
				across.append(along.cross(n).normalized())
				p += along * length / (POINTS - 1) + across[k] * sin(wave + k * 0.7) * 0.0012
				fall = (fall + Vector3(0, -0.35, 0)).normalized()
				p = outside(p, lift)
			all.append([middle, across, rng.randf()])
	return all


func strand_across(card: int, strand: int, t: float) -> float:
	var h := hash(card * 1000 + strand)
	var from := (strand + 0.5 + 0.7 * (float(h % 1000) / 1000.0 - 0.5)) / STRANDS
	# Strands gather a little toward the tip.
	return lerpf(from, 0.5 + (from - 0.5) * 0.75, t * t) + 0.006 * sin(t * 9.0 + float(h % 628) / 100.0)


const SHEETS := 4


## The strands of a card as a picture: alpha, and in red a number for each strand.
func strand_picture() -> Image:
	var w := 512
	var h := 512
	var image := Image.create(w * SHEETS, h, false, Image.FORMAT_RGBA8)
	image.fill(Color(0.5, 0.5, 0.5, 0.0))
	var half := THICK / WIDTH * w * 0.5
	for s in SHEETS:
		for y in h:
			var t := (y + 0.5) / h
			for i in STRANDS:
				var x := strand_across(s, i, t) * w
				var thin := half * (1.0 - 0.6 * smoothstep(0.7, 1.0, t))
				for px in range(maxi(int(x - thin - 1.0), 0), mini(int(x + thin + 2.0), w)):
					var cover := clampf(thin + 0.5 - absf(px + 0.5 - x), 0.0, 1.0)
					if cover > 0.0:
						var old := image.get_pixel(s * w + px, y)
						if cover > old.a:
							image.set_pixel(s * w + px, y, Color(float(hash(i * 77 + s) % 1000) / 1000.0, 0.5, 0.5, cover))
	return image


## Mathdot's hair without writing a shader.
func standard(picture: Image) -> StandardMaterial3D:
	var white := picture.duplicate() as Image
	white.adjust_bcs(100.0, 1.0, 1.0) # Only the alpha counts here.
	var m := StandardMaterial3D.new()
	m.albedo_color = COLORS[value("hair", "brown")]
	m.albedo_texture = ImageTexture.create_from_image(white)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_HASH
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.set("specular_mode", 3) # SPECULAR_HAIR, as a number so that other engines can read this script.
	m.roughness = 0.3
	return m


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]
	var cards := locks()
	if a.has("export"):
		var file := FileAccess.open(a.export + "/strands.bin", FileAccess.WRITE)
		file.store_32(cards.size() * STRANDS)
		file.store_32(POINTS)
		for c in cards.size():
			for i in STRANDS:
				for k in POINTS:
					var t := float(k) / (POINTS - 1)
					var p: Vector3 = cards[c][0][k] + cards[c][1][k] * (strand_across(c % SHEETS, i, t) - 0.5) * WIDTH
					file.store_float(p.x)
					file.store_float(p.y)
					file.store_float(p.z)
		get_tree().quit()
		return

	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for c in cards.size():
		for k in POINTS:
			var middle: PackedVector3Array = cards[c][0]
			var x: Vector3 = cards[c][1][k]
			var along := (middle[mini(k + 1, POINTS - 1)] - middle[maxi(k - 1, 0)]).normalized()
			var n := x.cross(along).normalized()
			if n.dot(Vector3(middle[k].x, 0.0, middle[k].z)) < 0.0:
				n = -n
			for s in 2:
				points.append(middle[k] + x * (s - 0.5) * WIDTH)
				normals.append(n)
				tangents.append_array([x.x, x.y, x.z, 1.0 if n.cross(x).dot(along) > 0.0 else -1.0])
				uvs.append(Vector2((c % SHEETS + 0.002 + s * 0.996) / SHEETS, float(k) / (POINTS - 1)))
			if k > 0:
				var q := points.size() - 4
				index.append_array([q, q + 2, q + 1, q + 1, q + 2, q + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	if value("tangents", "1") == "1":
		arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var cache := "%s/strands.png" % value("cache", "user:/")
	var picture := Image.load_from_file(cache) if FileAccess.file_exists(cache) else strand_picture()
	picture.save_png(cache)
	picture.generate_mipmaps()
	var hair := ShaderMaterial.new()
	if value("mode", "new") != "material":
		hair.shader = load("res://%s.gdshader" % value("mode", "new"))
	hair.set_shader_parameter("strands", ImageTexture.create_from_image(picture))
	hair.set_shader_parameter("tone", COLORS[value("hair", "brown")])
	for key: String in a:
		if key.begins_with("p_"):
			hair.set_shader_parameter(key.substr(2), float(a[key]))
	mesh.surface_set_material(0, hair if value("mode", "new") != "material" else standard(picture))
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	add_child(mi)

	var egg := SphereMesh.new()
	egg.radius = 0.5
	egg.height = 1.0
	egg.radial_segments = 96
	egg.rings = 48
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color(0.62, 0.43, 0.34)
	skin.roughness = 0.6
	egg.material = skin
	var head := MeshInstance3D.new()
	head.mesh = egg
	head.scale = Vector3(0.078, 0.105, 0.095) * 2.0
	add_child(head)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = SKY
	env.ambient_light_energy = 1.0
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.ssao_enabled = true
	env.ssao_radius = 0.06
	env.ssao_intensity = 3.0
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = LIGHTS[value("light", "front")]
	sun.light_energy = 2.5
	sun.visible = value("light", "front") != "none"
	sun.shadow_enabled = true
	sun.shadow_bias = 0.01
	sun.shadow_normal_bias = 0.3
	sun.light_angular_distance = 0.5
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 20.0 if value("cam", "near") == "game" else 4.0
	add_child(sun)

	var c: Array = CAMS[value("cam", "near")]
	var cam := Camera3D.new()
	cam.near = 0.05
	cam.far = 60.0
	add_child(cam)
	cam.look_at_from_position(c[0], c[1])
	cam.fov = c[2]
	cam.current = true
	get_viewport().use_taa = value("taa", "1") == "1"
	var frames := int(value("frames", "24"))
	var move := float(value("move", "0"))
	cam.position -= cam.basis.x * move * frames
	for i in frames:
		cam.position += cam.basis.x * move
		await RenderingServer.frame_post_draw
		if a.has("film") and i >= frames - 30:
			get_viewport().get_texture().get_image().save_png("%s/%03d.png" % [a.film, i])
	if a.has("out"):
		get_viewport().get_texture().get_image().save_png(a.out)
	if a.has("seconds"):
		await measure(float(a.seconds))
	get_tree().quit()


## Prints the middle GPU time of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var times: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 2.0) * 1000.0)
	while Time.get_ticks_msec() < end:
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
	times.sort()
	print("GPU ms per frame: %.3f (middle of %d frames), mode %s" % [times[times.size() / 2] if times else 0.0, times.size(), value("mode", "new")])
