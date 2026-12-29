extends SceneTree
# Plays one plan in a game and reports what happened. Started by session.cjs, not by hand.
# The game describes itself in res://mathdot_game_test.gd. See README.md.

const GAME := "res://mathdot_game_test.gd"
const MARKER := "MATHDOT_GAME_TEST="
const MAX_FIELDS := 64
const MAX_ROWS := 20000


# What the game's own file gets to work with. Input goes to this game only, never to the computer.
class Play:
	extends RefCounted
	var tree: SceneTree
	var scene: Node
	var held: Dictionary[StringName, bool] = {}

	func open(path: String) -> Node:
		scene = (load(path) as PackedScene).instantiate()
		tree.root.add_child(scene)
		tree.current_scene = scene
		return scene

	func hold(action: StringName) -> void:
		_send(action, true)

	func release(action: StringName) -> void:
		_send(action, false)

	# Pressed for this tick, released by the runner before the next one.
	func tap(action: StringName) -> void:
		_send(action, true)
		tapped.append(action)

	func click(control: Control) -> void:
		var at := control.get_global_transform_with_canvas() * (control.size / 2)
		for pressed: bool in [true, false]:
			var event := InputEventMouseButton.new()
			event.button_index = MOUSE_BUTTON_LEFT
			event.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0
			event.pressed = pressed
			event.position = at
			event.global_position = at
			control.get_viewport().push_input(event, true)

	var tapped: Array[StringName] = []

	func _send(action: StringName, pressed: bool) -> void:
		if not InputMap.has_action(action):
			push_error("The game has no input action called " + action)
			return
		var event := InputEventAction.new()
		event.action = action
		event.pressed = pressed
		Input.parse_input_event(event)
		Input.flush_buffered_events()
		if pressed:
			held[action] = true
		else:
			held.erase(action)

	func _let_go() -> void:
		for action: StringName in tapped:
			_send(action, false)
		tapped.clear()


var play := Play.new()
var game: RefCounted
var actions: Dictionary = {}
var kinds: Dictionary = {}
var first: Dictionary = {}
var now: Dictionary = {}
var tick := 0
var max_ticks := 0
var game_seed := 0
var rows: Array = []
var log_steps: Array = []
var problem := ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("MATHDOT_GAME_TEST_PLAN")))
	max_ticks = int(plan["max_ticks"])
	game_seed = int(plan["seed"])
	play.tree = self
	var script: GDScript = load(GAME) if ResourceLoader.exists(GAME) else null
	if script == null or not script.can_instantiate():
		_finish("no_game_file", -1)
		return
	game = script.new()
	for method: String in ["actions", "start", "act", "observe"]:
		if not game.has_method(method):
			_finish("game_file_lacks_" + method, -1)
			return
	actions = game.actions()
	await _start()
	if not problem:
		first = now
		if plan["describe"]:
			_finish("", -1)
			return
		await _play_steps(plan["steps"])
		return
	_finish(problem, -1)


func _play_steps(steps: Array) -> void:
	var marks: Dictionary = {}
	var way: Array = [] # The steps that lead from a fresh start to this moment.
	for i in steps.size():
		var step: Dictionary = steps[i]
		if step.has("checkpoint"):
			marks[step["checkpoint"]] = {"way": way.duplicate(), "seen": now}
		elif step.has("restore"):
			# There is no general way to copy a running game, so play up to the mark once more.
			var mark: Dictionary = marks.get(step["restore"], {})
			if mark.is_empty():
				problem = "no_such_checkpoint"
			else:
				await _restart()
				way = mark["way"].duplicate()
				for old: Dictionary in way:
					if not problem:
						await _step(old)
				if not problem and now != mark["seen"]:
					problem = "replay_differs:" + ",".join(_differences(now, mark["seen"]))
		elif step.has("restart"):
			await _restart()
			way.clear()
		else:
			await _step(step)
			way.append(step)
		if problem:
			_finish(problem, i)
			return
		log_steps.append({"step": i, "tick": tick})
	_finish("", -1)


func _step(step: Dictionary) -> void:
	if step.has("act"):
		await _act(step)
	elif step.has("wait"):
		await _advance(int(step["wait"]))
	elif step.has("until"):
		var end := tick + int(step["within"])
		var verdict := _holds(step["until"], step["is"], step["value"], 0.0)
		while not verdict and not problem and tick < end:
			await _advance(1)
			verdict = _holds(step["until"], step["is"], step["value"], 0.0)
		if not verdict and not problem:
			problem = "never_happened"
	elif step.has("expect"):
		if not _holds(step["expect"], step["is"], step["value"], float(step.get("within", 0.0))) and not problem:
			problem = "expectation_failed"


