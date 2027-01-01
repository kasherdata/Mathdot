@tool
extends Node3D
class_name MathdotDressingEditor

@export_enum("bedroom", "kitchen", "tavern", "storeroom", "study", "outside") var purpose := "bedroom"
@export var catalog: Array[MathdotDressingProp]
@export var custom_rules: Array[Dictionary] = []
@export var width := 8.0
@export var depth := 7.0
@export var doors := PackedVector2Array([Vector2(0,3.5),Vector2(8,3.5)])
@export var low_spots := PackedVector2Array()
@export var shade_spots := PackedVector2Array()
@export var agent_clearance := 0.35
@export var triangle_budget := 20000
@export var seed: int = 173
@export var locked_names: PackedStringArray = []
@export_tool_button("Bake room; preserves locked props") var bake_button := bake
var last_error := ""

func _scan(node: Node, base: Transform3D, state: Dictionary) -> void:
	var t := base
	if node is Node3D:
		t = base * node.transform
	if node is MeshInstance3D and node.mesh != null:
		if node.skin != null:
			state["error"] = "Skinned meshes are not static props."
		var b: AABB = t * node.mesh.get_aabb()
		state["bounds"] = state.bounds.merge(b) if state.found else b
		state["found"] = true
		for s in node.mesh.get_surface_count():
			var a: Array = node.mesh.surface_get_arrays(s)
			if a.size() != Mesh.ARRAY_MAX or a[Mesh.ARRAY_VERTEX] == null:
				state["error"] = "Unable to inspect mesh surface."
				continue
			if node.mesh is ArrayMesh and node.mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
				state["error"] = "Only triangle surfaces are accepted."
				continue
			var n: int = a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX] != null and not a[Mesh.ARRAY_INDEX].is_empty() else a[Mesh.ARRAY_VERTEX].size()
			state["triangles"] += n / 3
	for child in node.get_children():
		_scan(child, t, state)

func _catalog_data() -> Dictionary:
	var data: Array = []
	var bounds: Array[AABB] = []
	var ids: Dictionary = {}
	for item in catalog:
		if item == null or item.scene == null or item.id.is_empty() or ids.has(item.id):
			return {"error":"Every catalog entry needs a unique ID and static scene."}
		ids[item.id] = true
		var asset := item.scene.instantiate()
		if not asset is Node3D:
			asset.free()
			return {"error":"Catalog scene root must be Node3D."}
		var state := {"found":false,"bounds":AABB(),"triangles":0,"error":""}
		_scan(asset, Transform3D.IDENTITY, state)
		asset.free()
		if not state.error.is_empty() or not state.found:
			return {"error":"Invalid catalog prop: %s %s" % [item.id,state.error]}
		var b: AABB = state.bounds
		if b.size.x <= 0.0 or b.size.y <= 0.0 or b.size.z <= 0.0:
			return {"error":"Prop must have positive bounding-box thickness: "+item.id}
		data.append({"id":item.id,"kind":item.kind,"size":b.size,"triangles":state.triangles,"front_positive":item.front_positive})
		bounds.append(b)
	return {"data":data,"bounds":bounds,"error":""}

func _locked(data: Dictionary) -> Dictionary:
	var selected: Array[Node3D] = []
	var records: Array = []
	for n in locked_names:
		var prop := get_node_or_null(NodePath(n))
		if not prop is Node3D or not prop.has_meta("md_prop_id"):
			return {"error":"Locked node not found: "+n}
		if prop in selected:
			return {"error":"Duplicate lock: "+n}
		selected.append(prop)
	for p in selected:
		var idx := -1
		for i in data.data.size():
			if data.data[i].id == p.get_meta("md_prop_id"):
				idx = i
		if idx < 0:
			return {"error":"Locked prop missing from catalog: "+str(p.name)}
		var quarter := roundi(p.rotation.y / (PI/2))
		if absf(p.rotation.y - quarter*PI/2) > .0001 or absf(p.rotation.x)+absf(p.rotation.z) > .0001 or not p.scale.is_equal_approx(Vector3.ONE):
			return {"error":"Locked nodes require unit wrapper scale and quarter-turn rotation."}
		var support := -1
		var support_name: String = p.get_meta("md_support","")
		if not support_name.is_empty():
			var s := get_node_or_null(NodePath(support_name))
			support = selected.find(s)
			if support < 0 or support >= records.size():
				return {"error":"Lock the supporting table before locking "+str(p.name)}
		records.append({"prop":idx,"position":p.position,"rotation":posmod(quarter,4),"support":support})
	return {"error":"","records":records,"nodes":selected}

func _report(message: String) -> void:
	last_error = message
	if not message.is_empty():
		push_warning("Mathdot set dressing: "+message)

func bake() -> void:
	if not Engine.is_editor_hint():
		_report("Baking is editor-only.")
		return
	if not ClassDB.class_exists("MathdotSetDressing"):
		_report("Enable the MathdotSetDressing native module.")
		return
	var d := _catalog_data()
	if not d.error.is_empty():
		_report(d.error)
		return
	var locks := _locked(d)
	if not locks.error.is_empty():
		_report(locks.error)
		return
	var solver = ClassDB.instantiate("MathdotSetDressing")
	var room := {"width":width,"depth":depth,"doors":Array(doors),"budget":triangle_budget,"clearance":agent_clearance,"purpose":purpose,"low_spots":Array(low_spots),"shade_spots":Array(shade_spots)}
	var result: Dictionary = solver.bake(room,d.data,custom_rules,seed,locks.records)
	if not result.ok:
		_report("Invalid room, rules, locked placement or blocked doorway; previous layout untouched.")
		return
	for child in get_children():
		if child.has_meta("md_prop_id") and child not in locks.nodes:
			remove_child(child)
			child.queue_free()
	var generated: Array[Node3D] = []
	for i in result.placements.size():
		var p: Dictionary = result.placements[i]
		if i < locks.nodes.size():
			generated.append(locks.nodes[i])
			continue
		var node := Node3D.new()
		node.name = "Dressed_%03d_%s" % [i,catalog[p.prop].id.validate_node_name()]
		add_child(node,true)
		node.owner = get_tree().edited_scene_root
		node.position = p.position
		node.rotation.y = p.rotation*PI/2
		node.set_meta("md_prop_id",catalog[p.prop].id)
		node.set_meta("md_support",str(generated[p.support].name) if p.support >= 0 else "")
		var asset := catalog[p.prop].scene.instantiate() as Node3D
		node.add_child(asset,true)
		asset.owner = get_tree().edited_scene_root
		var b: AABB = d.bounds[p.prop]
		asset.position -= Vector3(b.position.x+b.size.x/2,b.position.y,b.position.z+b.size.z/2)
		generated.append(node)
	_report("Missing requested slots: "+str(result.missing) if not result.missing.is_empty() else "")
	print("Dressing baked: %s props, %s LOD0 triangles" % [generated.size(),result.triangles])
