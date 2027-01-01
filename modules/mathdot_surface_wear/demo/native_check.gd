extends SceneTree

var checks := 0
var failures := 0

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		printerr("FAIL: ", label)

func _initialize() -> void:
	call_deferred("_run")

func cube(split: bool, divide: bool, shared: Material) -> ArrayMesh:
	var p := PackedVector3Array([
		Vector3(0,0,0),Vector3(0,0,1),Vector3(0,1,0),Vector3(0,1,1),
		Vector3(1,0,0),Vector3(1,0,1),Vector3(1,1,0),Vector3(1,1,1)])
	var quads := [[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
	var ns := [Vector3.LEFT,Vector3.RIGHT,Vector3.DOWN,Vector3.UP,Vector3.FORWARD,Vector3.BACK]
	var mesh := ArrayMesh.new()
	var n_surfaces := 2 if divide else 1
	for s in range(n_surfaces):
		var ids := PackedInt32Array()
		var pos := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var uv2s := PackedVector2Array()
		var start := s * 3 if divide else 0
		var stop := start+3 if divide else 6
		for i in range(start,stop):
			var q: Array = quads[i]
			for tri in [[q[0],q[1],q[2]], [q[0],q[2],q[3]]]:
				if (p[tri[2]]-p[tri[0]]).cross(p[tri[1]]-p[tri[0]]).dot(ns[i]) < 0.0:
					var tmp = tri[1]
					tri[1] = tri[2]
					tri[2] = tmp
				for j in tri:
					if split:
						pos.append(p[j])
						normals.append(ns[i])
						uvs.append(Vector2(p[j].x,p[j].z))
						uv2s.append(Vector2(p[j].z,p[j].y))
					else:
						ids.append(j)
		if not split:
			pos = p.duplicate()
			for v in pos:
				uvs.append(Vector2(v.x,v.z))
				uv2s.append(Vector2(v.z,v.y))
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = pos
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_TEX_UV2] = uv2s
		if split:
			arrays[Mesh.ARRAY_NORMAL] = normals
		else:
			arrays[Mesh.ARRAY_INDEX] = ids
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		mesh.surface_set_material(s,shared)
		mesh.surface_set_name(s,"original-"+str(s))
	return mesh

func bake(mesh: Mesh, open_edges: bool = true):
	var instance = ClassDB.instantiate("MathdotSurfaceWear")
	instance.source_mesh = mesh
	instance.chart_resolution = 32
	instance.bake_distance = 0.25
	instance.boundary_exposed = open_edges
	var result = instance.bake()
	instance.free()
	return result

func pixel_at(image: Image, uv: Vector2) -> Color:
	return image.get_pixel(clampi(int(uv.x*image.get_width()),0,image.get_width()-1),clampi(int(uv.y*image.get_height()),0,image.get_height()-1))

func _run() -> void:
	if not ClassDB.class_exists("MathdotSurfaceWear"):
		printerr("Custom Mathdot surface wear module is absent")
		quit(2)
		return
	var material := StandardMaterial3D.new()
	var original := cube(false,false,material)
	var split := cube(true,false,material)
	var split_surfaces := cube(true,true,material)
	var before := original.surface_get_arrays(0)
	var a = bake(original)
	var b = bake(split)
	var c = bake(split_surfaces)
	check(a != null and b != null and c != null,"all source layouts bake")
	if a == null or b == null or c == null:
		quit(1)
		return
	check(a.statistics.exposed_edges == 12,"cube twelve exposed edges")
	check(a.statistics.sheltered_edges == 0,"cube no concave edges")
	check(a.statistics.skipped_ambiguous_edges == 0,"consistent cube winding")
	check(a.atlas_image.get_data() == b.atlas_image.get_data(),"split vertices invariant")
	check(a.atlas_image.get_data() == c.atlas_image.get_data(),"material-surface split invariant")
	check(c.mesh.get_surface_count() == 2,"two surfaces preserved")
	check(c.mesh.surface_get_material(0) == material and c.mesh.surface_get_material(1) == material,"shared material remains shared and unchanged")
	check(a.mesh != original,"output separate mesh")
	check(before == original.surface_get_arrays(0),"source arrays unchanged")
	check(original.surface_get_material(0) == material,"source material unchanged")
	check(a.mesh.surface_get_name(0) == original.surface_get_name(0),"surface names preserved")
	var out: Array = a.mesh.surface_get_arrays(0)
	var src_indices: PackedInt32Array = before[Mesh.ARRAY_INDEX]
	for i in range(src_indices.size()):
		check(out[Mesh.ARRAY_VERTEX][i].is_equal_approx(before[Mesh.ARRAY_VERTEX][src_indices[i]]),"vertex preserved")
		check(out[Mesh.ARRAY_TEX_UV][i].is_equal_approx(before[Mesh.ARRAY_TEX_UV][src_indices[i]]),"UV1 preserved")
		check(out[Mesh.ARRAY_TEX_UV2][i].is_equal_approx(before[Mesh.ARRAY_TEX_UV2][src_indices[i]]),"UV2 preserved")
	var chart: PackedFloat32Array = out[Mesh.ARRAY_CUSTOM0]
	check(chart.size() == 72,"CUSTOM0 UV size")
	for i in range(0,chart.size(),2):
		var at := pixel_at(a.atlas_image,Vector2(chart[i],chart[i+1]))
		check(at.r < 0.01 and at.g > 0.99,"cube corner wear and no dirt")
	var image: Image = a.atlas_image
	# Cube face center is a coplanar triangulation diagonal, not exposed wear.
	for face in range(12):
		var centroid := Vector2.ZERO
		for j in range(3):
			var idx := (face*3+j)*2
			centroid += Vector2(chart[idx],chart[idx+1])/3.0
		var mid := pixel_at(image,centroid)
		check(mid.r > 0.99 and mid.g > 0.99,"cube triangle interior unworn")
		if face in [6,7]:
			check(mid.b > 0.99,"top face dust metric")
		else:
			check(mid.b < 0.01,"non-top face dust metric")
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(0,0,1),Vector3.ZERO,Vector3.RIGHT,Vector3.ZERO,Vector3(0,0,1),Vector3.UP])
	var wedge := ArrayMesh.new()
	wedge.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var concave = bake(wedge,false)
	check(concave != null and concave.statistics.sheltered_edges == 1 and concave.statistics.exposed_edges == 0,"concave hinge classification")
	var open_result = bake(wedge,true)
	check(open_result != null and open_result.statistics.exposed_edges == 4,"open boundary option")
	# Meshes imported by Godot have LODs; they must bake too.
	var importer := ImporterMesh.new()
	importer.add_surface(Mesh.PRIMITIVE_TRIANGLES, original.surface_get_arrays(0), [], {0.1: PackedInt32Array([0, 1, 2])})
	var with_lods = bake(importer.get_mesh())
	check(with_lods != null and with_lods.statistics.dropped_lods == 1, "mesh with LODs bakes (expected warning)")
	# A corner inside a thin wall must not stain the wall's other side: a slab at z = 0.1 whose back meets a floor.
	var slab := ArrayMesh.new()
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([
		Vector3(0,0,0), Vector3(1,0,0), Vector3(0,1,0), # Back of the wall, looks along -Z.
		Vector3(0,0,0), Vector3(0,0,-1), Vector3(1,0,0), # Floor behind it.
		Vector3(0,0,0.1), Vector3(0,1,0.1), Vector3(1,0,0.1)]) # Front of the wall, looks along +Z.
	slab.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var wall = bake(slab, false)
	var wall_uv: PackedFloat32Array = wall.mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
	check(wall.statistics.sheltered_edges == 1, "wall and floor meet in one sheltered edge")
	check(pixel_at(wall.atlas_image, Vector2(wall_uv[0], wall_uv[1])).g < 0.01, "dirt inside the corner")
	check(pixel_at(wall.atlas_image, Vector2(wall_uv[12], wall_uv[13])).g > 0.99, "no dirt through the wall")
	var shader_include: ShaderInclude = ClassDB.class_call_static("MathdotSurfaceWear","get_shader_include")
	var include_code: String = shader_include.code
	check(include_code.strip_edges() == FileAccess.get_file_as_string("res://surface_wear.gdshaderinc").strip_edges(),"embedded shader and project include identical")
	# In a disposable project only, save and reload the complete resource without modifying source.
	var prefix := "res://_wear_fixture_"+str(Time.get_ticks_usec())
	var src := prefix+".res"
	var dst := prefix+".wear.res"
	if FileAccess.file_exists(src) or FileAccess.file_exists(dst):
		check(false,"save test path collision")
	else:
		var save_ok := ResourceSaver.save(original,src)
		check(save_ok == OK,"save independent input fixture")
		if save_ok == OK:
			original.resource_path = src
			var before_hash := FileAccess.get_sha256(src)
			var node = ClassDB.instantiate("MathdotSurfaceWear")
			node.source_mesh = original
			node.chart_resolution = 32
			node.bake_distance = 0.25
			check(node.save_beside_source() == OK,"save beside source")
			check(FileAccess.get_sha256(src) == before_hash,"original file hash unchanged")
			if FileAccess.file_exists(dst):
				var loaded = ResourceLoader.load(dst)
				check(loaded != null and loaded.atlas_image.get_data() == a.atlas_image.get_data(),"saved atlas round trip")
				var result_hash := FileAccess.get_sha256(dst)
				check(node.save_beside_source() == ERR_ALREADY_EXISTS,"refuse to overwrite old output (expected error)")
				check(FileAccess.get_sha256(dst) == result_hash,"existing output bytes unchanged")
				DirAccess.remove_absolute(ProjectSettings.globalize_path(dst))
			else:
				check(false,"output path missing")
			node.free()
			DirAccess.remove_absolute(ProjectSettings.globalize_path(src))
	print("Surface wear native ", checks, " checks; failures ", failures)
	quit(1 if failures else 0)
