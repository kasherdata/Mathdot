extends SceneTree
var events: Array = []
var accelerated: SceneTreeTimer
var postponed: SceneTreeTimer

func _initialize() -> void:
	call_deferred("_run")

func _record(label: String) -> void:
	events.append([label, Engine.get_process_frames()])

func _first() -> void:
	_record("first")
	accelerated.time_left = 0.0
	postponed.time_left = 0.05
	create_timer(0.0).timeout.connect(_record.bind("created_in_callback"))

func _run() -> void:
	create_timer(0.0).timeout.connect(_first)
	accelerated = create_timer(600.0)
	accelerated.timeout.connect(_record.bind("accelerated"))
	postponed = create_timer(0.0)
	postponed.timeout.connect(_record.bind("postponed"))
	for i in range(8):
		await process_frame
	print("CALLBACK_MUTATION ", JSON.stringify(events))
	if events.size() != 4 or events[0][0] != "first" or events[1][0] != "accelerated" or events[1][1] != events[0][1] or events[2][0] != "created_in_callback" or events[2][1] <= events[0][1] or events[3][0] != "postponed" or events[3][1] <= events[2][1]:
		push_error("Unexpected callback ordering")
		quit(1)
		return
	events.clear()
	paused = true
	create_timer(0.03, true).timeout.connect(_record.bind("always"))
	create_timer(0.03, false).timeout.connect(_record.bind("paused"))
	for i in range(5):
		await process_frame
	if events.size() != 1 or events[0][0] != "always":
		quit(1)
		return
	paused = false
	for i in range(5):
		await process_frame
	print("PAUSE ", JSON.stringify(events))
	if events.size() != 2 or events[1][0] != "paused":
		quit(1)
		return
	events.clear()
	Engine.time_scale = 0.5
	create_timer(0.08, true, false, false).timeout.connect(_record.bind("scaled"))
	create_timer(0.08, true, false, true).timeout.connect(_record.bind("unscaled"))
	for i in range(20):
		await process_frame
	Engine.time_scale = 1.0
	print("SCALE ", JSON.stringify(events))
	if events.size() != 2 or events[0][0] != "unscaled" or events[1][0] != "scaled" or events[0][1] >= events[1][1]:
		quit(1)
		return
	print("PASS public timer semantics")
	quit(0)
