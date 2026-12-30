extends Node3D
## godot --path mathdot/checks/water -- scene=harbor water=new look=0 camera=quay time=20 out=/tmp/a.png
## water: none, plain or new. look: 0 realistic, 1 painted. Without out=, it just runs.
## clip=96 writes 96 pictures of a moving scene. set=wind_speed:12.0,look:1 changes the water.

const Kit = preload("res://kit.gd")


func _ready() -> void:
	var args := { "scene": "harbor", "water": "new", "look": "0", "camera": "quay", "time": "20", "out": "", "frames": "12", "set": "", "clip": "0" }
	for arg in OS.get_cmdline_user_args():
		var parts := arg.split("=", true, 1)
		args[parts[0]] = parts[1]
	var look := int(args.look)
	Kit.painted = look == 1

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -152 if args.scene == "harbor" else 128, 0)
	if args.scene == "river":
		sun.rotation_degrees = Vector3(-52, 35, 0)
	sun.light_color = Color(1.0, 0.94, 0.84)
	sun.light_energy = 1.5
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 130.0
	add_child(sun)
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.16, 0.34, 0.66)
	sky_material.sky_horizon_color = Color(0.62, 0.74, 0.86)
	sky_material.ground_horizon_color = Color(0.62, 0.74, 0.86)
	sky_material.ground_bottom_color = Color(0.2, 0.28, 0.33)
	sky_material.sky_curve = 0.12
	var clouds := NoiseTexture2D.new()
	clouds.width = 1024
	clouds.height = 512
	clouds.seamless = true
	clouds.noise = FastNoiseLite.new()
	clouds.noise.frequency = 0.006
	clouds.noise.fractal_octaves = 6
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.5, 0.85])
	ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.75)])
	clouds.color_ramp = ramp
	sky_material.sky_cover = clouds
	sky_material.sky_cover_modulate = Color(0.75, 0.75, 0.75, 0.6)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	environment.sky.sky_material = sky_material
	environment.sky.radiance_size = Sky.RADIANCE_SIZE_256
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.fog_enabled = true
	environment.fog_density = 0.0009
	environment.fog_light_color = Color(0.62, 0.74, 0.86)
	environment.fog_light_energy = 0.9
	environment.fog_sun_scatter = 0.1
	environment.fog_sky_affect = 0.0
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_exposure = 0.9
	environment.tonemap_white = 6.0
	if look == 1:
		environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		environment.tonemap_exposure = 0.95
		sun.light_energy = 1.1
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	var scene: Node3D = load("res://%s.gd" % args.scene).new()
	add_child(scene)
	var water: Node3D = null
	if args.water == "plain":
		scene.plain_water()
	elif args.water == "new":
		water = scene.new_water(look)
		water.set_water_time(float(args.time))
		for pair in args.set.split(",", false):
			var kv: PackedStringArray = pair.split(":")
			water.set(kv[0], str_to_var(kv[1]))

	var view: Array = scene.CAMERAS[args.camera]
	var camera := Camera3D.new()
	camera.fov = view[2]
	camera.near = 0.1
	camera.far = 6000.0
	add_child(camera)
	camera.look_at_from_position(view[0], view[1])
	camera.make_current()

	if args.out == "":
		return
	if water:
		await RenderingServer.frame_post_draw
		var before := Time.get_ticks_usec()
		water.update_ground()
		print("Looking at the ground took %.0f ms." % ((Time.get_ticks_usec() - before) / 1000.0))
	if args.clip != "0":
		# A series of pictures, 24 for each second of water.
		for i in int(args.clip) + 6:
			if water:
				water.set_water_time(float(args.time) + maxi(i - 6, 0) / 24.0)
			await RenderingServer.frame_post_draw
			if i >= 6:
				get_viewport().get_texture().get_image().save_jpg("%s_%04d.jpg" % [args.out.get_basename(), i - 6], 0.92)
		get_tree().quit()
		return
	for i in int(args.frames):
		if water:
			water.set_water_time(float(args.time) + i / 60.0)
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args.out)
	get_tree().quit()
