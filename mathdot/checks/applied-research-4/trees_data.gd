## The tree of checks/bosun-lifting/sway3d.py, standing along Y.
static func make() -> Dictionary:
	var tree := {"parents": PackedInt32Array(), "starts": PackedVector3Array(), "ends": PackedVector3Array(), "radii": PackedFloat32Array(), "leaves": PackedFloat32Array()}
	for i in 10:
		_add(tree, i - 1, Vector3(0.018 * sin(i * 0.9), 1, 0.022 * cos(i * 0.7)), 0.55, 0.16 - 0.0075 * i, 0.0)
	for j in 6:
		var around := j * 2.399963229728653
		var way := Vector3(cos(around), 0.62, sin(around))
		var last := j + 3
		var first := 0
		for i in 3:
			way.y += 0.17
			last = _add(tree, last, way, 0.43 - 0.04 * i, 0.065 - 0.013 * i, 0.15 if i == 2 else 0.025)
			if i == 1:
				first = last
		around += 0.72 if j % 2 else -0.72
		last = first
		for i in 2:
			last = _add(tree, last, Vector3(cos(around), 0.94, sin(around)), 0.28 - 0.035 * i, 0.026 - 0.009 * i, 0.11 if i == 1 else 0.025)
	return tree


static func _add(tree: Dictionary, parent: int, way: Vector3, length: float, radius: float, leaves: float) -> int:
	var start: Vector3 = tree.ends[parent] if parent >= 0 else Vector3()
	tree.parents.push_back(parent)
	tree.starts.push_back(start)
	tree.ends.push_back(start + way.normalized() * length)
	tree.radii.push_back(radius)
	tree.leaves.push_back(leaves)
	return tree.parents.size() - 1
