@tool
extends EditorPlugin
const Guide=preload("res://addons/mathdot_hair_motion/hair_guide.gd")
func _enter_tree() -> void:
	add_tool_menu_item("Mathdot: extract hair guide",_create)
func _exit_tree() -> void:
	remove_tool_menu_item("Mathdot: extract hair guide")
func _create() -> void:
	var selected:=get_editor_interface().get_selection().get_selected_nodes()
	if selected.size()!=1 or not (selected[0] is Path3D or selected[0] is MeshInstance3D):
		push_warning("Select one Path3D or a regular root-to-tip card mesh.")
		return
	var src:Node=selected[0]
	var node=Guide.new()
	node.name="MathdotHairGuide"
	var undo:=get_undo_redo()
	undo.create_action("Extract decorative motion guide")
	undo.add_do_method(src,"add_child",node,true)
	undo.add_do_property(node,"owner",get_editor_interface().get_edited_scene_root())
	undo.add_do_method(node,"extract")
	undo.add_undo_method(src,"remove_child",node)
	undo.add_do_reference(node)
	undo.commit_action()
