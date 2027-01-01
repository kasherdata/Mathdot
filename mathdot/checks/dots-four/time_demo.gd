# Runs a demo's main scene, saves a picture with the effect on and off, and times both in turns.
# Use through run.py.
extends SceneTree

const WARM := 150
const SETTLE := 40
const FRAMES := 200
const ROUNDS := 4

var kind := ""
var out := ""
var warm := WARM
var frames := FRAMES
var scene: Node
var swapped: Array = []


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	kind = args[0]
	out = args[1]
	if args.size() > 2: # A quick run, only to see that everything works.
		warm = 60
		frames = 10
	_run()


func of_class(type: String) -> Array:
	return root.find_children("*", type, true, false)


func switch(on: bool) -> void:
	match kind:
		"ground_marks":
			scene.marks.automatic_update = on
			for node in of_class("GeometryInstance3D"):
				if node.material_override is ShaderMaterial:
					if on:
						scene.marks.bind_material(node.material_override)
					else:
						scene.marks.unbind_material(node.material_override)
		"surface_wear":
			if swapped.is_empty():
				for node in of_class("MeshInstance3D"):
					if node.material_override is ShaderMaterial:
						var plain := StandardMaterial3D.new()
						plain.albedo_color = node.material_override.get_shader_parameter("base_color")
						plain.metallic = node.material_override.get_shader_parameter("base_metallic")
						plain.roughness = node.material_override.get_shader_parameter("base_roughness")
						swapped.append([node, node.material_override, plain])
			for entry in swapped:
				entry[0].material_override = entry[1] if on else entry[2]
		"trails":
			for node in of_class("MathdotWeaponTrail3D") + of_class("MathdotLightning3D"):
				node.enabled = on
		"rain":
			scene.rain.enabled = on


func middle(values: Array) -> float:
	values.sort()
	return values[values.size() / 2]


func _run() -> void:
	await process_frame
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	await process_frame
	await process_frame
	scene = current_scene
	var view := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	for i in warm:
		await process_frame
	if frames == FRAMES:
		await create_timer(9.0).timeout # Until the ground demo has walked, burnt and wetted its ground.
	var result := { true: { "gpu": [], "cpu": [], "frame": [] }, false: { "gpu": [], "cpu": [], "frame": [] } }
	for turn in ROUNDS:
		for on in ([true, false] if turn % 2 == 0 else [false, true]):
			switch(on)
			for i in SETTLE:
				await process_frame
			if frames == FRAMES:
				await create_timer(0.5).timeout
			if kind == "rain" and on:
				# The roofs are looked for again after switching on.
				for i in 60:
					await physics_frame
			for i in frames:
				var start := Time.get_ticks_usec()
				await process_frame
				result[on].frame.append((Time.get_ticks_usec() - start) / 1000.0)
				result[on].gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
				result[on].cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(view))
			if turn == ROUNDS - 1:
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_png(out.path_join("%s_%s.png" % [kind, "on" if on else "off"]))
	for on in [false, true]:
		print("TIME %s %s: graphics card %.3f ms, drawing calls %.3f ms, whole frame %.3f ms" % [kind, "on " if on else "off", middle(result[on].gpu), middle(result[on].cpu), middle(result[on].frame)])
	quit()
