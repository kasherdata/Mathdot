# SPDX-License-Identifier: MIT
extends Node3D
# --close, --arch, --statue, --far: other places to look from. --clean: no plants.
# --young: young plants. --once --shots=FOLDER: one picture. --time: what the plants cost.
const Fixture = preload("fixture.gd")
const Baker = preload("addons/mathdot_overgrowth/baker.gd")

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var fixture := Fixture.new()
	var baker := Baker.new()
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(60, 60)
	ground.mesh = plane
	var earth := StandardMaterial3D.new()
	earth.albedo_color = Color(0.2, 0.2, 0.12)
	earth.roughness = 1.0
	ground.material_override = earth
	add_child(ground)
	for kind in 4:
		var root := fixture.build(self, kind, Vector3([-4.0, 0.0, 2.9, 5.0][kind], 0, 0))
		if "--clean" in args:
			continue
		var young := "--young" in args
		var settings := {"length": 1.6 if young else [5.0, 6.5, 4.5, 2.4][kind], "age": 0.3 if young else 0.9, "density": 0.75, "branching": 0.7,
			"upward": [0.45, 0.6, 0.6, 0.6][kind], "hanging": 0.6, "seed": [4, 11, 5, 6][kind], "leaf_size": [0.1, 0.1, 0.09, 0.07][kind], "budget": 60000}
		var hit := baker.pick(root, root.position + Fixture.STARTS[kind] + Vector3(0, 0, 3), Vector3.FORWARD)
		var began := Time.get_ticks_msec()
		var result := baker.grow(root, hit.point, hit.normal, settings)
		if not result.ok:
			push_error(result.error)
			get_tree().quit(1)
			return
		var plant := baker.build(result, settings)
		plant.position = hit.point
		add_child(plant)
		print("DEMO %s: %d triangles, %d leaves, %.1f m of stems, thinned %s, %d ms" % [["wall", "arch", "pillar", "statue"][kind], result.triangles, result.leaf_count, result.total_length, result.thinned, Time.get_ticks_msec() - began])
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-46, 38, 0)
	sun.shadow_enabled = true
	sun.light_energy = 1.7
	sun.light_color = Color(1, 0.95, 0.86)
	sun.directional_shadow_max_distance = 40
	add_child(sun)
	var world := WorldEnvironment.new()
	var e := Environment.new()
	e.sky = Sky.new()
	e.sky.sky_material = ProceduralSkyMaterial.new()
	e.background_mode = Environment.BG_SKY
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.7
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.ssao_enabled = true
	world.environment = e
	add_child(world)
	var camera := Camera3D.new()
	add_child(camera)
	camera.fov = 40
	var view := [Vector3(0.2, 2.2, 11.0), Vector3(0.0, 1.75, 0)]
	if "--close" in args:
		view = [Vector3(-2.8, 1.6, 2.2), Vector3(-3.7, 1.25, 0)]
	elif "--arch" in args:
		view = [Vector3(-0.9, 1.5, 5.2), Vector3(0.1, 1.9, 0)]
	elif "--statue" in args:
		view = [Vector3(5.0, 2.0, 5.0), Vector3(4.3, 1.7, 0)]
	elif "--far" in args:
		view = [Vector3(0.6, 9, 26), Vector3(0.3, 1.0, 0)]
	camera.look_at_from_position(view[0], view[1])
	for arg in args:
		if arg.begins_with("--shots="):
			for i in 3:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(arg.substr(8).path_join("overgrowth.png"))
	if "--time" in args:
		await time_plants()
		get_tree().quit()
	if "--once" in args:
		get_tree().quit()

# Graphics card time with and without the plants; needs a real graphics card.
func time_plants() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var medians := [[], []]
	for turn in 6:
		for child in get_children():
			if child.has_meta("mathdot_overgrowth"):
				child.visible = turn % 2 == 1
		var times := []
		for i in 120:
			await get_tree().process_frame
			if i >= 30:
				times.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
		times.sort()
		medians[turn % 2].append(times[times.size() / 2])
	for list: Array in medians:
		list.sort()
	print("TIME overgrowth, four plants, ms: without %.3f, with %.3f, difference %.3f" % [medians[0][1], medians[1][1], medians[1][1] - medians[0][1]])
