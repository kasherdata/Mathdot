@tool
extends RefCounted
const Join = preload("skeleton_join.gd")
const Materials = preload("materials.gd")
var last_error := ""

func descendant_nodes(root: Node) -> Array[Node]:
	var result: Array[Node]=[root]
	for child in root.get_children():
		result.append_array(descendant_nodes(child))
	return result

func accumulated_transform(root: Node, node: Node3D) -> Transform3D:
	var result := node.transform
	var p := node.get_parent()
	while p != null and p != root:
		if p is Node3D:
			result = p.transform*result
		p=p.get_parent()
	return result

# Assemble a new scene from explicit imported PackedScenes. Original scenes and shared meshes are untouched.
# Entry scene, skeleton_path, part_to_character (optional), materials (per stable relative mesh path).
func build(parts: Array, aliases: Dictionary = {}, overrides: Dictionary = {}) -> Dictionary:
	last_error=""
	if parts.is_empty():
		last_error="No imported parts selected"
		return {}
	var inputs: Array=[]
	var originals: Array[Node]=[]
	var source_skins: Array[Skeleton3D]=[]
	var report: Array[String]=[]
	for entry in parts:
		var scene: PackedScene=entry.get("scene")
		if scene==null:
			last_error="Missing imported scene"
			break
		var source := scene.instantiate()
		originals.append(source)
		var skeleton=source.get_node_or_null(entry.get("skeleton_path",""))
		if not skeleton is Skeleton3D:
			last_error="Missing selected skeleton"
			break
		source_skins.append(skeleton)
		inputs.append({"skeleton":skeleton,"part_to_character":entry.get("part_to_character",Transform3D.IDENTITY)})
	if not last_error.is_empty():
		for n in originals: n.free()
		return {}
	var join=Join.new()
	var merged=join.assemble(inputs,aliases)
	if merged.is_empty():
		last_error="; ".join(join.errors)
		for n in originals: n.free()
		return {}
	var root:=Node3D.new()
	root.name="Character"
	root.add_child(merged.skeleton)
	merged.skeleton.owner=root
	var mat=Materials.new()
	var identities: Dictionary={}
	for p in originals.size():
		var source=originals[p]
		var part=parts[p]
		var skel=source_skins[p]
		for node in descendant_nodes(source):
			if not node is MeshInstance3D or node.mesh==null:
				continue
			var id := str(part.get("id",str(p)))+":"+str(source.get_path_to(node))
			if identities.has(id):
				last_error="Duplicate stable mesh identity "+id
				break
			identities[id]=true
			# Strictly handle only meshes explicitly skinned to selected skeleton.
			var target_skeleton=node.get_node_or_null(node.skeleton)
			if node.skin != null and target_skeleton != skel:
				last_error="Incompatible skeleton reference "+id
				break
			if node.skin != null and not accumulated_transform(source,skel).affine_inverse().is_equal_approx(accumulated_transform(source,node).affine_inverse()):
				last_error="Skinned mesh has independent transform; bake to selected skeleton space explicitly: "+id
				break
			var instance:=MeshInstance3D.new()
			instance.name="Part_"+str(p)+"_"+str(root.get_child_count())
			instance.set_meta("source_id",id)
			instance.mesh=node.mesh
			for i in node.mesh.get_surface_count():
				instance.set_surface_override_material(i,node.get_surface_override_material(i))
			root.add_child(instance)
			instance.owner=root
			instance.transform=Transform3D.IDENTITY if node.skin != null else part.get("part_to_character",Transform3D.IDENTITY)*accumulated_transform(source,node)
			if node.skin != null:
				instance.skin=join.rebase_skin(skel,node.skin,merged.maps[p],merged.globals,part.get("part_to_character",Transform3D.IDENTITY))
				if instance.skin==null:
					last_error="; ".join(join.errors)
					break
				instance.skeleton=instance.get_path_to(merged.skeleton)
			for i in node.get_blend_shape_count():
				instance.set_blend_shape_value(i,node.get_blend_shape_value(i))
			var specs: Dictionary=part.get("materials",{})
			if specs.has(id) and not mat.apply_surface_materials(instance,specs[id]):
				last_error=mat.last_error
				break
			# Reapply explicitly stored author tweaks; leave the previous authored scene alone.
			var edit: Dictionary=overrides.get(id,{})
			if edit.has("transform"):
				instance.transform=edit.transform
			if edit.has("surface_materials"):
				for i in edit.surface_materials:
					if int(i)<0 or int(i)>=instance.mesh.get_surface_count():
						last_error="Designer material index invalid for "+id
						break
					instance.set_surface_override_material(int(i),edit.surface_materials[i])
			report.append("Mapped "+id+" surfaces="+str(instance.mesh.get_surface_count())+" skinned="+str(instance.skin!=null))
		if not last_error.is_empty():
			break
	for n in originals: n.free()
	if not last_error.is_empty():
		root.free()
		return {}
	for id in overrides:
		if not identities.has(id):
			report.append("Unmatched designer override retained externally: "+str(id))
	return {"root":root,"bone_map":merged.bone_map,"report":report,"join_notes":merged.notes}

