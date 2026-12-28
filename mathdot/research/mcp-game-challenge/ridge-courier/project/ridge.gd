extends Node3D

const SPEED := 5.5
const GRAVITY := 20.0
const TOTAL_TICKS := 1800
const START_POS := Vector3(-1.0, 0.78, 0.0)
const CHECKPOINTS := [
	Vector3(2.0, 0.8, -1.6),
	Vector3(8.0, 1.55, 0.0),
	Vector3(14.0, 2.3, 0.0),
	Vector3(20.0, 1.3, 0.0)
]
const FINISH := Vector3(26.0, 0.8, 0.0)

enum Stage { MENU, PLAY, WIN, LOSE }
var stage: Stage = Stage.MENU
var next_checkpoint := 0
var ticks_left := TOTAL_TICKS
var player: CharacterBody3D
var camera: Camera3D
var marker_materials: Array[StandardMaterial3D] = []
var checkpoint_labels: Array[Label3D] = []
var hud: Label
var feedback: Label
var menu_panel: PanelContainer
var menu_title: Label
var menu_copy: Label
var menu_button: Button
var events: Array[String] = []
var loss_reason := ""
var was_start := false
var max_player_y := 0.0
var floor_ticks := 0

func _ready() -> void:
	_install_input()
	_build_world()
	_build_ui()
	_update_hud()
	_update_camera()

func _install_input() -> void:
	var keys := {
		"ridge_forward": [KEY_D, KEY_RIGHT],
		"ridge_back": [KEY_A, KEY_LEFT],
		"ridge_left": [KEY_W, KEY_UP],
		"ridge_right": [KEY_S, KEY_DOWN],
		"ridge_start": [KEY_SPACE, KEY_ENTER, KEY_R]
	}
	for action in keys:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in keys[action]:
			var event := InputEventKey.new()
			event.physical_keycode = key
			InputMap.action_add_event(action, event)

func _material(color: Color, glow: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.82
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = glow
	return m

func _box_mesh(parent: Node3D, size: Vector3, position: Vector3, material: Material) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	var primitive := BoxMesh.new()
	primitive.size = size
	mesh.mesh = primitive
	mesh.material_override = material
	mesh.position = position
	parent.add_child(mesh)
	return mesh

func _platform(x0: float, x1: float, y0: float, y1: float, color: Color) -> void:
	var dx := x1 - x0
	var rise := y1 - y0
	var angle := atan2(rise, dx)
	var length := sqrt(dx * dx + rise * rise)
	var size := Vector3(length, 0.5, 6.0)
	var body := StaticBody3D.new()
	body.name = "CourseDeck"
	body.collision_layer = 1
	body.collision_mask = 0
	add_child(body)
	body.rotation.z = angle
	body.position = Vector3((x0 + x1) * 0.5 + sin(angle) * 0.25, (y0 + y1) * 0.5 - cos(angle) * 0.25, 0.0)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	body.add_child(cs)
	_box_mesh(body, size, Vector3.ZERO, _material(color))
	for side in [-1.0, 1.0]:
		_box_mesh(body, Vector3(length, 0.035, 0.10), Vector3(0.0, 0.27, 2.92 * side), _material(Color("#ffd06a"), 0.15))
	_box_mesh(body, Vector3(length, 0.018, 0.035), Vector3(0.0, 0.265, 0.0), _material(Color("#69b6bc")))

func _build_world() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("#23354a")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("#a7c5e0")
	e.ambient_light_energy = 0.65
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -32, 0)
	sun.light_color = Color("#ffe3bd")
	sun.light_energy = 1.5
	sun.shadow_enabled = true
	add_child(sun)
	_platform(-3.0, 5.0, 0.0, 0.0, Color("#3a6b70"))
	_platform(5.0, 11.0, 0.0, 1.5, Color("#477d7c"))
	_platform(11.0, 16.0, 1.5, 1.5, Color("#3a6b70"))
	_platform(16.0, 22.0, 1.5, 0.0, Color("#477d7c"))
	_platform(22.0, 28.0, 0.0, 0.0, Color("#3a6b70"))
	# Silhouette scenery, no collision. The deck edge is deliberately open.
	var dark := _material(Color("#304d60"))
	for x in range(-4, 31, 5):
		_box_mesh(self, Vector3(2.2, 3.0, 2.0), Vector3(float(x), -2.6, -6.0), dark)
		_box_mesh(self, Vector3(1.7, 2.2, 2.4), Vector3(float(x) + 1.0, -2.75, 5.5), dark)
	for i in CHECKPOINTS.size():
		_make_checkpoint(i, CHECKPOINTS[i])
	_make_finish()
	_spawn_player()
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 11.5
	camera.current = true
	add_child(camera)

