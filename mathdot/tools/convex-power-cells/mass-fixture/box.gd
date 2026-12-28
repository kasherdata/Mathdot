extends SceneTree
func _initialize() -> void:
	var mesh = BoxMesh.new()
	mesh.size = Vector3(1.0, 2.0, 3.0)
	# BoxMesh has separate UV/normal seam vertices. Weld exactly equal positions
	# for this simple synthetic fixture only; reverse Godot's clockwise front faces.
	var arrays = mesh.surface_get_arrays(0)
	var vertices = arrays[Mesh.ARRAY_VERTEX]
	var indices = arrays[Mesh.ARRAY_INDEX]
	var weld = {}
	var points = []
	var remap = PackedInt32Array()
	for p in vertices:
		if not weld.has(p):
			weld[p] = points.size()
			points.append([p.x,p.y,p.z])
		remap.append(weld[p])
	var faces = []
	for i in range(0,indices.size(),3):
		faces.append([remap[indices[i]],remap[indices[i+2]],remap[indices[i+1]]])
	var payload = {"vertices":points,"triangles":faces}
	var f = FileAccess.open("res://box-local.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(payload))
	f.close()
	print("NATIVE_BOX_VERTICES=",points.size()," TRIANGLES=",faces.size())
	quit(0)
