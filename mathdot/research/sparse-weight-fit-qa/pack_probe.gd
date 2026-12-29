extends SceneTree
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func _initialize()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://solutions.json"))
	var ndata:Array=JSON.parse_string(FileAccess.get_file_as_string("res://native.json"))
	var fail:int=0;var checks:int=0;var points:int=0;var max_err:float=0.0;var max_deficit:float=0.0
	for j in range(d.rows.size()):
		var row:Dictionary=d.rows[j];var k:int=row.k;var n:int=row.n
		var p:Vector3=v(row.p)
		for m in range(row.q.size()):
			var ids:Array[int]=[];var ww:Array[float]=[]
			for i in range(n):
				var q:int=row.q[m][i]
				if q>0:ids.append(i);ww.append(float(q)/65535.0)
			if ids.size()>k:fail+=1;continue
			while ids.size()<k:ids.append(0);ww.append(0.0)
			var aa:Array=[];aa.resize(Mesh.ARRAY_MAX)
			aa[Mesh.ARRAY_VERTEX]=PackedVector3Array([p,p+Vector3(.001,0,0),p+Vector3(0,.001,0)])
			var bones:=PackedInt32Array();var weights:=PackedFloat32Array()
			for i in range(3):bones.append_array(PackedInt32Array(ids));weights.append_array(PackedFloat32Array(ww))
			aa[Mesh.ARRAY_BONES]=bones;aa[Mesh.ARRAY_WEIGHTS]=weights
			var mesh:=ArrayMesh.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,aa,[],{},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if k==8 else 0)
			var ar:Array=mesh.surface_get_arrays(0);var bs:PackedInt32Array=ar[Mesh.ARRAY_BONES];var ws:PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
			var packed:Array[int]=[];packed.resize(n);packed.fill(0);var sumq:int=0;var sumf:float=0.0
			for i in range(k):
				var q:int=roundi(ws[i]*65535.0)
				if bs[i]<0 or bs[i]>=n:fail+=1;continue
				packed[bs[i]]+=q;sumq+=q;sumf+=ws[i]
			max_deficit=maxf(max_deficit,absf(sumf-1))
			if sumq!=65535:fail+=1
			for i in range(n):
				if packed[i]!=int(row.q[m][i]):fail+=1
			for pose in range(12):
				var x:=Vector3.ZERO
				for i in range(k):x+=v(ndata[j][pose][bs[i]])*ws[i]
				var err:float=x.distance_to(v(row.pred[m][pose]));max_err=maxf(max_err,err)
				if err>2e-6:fail+=1
				points+=1
			checks+=1
	print("actual native packed candidate rows=",checks," weighted native-input CPU source emulation points=",points," failures=",fail," max point discrepancy=",max_err," max float sum deficit=",max_deficit)
	quit(0 if fail==0 else 1)
