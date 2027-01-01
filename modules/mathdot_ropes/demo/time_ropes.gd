extends SceneTree
# What 50 ropes cost at rest and in the wind. Needs a window and a real
# graphics card: GODOT --path . --script res://time_ropes.gd [-- --chain]
func _initialize() -> void:
	run.call_deferred()

func measure() -> Array:
	var gpu := []
	var cpu := []
	for i in 240:
		await process_frame
		if i >= 60:
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
			cpu.append((Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0)
	gpu.sort()
	cpu.sort()
	return [snappedf(gpu[gpu.size() / 2], 0.001), snappedf(cpu[cpu.size() / 2], 0.001)]

func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.look_at_from_position(Vector3(0, 9, 11.5), Vector3.ZERO)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var empty: Array = await measure()
	var chain := "--chain" in OS.get_cmdline_user_args()
	var ropes := []
	for i in 50:
		var r: Node3D = ClassDB.instantiate("MathdotRope3D")
		r.position = Vector3((i % 10 - 5) * 1.5, 1.5, (i / 10 - 2) * 1.5)
		r.end_offset = Vector3(1.4, 0, 0)
		r.rope_length = 1.8
		r.radius = 0.01 if chain else 0.025
		r.look = int(chain)
		root.add_child(r)
		ropes.append(r)
	await create_timer(2.0).timeout
	var rest: Array = await measure()
	for r in ropes:
		r.wind = Vector3(2, 0, 2)
		r.gusts = 1.0
	var blown: Array = await measure()
	print("TIME 50 ", "chains" if chain else "ropes", " [graphics card, processor] ms: empty ", empty, ", at rest ", rest, ", in the wind ", blown)
	quit()