func _spawn_player() -> void:
	player = CharacterBody3D.new()
	player.name = "Courier"
	player.collision_layer = 2
	player.collision_mask = 1
	player.floor_snap_length = 0.55
	player.floor_max_angle = deg_to_rad(48.0)
	player.position = START_POS
	add_child(player)
	var cs := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.36
	capsule.height = 1.4
	cs.shape = capsule
	player.add_child(cs)
	var m := MeshInstance3D.new()
	var cm := CapsuleMesh.new()
	cm.radius = 0.36
	cm.height = 1.4
	m.mesh = cm
	m.material_override = _material(Color("#ffdf89"))
	player.add_child(m)
	_box_mesh(player, Vector3(0.30, 0.38, 0.48), Vector3(-0.3, 0.14, 0.0), _material(Color("#ed694c")))
	_box_mesh(player, Vector3(0.08, 0.09, 0.44), Vector3(0.34, 0.22, 0.0), _material(Color("#253c52")))

func _checkpoint_area(pos: Vector3, size: Vector3) -> Area3D:
	var area := Area3D.new()
	area.position = pos
	area.collision_layer = 0
	area.collision_mask = 2
	add_child(area)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	area.add_child(cs)
	return area

func _make_checkpoint(index: int, pos: Vector3) -> void:
	var area := _checkpoint_area(pos, Vector3(1.3, 2.5, 1.4))
	area.name = "Checkpoint%d" % (index + 1)
	area.body_entered.connect(_on_checkpoint.bind(index))
	var mat := _material(Color("#f29e38"), 0.28)
	marker_materials.append(mat)
	# Open portal posts and top bar around collision area; no rigid barrier.
	for z in [-0.7, 0.7]:
		_box_mesh(area, Vector3(0.13, 1.95, 0.13), Vector3(0, 0.05, z), mat)
	_box_mesh(area, Vector3(0.13, 0.13, 1.5), Vector3(0, 1.0, 0), mat)
	var label := Label3D.new()
	label.text = "0%d" % (index + 1)
	label.position = Vector3(0, 1.45, 0)
	label.font_size = 58
	label.pixel_size = 0.017
	label.modulate = Color.WHITE
	label.outline_size = 6
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	area.add_child(label)
	checkpoint_labels.append(label)

func _make_finish() -> void:
	var area := _checkpoint_area(FINISH, Vector3(1.4, 2.4, 2.4))
	area.name = "Finish"
	area.body_entered.connect(_on_finish)
	var mat := _material(Color("#8bdb9b"), 0.3)
	for z in [-1.2, 1.2]:
		_box_mesh(area, Vector3(0.22, 2.1, 0.22), Vector3(0, 0.15, z), mat)
	_box_mesh(area, Vector3(0.22, 0.2, 2.6), Vector3(0, 1.25, 0), mat)
	var label := Label3D.new()
	label.text = "FINISH"
	label.position = Vector3(0, 1.7, 0)
	label.font_size = 40
	label.pixel_size = 0.014
	label.outline_size = 6
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	area.add_child(label)

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var ui := Control.new()
	ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(ui)
	var header := PanelContainer.new()
	header.position = Vector2(18, 18)
	var top := StyleBoxFlat.new()
	top.bg_color = Color(0.055, 0.11, 0.17, 0.95)
	top.corner_radius_top_left = 10
	top.corner_radius_top_right = 10
	top.corner_radius_bottom_left = 10
	top.corner_radius_bottom_right = 10
	top.content_margin_left = 18
	top.content_margin_right = 18
	top.content_margin_top = 10
	top.content_margin_bottom = 10
	header.add_theme_stylebox_override("panel", top)
	ui.add_child(header)
	var rows := VBoxContainer.new()
	header.add_child(rows)
	hud = Label.new()
	hud.add_theme_font_size_override("font_size", 27)
	rows.add_child(hud)
	feedback = Label.new()
	feedback.add_theme_font_size_override("font_size", 16)
	feedback.modulate = Color("#cae1e9")
	rows.add_child(feedback)
	menu_panel = PanelContainer.new()
	menu_panel.set_anchors_preset(Control.PRESET_CENTER)
	menu_panel.offset_left = -250
	menu_panel.offset_right = 250
	menu_panel.offset_top = -165
	menu_panel.offset_bottom = 165
	var card := StyleBoxFlat.new()
	card.bg_color = Color(0.055, 0.10, 0.16, 0.97)
	card.border_color = Color("#ebbc67")
	card.set_border_width_all(2)
	card.set_corner_radius_all(14)
	card.content_margin_left = 28
	card.content_margin_right = 28
	card.content_margin_top = 25
	card.content_margin_bottom = 25
	menu_panel.add_theme_stylebox_override("panel", card)
	ui.add_child(menu_panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 15)
	menu_panel.add_child(box)
	menu_title = Label.new()
	menu_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	menu_title.add_theme_font_size_override("font_size", 38)
	menu_title.modulate = Color("#ffda80")
	box.add_child(menu_title)
	menu_copy = Label.new()
	menu_copy.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	menu_copy.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	menu_copy.add_theme_font_size_override("font_size", 19)
	box.add_child(menu_copy)
	menu_button = Button.new()
	menu_button.custom_minimum_size = Vector2(0, 52)
	menu_button.add_theme_font_size_override("font_size", 21)
	menu_button.pressed.connect(_start_game)
	box.add_child(menu_button)
	_show_menu("RIDGE COURIER", "Make four checkpoints in order, then reach the green finish before time runs out. The first gate is on the far side of the deck.\n\nWASD / arrows  •  Space to start", "START DELIVERY")

