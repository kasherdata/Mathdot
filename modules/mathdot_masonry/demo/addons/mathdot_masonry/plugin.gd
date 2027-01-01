@tool
extends EditorPlugin
const Masonry = preload("res://addons/mathdot_masonry/masonry_surface.gd")
func _handles(object: Object) -> bool:
	return object is MeshInstance3D
func _enter_tree() -> void:
	add_tool_menu_item("Mathdot: add masonry baker to selected mesh", _add_baker)
func _exit_tree() -> void:
	remove_tool_menu_item("Mathdot: add masonry baker to selected mesh")
func _add_baker() -> void:
	var selected := get_editor_interface().get_selection().get_selected_nodes()
	if selected.size() != 1 or not selected[0] is MeshInstance3D:
		push_error("Select exactly one static MeshInstance3D.")
		return
	var source: MeshInstance3D = selected[0]
	var root := get_editor_interface().get_edited_scene_root()
	var baker := Masonry.new()
	baker.name = "MasonryBaker"
	var mgr := get_undo_redo()
	mgr.create_action("Add masonry baker")
	mgr.add_do_method(source, "add_child", baker, true)
	mgr.add_do_property(baker, "owner", root)
	mgr.add_undo_method(source, "remove_child", baker)
	mgr.add_do_reference(baker)
	mgr.commit_action()
