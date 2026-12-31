extends Node3D
## Normal maps, compressed in different ways. Arguments after "--":
##   mode=source|godot|clean    not compressed, as Godot does, or with rendering/mathdot/cleaner_normal_maps
##   map=waves|metal|leather    which bumps
##   size=512                   of the normal map
##   file=picture.png           a normal map of your own, instead of map=
##   roughness=0.2 metallic=1   of the surface
##   zoom=1                     a closer look
##   direct=1                   hand the compressed picture to the graphics card. Without it, the script unpacks it first,
##                              because the software driver rounds where real cards don't
##   out=picture.png            save a picture and quit

var args := {"mode": "clean", "map": "waves", "size": "512", "file": "", "roughness": "0.2", "metallic": "1", "zoom": "0", "direct": "0", "out": ""}


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		if parts.size() == 2:
			args[parts[0]] = parts[1]
	var source := Image.load_from_file(args.file) if args.file else _draw(int(args.size))
	source.convert(Image.FORMAT_RGB8)
	source.generate_mipmaps(true)
	var image: Image = source.duplicate()
	if args.mode != "source":
		ProjectSettings.set_setting("rendering/mathdot/cleaner_normal_maps", args.mode == "clean")
		var start := Time.get_ticks_usec()
		image.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_NORMAL)
		print("%s %s: %.0f ms, %.3f degrees off" % [args.map, args.mode, (Time.get_ticks_usec() - start) / 1000.0, _degrees_off(image, source)])
		if args.direct != "1":
			image = _unpack(image)
			image.generate_mipmaps()
	_scene(image)
	for i in 4:
		await RenderingServer.frame_post_draw
	if args.out:
		get_viewport().get_texture().get_image().save_png(args.out)
		get_tree().quit()


func _scene(image: Image) -> void:
	var sky := Sky.new()
	sky.sky_material = ProceduralSkyMaterial.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 150, 0)
	add_child(sun)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.55, 0.42, 0.3)
	material.metallic = float(args.metallic)
	material.roughness = float(args.roughness)
	material.normal_enabled = true
	material.normal_texture = ImageTexture.create_from_image(image)
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var plane := MeshInstance3D.new()
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(2, 2)
	plane.mesh = mesh
	plane.material_override = material
	add_child(plane)
	var camera := Camera3D.new()
	add_child(camera)
	camera.look_at_from_position(Vector3(0, 0.75, 1.0), Vector3(0, 0, 0.1))
	if args.zoom == "1":
		camera.look_at_from_position(Vector3(0, 0.22, 0.45), Vector3(0, 0, 0.2))


## How far the directions are off, as the material sees them.
func _degrees_off(image: Image, source: Image) -> float:
	var found := _unpack(image)
	var sum := 0.0
	for y in range(0, source.get_height(), 3):
		for x in range(0, source.get_width(), 3):
			sum += _direction(found.get_pixel(x, y)).angle_to(_direction(source.get_pixel(x, y))) ** 2
	return rad_to_deg(sqrt(sum / (ceilf(source.get_height() / 3.0) * ceilf(source.get_width() / 3.0))))


## The largest level, blended without rounding, as graphics cards do.
func _unpack(image: Image) -> Image:
	var width := image.get_width()
	var data := image.get_data()
	var found := Image.create_empty(width, image.get_height(), false, Image.FORMAT_RGF)
	var at := 0
	for y in range(0, image.get_height(), 4):
		for x in range(0, width, 4):
			var channels: Array[PackedFloat32Array] = []
			for channel in 2:
				var a := data[at] / 255.0
				var b := data[at + 1] / 255.0
				var steps: Array[float] = [a, b]
				var count := 7 if a > b else 5
				for i in range(1, count):
					steps.append(((count - i) * a + i * b) / count)
				steps.append_array([0.0, 1.0])
				var bits := 0
				for i in 6:
					bits |= data[at + 2 + i] << (8 * i)
				var values := PackedFloat32Array()
				for i in 16:
					values.append(steps[(bits >> (3 * i)) & 7])
				channels.append(values)
				at += 8
			for i in 16:
				found.set_pixel(x + i % 4, y + i / 4, Color(channels[0][i], channels[1][i], 0))
	return found


func _direction(color: Color) -> Vector3:
	var x := color.r * 2.0 - 1.0
	var y := color.g * 2.0 - 1.0
	return Vector3(x, y, sqrt(maxf(0.0, 1.0 - x * x - y * y)))


## Invented bumps, from a height that repeats.
func _draw(size: int) -> Image:
	var height := PackedFloat32Array()
	height.resize(size * size)
	var dents: Array[Vector3] = []
	var random := RandomNumberGenerator.new()
	random.seed = 5
	for i in (90 if args.map == "metal" else 1400):
		dents.append(Vector3(random.randf(), random.randf(), random.randf_range(0.6, 1.4)))
	if args.map == "waves":
		for y in size:
			for x in size:
				var u := TAU * x / size
				var v := TAU * y / size
				height[y * size + x] = 0.012 * sin(2 * u + 3 * v) + 0.008 * sin(5 * u - 2 * v + 1.0) + 0.004 * sin(7 * v + 4 * u + sin(3 * u)) + 0.0015 * sin(13 * u + 11 * v)
	else:
		var wide := 0.075 if args.map == "metal" else 0.02
		for dent in dents:
			var r := int(wide * dent.z * size)
			for j in range(-r, r + 1):
				for i in range(-r, r + 1):
					var d := (i * i + j * j) / float(r * r)
					if d < 1.0:
						var at := posmod(int(dent.y * size) + j, size) * size + posmod(int(dent.x * size) + i, size)
						height[at] += (-0.012 if args.map == "metal" else 0.003) * dent.z * (1.0 - d) ** 2
	var image := Image.create_empty(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var dx := (height[y * size + (x + 1) % size] - height[y * size + (x + size - 1) % size]) * size * 0.5
			var dy := (height[((y + 1) % size) * size + x] - height[((y + size - 1) % size) * size + x]) * size * 0.5
			var normal := Vector3(-dx, dy, 1.0).normalized() * 0.5 + Vector3(0.5, 0.5, 0.5)
			image.set_pixel(x, y, Color(normal.x, normal.y, normal.z))
	return image