func _show_menu(title: String, copy: String, button: String) -> void:
	menu_title.text = title
	menu_copy.text = copy
	menu_button.text = button
	menu_panel.visible = true

func _start_game() -> void:
	if stage == Stage.PLAY:
		return
	stage = Stage.PLAY
	next_checkpoint = 0
	ticks_left = TOTAL_TICKS
	events.clear()
	loss_reason = ""
	floor_ticks = 0
	max_player_y = START_POS.y
	# Recreate the native body, not just its transform, to clear cached floor/contact state.
	if is_instance_valid(player):
		player.name = "PreviousCourier"
		player.queue_free()
	_spawn_player()
	menu_panel.visible = false
	feedback.text = "First gate is on the far side. Stay on the ridge!"
	for i in marker_materials.size():
		marker_materials[i].albedo_color = Color("#f29e38")
		marker_materials[i].emission = Color("#f29e38")
		checkpoint_labels[i].text = "0%d" % (i + 1)
	_update_hud()

func _on_checkpoint(body: Node3D, index: int) -> void:
	if body != player or stage != Stage.PLAY:
		return
	if index != next_checkpoint:
		events.append("ignored_%d" % (index + 1))
		feedback.text = "Gate %d is next. Keep the order!" % (next_checkpoint + 1)
		return
	next_checkpoint += 1
	events.append("checkpoint_%d" % next_checkpoint)
	marker_materials[index].albedo_color = Color("#8bdb9b")
	marker_materials[index].emission = Color("#8bdb9b")
	checkpoint_labels[index].text = "OK %d" % next_checkpoint
	feedback.text = "Checkpoint %d delivered!" % next_checkpoint
	_update_hud()

func _on_finish(body: Node3D) -> void:
	if body != player or stage != Stage.PLAY:
		return
	if next_checkpoint != CHECKPOINTS.size():
		events.append("finish_locked")
		feedback.text = "Finish locked: collect all four gates in order."
		return
	stage = Stage.WIN
	player.velocity = Vector3.ZERO
	events.append("win")
	_show_menu("DELIVERY COMPLETE", "All four gates delivered.\nTime left: %.1f s\n\nSpace / R to run again." % (ticks_left / 60.0), "RUN AGAIN")

func _lose(reason: String) -> void:
	if stage != Stage.PLAY:
		return
	stage = Stage.LOSE
	loss_reason = reason
	player.velocity = Vector3.ZERO
	events.append("lose_" + reason)
	_show_menu("DELIVERY MISSED", ("You fell off the ridge." if reason == "fall" else "Time ran out.") + "\n\nSpace / R to retry.", "TRY AGAIN")

func _update_hud() -> void:
	hud.text = "RIDGE  •  %d / 4 GATES  •  %04.1f s" % [next_checkpoint, ticks_left / 60.0]

func _update_camera() -> void:
	var px := clampf(player.position.x, -1.0, 24.0)
	var target := Vector3(px + 2.8, 0.45, 0.0)
	camera.position = target + Vector3(2.6, 8.9, 10.5)
	camera.look_at(target)

func _physics_process(delta: float) -> void:
	var pressed := Input.is_action_pressed("ridge_start")
	var edge := pressed and not was_start
	was_start = pressed
	if edge and stage != Stage.PLAY:
		_start_game()
		_update_camera()
		return
	if stage != Stage.PLAY:
		return
	ticks_left = maxi(0, ticks_left - 1)
	if ticks_left == 0:
		_lose("timeout")
		_update_hud()
		return
	var dir := Vector2(Input.get_axis("ridge_back", "ridge_forward"), Input.get_axis("ridge_left", "ridge_right"))
	if dir.length_squared() > 1.0:
		dir = dir.normalized()
	player.velocity.x = dir.x * SPEED
	player.velocity.z = dir.y * SPEED
	if not player.is_on_floor():
		player.velocity.y -= GRAVITY * delta
	else:
		player.velocity.y = -0.5
	player.move_and_slide()
	max_player_y = maxf(max_player_y, player.position.y)
	if player.is_on_floor():
		floor_ticks += 1
	if player.position.y < -3.0:
		_lose("fall")
	_update_hud()
	_update_camera()
