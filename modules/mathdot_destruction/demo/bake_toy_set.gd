@tool
extends EditorScript
## Explicit editor command: create an original authored toy-breakaway example
## in the currently open Node3D scene. No game scene is silently changed.
func _run() -> void:
	var root_node=get_scene() as Node3D
	if root_node==null:
		push_warning("Open your own Node3D scene first.")
		return
	var group=BreakawayFixture.arch(root_node,Vector3.ZERO,false)
	group.name="AuthoredToyBreakaway"
	own_recursive(group,root_node)
	get_editor_interface().mark_scene_as_unsaved()

func own_recursive(node: Node, root_node: Node) -> void:
	node.owner=root_node
	for child in node.get_children():
		own_recursive(child,root_node)
