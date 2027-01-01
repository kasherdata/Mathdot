# SPDX-License-Identifier: MIT
# Explicit application helper. All resources must have the same opaque mesh and
# all transforms and displacement bounds are in the shared parent-local space.
extends RefCounted

# The MultiMesh buffer stores float32 even on a double-precision engine.
# Bound inputs conservatively to avoid overflow/NaN and extreme cancellation.
const LIMIT: float = 1.0e12
const CELL_LIMIT: float = 1.0e8
const DEFAULT_PAGE_CAP: int = 256

static func _error(message: String) -> Dictionary:
	return {"ok": false, "error": message, "pages": [], "locations": {}}

static func _bounded(v: Vector3) -> bool:
	return v.is_finite() and max(absf(v.x), absf(v.y), absf(v.z)) <= LIMIT

static func _less_cell(a: Vector3i, b: Vector3i) -> bool:
	if a.x != b.x:
		return a.x < b.x
	if a.y != b.y:
		return a.y < b.y
	return a.z < b.z

# Compute conservative bounds of the exact float32-quantized transform submitted
# to the renderer. Accumulate in scalar double precision, then add guard slack
# for float32 transform arithmetic, storage, and the AABB position+size sum.
static func instance_bounds(mesh_bounds: AABB, transform: Transform3D, max_displacement: float) -> AABB:
	var low := Vector3.ZERO
	var high := Vector3.ZERO
	var columns := [transform.basis.x, transform.basis.y, transform.basis.z]
	for i in range(3):
		var lo: float = transform.origin[i]
		var hi: float = lo
		var magnitude: float = absf(lo) + max_displacement
		for j in range(3):
			var a: float = float(columns[j][i]) * float(mesh_bounds.position[j])
			var b: float = float(columns[j][i]) * (float(mesh_bounds.position[j]) + float(mesh_bounds.size[j]))
			lo += minf(a, b)
			hi += maxf(a, b)
			magnitude += maxf(absf(a), absf(b))
		var guard := maxf(0.00001, magnitude * 0.000004)
		low[i] = lo - max_displacement - guard
		high[i] = hi + max_displacement + guard
	return AABB(low, high - low)

static func _quantized(transform: Transform3D) -> Transform3D:
	# Match the 32-bit scalar format of MultiMesh, including on double builds.
	var b := transform.basis
	var f := PackedFloat32Array([b.x.x, b.x.y, b.x.z, b.y.x, b.y.y, b.y.z, b.z.x, b.z.y, b.z.z, transform.origin.x, transform.origin.y, transform.origin.z])
	return Transform3D(Basis(Vector3(f[0], f[1], f[2]), Vector3(f[3], f[4], f[5]), Vector3(f[6], f[7], f[8])), Vector3(f[9], f[10], f[11]))

# No partial results on refusal. Pass is_static=false for dynamic batches, and
# is_opaque=false for transparent/order-dependent materials. IDs must be unique.
# The caller owns immutability, shader behavior and declared displacement.
static func plan(mesh_bounds: AABB, ids: PackedInt64Array, transforms: Array[Transform3D], cell_size: float, max_displacement: float = 0.0, page_cap: int = DEFAULT_PAGE_CAP, is_static: bool = true, is_opaque: bool = true) -> Dictionary:
	if not is_static or not is_opaque:
		return _error("Only static, opaque order-independent batches are supported")
	if ids.size() != transforms.size() or page_cap < 1 or page_cap > 65536:
		return _error("Invalid transform/ID counts or page capacity")
	if not is_finite(cell_size) or cell_size < 0.0001 or cell_size > LIMIT or not is_finite(max_displacement) or max_displacement < 0.0 or max_displacement > LIMIT:
		return _error("Invalid cell size or displacement")
	if not _bounded(mesh_bounds.position) or not _bounded(mesh_bounds.size) or mesh_bounds.size.x < 0 or mesh_bounds.size.y < 0 or mesh_bounds.size.z < 0:
		return _error("Invalid mesh bounds")
	var buckets: Dictionary = {}
	var seen: Dictionary = {}
	for i in range(ids.size()):
		var transform := transforms[i]
		var id := ids[i]
		if seen.has(id):
			return _error("Duplicate logical ID")
		if not _bounded(transform.basis.x) or not _bounded(transform.basis.y) or not _bounded(transform.basis.z) or not _bounded(transform.origin):
			return _error("Invalid or unsupported transform range")
		seen[id] = true
		var t := _quantized(transform)
		var cell := Vector3i.ZERO
		for axis in range(3):
			var coordinate := floorf(float(t.origin[axis]) / cell_size)
			if absf(coordinate) > CELL_LIMIT:
				return _error("Cell coordinate outside supported range")
			cell[axis] = int(coordinate)
		var bounds := instance_bounds(mesh_bounds, t, max_displacement)
		if not bounds.is_finite():
			return _error("Non-finite transformed bounds")
		if not buckets.has(cell):
			buckets[cell] = []
		buckets[cell].append({"id": id, "transform": t, "bounds": bounds})
	var cells := buckets.keys()
	cells.sort_custom(_less_cell)
	var pages: Array = []
	var locations: Dictionary = {}
	for cell in cells:
		var records: Array = buckets[cell]
		records.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.id < b.id)
		var start := 0
		while start < records.size():
			var end := mini(start + page_cap, records.size())
			var page_ids := PackedInt64Array()
			var page_transforms: Array[Transform3D] = []
			var bounds: AABB = records[start].bounds
			for i in range(start, end):
				var record: Dictionary = records[i]
				bounds = bounds.merge(record.bounds)
				locations[record.id] = Vector2i(pages.size(), page_ids.size())
				page_ids.append(record.id)
				page_transforms.append(record.transform)
			# Extra merge slack accounts for AABB reconstruction of the union.
			var extent := maxf(maxf(absf(bounds.position.x), absf(bounds.position.y)), absf(bounds.position.z))
			extent = maxf(extent, maxf(maxf(bounds.size.x, bounds.size.y), bounds.size.z))
			bounds = bounds.grow(maxf(0.00001, extent * 0.000004))
			if not bounds.is_finite():
				return _error("Non-finite page bounds")
			pages.append({"cell": cell, "ids": page_ids, "transforms": page_transforms, "bounds": bounds})
			start = end
	return {"ok": true, "error": "", "pages": pages, "locations": locations, "mesh_bounds": mesh_bounds}

# Creates detached container; parent it once to establish the shared transform.
# No per-frame script, no visibility count changes and no engine modifications.
static func instantiate(mesh: Mesh, layout: Dictionary) -> Node3D:
	if mesh == null or not layout.get("ok", false) or mesh.get_aabb() != layout.mesh_bounds:
		return null
	var root := Node3D.new()
	root.name = "SpatialPages"
	for page in layout.pages:
		var resource := MultiMesh.new()
		resource.transform_format = MultiMesh.TRANSFORM_3D
		resource.mesh = mesh
		resource.instance_count = page.ids.size()
		for i in range(resource.instance_count):
			resource.set_instance_transform(i, page.transforms[i])
		resource.custom_aabb = page.bounds
		var node := MultiMeshInstance3D.new()
		node.multimesh = resource
		root.add_child(node)
	return root
