extends SceneTree
## Actual engine workload, no candidate engine modification.
## Run with --headless --disable-render-loop --fixed-fps 60 --script bench.gd -- KIND COUNT SCENARIO THREADS

var workload: String
var count: int
var scenario: String
var threads: bool
var rng := RandomNumberGenerator.new()
var map := RID()
var agents: Array[RID] = []
var positions := PackedVector3Array()
var velocities := PackedVector3Array()
var callbacks := 0
var fired := 0
var frame := 0
var running := false
var timer_renew := true
var update_usec := 0

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 4:
		push_error("Expected kind count scenario threads")
		quit(2)
		return
	workload = args[0]
	count = int(args[1])
	scenario = args[2]
	threads = args[3] == "1"
	rng.seed = 2026
	Engine.max_fps = 0
	Engine.physics_ticks_per_second = 60
	call_deferred("_bench")

func _timer_new() -> void:
	var delay := 600.0 if scenario == "idle" else rng.randf_range(0.2, 8.0)
	var timer := create_timer(delay, true, false, false)
	if scenario == "churn":
		timer.timeout.connect(_timer_timeout)

func _timer_timeout() -> void:
	fired += 1
	if timer_renew:
		_timer_new()

func _safe_velocity(_value: Vector3) -> void:
	callbacks += 1

func _setup_crowd() -> void:
	ProjectSettings.set_setting("navigation/avoidance/thread_model/avoidance_use_multiple_threads", threads)
	map = NavigationServer3D.map_create()
	NavigationServer3D.map_set_use_async_iterations(map, false)
	NavigationServer3D.map_set_active(map, true)
	var width := sqrt(float(count) * 4.0)
	for i in range(count):
		var pos := Vector3(rng.randf_range(0, width), 0, rng.randf_range(0, width))
		var angle := rng.randf_range(0, TAU)
		var velocity := Vector3(cos(angle), 0, sin(angle)) * 1.4 if scenario == "moving" else Vector3.ZERO
		positions.append(pos)
		velocities.append(velocity)
		var agent := NavigationServer3D.agent_create()
		agents.append(agent)
		NavigationServer3D.agent_set_map(agent, map)
		NavigationServer3D.agent_set_use_3d_avoidance(agent, false)
		NavigationServer3D.agent_set_radius(agent, 0.4)
		NavigationServer3D.agent_set_max_speed(agent, 1.5)
		NavigationServer3D.agent_set_neighbor_distance(agent, 5.0)
		NavigationServer3D.agent_set_max_neighbors(agent, 10)
		NavigationServer3D.agent_set_time_horizon_agents(agent, 1.0)
		NavigationServer3D.agent_set_position(agent, pos)
		NavigationServer3D.agent_set_velocity(agent, velocity)
		NavigationServer3D.agent_set_avoidance_enabled(agent, true)
		NavigationServer3D.agent_set_avoidance_callback(agent, _safe_velocity)

func _physics_process(delta: float) -> bool:
	if workload == "crowd" and scenario == "moving" and running:
		var t := Time.get_ticks_usec()
		for i in range(count):
			positions[i] += velocities[i] * delta
			NavigationServer3D.agent_set_position(agents[i], positions[i])
		update_usec += Time.get_ticks_usec() - t
	return false

func _stats(values: Array[float]) -> Dictionary:
	values.sort()
	var n := values.size()
	var total := 0.0
	for value in values:
		total += value
	return {"mean": total / n, "p50": values[n / 2], "p95": values[int((n - 1) * 0.95)], "min": values[0], "max": values[n - 1]}

func _bench() -> void:
	var start_setup := Time.get_ticks_usec()
	if workload == "timer":
		for i in range(count):
			_timer_new()
	else:
		_setup_crowd()
	var setup_usec := Time.get_ticks_usec() - start_setup
	running = true
	for i in range(45):
		await process_frame
	var samples: Array[float] = []
	var nav_peak_values: Array[float] = []
	var prev_nav := -1.0
	var t0 := Time.get_ticks_usec()
	var t0_callbacks := callbacks
	var t0_fired := fired
	var t0_update := update_usec
	var last := t0
	var physics_start := Engine.get_physics_frames()
	while samples.size() < 120 or (Time.get_ticks_usec() - t0 < 1800000 and samples.size() < 10000):
		await process_frame
		var now := Time.get_ticks_usec()
		samples.append(float(now - last))
		last = now
		if workload == "crowd":
			var nav_peak := Performance.get_monitor(Performance.TIME_NAVIGATION_PROCESS) * 1000000.0
			if nav_peak > 0.0 and nav_peak != prev_nav:
				nav_peak_values.append(nav_peak)
				prev_nav = nav_peak
	var physics_frames := Engine.get_physics_frames() - physics_start
	running = false
	timer_renew = false
	var result := {"kind": workload, "count": count, "scenario": scenario, "threads": threads, "frames": samples.size(), "physics_frames": physics_frames, "setup_ms": setup_usec / 1000.0, "elapsed_ms": (last - t0) / 1000.0, "frame_us": _stats(samples), "nav_monitor_us": nav_peak_values, "callbacks": callbacks - t0_callbacks, "fired": fired - t0_fired, "script_position_update_us_per_frame": float(update_usec - t0_update) / max(1, physics_frames)}
	print("RESULT ", JSON.stringify(result))
	if workload == "crowd":
		for agent in agents:
			NavigationServer3D.free_rid(agent)
		NavigationServer3D.free_rid(map)
		await process_frame
	quit(0)
