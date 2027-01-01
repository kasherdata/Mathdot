@tool
extends EditorPlugin
const Ground=preload("res://addons/mathdot_natural_ground/natural_ground.gd")
func _enter_tree()->void:
	add_tool_menu_item("Mathdot: add decorative terrain baker",_add)
func _exit_tree()->void:
	remove_tool_menu_item("Mathdot: add decorative terrain baker")
func _add()->void:
	var root:=get_editor_interface().get_edited_scene_root()
	if not root is Node3D:return
	var selected:=get_editor_interface().get_selection().get_selected_nodes()
	var parent:Node=root
	if selected.size()==1 and selected[0] is Node3D:parent=selected[0]
	var node:=Ground.new();node.name="MathdotNaturalGround"
	var mgr:=get_undo_redo()
	mgr.create_action("Add natural ground baker")
	mgr.add_do_method(parent,"add_child",node,true)
	mgr.add_do_property(node,"owner",root)
	mgr.add_undo_method(parent,"remove_child",node)
	mgr.add_do_reference(node)
	mgr.commit_action()
