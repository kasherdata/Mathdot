extends Node3D
## A dark room with a lamp behind bars. What is in the air decides what the light shows.
##   air=     fog (thin, everywhere), gas (MathdotFire3D), cards (flat smoke pictures),
##            cloud (two FogVolumes), none. Joined with +, for example fog+gas
##   lamp=    map (a shadow map of its own), plain (none), off
##   spell=1  a spell flies through the room instead of the lamp, 6 m/s. spell=still holds it
##   cam=     eye, side, above (an action RPG's camera)
##   frames=  pictures before the one that is kept, 60 for each second
##   out=a.png   one picture, then quit.  gas=a.bin also writes the gas, for the path tracer
##   clip=folder every second picture.  taa=1  linear=1 (no tone curve)  set=name:number changes the gas
##   time=1   prints milliseconds of the graphics card

var args: Dictionary[String, String] = {}
var frame := 0
var spell: Node3D
var gas: Node3D
var total := 0.0
var counted := 0


func box(at: Vector3, size: Vector3, color: Color, turn := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var look := StandardMaterial3D.new()
	look.albedo_color = color
	look.roughness = 1.0
	look.metallic_specular = 0.0
	mesh.material = look
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.position = at
	part.rotation.y = turn
	add_child(part)


func has_air(name_of: String) -> bool:
	return name_of in args.get("air", "fog").split("+")


func make_lamp(shadow: bool, color: Color, energy: float, reach: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = reach
	lamp.omni_attenuation = 2.0
	lamp.shadow_enabled = shadow
	lamp.light_specular = 0.0
	return lamp


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		var both: PackedStringArray = arg.split("=", true, 1)
		args[both[0]] = both[1] if both.size() > 1 else "1"
	# The path tracer's script reads the same list.
	var room: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://room.json"))
	for b: Array in room["boxes"]:
		if b[1] > 4.0 and args.get("cam", "eye") == "above":
			continue # The ceiling.
		box(Vector3(b[0], b[1], b[2]), Vector3(b[3], b[4], b[5]), Color(b[6], b[7], b[8]).linear_to_srgb(), b[9])
	var view := Camera3D.new()
	var c: Array = room["cameras"][args.get("cam", "eye")]
	view.fov = c[6]
	add_child(view)
	view.look_at_from_position(Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]))
	view.near = 0.1
	view.far = 60.0

	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color.BLACK
	world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.ambient_light_energy = 0.0
	world.tonemap_mode = Environment.TONE_MAPPER_LINEAR if args.has("linear") else Environment.TONE_MAPPER_AGX
	world.tonemap_exposure = float(args.get("exposure", "1.0"))
	if has_air("fog") or has_air("cloud"):
		world.volumetric_fog_enabled = true
		world.volumetric_fog_density = room["fog_density"] if has_air("fog") else 0.0
		world.volumetric_fog_albedo = Color.WHITE
		world.volumetric_fog_anisotropy = 0.0
		world.volumetric_fog_length = float(args.get("fog_length", "24"))
		world.volumetric_fog_gi_inject = 0.0
		world.volumetric_fog_ambient_inject = 0.0
		world.volumetric_fog_temporal_reprojection_enabled = args.get("history", "1") == "1"
	var holder := WorldEnvironment.new()
	holder.environment = world
	add_child(holder)
	if args.has("taa"):
		get_viewport().use_taa = true

	var l: Array = room["lamp"]
	if args.has("spell"):
		spell = Node3D.new()
		add_child(spell)
		var ball := MeshInstance3D.new()
		var mesh := SphereMesh.new()
		mesh.radius = 0.09
		mesh.height = 0.18
		var glow := StandardMaterial3D.new()
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = Color(0.5, 0.75, 1.0)
		mesh.material = glow
		ball.mesh = mesh
		ball.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spell.add_child(ball)
		spell.add_child(make_lamp(args.get("lamp", "map") == "map", Color(0.45, 0.7, 1.0), float(args.get("energy", "6")), 9.0))
	elif args.get("lamp", "map") != "off":
		var lamp := make_lamp(args.get("lamp", "map") == "map", Color(l[3], l[4], l[5]).linear_to_srgb(), l[6] * float(args.get("energy", "1")), l[7])
		lamp.position = Vector3(l[0], l[1], l[2])
		add_child(lamp)

	if has_air("gas"):
		gas = ClassDB.instantiate(&"MathdotFire3D") as Node3D
		gas.call(&"apply_preset", 5)
		for key: String in room["gas"]:
			var value: Variant = room["gas"][key]
			if value is Array:
				value = Vector3(value[0], value[1], value[2]) if value.size() == 3 and key != "smoke_color" else Color(value[0], value[1], value[2])
			gas.set(key, type_convert(value, typeof(gas.get(key))))
		for change: String in args.get("set", "").split(",", false):
			var pair: PackedStringArray = change.split(":")
			gas.set(pair[0], type_convert(pair[1].to_float(), typeof(gas.get(pair[0]))))
		var at: Array = room["gas_at"]
		gas.position = Vector3(at[0], at[1], at[2])
		add_child(gas)
	if has_air("cloud"):
		for v: Array in room["clouds"]:
			var volume := FogVolume.new()
			volume.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
			volume.size = Vector3(v[3], v[4], v[5])
			volume.position = Vector3(v[0], v[1], v[2])
			var fog := FogMaterial.new()
			fog.density = v[6]
			fog.albedo = Color(0.9, 0.9, 0.9)
			fog.edge_fade = 0.1
			volume.material = fog
			add_child(volume)
	if has_air("cards"):
		_add_cards(room)
	if args.has("time"):
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)


