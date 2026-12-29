extends SceneTree
# Loads imported files the way a game would and says what is in them. Started by catalog.cjs.


func _initialize() -> void:
	var out: Dictionary = {}
	for path: String in JSON.parse_string(OS.get_environment("MATHDOT_ASSET_PATHS")):
		out[path] = _look(path)
	print("MATHDOT_ASSETS=" + JSON.stringify(out))
	quit()


func _look(path: String) -> Dictionary:
	var resource: Resource = ResourceLoader.load(path) if ResourceLoader.exists(path) else null
	if resource is Texture2D:
		var image: Image = resource.get_image()
		if image == null or image.is_empty():
			return {}
		return {"kind": "texture", "width": resource.get_width(), "height": resource.get_height(), "transparent": image.detect_alpha() != Image.ALPHA_NONE}
	if resource is AudioStream:
		return {"kind": "sound", "seconds": snappedf(resource.get_length(), 0.001)} if resource.get_length() > 0 else {}
	if resource is PackedScene and resource.can_instantiate():
		return _model(resource.instantiate())
	return {}


func _model(scene: Node) -> Dictionary:
	var meshes := 0
	var triangles := 0
	var materials: Dictionary = {}
	var bones := 0
	var bodies := 0
	var animations: Dictionary = {}
	var box := AABB()
	for node: Node in [scene] + scene.find_children("*", "", true, false):
		if node is MeshInstance3D and node.mesh != null:
			var place := Transform3D()
			var at := node
			while at is Node3D:
				place = at.transform * place
				at = at.get_parent()
			var here: AABB = place * node.mesh.get_aabb()
			box = here if meshes == 0 else box.merge(here)
			meshes += 1
			for i: int in node.mesh.get_surface_count():
				var arrays: Array = node.mesh.surface_get_arrays(i)
				var index: Variant = arrays[Mesh.ARRAY_INDEX]
				triangles += (index if index else arrays[Mesh.ARRAY_VERTEX]).size() / 3
				var material: Material = node.mesh.surface_get_material(i)
				if material != null:
					materials[material.resource_name] = true
		elif node is Skeleton3D:
			bones += node.get_bone_count()
		elif node is CollisionObject3D:
			bodies += 1
		elif node is AnimationPlayer:
			for name: String in node.get_animation_list():
				animations[name] = snappedf(node.get_animation(name).length, 0.001)
	scene.free()
	return {"kind": "model", "meshes": meshes, "triangles": triangles, "materials": materials.keys(), "bones": bones, "bodies": bodies, "animations": animations, "size": [box.size.x, box.size.y, box.size.z]}
