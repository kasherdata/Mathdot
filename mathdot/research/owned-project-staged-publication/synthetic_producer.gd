extends SceneTree
func _initialize() -> void:
	var root := Node.new()
	root.name="MathdotOwnedScene"
	var group := Node.new()
	group.name="Prototype"
	root.add_child(group)
	group.owner=root
	var plane := Node2D.new()
	plane.name="Plane"
	plane.position=Vector2(10,-20)
	group.add_child(plane)
	plane.owner=root
	var space := Node3D.new()
	space.name="Space"
	space.position=Vector3(1,-2,3)
	group.add_child(space)
	space.owner=root
	var scene := PackedScene.new()
	var err := scene.pack(root)
	root.free()
	if err==OK:
		err=ResourceSaver.save(scene,"res://mathdot_owned_scene.tscn")
	quit(0 if err==OK else 1)
