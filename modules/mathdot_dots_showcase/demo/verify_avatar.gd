extends SceneTree
func _initialize()->void:call_deferred("run")
func run()->void:
	var filename=OS.get_cmdline_user_args()[0]
	var g:=GLTFDocument.new();var s:=GLTFState.new()
	var e:=g.append_from_file(filename,s)
	if e!=OK:push_error("gltf import "+str(e));quit(1);return
	var n:=g.generate_scene(s);get_root().add_child(n)
	var skins=n.find_children("*","Skeleton3D",true,false)
	var meshes=n.find_children("*","MeshInstance3D",true,false)
	var total:=0;var box:=AABB();var init:=false
	var posed_box:=AABB();var posed_init:=false;var weighted:=0
	for q in [n]+n.find_children("*","Node3D",true,false):
		print(q.name, " local=",q.transform," world=",q.global_transform)
	for sk in skins:
		var rest_min=Vector3.INF;var rest_max=-Vector3.INF
		for i in sk.get_bone_count():
			var w=sk.global_transform*sk.get_bone_global_rest(i).origin;rest_min=rest_min.min(w);rest_max=rest_max.max(w)
		print("bone extent ",rest_min,rest_max)
	for m in meshes:
		print("local mesh AABB ",m.get_aabb()," skin ",m.skin," skelpath ",m.skeleton)
		var a:AABB=m.global_transform*m.get_aabb()
		box=a if not init else box.merge(a);init=true
		total+=m.mesh.get_blend_shape_count()
		if m.skin!=null and skins.size()==1:
			var sk:Skeleton3D=skins[0]
			var bind_xforms:Array=[]
			for k in m.skin.get_bind_count():
				var bone=m.skin.get_bind_bone(k)
				if bone<0:bone=sk.find_bone(m.skin.get_bind_name(k))
				if bone<0:push_error("unresolved bone");quit(2);return
				bind_xforms.append(sk.get_bone_global_rest(bone)*m.skin.get_bind_pose(k))
			for surf in m.mesh.get_surface_count():
				var arrays=m.mesh.surface_get_arrays(surf)
				var verts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX];var weights:PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS];var bones:PackedInt32Array=arrays[Mesh.ARRAY_BONES]
				var count=weights.size()/verts.size()
				for i in verts.size():
					var p:=Vector3.ZERO;var w:=0.0
					for j in count:
						var k=i*count+j;var mass=weights[k]
						if mass>0:p+=mass*(bind_xforms[bones[k]]*verts[i]);w+=mass
					if absf(w-1)>0.001:push_error("weight norm");quit(2);return
					p=sk.global_transform*p
					posed_box=AABB(p,Vector3.ZERO) if not posed_init else posed_box.expand(p);posed_init=true;weighted+=1
	print("SHOWCASE AVATAR bones ",skins[0].get_bone_count() if skins.size()>0 else 0," meshes ",meshes.size()," morphs ",total," world AABB ",box)
	print("SKINNED REST WORLD ",posed_box," vertices ",weighted)
	if skins.size()!=1 or skins[0].get_bone_count()!=80 or total!=175 or posed_box.size.y<1.4 or posed_box.size.y>2.2 or absf(posed_box.position.y)>.1:quit(2);return
	quit()
