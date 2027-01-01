# SPDX-License-Identifier: MIT
@tool
extends RefCounted
# Collects the surfaces of a scene, lets MathdotOvergrowth grow a plant on
# them and turns it into ordinary nodes: one mesh of stems, MultiMeshes of
# leaves. The result needs neither this script nor the module.
const LeafShader = preload("leaf.gdshader")
const BarkShader = preload("bark.gdshader")
const MARK := "mathdot_overgrowth"

var skipped := PackedStringArray() # what can't carry a plant, for the message

func _surfaces(root: Node) -> Array:
	var found := []
	skipped.clear()
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n.has_meta(MARK):
			continue
		stack.append_array(n.get_children())
		if not n is GeometryInstance3D or not n.is_visible_in_tree():
			continue
		if n is MeshInstance3D and n.mesh:
			if n.skin or n.get_blend_shape_count() > 0:
				skipped.append(n.name)
			else:
				found.append([n.mesh, n.global_transform])
		elif n is MultiMeshInstance3D and n.multimesh and n.multimesh.mesh:
			for i in n.multimesh.instance_count:
				found.append([n.multimesh.mesh, n.global_transform * n.multimesh.get_instance_transform(i)])
		elif n is CSGShape3D and n.is_root_shape():
			var made: Array = n.get_meshes()
			if made.size() == 2:
				found.append([made[1], n.global_transform * made[0]])
	return found

# The first surface that a ray from the camera meets.
func pick(root: Node, from: Vector3, direction: Vector3) -> Dictionary:
	var best := INF
	var hit := {}
	for s: Array in _surfaces(root):
		var xf: Transform3D = s[1]
		if absf(xf.basis.determinant()) < 1e-12:
			continue
		var back := xf.affine_inverse()
		var a := back * from
		var d := back.basis * direction
		var box: AABB = s[0].get_aabb().grow(0.01)
		if not box.has_point(a) and box.intersects_ray(a, d) == null:
			continue
		var solid: TriangleMesh = s[0].generate_triangle_mesh()
		if solid == null:
			continue
		var h := solid.intersect_ray(a, d.normalized())
		if h.is_empty():
			continue
		var place: Vector3 = xf * h.position
		var far := from.distance_squared_to(place)
		if far < best:
			best = far
			var n: Vector3 = (xf.basis.inverse().transposed() * h.normal).normalized()
			hit = {"point": place, "normal": n if n.dot(direction) < 0 else -n}
	return hit

# Every triangle the plant could reach, in world coordinates.
func triangles(root: Node, around: Vector3, reach: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for s: Array in _surfaces(root):
		var xf: Transform3D = s[1]
		var box: AABB = (xf * s[0].get_aabb()).grow(reach + 1.0)
		if not box.has_point(around):
			continue
		var faces: PackedVector3Array = xf * s[0].get_faces()
		if xf.basis.determinant() < 0:
			for i in range(0, faces.size(), 3):
				var v := faces[i]
				faces[i] = faces[i + 1]
				faces[i + 1] = v
		out.append_array(faces)
	return out

func grow(root: Node, point: Vector3, normal: Vector3, settings: Dictionary) -> Dictionary:
	if not ClassDB.class_exists("MathdotOvergrowth"):
		return {"ok": false, "error": "This needs a Mathdot build with the overgrowth module."}
	var engine: Object = ClassDB.instantiate("MathdotOvergrowth")
	return engine.generate(triangles(root, point, settings.get("length", 4.0)), point, normal, settings)

static func _leaf_mesh() -> ArrayMesh:
	# An ivy leaf with five lobes, a little arched, and its stalk.
	var half := [Vector2(0, 0), Vector2(0.27, -0.16), Vector2(0.4, 0.08), Vector2(0.57, 0.38), Vector2(0.28, 0.53), Vector2(0, 1)]
	var flat: Array[Vector2] = [Vector2(0, 0.3)]
	for p: Vector2 in half:
		flat.append(p)
	for i in [4, 3, 2, 1]:
		flat.append(Vector2(-half[i].x, half[i].y))
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	for p in flat:
		v.append(Vector3(p.x, p.y, 0.1 - 0.42 * p.x * p.x - 0.22 * (p.y - 0.25) * (p.y - 0.25)))
		n.append(Vector3(0.84 * p.x, 0.44 * (p.y - 0.25), 1).normalized())
		uv.append(p)
	for p: Vector3 in [Vector3(-0.02, 0, 0.08), Vector3(0.02, 0, 0.08), Vector3(-0.02, -0.4, -0.25), Vector3(0.02, -0.4, -0.25)]:
		v.append(p)
		n.append(Vector3(0, 0.5, 0.8).normalized())
		uv.append(Vector2(0, -1))
	var fine := PackedInt32Array()
	for i in 10:
		fine.append_array([0, 1 + (i + 1) % 10, 1 + i])
	fine.append_array([11, 12, 13, 13, 12, 14])
	var middle := PackedInt32Array([1, 6, 4, 1, 8, 6, 1, 4, 2, 1, 10, 8])
	var coarse := PackedInt32Array([2, 6, 4, 10, 8, 6])
	# Same outline direction for every level.
	for list: PackedInt32Array in [fine, middle, coarse]:
		for i in range(0, list.size(), 3):
			if (v[list[i + 2]] - v[list[i]]).cross(v[list[i + 1]] - v[list[i]]).z < 0:
				var t := list[i + 1]
				list[i + 1] = list[i + 2]
				list[i + 2] = t
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = fine
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {0.12: middle, 0.35: coarse})
	return mesh

func build(result: Dictionary, settings: Dictionary) -> Node3D:
	var plant := Node3D.new()
	plant.name = "Overgrowth"
	plant.set_meta(MARK, settings.duplicate())
	var bark := ShaderMaterial.new()
	bark.shader = BarkShader
	var importer := ImporterMesh.new()
	importer.add_surface(Mesh.PRIMITIVE_TRIANGLES, result.stem_arrays, [], {}, bark)
	importer.generate_lods(25, 60, [])
	var stems := MeshInstance3D.new()
	stems.name = "Stems"
	stems.mesh = importer.get_mesh()
	plant.add_child(stems)
	if result.leaf_count > 0:
		var leaf := _leaf_mesh()
		var material := ShaderMaterial.new()
		material.shader = LeafShader
		material.set_shader_parameter("autumn", settings.get("autumn", 0.0))
		leaf.surface_set_material(0, material)
		for buffer: PackedFloat32Array in result.leaf_groups:
			var many := MultiMesh.new()
			many.transform_format = MultiMesh.TRANSFORM_3D
			many.use_custom_data = true
			many.mesh = leaf
			many.instance_count = buffer.size() / 16
			many.buffer = buffer
			var node := MultiMeshInstance3D.new()
			node.name = "Leaves"
			node.multimesh = many
			plant.add_child(node, true)
	return plant
