# SPDX-License-Identifier: MIT
@tool
extends EditorPlugin
# Turn "Grow" on and click a surface in the 3D view.
const Baker = preload("baker.gd")
const SETTINGS := [
	["length", "Length (m)", 0.2, 20.0, 0.1, 4.0, "How far the longest stems reach from the click."],
	["age", "Age", 0.0, 1.0, 0.05, 0.8, "More and thicker stems, larger leaves."],
	["density", "Density", 0.0, 1.0, 0.05, 0.7, "How closely it covers the surface."],
	["branching", "Branching", 0.0, 1.0, 0.05, 0.6, "0 is a single stem."],
	["upward", "Upward pull", 0.0, 1.0, 0.05, 0.7, "0 spreads to all sides."],
	["hanging", "Hanging", 0.0, 1.0, 0.05, 0.5, "How often stems let go at edges and under arches."],
	["leaf_size", "Leaf size (m)", 0.02, 0.4, 0.005, 0.085, ""],
	["radius", "Thickest stem (m)", 0.003, 0.09, 0.001, 0.014, "Radius."],
	["autumn", "Autumn", 0.0, 1.0, 0.05, 0.0, "Share of red and yellow leaves."],
	["light_x", "Light from X", -1.0, 1.0, 0.05, 0.3, "Leaves turn towards it."],
	["light_y", "Light from Y", -1.0, 1.0, 0.05, 1.0, ""],
	["light_z", "Light from Z", -1.0, 1.0, 0.05, 0.4, ""],
	["budget", "Most triangles", 200.0, 2000000.0, 100.0, 30000.0, "Of the finest level, leaves included. Over it, the plant gets thinner."],
	["seed", "Seed", 1.0, 1000000.0, 1.0, 3.0, "The same seed and settings give the same plant."],
]
var panel: VBoxContainer
var grow: CheckButton
var roots: CheckButton
var new_seed: CheckButton
var status: Label
var fields := {}

func _enter_tree() -> void:
	panel = VBoxContainer.new()
	panel.name = "Overgrowth"
	grow = _switch("Grow on click", false)
	roots = _switch("Roots (downwards, no leaves)", false)
	new_seed = _switch("New seed after each plant", true)
	for spec: Array in SETTINGS:
		var row := HBoxContainer.new()
		var label := Label.new()
		label.text = spec[1]
		label.tooltip_text = spec[6]
		label.mouse_filter = Control.MOUSE_FILTER_PASS
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(label)
		var spin := SpinBox.new()
		spin.min_value = spec[2]
		spin.max_value = spec[3]
		spin.step = spec[4]
		spin.value = spec[5]
		spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(spin)
		panel.add_child(row)
		fields[spec[0]] = spin
	status = Label.new()
	status.text = "Turn on \"Grow on click\" and click a wall. Undo works."
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(status)
	add_control_to_dock(DOCK_SLOT_RIGHT_UL, panel)
	set_input_event_forwarding_always_enabled()

func _switch(text: String, on: bool) -> CheckButton:
	var b := CheckButton.new()
	b.text = text
	b.button_pressed = on
	panel.add_child(b)
	return b

func _exit_tree() -> void:
	remove_control_from_docks(panel)
	panel.queue_free()

func settings() -> Dictionary:
	var s := {}
	for key: String in fields:
		s[key] = fields[key].value
	s.seed = int(s.seed)
	s.budget = int(s.budget)
	s.light = Vector3(s.light_x, s.light_y, s.light_z)
	s.roots = roots.button_pressed
	for key in ["light_x", "light_y", "light_z"]:
		s.erase(key)
	return s

func _forward_3d_gui_input(camera: Camera3D, event: InputEvent) -> int:
	if not grow.button_pressed or not event is InputEventMouseButton or event.button_index != MOUSE_BUTTON_LEFT:
		return AFTER_GUI_INPUT_PASS
	if event.pressed:
		plant(camera.project_ray_origin(event.position), camera.project_ray_normal(event.position))
	return AFTER_GUI_INPUT_STOP

func plant(from: Vector3, direction: Vector3) -> Node3D:
	var scene := EditorInterface.get_edited_scene_root()
	if scene == null:
		status.text = "Open a 3D scene first."
		return null
	var baker := Baker.new()
	var hit := baker.pick(scene, from, direction)
	if hit.is_empty():
		status.text = "There is no surface under the click."
		return null
	var s := settings()
	var result := baker.grow(scene, hit.point, hit.normal, s)
	if not result.ok:
		status.text = result.error
		return null
	var node := baker.build(result, s)
	node.transform = Transform3D(Basis(), hit.point)
	if scene is Node3D:
		node.transform = scene.global_transform.affine_inverse() * node.transform
	var undo := get_undo_redo()
	undo.create_action("Grow plant")
	undo.add_do_method(scene, "add_child", node, true)
	undo.add_do_method(node, "set_owner", scene)
	for child in node.get_children():
		undo.add_do_method(child, "set_owner", scene)
	undo.add_undo_method(scene, "remove_child", node)
	undo.add_do_reference(node)
	undo.commit_action()
	status.text = "%d triangles, %d leaves.%s%s" % [result.triangles, result.leaf_count,
			" Thinned out to stay under the limit." if result.thinned else "",
			" Left out, because they move: " + ", ".join(baker.skipped) + "." if not baker.skipped.is_empty() else ""]
	if new_seed.button_pressed:
		fields.seed.value = randi_range(1, 1000000)
	return node
