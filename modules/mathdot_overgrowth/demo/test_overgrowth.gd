# SPDX-License-Identifier: MIT
extends SceneTree
const Baker=preload("addons/mathdot_overgrowth/baker.gd")
const Ref=preload("addons/mathdot_overgrowth/geometry_reference.gd")
const Fixture=preload("fixture.gd")
var count:=0
var failed:=0
func check(value:bool,label:String)->void:
	count+=1
	if not value:
		failed+=1
		push_error(label)
func _initialize()->void:
	call_deferred("_run")
func _run()->void:
	var reference:=OS.get_cmdline_user_args().has("--reference")
	var root3:=Node3D.new()
	root.add_child(root3)
	var fixture:=Fixture.new()
	var baker:=Baker.new()
	var mat:=fixture.material(Color.GRAY)
	var box:=fixture.box(root3,Vector3(0,3,-.12),Vector3(4,6,.24),mat)
	box.scale=Vector3(1.2,1.1,.78)
	# Converted LOD mesh uses same vertices and maps, extra surface and shared material.
	var arrays:=box.mesh.surface_get_arrays(0)
	var source:=ArrayMesh.new()
	var lod_idx:PackedInt32Array=arrays[Mesh.ARRAY_INDEX].slice(0,18)
	source.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{.08:lod_idx})
	source.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	source.surface_set_material(0,mat)
	source.surface_set_material(1,mat)
	box.mesh=source
	var snap:=baker.snapshot(root3,Vector3.ZERO)
	check(snap.ok and snap.triangles.size()==72,"snapshot two surfaces/LOD0")
	var h:=baker.pick(snap.triangles,Vector3(0,.4,2),Vector3.FORWARD)
	check(not h.is_empty(),"ray pick actual triangles")
	var s:Dictionary={"length":5.0,"step":.15,"seed":93,"radius":.018,"branching":.7,"age":1.0,"budget":2300}
	var a:=baker.generate(snap.triangles,h.point,h.normal,s,reference)
	var b:=baker.generate(snap.triangles,h.point,h.normal,s,reference)
	check(a.ok and b.ok,"growth")
	if not a.ok or not b.ok:
		quit(1)
		return
	check(absf(a.main_length-5)<.07,"five metre target achieved")
	check(a.triangles<=s.budget and a.triangles==b.triangles,"triangle budget")
	var oracle:=Ref.new()
	oracle._triangles=snap.triangles
	oracle._normals.resize(snap.triangles.size()/3)
	for i in oracle._normals.size():
		oracle._normals[i]=(snap.triangles[i*3+2]-snap.triangles[i*3]).cross(snap.triangles[i*3+1]-snap.triangles[i*3]).normalized()
	var k:=0
	for st:Dictionary in a.stems:
		check(st.points==b.stems[k].points,"same seed positions")
		for i in range(1,st.points.size()):
			check(oracle._clear(st.points[i-1],st.points[i],st.radius),"whole segment clearance")
			for j in 9:
				var p:Vector3=st.points[i-1].lerp(st.points[i],j/8.0)
				check(sqrt(float(oracle._nearest(p).sq))>=float(st.radius),"independent point clearance")
		k+=1
	var baked:=baker.build(a,s)
	check(baked.ok and baked.triangles==a.triangles and baked.lod_triangles<=baked.triangles,"actual mesh triangle and LOD counts")
	if baked.ok:
		var node:Node3D=baked.node
		root3.add_child(node)
		node.owner=root3
		for child in node.get_children(): child.owner=root3
		var packed:=PackedScene.new()
		check(packed.pack(root3)==OK,"pack baked mesh scene")
		var loaded:=packed.instantiate()
		check(loaded.get_node_or_null("MathdotOvergrowth/Stems") is MeshInstance3D,"saved ordinary mesh node")
		loaded.free()
		# 50 ordinary baked instances: no processing scripts or callbacks.
		var crowd:Array[Node]=[]
		for i in 50:
			var instance:Node=packed.instantiate()
			root.add_child(instance)
			crowd.append(instance)
			var plant:Node=instance.get_node("MathdotOvergrowth")
			check(not plant.is_processing() and not plant.is_physics_processing() and not plant.get_child(0).is_processing() and not plant.get_child(1).is_processing(),"baked plant has no process callbacks")
		await process_frame
		for instance in crowd: instance.free()
		check(node.get_child(0).get_script()==null and node.get_child(1).get_script()==null and node.get_script()==null,"no runtime scripts")
		node.free()
	check(box.mesh==source and source.surface_get_material(0)==mat and source.surface_get_material(1)==mat and source.get_surface_count()==2,"source mesh material unchanged")
	s.budget=150
	var low:=baker.generate(snap.triangles,h.point,h.normal,s,reference)
	check(low.ok and low.truncated and low.triangles<=150,"explicit partial budget")
	s.radius=.09
	s.step=.05
	check(not baker.generate(snap.triangles,h.point,h.normal,s,reference).ok,"invalid radius/step explicit refusal")
	# Exact convex wall/top shared-edge transition and open edge hang.
	var edge_tris:=PackedVector3Array([Vector3(-1,0,0),Vector3(-1,1,0),Vector3(1,1,0),Vector3(-1,0,0),Vector3(1,1,0),Vector3(1,0,0),Vector3(-1,1,0),Vector3(-1,1,-2),Vector3(1,1,-2),Vector3(-1,1,0),Vector3(1,1,-2),Vector3(1,1,0)])
	var edge_s:Dictionary={"length":3.0,"seed":5,"branching":0.0,"upward":1.0,"light":Vector3(0,0,-1)}
	var edge:=baker.generate(edge_tris,Vector3(0,.5,0),Vector3.BACK,edge_s,reference)
	var top_points:=0
	if edge.ok:
		for p:Vector3 in edge.stems[0].points:
			if p.y>1 and p.z<-.03: top_points+=1
	check(edge.ok and top_points>5,"wrap convex top plane")
	var free_result:=baker.generate(edge_tris.slice(0,6),Vector3(0,.8,0),Vector3.BACK,edge_s,reference)
	check(free_result.ok and free_result.hanging>0,"hang at unsupported edge")
	var demo:=Node3D.new()
	root.add_child(demo)
	var demo_result:=fixture.populate(demo,reference)
	check(demo_result.ok and demo_result.results.size()==6,"wall, pillar, statue young/old")
	print("FIXTURE ",demo_result)
	demo.free()
	root3.free()
	print("OVERGROWTH CHECKS ",count," failures ",failed)
	quit(1 if failed else 0)
