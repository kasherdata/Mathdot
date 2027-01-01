extends SceneTree

var g: Node
var failures := 0
var checks := 0

func _initialize() -> void:
	call_deferred("run")

func wait_ticks(count: int) -> void:
	for i in count:
		await physics_frame

func hold(action: String, count: int) -> void:
	Input.action_press(action)
	await wait_ticks(count)
	Input.action_release(action)
	await wait_ticks(2)

func check(ok: bool, label: String) -> void:
	checks += 1
	if ok:
		print("PASS ", label)
	else:
		failures += 1
		printerr("FAIL ", label)

func trace(label: String) -> void:
	print("TRACE ", label, " stage=", g.stage, " pos=", g.player.position, " next=", g.next_checkpoint, " ticks=", g.ticks_left, " floor_ticks=", g.floor_ticks, " max_y=", g.max_player_y, " events=", g.events, " loss=", g.loss_reason)

func start() -> void:
	await hold("ridge_start", 1)
	await wait_ticks(10)

func fingerprint() -> Array:
	return [g.stage, g.next_checkpoint, g.ticks_left, g.player.position, g.player.velocity, g.events.duplicate(), g.loss_reason, g.floor_ticks, g.max_player_y]

func same_initial(ref: Array) -> bool:
	var now := fingerprint()
	return now[0] == ref[0] and now[1] == ref[1] and now[2] == ref[2] and now[3].distance_to(ref[3]) < 0.01 and now[4].distance_to(ref[4]) < 0.01 and now[5] == ref[5] and now[6] == ref[6] and now[7] == ref[7] and absf(now[8] - ref[8]) < 0.000001

func unchanged_end(action: String) -> void:
	var before: Vector3 = g.player.position
	var time: int = g.ticks_left
	var end_stage: int = g.stage
	await hold(action, 24)
	check(g.player.position.distance_to(before) < 0.0001 and g.ticks_left == time and g.stage == end_stage, "end state freezes input and timer")

func run() -> void:
	g = load("res://ridge.tscn").instantiate()
	root.add_child(g)
	await wait_ticks(3)
	check(g.stage == 0 and g.menu_panel.visible and g.menu_title.text == "RIDGE COURIER", "native title/menu visible")
	await start()
	trace("start")
	check(g.stage == 1 and not g.menu_panel.visible and g.next_checkpoint == 0 and g.ticks_left < 1800 and g.ticks_left > 1770, "native input starts fresh playable state")
	var initial := fingerprint()
	await hold("ridge_forward", 110)
	trace("bypass_first_gate_on_ramp")
	check(g.stage == 1 and g.next_checkpoint == 0 and g.events.has("ignored_2"), "order enforcement: second gate cannot count before first")
	check(g.player.position.x > 8.0 and g.max_player_y > 1.6 and g.player.is_on_floor() and g.floor_ticks > 90, "native CharacterBody3D ascends ramp and is supported by collisions")
	await hold("ridge_forward", 190)
	trace("locked_finish")
	check(g.stage == 1 and g.next_checkpoint == 0 and g.events.has("finish_locked"), "finish locked when all gates skipped")
	await hold("ridge_right", 100)
	trace("fall")
	check(g.stage == 3 and g.loss_reason == "fall" and g.menu_panel.visible and g.menu_title.text == "DELIVERY MISSED", "fall loses and presents end menu")
	await unchanged_end("ridge_forward")
	await start()
	trace("restart_after_fall")
	check(same_initial(initial), "restart after loss resets position, timer, objectives, events and velocity")
	await hold("ridge_left", 18)
	await hold("ridge_forward", 36)
	trace("first_checkpoint")
	check(g.next_checkpoint == 1 and g.events.has("checkpoint_1"), "first gate native area trigger increments once")
	await hold("ridge_back", 20)
	await hold("ridge_forward", 20)
	trace("duplicate_checkpoint")
	check(g.next_checkpoint == 1 and g.events.count("checkpoint_1") == 1, "duplicate gate cannot increment")
	await hold("ridge_right", 18)
	await hold("ridge_forward", 290)
	trace("win")
	check(g.stage == 2 and g.next_checkpoint == 4 and g.events.filter(func(e): return e.begins_with("checkpoint_")) == ["checkpoint_1","checkpoint_2","checkpoint_3","checkpoint_4"] and g.menu_panel.visible and g.menu_title.text == "DELIVERY COMPLETE", "ordered legitimate native movement wins")
	await unchanged_end("ridge_left")
	await start()
	trace("restart_after_win")
	check(same_initial(initial), "restart after win resets fresh identical state")
	await wait_ticks(1810)
	trace("timeout")
	check(g.stage == 3 and g.loss_reason == "timeout" and g.ticks_left == 0 and g.next_checkpoint == 0 and not g.events.has("win"), "no-input negative control times out without winning")
	await unchanged_end("ridge_forward")
	await start()
	check(same_initial(initial), "restart after timeout resets fresh identical state")
	print("RIDGE_ACCEPTANCE checks=", checks, " failures=", failures)
	quit(0 if failures == 0 else 1)
