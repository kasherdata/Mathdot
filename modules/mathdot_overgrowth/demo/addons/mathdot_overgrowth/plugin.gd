# SPDX-License-Identifier: MIT
@tool
extends EditorPlugin
const Baker = preload("baker.gd")
var panel: VBoxContainer
var armed: CheckButton
var status: Label
var values: Dictionary={}
var roots: CheckButton
func _enter_tree() -> void:
	panel=VBoxContainer.new()
	panel.name="Overgrowth"
	armed=CheckButton.new()
	armed.text="Arm bake click (Alt + left)"
	panel.add_child(armed)
	status=Label.new()
	status.text="Select a static Node3D subtree, arm, then click its surface."
	status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(status)
	for spec: Array in [["length",0.2,20.0,0.1,5.0],["radius",0.004,0.09,0.001,0.018],["step",0.05,0.4,0.01,0.12],["upward",0.0,1.0,0.05,0.85],["branching",0.0,1.0,0.05,0.55],["age",0.0,1.0,0.05,0.8],["seed",1.0,2147483647.0,1.0,3.0],["budget",64.0,120000.0,1.0,6000.0],["light_x",-1.0,1.0,0.05,0.5],["light_y",-1.0,1.0,0.05,1.0],["light_z",-1.0,1.0,0.05,0.3]]:
		var row:=HBoxContainer.new()
		var label:=Label.new()
		label.text=spec[0]
		row.add_child(label)
		var spin:=SpinBox.new()
		spin.min_value=spec[1];spin.max_value=spec[2];spin.step=spec[3];spin.value=spec[4]
		spin.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(spin)
		panel.add_child(row)
		values[spec[0]]=spin
	roots=CheckButton.new()
	roots.text="Roots (downward, no leaves)"
	panel.add_child(roots)
	add_control_to_dock(DOCK_SLOT_RIGHT_UL,panel)
	set_input_event_forwarding_always_enabled()
func _exit_tree() -> void:
	remove_control_from_docks(panel)
	panel.queue_free()
func _forward_3d_gui_input(camera: Camera3D,event: InputEvent) -> int:
	if not armed.button_pressed or not event is InputEventMouseButton or not event.pressed or event.button_index!=MOUSE_BUTTON_LEFT or not event.alt_pressed:
		return AFTER_GUI_INPUT_PASS
	var selection:=get_editor_interface().get_selection().get_selected_nodes()
	if selection.size()!=1 or not selection[0] is Node3D:
		status.text="Select exactly one static Node3D subtree."
		return AFTER_GUI_INPUT_STOP
	var root:=selection[0] as Node3D
	var origin:=root.global_position
	var baker:=Baker.new()
	var snap:=baker.snapshot(root,origin)
	if not snap.ok:
		status.text=snap.error
		return AFTER_GUI_INPUT_STOP
	var hit:=baker.pick(snap.triangles,camera.project_ray_origin(event.position)-origin,camera.project_ray_normal(event.position))
	if hit.is_empty():
		status.text="No selected triangle under click."
		return AFTER_GUI_INPUT_STOP
	var settings:Dictionary={}
	for key in ["length","radius","step","upward","branching","age","seed","budget"]: settings[key]=values[key].value
	settings.seed=int(settings.seed);settings.budget=int(settings.budget)
	settings.light=Vector3(values.light_x.value,values.light_y.value,values.light_z.value)
	settings.roots=roots.button_pressed
	var result:=baker.generate(snap.triangles,hit.point,hit.normal,settings)
	var baked:=baker.build(result,settings)
	if not baked.ok:
		status.text=baked.error
		return AFTER_GUI_INPUT_STOP
	var scene:=get_editor_interface().get_edited_scene_root()
	var node:Node3D=baked.node
	# A child of the selected root, but inverse-root basis preserves world-metre authored geometry.
	node.transform=root.global_transform.affine_inverse()*Transform3D(Basis.IDENTITY,origin)
	var undo:=get_undo_redo()
	undo.create_action("Bake Mathdot Overgrowth")
	undo.add_do_method(root,"add_child",node,true)
	undo.add_do_method(node,"set_owner",scene)
	for child in node.get_children(): undo.add_do_method(child,"set_owner",scene)
	undo.add_undo_method(root,"remove_child",node)
	undo.add_do_reference(node)
	undo.commit_action()
	status.text="%d triangles, main length %.2fm%s" % [baked.triangles,result.main_length,"; truncated" if result.truncated else ""]
	armed.button_pressed=false
	return AFTER_GUI_INPUT_STOP
