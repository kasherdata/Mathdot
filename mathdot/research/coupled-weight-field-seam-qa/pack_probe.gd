extends SceneTree
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func bmat(a:Array)->Basis:return Basis(Vector3(a[0][0],a[1][0],a[2][0]),Vector3(a[0][1],a[1][1],a[2][1]),Vector3(a[0][2],a[1][2],a[2][2]))
func _initialize()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var native:Array=JSON.parse_string(FileAccess.get_file_as_string("res://native.json"))
	var sol:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://solutions.json"))
	var ss:Array=JSON.parse_string(FileAccess.get_file_as_string("res://seam_solutions.json"))
	var fail:int=0;var verts_checked:int=0;var checks:int=0;var pair_checks:int=0;var max_pos:float=0;var max_gap:float=0
	for j in range(d.rows.size()):
		var row:Dictionary=d.rows[j];var dat:Dictionary=native[j]
		var vv:=PackedVector3Array()
		for pp in dat.vertices:vv.append(v(pp))
		var variants:Array=sol.rows[j].q.duplicate()
		if row.family==6:variants.append_array(ss[row.seed].q)
		for k in range(variants.size()):
			var aa:Array=[];aa.resize(Mesh.ARRAY_MAX);aa[Mesh.ARRAY_VERTEX]=vv;aa[Mesh.ARRAY_INDEX]=PackedInt32Array(row.indices)
			var bones:=PackedInt32Array();var weights:=PackedFloat32Array()
			for i in range(vv.size()):
				for b in range(4):bones.append(b);weights.append(float(variants[k][i][b])/65535.0)
			aa[Mesh.ARRAY_BONES]=bones;aa[Mesh.ARRAY_WEIGHTS]=weights
			var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,aa)
			var ar:Array=mesh.surface_get_arrays(0);var ws:PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
			if ar[Mesh.ARRAY_VERTEX]!=vv or ar[Mesh.ARRAY_INDEX]!=PackedInt32Array(row.indices):fail+=1
			for i in range(vv.size()):
				var sum:int=0
				for b in range(4):
					var code:int=roundi(ws[i*4+b]*65535.0);sum+=code
					if code!=int(variants[k][i][b]):fail+=1
				if sum!=65535:fail+=1
				verts_checked+=1
			for pose in range(9):
				var trs:Array[Transform3D]=[]
				for b in range(4):trs.append(Transform3D(bmat(dat.rot[pose][b]),v(dat.trans[pose][b])))
				if k<6:
					for i in range(0,vv.size(),17):
						var p:=Vector3.ZERO
						for b in range(4):p+=(trs[b]*vv[i])*ws[i*4+b]
						var err:float=p.distance_to(v(sol.rows[j].pred[k][i][pose]));max_pos=maxf(max_pos,err)
						if err>2e-6:fail+=1
						checks+=1
				else:
					for pair in row.links:
						var ia:int=pair[0];var ib:int=pair[1]
						var x:=Vector3.ZERO;var y:=Vector3.ZERO
						for b in range(4):
							if ws[ia*4+b]!=ws[ib*4+b]:fail+=1
							x+=(trs[b]*vv[ia])*ws[ia*4+b];y+=(trs[b]*vv[ib])*ws[ib*4+b]
						var gap:float=x.distance_to(y);max_gap=maxf(max_gap,gap)
						if gap!=0:fail+=1
						pair_checks+=1
	print("native packed vertices=",verts_checked," CPU source position controls=",checks," exact authored seam pair pose checks=",pair_checks," failures=",fail," max point discrepancy=",max_pos," max seam gap=",max_gap)
	quit(0 if fail==0 else 1)
