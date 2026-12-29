extends SceneTree
const SCENE = "res://mathdot_owned_scene.tscn"
func finish(ok: bool, data: Dictionary = {}) -> void:
	print("P0_ARTIFACT_LOADER=" + JSON.stringify({"ok":ok,"data":data}))
	quit(0 if ok else 1)
func state_record(state: SceneState) -> Dictionary:
	if state.get_node_count()!=4 or state.get_connection_count()!=0:
		return {}
	var nodes: Array=[]
	for i in range(state.get_node_count()):
		var typ := str(state.get_node_type(i))
		if typ not in ["Node","Node2D","Node3D"] or state.get_node_instance(i)!=null or not state.get_node_groups(i).is_empty():
			return {}
		var props := {}
		for j in range(state.get_node_property_count(i)):
			var key := str(state.get_node_property_name(i,j))
			var value = state.get_node_property_value(i,j)
			if props.has(key) or typeof(value) not in [TYPE_BOOL,TYPE_INT,TYPE_FLOAT,TYPE_STRING,TYPE_STRING_NAME,TYPE_NODE_PATH,TYPE_VECTOR2,TYPE_VECTOR3,TYPE_TRANSFORM2D,TYPE_TRANSFORM3D,TYPE_QUATERNION]:
				return {}
			props[key]=value
		nodes.append({"path":str(state.get_node_path(i)),"owner":str(state.get_node_owner_path(i)),"class":typ,"props":props})
	return {"nodes":nodes}
func _initialize() -> void:
	var before := FileAccess.get_sha256(SCENE)
	if not ResourceLoader.get_dependencies(SCENE).is_empty():
		finish(false)
		return
	var scene := ResourceLoader.load(SCENE,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE_DEEP) as PackedScene
	if scene==null:
		finish(false)
		return
	var expected := Node.new()
	expected.name="MathdotOwnedScene"
	var group := Node.new()
	group.name="Prototype"
	expected.add_child(group)
	group.owner=expected
	var plane := Node2D.new()
	plane.name="Plane"
	plane.position=Vector2(10,-20)
	group.add_child(plane)
	plane.owner=expected
	var space := Node3D.new()
	space.name="Space"
	space.position=Vector3(1,-2,3)
	group.add_child(space)
	space.owner=expected
	var shadow := PackedScene.new()
	var packed := shadow.pack(expected)
	expected.free()
	var actual_record := state_record(scene.get_state())
	if packed!=OK or actual_record.is_empty() or actual_record!=state_record(shadow.get_state()):
		finish(false)
		return
	var node := scene.instantiate()
	var p := node.get_node_or_null("Prototype/Plane") as Node2D
	var s := node.get_node_or_null("Prototype/Space") as Node3D
	var g := node.get_node_or_null("Prototype")
	var ok := p!=null and s!=null and g!=null and node.name==&"MathdotOwnedScene" and p.owner==node and s.owner==node and g.owner==node
	var entries: Array=[]
	if ok:
		entries=[{"kind":"group","name":str(g.name),"parent":-1},{"kind":"node2d","name":str(p.name),"parent":0,"position":[p.position.x,p.position.y]},{"kind":"node3d","name":str(s.name),"parent":0,"position":[s.position.x,s.position.y,s.position.z]}]
	node.free()
	ok=ok and before==FileAccess.get_sha256(SCENE)
	finish(ok,{"scene_sha256":before,"readback_nodes":actual_record.nodes.size(),"entries":entries,"resource_free":ok})
