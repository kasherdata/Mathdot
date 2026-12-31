extends Node2D
## Coin Corridor: original small local game. No assets, network, or saves.

enum State { MENU, PLAYING, WON, LOST }
const START := Vector2(80, 120)
const COIN_POSITIONS := [Vector2(150, 120), Vector2(400, 120), Vector2(560, 320)]
const EXIT_POS := Vector2(560, 120)
const HAZARD_POS := Vector2(220, 320)
const SPEED := 180.0
const ROUND_TICKS := 1200
const PLAYER_LAYER := 1
const WALL_LAYER := 2
const AREA_LAYER := 4

var state: State = State.MENU
var player: CharacterBody2D
var coin_nodes: Array[Area2D] = []
var taken: Array[bool] = []
var coins_collected: int = 0
var ticks_left: int = ROUND_TICKS
var locked_attempts: int = 0
var wall_contacts: int = 0
var loss_reason: String = ""
var gate_visual: Polygon2D
var hud: Label
var overlay: Control
var title_label: Label
var info_label: Label
var start_button: Button
var events: Array[String] = []

func _ready() -> void:
	_install_inputs()
	_build_world()
	_build_ui()
	_update_ui()

func _install_inputs() -> void:
	_inputs_for(&"move_left", [KEY_LEFT, KEY_A])
	_inputs_for(&"move_right", [KEY_RIGHT, KEY_D])
	_inputs_for(&"move_up", [KEY_UP, KEY_W])
	_inputs_for(&"move_down", [KEY_DOWN, KEY_S])
	_inputs_for(&"start_game", [KEY_ENTER, KEY_SPACE])
	_inputs_for(&"restart_game", [KEY_R])

func _inputs_for(action: StringName, keys: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for key in keys:
		var event := InputEventKey.new()
		event.physical_keycode = key
		if not InputMap.action_has_event(action, event):
			InputMap.action_add_event(action, event)

func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 420), Color("#101b28"))
	draw_rect(Rect2(32, 70, 576, 330), Color("#1d3340"))
	for x in range(42, 608, 16):
		draw_line(Vector2(x, 82), Vector2(x, 388), Color("#25414c"), 1)
	for y in range(82, 389, 16):
		draw_line(Vector2(42, y), Vector2(598, y), Color("#25414c"), 1)
	draw_rect(Rect2(32, 70, 576, 330), Color("#456575"), false, 2)
	draw_circle(START, 22, Color("#2c6570"))
	draw_circle(START, 18, Color("#1d3340"))
	draw_rect(Rect2(0, 0, 640, 68), Color("#101b28"))

func _polygon(parent: Node2D, points: PackedVector2Array, color: Color) -> Polygon2D:
	var shape := Polygon2D.new()
	shape.polygon = points
	shape.color = color
	parent.add_child(shape)
	return shape

func _rect(parent: Node2D, size: Vector2, color: Color) -> Polygon2D:
	var h := size * 0.5
	return _polygon(parent, PackedVector2Array([Vector2(-h.x, -h.y), Vector2(h.x, -h.y), Vector2(h.x, h.y), Vector2(-h.x, h.y)]), color)

func _circle(parent: Node2D, radius: float, color: Color) -> Polygon2D:
	var points := PackedVector2Array()
	for i in range(24):
		var a := TAU * float(i) / 24.0
		points.append(Vector2(cos(a), sin(a)) * radius)
	return _polygon(parent, points, color)

func _wall(center: Vector2, size: Vector2) -> void:
	var body := StaticBody2D.new()
	body.position = center
	body.collision_layer = WALL_LAYER
	body.collision_mask = PLAYER_LAYER
	var collider := CollisionShape2D.new()
	var rect_shape := RectangleShape2D.new()
	rect_shape.size = size
	collider.shape = rect_shape
	body.add_child(collider)
	_rect(body, size, Color("#506b78"))
	_rect(body, Vector2(maxf(size.x - 6.0, 1.0), maxf(size.y - 6.0, 1.0)), Color("#6b8790"))
	add_child(body)

func _area(center: Vector2, radius: float) -> Area2D:
	var a := Area2D.new()
	a.position = center
	a.collision_layer = AREA_LAYER
	a.collision_mask = PLAYER_LAYER
	a.monitoring = true
	a.monitorable = false
	var collider := CollisionShape2D.new()
	var circle_shape := CircleShape2D.new()
	circle_shape.radius = radius
	collider.shape = circle_shape
	a.add_child(collider)
	add_child(a)
	return a

