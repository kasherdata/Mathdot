extends SceneTree

const GameScene := preload("res://main.tscn")
var game: Node2D
var checks: int = 0
var failures: Array[String] = []
var observations: Dictionary = {}

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("COIN_CORRIDOR_FAIL " + label)

func _frames(n: int) -> void:
	for i in range(n):
		await physics_frame
		await process_frame

func _hold(action: StringName, ticks: int) -> void:
	Input.action_press(action)
	await _frames(ticks)
	Input.action_release(action)
	await _frames(1)

func _tap(action: StringName) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	Input.parse_input_event(event)
	await process_frame
	event = InputEventAction.new()
	event.action = action
	event.pressed = false
	Input.parse_input_event(event)
	await _frames(1)

func _record() -> Dictionary:
	return {"state": game.state, "position": [game.player.position.x, game.player.position.y], "coins": game.coins_collected, "ticks": game.ticks_left, "contacts": game.wall_contacts, "locked_attempts": game.locked_attempts, "loss": game.loss_reason, "events": game.events.duplicate()}

func _fresh(label: String) -> void:
	_check(game.state == game.State.PLAYING, label + " playing")
	_check(game.player.position.distance_to(game.START) < 0.01, label + " reset position")
	_check(game.coins_collected == 0 and game.taken == [false, false, false], label + " reset coins")
	_check(game.wall_contacts == 0 and game.locked_attempts == 0 and game.loss_reason == "", label + " reset counters")
	_check(game.ticks_left >= game.ROUND_TICKS - 3 and game.ticks_left <= game.ROUND_TICKS, label + " reset timer")
	_check(not game.overlay.visible and game.events == ["start"], label + " reset UI/event state")

func _win_route(duplicate: bool) -> void:
	if duplicate:
		await _hold(&"move_right", 24)
		_check(game.coins_collected == 1, "first coin through Area2D")
		await _hold(&"move_left", 8)
		await _hold(&"move_right", 8)
		_check(game.coins_collected == 1, "reenter collected coin does not score twice")
		await _hold(&"move_right", 136)
	else:
		await _hold(&"move_right", 160)
	_check(game.coins_collected == 2, "two coins and no extra")
	_check(game.state == game.State.PLAYING and game.locked_attempts >= 1, "locked exit cannot win before third coin")
	observations["locked_exit"] = _record()
	await _hold(&"move_down", 66)
	_check(game.coins_collected == 3 and game.state == game.State.PLAYING, "third coin opens gate, not automatic victory")
	await _hold(&"move_up", 66)
	_check(game.state == game.State.WON and game.coins_collected == 3, "legitimate route wins")
	_check(game.overlay.visible and game.events[-1] == "win", "win end screen and event")
	observations["win"] = _record()

func _run() -> void:
	game = GameScene.instantiate()
	root.add_child(game)
	await _frames(3)
	_check(game.state == game.State.MENU and game.overlay.visible, "title menu visible")
	_check(game.title_label.text == "COIN CORRIDOR", "title text")
	await _hold(&"move_right", 10)
	_check(game.state == game.State.MENU and game.player.position == game.START, "menu input cannot move player or win")
	await _tap(&"start_game")
	_fresh("start")
	await _hold(&"move_down", 34)
	await _hold(&"move_right", 100)
	_check(game.state == game.State.PLAYING and game.player.position.x < 278 and game.wall_contacts > 0, "native wall collision blocks crossing")
	_check(game.coins_collected == 0, "wall branch has no coins")
	observations["wall"] = _record()
	await _hold(&"move_left", 18)
	await _hold(&"move_down", 33)
	_check(game.state == game.State.LOST and game.loss_reason == "Hazard touched", "actual hazard contact loses")
	_check(game.overlay.visible and game.events[-1] == "loss:Hazard touched", "hazard end screen")
	observations["hazard_loss"] = _record()
	var frozen: Dictionary = _record()
	await _hold(&"move_right", 10)
	_check(_record() == frozen, "loss freezes movement and timer")
	await _tap(&"restart_game")
	_fresh("restart from hazard")
	await _win_route(true)
	frozen = _record()
	await _hold(&"move_left", 10)
	_check(_record() == frozen, "win freezes movement and timer")
	await _tap(&"restart_game")
	_fresh("restart from win")
	await _frames(game.ROUND_TICKS + 2)
	_check(game.state == game.State.LOST and game.ticks_left == 0 and game.loss_reason == "Time expired", "no-input timeout loses")
	_check(game.coins_collected == 0 and game.overlay.visible, "no-input cannot falsely win")
	observations["timeout_loss"] = _record()
	await _tap(&"restart_game")
	_fresh("restart from timeout")
	await _win_route(false)
	_check(game.events.count("coin_0") == 1 and game.events.count("coin_1") == 1 and game.events.count("coin_2") == 1, "replay collects each coin exactly once")
	observations["replay_win"] = _record()
	print("COIN_CORRIDOR_RESULT=" + JSON.stringify({"checks": checks, "failures": failures, "observations": observations}))
	game.queue_free()
	await process_frame
	quit(0 if failures.is_empty() else 1)