func _act(step: Dictionary) -> void:
	var action: String = step["act"]
	if not actions.has(action):
		problem = "unknown_action"
		return
	var args: Dictionary = step.get("with", {}).duplicate()
	var wanted: Dictionary = actions[action]
	if args.size() != wanted.size() or not args.has_all(wanted.keys()):
		problem = "wrong_arguments"
		return
	for key: String in wanted:
		var allowed: Array = wanted[key]
		var value: Variant = args[key]
		if allowed[0] is String:
			if value not in allowed:
				problem = "wrong_argument:" + key
		elif not (value is float) or value < allowed[0] or value > allowed[1]:
			problem = "wrong_argument:" + key
		elif allowed[0] is int:
			if value != floorf(value):
				problem = "wrong_argument:" + key
			args[key] = int(value)
	if not problem:
		game.act(play, action, args)
		await _advance(1)


func _start() -> void:
	seed(game_seed)
	game.start(play)
	await _advance(1)


func _restart() -> void:
	play._let_go()
	for action: StringName in play.held.keys():
		play.release(action)
	if is_instance_valid(play.scene):
		play.scene.queue_free()
	play.scene = null
	await physics_frame
	await process_frame
	if game.has_method("reset"):
		game.reset()
	await _start()
	if not problem and now != first:
		problem = "restart_not_clean:" + ",".join(_differences(now, first))


func _advance(ticks: int) -> void:
	for i in ticks:
		if problem:
			return
		if tick >= max_ticks:
			problem = "out_of_ticks"
			return
		await physics_frame
		play._let_go()
		tick += 1
		_look()


func _look() -> void:
	var seen: Dictionary = game.observe(play)
	var plain: Dictionary = {}
	if seen.is_empty() or seen.size() > MAX_FIELDS:
		problem = "observation_size"
		return
	for key: Variant in seen:
		var kind := typeof(seen[key])
		var value: Variant = _plain(seen[key])
		if not (key is String) or value == null:
			problem = "observation_type:" + str(key)
			return
		if not kinds.has(key):
			if not first.is_empty():
				problem = "observation_changed:" + key
				return
			kinds[key] = type_string(kind)
		elif kinds[key] != type_string(kind):
			problem = "observation_changed:" + key
			return
		plain[key] = value
	if plain.size() != kinds.size():
		problem = "observation_changed"
		return
	if plain != now and rows.size() < MAX_ROWS:
		var changed: Dictionary = {}
		for key: String in _differences(plain, now):
			changed[key] = plain[key]
		rows.append([tick, changed])
	now = plain


static func _plain(value: Variant) -> Variant:
	match typeof(value):
		TYPE_BOOL, TYPE_INT:
			return value
		TYPE_FLOAT:
			return value if is_finite(value) else null
		TYPE_STRING, TYPE_STRING_NAME:
			return str(value).left(256)
		TYPE_VECTOR2, TYPE_VECTOR2I:
			return [value.x, value.y] if Vector2(value).is_finite() else null
		TYPE_VECTOR3, TYPE_VECTOR3I:
			return [value.x, value.y, value.z] if Vector3(value).is_finite() else null
	return null


static func _differences(a: Dictionary, b: Dictionary) -> Array:
	return a.keys().filter(func(key: String) -> bool: return not b.has(key) or a[key] != b[key])


func _holds(field: String, relation: String, value: Variant, within: float) -> bool:
	if not now.has(field):
		problem = "unknown_field"
		return false
	var seen: Variant = now[field]
	var numbers: bool = (seen is int or seen is float) and value is float
	if relation == "near":
		if numbers:
			return absf(seen - value) <= within
		if seen is Array and value is Array and seen.size() == value.size():
			var sum := 0.0
			for i: int in seen.size():
				if not value[i] is float:
					problem = "wrong_type"
					return false
				sum += (seen[i] - value[i]) ** 2
			return sqrt(sum) <= within
		problem = "wrong_type"
		return false
	if not numbers and (typeof(seen) != typeof(value) or relation not in ["==", "!="]):
		problem = "wrong_type"
		return false
	match relation:
		"==":
			return seen == value
		"!=":
			return seen != value
		"<":
			return seen < value
		"<=":
			return seen <= value
		">":
			return seen > value
		">=":
			return seen >= value
	problem = "unknown_relation"
	return false


func _finish(reason: String, step: int) -> void:
	print(MARKER + JSON.stringify({"reason": reason, "step": step, "tick": tick, "seen": now, "steps": log_steps, "fields": kinds, "actions": actions, "rows": rows}, "", true, true))
	quit()
