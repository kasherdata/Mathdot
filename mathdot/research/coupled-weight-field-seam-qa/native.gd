extends SceneTree
func _initialize()->void:call_deferred("_run")
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func bmat(a:Array)->Basis:return Basis(Vector3(a[0][0],a[1][0],a[2][0]),Vector3(a[0][1],a[1][1],a[2][1]),Vector3(a[0][2],a[1][2],a[2][2]))
func rowmat(b:Basis)->Array:return [[b.x.x,b.y.x,b.z.x],[b.x.y,b.y.y,b.z.y],[b.x.z,b.y.z,b.z.z]]
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var sk:=Skeleton3D.new();root.add_child(sk)
	for i in range(4):sk.add_bone("b%d"%i);sk.set_bone_rest(i,Transform3D.IDENTITY)
	var out:Array=[];var fail:int=0;var points:int=0;var edge_count:int=0;var max_error:float=0
	for row in d.rows:
		var a:Array=[];a.resize(Mesh.ARRAY_MAX)
		var verts:=PackedVector3Array()
		for pp in row.vertices:verts.append(v(pp))
		a[Mesh.ARRAY_VERTEX]=verts;a[Mesh.ARRAY_INDEX]=PackedInt32Array(row.indices)
		var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		var mdt:=MeshDataTool.new()
		if mdt.create_from_surface(mesh,0)!=OK:fail+=1;continue
		if mdt.get_vertex_count()!=verts.size():fail+=1
		var va:Array=[];var edges:Array=[]
		for i in range(mdt.get_vertex_count()):
			var p:=mdt.get_vertex(i);va.append([p.x,p.y,p.z])
			if p.distance_to(verts[i])>1e-7:fail+=1
		for i in range(mdt.get_edge_count()):
			edges.append([mdt.get_edge_vertex(i,0),mdt.get_edge_vertex(i,1)]);edge_count+=1
		var rr:Array=[];var tt:Array=[]
		for j in range(9):
			for i in range(4):
				sk.set_bone_pose_rotation(i,bmat(row.rot[j][i]).get_rotation_quaternion());sk.set_bone_pose_position(i,v(row.trans[j][i]))
			sk.force_update_all_bone_transforms()
			var r0:Array=[];var t0:Array=[]
			for i in range(4):
				var tr:=sk.get_bone_global_pose(i);r0.append(rowmat(tr.basis));t0.append([tr.origin.x,tr.origin.y,tr.origin.z])
				# Actual native point multiplication control, subset of vertices per pose.
				for ix in range(0,verts.size(),17):
					var pp:Vector3=verts[ix];var want:Vector3=bmat(row.rot[j][i])*pp+v(row.trans[j][i])
					var err:float=(tr*pp).distance_to(want);max_error=maxf(max_error,err);if err>2e-6:fail+=1
					points+=1
			rr.append(r0);tt.append(t0)
		out.append({"vertices":va,"edges":edges,"rot":rr,"trans":tt})
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(out));f.close()
	print("native MeshDataTool meshes=",out.size()," edges=",edge_count," skeletal point controls=",points," failures=",fail," max point discrepancy=",max_error)
	quit(0 if fail==0 else 1)