func _build_world() -> void:
	_wall(Vector2(320, 76), Vector2(576, 12))
	_wall(Vector2(320, 394), Vector2(576, 12))
	_wall(Vector2(38, 235), Vector2(12, 318))
	_wall(Vector2(602, 235), Vector2(12, 318))
	_wall(Vector2(300, 229), Vector2(24, 130))
	for i in range(COIN_POSITIONS.size()):
		var c := _area(COIN_POSITIONS[i], 10)
		_circle(c, 13, Color("#926124"))
		_circle(c, 10, Color("#f6c45c"))
		_circle(c, 6, Color("#fff0a8"))
		_rect(c, Vector2(3, 10), Color("#d7973d"))
		c.body_entered.connect(_on_coin.bind(i))
		coin_nodes.append(c)
		taken.append(false)
	var hazard := _area(HAZARD_POS, 17)
	_circle(hazard, 20, Color("#751f36"))
	_circle(hazard, 17, Color("#ff6274"))
	var slash := _rect(hazard, Vector2(25, 5), Color("#521925"))
	slash.rotation = PI / 4.0
	var slash2 := _rect(hazard, Vector2(25, 5), Color("#521925"))
	slash2.rotation = -PI / 4.0
	hazard.body_entered.connect(_on_hazard)
	var gate := _area(EXIT_POS, 19)
	_rect(gate, Vector2(39, 39), Color("#0f1e29"))
	gate_visual = _rect(gate, Vector2(31, 31), Color("#ce5970"))
	_rect(gate, Vector2(4, 19), Color("#eaf6ee"))
	_rect(gate, Vector2(19, 4), Color("#eaf6ee"))
	gate.body_entered.connect(_on_gate)
	player = CharacterBody2D.new()
	player.position = START
	player.motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	player.collision_layer = PLAYER_LAYER
	player.collision_mask = WALL_LAYER
	var collider := CollisionShape2D.new()
	var circle_shape := CircleShape2D.new()
	circle_shape.radius = 12
	collider.shape = circle_shape
	player.add_child(collider)
	_circle(player, 15, Color("#101b28"))
	_circle(player, 12, Color("#62dfdc"))
	_circle(player, 4, Color("#d9fffb"))
	add_child(player)

func _label(parent: Control, pos: Vector2, size: Vector2, font_size: int, color: Color, centered: bool = false) -> Label:
	var label := Label.new()
	label.position = pos
	label.size = size
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if centered:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(label)
	return label

func _build_ui() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var ui := Control.new()
	ui.size = Vector2(640, 420)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(ui)
	hud = _label(ui, Vector2(18, 8), Vector2(604, 50), 19, Color("#eaf6ee"))
	overlay = Control.new()
	overlay.size = Vector2(640, 420)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(overlay)
	var shade := ColorRect.new()
	shade.size = Vector2(640, 420)
	shade.color = Color(0.04, 0.08, 0.13, 0.90)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(shade)
	title_label = _label(overlay, Vector2(20, 78), Vector2(600, 66), 38, Color("#fff0a8"), true)
	info_label = _label(overlay, Vector2(24, 145), Vector2(592, 130), 19, Color("#eaf6ee"), true)
	start_button = Button.new()
	start_button.position = Vector2(220, 285)
	start_button.size = Vector2(200, 49)
	start_button.focus_mode = Control.FOCUS_NONE
	start_button.add_theme_font_size_override("font_size", 23)
	start_button.pressed.connect(_start_round)
	overlay.add_child(start_button)

func _input(event: InputEvent) -> void:
	if state != State.PLAYING and (event.is_action_pressed(&"start_game") or event.is_action_pressed(&"restart_game")):
		_start_round()
		get_viewport().set_input_as_handled()

func _start_round() -> void:
	if state == State.PLAYING:
		return
	state = State.PLAYING
	coins_collected = 0
	ticks_left = ROUND_TICKS
	locked_attempts = 0
	wall_contacts = 0
	loss_reason = ""
	events.clear()
	events.append("start")
	for i in range(coin_nodes.size()):
		taken[i] = false
		coin_nodes[i].show()
	player.position = START
	player.velocity = Vector2.ZERO
	_update_ui()

func _physics_process(_delta: float) -> void:
	if state != State.PLAYING:
		return
	var motion := Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	player.velocity = motion * SPEED
	player.move_and_slide()
	if player.get_slide_collision_count() > 0:
		wall_contacts += 1
	ticks_left = maxi(0, ticks_left - 1)
	if ticks_left == 0:
		_finish(false, "Time expired")
	else:
		_update_hud()

func _on_coin(body: Node2D, index: int) -> void:
	if state != State.PLAYING or body != player or taken[index]:
		return
	taken[index] = true
	coins_collected += 1
	coin_nodes[index].hide()
	events.append("coin_" + str(index))
	_update_ui()

func _on_hazard(body: Node2D) -> void:
	if state == State.PLAYING and body == player:
		_finish(false, "Hazard touched")

func _on_gate(body: Node2D) -> void:
	if state != State.PLAYING or body != player:
		return
	if coins_collected == COIN_POSITIONS.size():
		_finish(true, "")
	else:
		locked_attempts += 1
		events.append("gate_locked")

func _finish(won: bool, reason: String) -> void:
	if state != State.PLAYING:
		return
	state = State.WON if won else State.LOST
	loss_reason = reason
	player.velocity = Vector2.ZERO
	events.append("win" if won else "loss:" + reason)
	_update_ui()

func _update_hud() -> void:
	hud.text = "COINS  %d / 3      TIME  %02d     GATE  %s\nArrows / WASD  •  Avoid red hazard  •  Gold coins first" % [coins_collected, ceili(float(ticks_left) / 60.0), "OPEN" if coins_collected == 3 else "LOCKED"]

func _update_ui() -> void:
	_update_hud()
	gate_visual.color = Color("#62df9b") if coins_collected == 3 else Color("#ce5970")
	overlay.visible = state != State.PLAYING
	match state:
		State.MENU:
			title_label.text = "COIN CORRIDOR"
			info_label.text = "Collect all 3 gold coins, then reach the gate.\nAvoid the red hazard. You have 20 seconds.\nMove with arrows or WASD."
			start_button.text = "START  [ENTER]"
		State.WON:
			title_label.text = "ESCAPED!"
			info_label.text = "All three coins collected.\nYou reached the open gate."
			start_button.text = "RESTART  [R]"
		State.LOST:
			title_label.text = "TRY AGAIN"
			info_label.text = loss_reason + "\nCollect the coins and avoid the red hazard."
			start_button.text = "RESTART  [R]"
