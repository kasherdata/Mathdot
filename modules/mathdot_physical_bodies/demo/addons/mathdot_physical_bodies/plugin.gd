@tool
extends EditorPlugin
const Setup=preload("res://addons/mathdot_physical_bodies/physical_setup.gd")
const Transition=preload("res://addons/mathdot_physical_bodies/physical_transition.gd")
const Guard=preload("res://addons/mathdot_physical_bodies/length_guard.gd")
func _enter_tree()->void:
	add_tool_menu_item("Mathdot: setup selected toy/humanoid skeleton",_setup)
func _exit_tree()->void:
	remove_tool_menu_item("Mathdot: setup selected toy/humanoid skeleton")
func _setup()->void:
	var selected:=get_editor_interface().get_selection().get_selected_nodes()
	if selected.size()!=1 or not selected[0] is Skeleton3D:
		push_warning("Select a skeleton with recognized humanoid names.")
		return
	var sk:Skeleton3D=selected[0]
	var names:=Setup.canonical_names(sk)
	if names.is_empty():
		push_warning("Unrecognized rig; explicitly map bone names in setup() instead.")
		return
	var simulator:=Setup.setup(sk,names)
	if not simulator:
		push_warning("Could not prepare skeleton; existing simulators or non-unit scales are untouched.")
		return
	var tr:=Transition.new();tr.name="MathdotPhysicalTransition";tr.simulator=simulator;sk.add_child(tr)
	var guard:=Guard.new();guard.name="MathdotVisualLengthGuard";guard.simulator=simulator;guard.active=false;sk.add_child(guard)
	var owner_node:=get_editor_interface().get_edited_scene_root()
	var undo:=get_undo_redo()
	undo.create_action("Add physical mannequin setup")
	for node in [simulator,tr,guard]:
		node.owner=owner_node
		undo.add_do_method(sk,"add_child",node,true)
		undo.add_do_property(node,"owner",owner_node)
		undo.add_undo_method(sk,"remove_child",node)
		undo.add_do_reference(node)
	for bone in simulator.get_children():
		bone.owner=owner_node
		undo.add_do_property(bone,"owner",owner_node)
		for child in bone.get_children():
			child.owner=owner_node
			undo.add_do_property(child,"owner",owner_node)
	undo.commit_action(false)
