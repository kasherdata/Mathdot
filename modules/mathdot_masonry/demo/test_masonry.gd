extends SceneTree
const Baker = preload("res://addons/mathdot_masonry/masonry_baker.gd")
var count := 0
var failures := 0
func check(condition: bool, label: String) -> void:
	count += 1
	if not condition:
		failures += 1
		printerr("FAIL: ", label)
func _initialize() -> void:
	call_deferred("run")
func make_source(size: Vector2, scale_value: Vector3 = Vector3.ONE) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = size
	p.material = StandardMaterial3D.new()
	p.material.albedo_color = Color(0.64, 0.45, 0.28)
	m.mesh = p
	m.scale = scale_value
	root.add_child(m)
	return m
func run() -> void:
	var settings := {"style":0,"surface":0,"width":0.32,"height":0.25,"depth":0.055,"gap":0.018,"missing":0.025,"wear":0.25,"seed":42,"grain":0.0,"triangle_limit":80000,"memory_limit":32*1048576,"res":64}
	for style in 7:
		for scale_value in [Vector3.ONE, Vector3(1.2, 1.0, 0.8), Vector3(-1,1,1)]:
			var m := make_source(Vector2(2, 1.5), scale_value)
			var original_mesh := m.mesh
			var original_material := m.get_active_material(0)
			settings.style = style
			var result := Baker.generate(m, settings)
			check(result.ok, "generation %s %s: %s" % [style, scale_value, result.get("error", "")])
			if result.ok:
				print(style, " ",scale_value," ",result.stats)
				var a: Array = result.detail.surface_get_arrays(0)
				var verts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				var normals: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
				check(verts.size()==normals.size(),"normal count")
				for i in verts.size():
					var p := m.global_transform * verts[i]
					check(absf(p.x)<=absf(scale_value.x)*1.0+0.0001 and absf(p.z)<=absf(scale_value.z)*0.75+0.0001 and p.y>=-0.0001 and p.y<=0.1,"vertex bounds")
					check(absf(normals[i].length()-1.0)<0.0001,"unit normal")
				for i in range(0,verts.size(),3):
					var cross := (verts[i+2]-verts[i]).cross(verts[i+1]-verts[i])
					check(cross.dot(normals[i]) > 0.0, "clockwise local winding")
				check(m.mesh == original_mesh and m.get_active_material(0) == original_material, "source untouched")
				check(result.detail.surface_get_material(0) == original_material, "material shared")
				var flat: Array = result.flat.surface_get_arrays(0)
				check(flat[Mesh.ARRAY_VERTEX].size()==6,"flat triangle count")
				check(result.normal_image.has_mipmaps(),"normal mips")
				# Independently sample the actual generated mesh at atlas texel centers;
				# compare highest triangle's normal with encoded chart normal.
				var chart: Dictionary = result.chart
				var uv_chart := PackedVector3Array()
				for q in verts:
					var world: Vector3 = m.global_transform*q-chart.origin
					uv_chart.append(Vector3(world.dot(chart.u),world.dot(chart.v),world.dot(chart.n)))
				for py in [7,21,38,52]:
					for px in [9,24,39,54]:
						var probe: Vector2 = chart.lo+Vector2(px+0.5,py+0.5)/64.0*chart.span
						var best := -INF
						var wanted := Vector3(0,0,1)
						for k in range(0,uv_chart.size(),3):
							var i0 := uv_chart[k]
							var i1 := uv_chart[k+1]
							var i2 := uv_chart[k+2]
							var t := PackedVector2Array([Vector2(i0.x,i0.y),Vector2(i1.x,i1.y),Vector2(i2.x,i2.y)])
							if absf(Baker.signed_area(t[0],t[1],t[2]))<1e-9: continue
							var w: Vector3 = Baker.bary(probe,t)
							if minf(w.x,minf(w.y,w.z))< -1e-6: continue
							var z := w.x*i0.z+w.y*i1.z+w.z*i2.z
							if z<=best: continue
							best=z
							var n: Vector3 = (m.global_transform.basis.inverse().transposed()*normals[k]).normalized()
							wanted=Vector3(n.dot(chart.u),n.dot(chart.v),n.dot(chart.n))
						var color: Color = result.normal_image.get_pixel(px,py)
						var stored := Vector3(color.r*2-1,color.g*2-1,color.b*2-1)
						check(stored.distance_to(wanted)<0.015,"baked normal matches geometry")

				var again := Baker.generate(m, settings)
				check(again.ok and again.detail.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]==verts,"deterministic")
				check(again.ok and again.normal_image.get_data()==result.normal_image.get_data(),"deterministic normal map")
				var limits := settings.duplicate()
				limits.triangle_limit = 2
				check(not Baker.generate(m,limits).ok,"triangle budget refuses")
				limits=settings.duplicate()
				limits.memory_limit=16
				check(not Baker.generate(m,limits).ok,"memory budget refuses")
			m.queue_free()
	var invalid := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.material = StandardMaterial3D.new()
	invalid.mesh = box
	root.add_child(invalid)
	check(not Baker.generate(invalid,settings).ok,"nonplanar patch refused")
	invalid.queue_free()
	var richer := make_source(Vector2(2,1.5))
	richer.get_active_material(0).normal_enabled=true
	var richer_result := Baker.generate(richer,settings)
	check(richer_result.ok and not richer_result.fallback_supported, "richer material refuses fallback")
	var owner_node := Node3D.new()
	richer.add_child(owner_node)
	if richer_result.ok:
		Baker.install(owner_node,richer_result,true,32.0)
		check(owner_node.get_child_count()==1,"rich material retains real geometry only")
	richer.queue_free()
	var src := make_source(Vector2(2,1.5))
	var primitive := src.mesh
	var arr := ArrayMesh.new()
	arr.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,primitive.surface_get_arrays(0))
	arr.surface_set_material(0,StandardMaterial3D.new())
	var other_material := StandardMaterial3D.new()
	other_material.albedo_color = Color(0.12,0.7,0.3)
	arr.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,primitive.surface_get_arrays(0))
	arr.surface_set_material(1,other_material)
	src.mesh=arr
	settings.surface=1
	var selected := Baker.generate(src,settings)
	check(selected.ok and selected.detail.surface_get_material(0)==other_material,"selected surface material")
	check(src.mesh.get_surface_count()==2 and src.get_active_material(1)==other_material,"other surfaces unchanged")
	var authored := Node3D.new()
	root.add_child(authored)
	src.reparent(authored)
	src.owner=authored
	if selected.ok:
		Baker.install(src,selected,true,32.0,authored)
		check(src.get_child_count()==2,"normal fallback paired")
		var detail := src.get_node("MasonryDetail") as MeshInstance3D
		var proxy := src.get_node("MasonryNormalFallback") as MeshInstance3D
		check(detail.visibility_range_end==32.0 and proxy.visibility_range_begin==32.0,"distance range configuration")
		var packed := PackedScene.new()
		check(packed.pack(authored)==OK,"pack generated scene")
		var path := "res://masonry_test_serialized.tscn"
		check(ResourceSaver.save(packed,path)==OK,"save generated scene")
		var loaded := ResourceLoader.load(path,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		check(loaded!=null,"reload scene")
		if loaded:
			var inst := loaded.instantiate()
			var src_loaded := inst.get_child(0)
			check(src_loaded.get_child_count()==2 and src_loaded.get_child(0).has_meta("mathdot_masonry_bake"),"serialized owned children")
			inst.free()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	authored.queue_free()
	print("MASONRY checks=", count, " failures=", failures)
	quit(1 if failures else 0)
