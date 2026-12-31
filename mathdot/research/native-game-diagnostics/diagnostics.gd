extends SceneTree

const WARMUP := 12
const SAMPLES := 80
const BASE_ITERS := 12000
const SLOW_MULTIPLIER := 10
var variant: String
var process_events := 0
var physics_events := 0
var warmup_physics := 0
var start_process_frames := 0
var start_physics_frames := 0
var start_drawn_frames := 0
var workload_us := PackedInt64Array()
var memory_current := PackedInt64Array()
var memory_peak := PackedInt64Array()
var engine_process_ms := PackedFloat64Array()
var engine_physics_ms := PackedFloat64Array()
var workload_checksum := 0
var game_ticks := 0
var fixture_node: Node
var warning_count := 0
var error_count := 0

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var args := OS.get_cmdline_user_args()
    if args.size() != 1 or not (args[0] in ["--variant=baseline", "--variant=slow", "--variant=fault"]):
        print("MATHDOT_DIAGNOSTICS "+JSON.stringify({"schema":1,"status":"invalid_variant"}))
        quit(2)
        return
    variant = args[0].trim_prefix("--variant=")
    fixture_node = Node.new()
    fixture_node.name = "SyntheticDiagnosticWorld"
    root.add_child(fixture_node)
    process_frame.connect(_on_process_frame)
    physics_frame.connect(_on_physics_frame)

func _on_physics_frame() -> void:
    physics_events += 1

func _work(seed: int, iterations: int) -> int:
    var x := seed
    for i in range(iterations):
        x = (x * 1664525 + 1013904223) & 0x7fffffff
    return x

func _record_integers() -> void:
    if OS.is_debug_build():
        var cur := int(Performance.get_monitor(Performance.MEMORY_STATIC))
        var peak := int(Performance.get_monitor(Performance.MEMORY_STATIC_MAX))
        if cur > 0:
            memory_current.append(cur)
        if peak > 0:
            memory_peak.append(peak)
    var p := Performance.get_monitor(Performance.TIME_PROCESS)
    var ph := Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
    if p > 0.0 and is_finite(p):
        engine_process_ms.append(p * 1000.0)
    if ph > 0.0 and is_finite(ph):
        engine_physics_ms.append(ph * 1000.0)

func _on_process_frame() -> void:
    process_events += 1
    var n := BASE_ITERS * (SLOW_MULTIPLIER if variant=="slow" else 1)
    var start := Time.get_ticks_usec()
    var computed := _work(process_events+101, n)
    var duration := Time.get_ticks_usec()-start
    if process_events <= WARMUP:
        if process_events == WARMUP:
            warmup_physics = physics_events
            start_process_frames = Engine.get_process_frames()
            start_physics_frames = Engine.get_physics_frames()
            start_drawn_frames = Engine.get_frames_drawn()
        return
    workload_us.append(duration)
    workload_checksum = workload_checksum ^ computed
    game_ticks += 1
    _record_integers()
    if game_ticks == SAMPLES:
        warning_count += 1
        push_warning("MATHDOT_DIAGNOSTICS_EXPECTED_WARNING")
        if variant=="fault":
            error_count += 1
            push_error("MATHDOT_DIAGNOSTICS_EXPECTED_FAULT")
        _finish()

func _stats_i(values: PackedInt64Array) -> Variant:
    if values.is_empty():
        return null
    var v := values.duplicate()
    v.sort()
    return {"samples":v.size(),"min":v[0],"median":v[int(v.size()/2)],"p95":v[ceili(v.size()*0.95)-1],"max":v[-1]}

func _stats_f(values: PackedFloat64Array) -> Variant:
    if values.is_empty():
        return null
    var v := values.duplicate()
    v.sort()
    return {"samples":v.size(),"min":v[0],"median":v[int(v.size()/2)],"p95":v[ceili(v.size()*0.95)-1],"max":v[-1]}

func _finish() -> void:
    var result := {
        "schema":1,
        "variant":variant,
        "status":"fault" if error_count>0 else "ok",
        "mode":"headless" if DisplayServer.get_name().to_lower()=="headless" else "rendering",
        "workload_iterations_per_frame":BASE_ITERS*(SLOW_MULTIPLIER if variant=="slow" else 1),
        "workload_checksum":workload_checksum,
        "warmup_process_callbacks":WARMUP,
        "sample_process_callbacks":game_ticks,
        "sample_physics_callbacks":physics_events-warmup_physics,
        "sample_engine_process_frames":Engine.get_process_frames()-start_process_frames,
        "sample_engine_physics_frames":Engine.get_physics_frames()-start_physics_frames,
        "sample_frames_drawn":Engine.get_frames_drawn()-start_drawn_frames,
        "workload_elapsed_us":_stats_i(workload_us),
        "engine_process_frame_ms":_stats_f(engine_process_ms),
        "engine_physics_frame_ms":_stats_f(engine_physics_ms),
        "engine_static_allocated_bytes":_stats_i(memory_current),
        "engine_static_peak_allocated_bytes":_stats_i(memory_peak),
        "engine_object_count":int(Performance.get_monitor(Performance.OBJECT_COUNT)),
        "engine_node_count":int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
        "gpu_frame_ms":null,
        "gpu_memory_bytes":null,
        "gpu_status":"unavailable_headless" if DisplayServer.get_name().to_lower()=="headless" else "not_measured_by_fixture",
        "diagnostic_log_counts":{"fixture_expected_warning":warning_count,"fixture_expected_fault":error_count}
    }
    print("MATHDOT_DIAGNOSTICS "+JSON.stringify(result))
    quit(3 if error_count>0 else 0)