# Smoke as most games make it: soft round pictures that face the camera.
func _add_cards(room: Dictionary) -> void:
	var puff := GradientTexture2D.new()
	puff.fill = GradientTexture2D.FILL_RADIAL
	puff.fill_from = Vector2(0.5, 0.5)
	puff.fill_to = Vector2(1.0, 0.5)
	puff.gradient = Gradient.new()
	puff.gradient.set_color(0, Color(1, 1, 1, 0.5))
	puff.gradient.set_color(1, Color(1, 1, 1, 0))
	var look := StandardMaterial3D.new()
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_texture = puff
	look.albedo_color = Color(0.8, 0.8, 0.8, 0.6)
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.roughness = 1.0
	look.metallic_specular = 0.0
	look.backlight_enabled = true
	look.backlight = Color(0.5, 0.5, 0.5)
	if args.has("cast") and &"shadow_by_alpha" in look:
		look.set(&"shadow_by_alpha", true)
	var mesh := QuadMesh.new()
	mesh.size = Vector2(1.1, 1.1)
	mesh.material = look
	var random := RandomNumberGenerator.new()
	random.seed = 4
	var at: Array = room["gas_at"]
	for i in 26:
		var card := MeshInstance3D.new()
		card.mesh = mesh
		card.position = Vector3(at[0], 0, at[2]) + Vector3(random.randf_range(-0.8, 0.8), random.randf_range(0.4, 2.5), random.randf_range(-0.8, 0.8))
		add_child(card)


func _process(_delta: float) -> void:
	frame += 1
	var last := int(args.get("frames", "40"))
	if spell:
		var along := 0.0 if args["spell"] == "still" else (frame - last) / 60.0 * 6.0
		spell.position = Vector3(-0.35 + along, 1.55, -1.6)
	if args.has("time"):
		if frame > 60:
			total += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
			counted += 1
		if frame == 360:
			print("GPU ms %.3f" % (total / counted))
			get_tree().quit()
		return
	if args.has("clip") and frame % 2 == 0:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg("%s/%04d.jpg" % [args["clip"], frame / 2], 0.93)
	if frame == last and (args.has("out") or args.has("clip")):
		set_process(false)
		if gas:
			gas.set_process_internal(false)
		await RenderingServer.frame_post_draw
		if args.has("out"):
			get_viewport().get_texture().get_image().save_png(args["out"])
		if args.has("gas") and gas:
			RenderingServer.call_on_render_thread(_write_gas)
			await RenderingServer.frame_post_draw
		get_tree().quit()


func _write_gas() -> void:
	for part: Node in gas.find_children("*", "MeshInstance3D", true, false):
		var look := (part as MeshInstance3D).material_override
		var map: Variant = RenderingServer.material_get_param(look.get_rid(), "gas_map") if look else null
		if map is RID and (map as RID).is_valid():
			var device := RenderingServer.get_rendering_device()
			var picture := RenderingServer.texture_get_rd_texture(map)
			var form := device.texture_get_format(picture)
			var file := FileAccess.open(args["gas"], FileAccess.WRITE)
			for number: int in [form.width, form.height, form.depth, form.format]:
				file.store_32(number)
			file.store_buffer(device.texture_get_data(picture, 0))
			return
