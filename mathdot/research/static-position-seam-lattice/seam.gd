extends SceneTree

func make_pair(label: String, size: float, far: float, origin: Vector3, asym: float) -> Array:
	var seam = PackedVector3Array()
	for z in [[.13,0.0],[.233,.173],[-.17,.387],[.31,.619],[.081,.823],[.147,1.0]]:
		seam.append(origin + Vector3(z[0]*size,z[1]*size,0.0))
	var pair=[]
	for side in [-1,1]:
		var V=seam.duplicate()
		var idx=PackedInt32Array()
		for i in range(seam.size()):
			var p: Vector3=seam[i]
			V.append(p+Vector3(side*size*(.5+i*.09),size*asym*sin(float(i)*.7),0))
		var K=seam.size()
		for i in range(K-1):
			var a=i
			var b=i+1
			var c=i+K
			var d=i+K+1
			if side<0:
				idx.append_array(PackedInt32Array([c,a,b,c,b,d]))
			else:
				idx.append_array(PackedInt32Array([a,c,d,a,d,b]))
		if far>0.0 and side>0:
			var j=V.size()
			V.append(origin+Vector3(far,size*3.173,0))
			V.append(origin+Vector3(far+size*2.0,size*3.173,0))
			V.append(origin+Vector3(far+size*.5,size*4.117,0))
			idx.append_array(PackedInt32Array([j,j+1,j+2]))
		pair.append({"vertices":V,"indices":idx})
	return pair

func vec(v: Vector3)->Array:
	return [v.x,v.y,v.z]

func test_mode(label: String,pair: Array,mode: String)->Dictionary:
	var mesh=ArrayMesh.new()
	var lo=pair[0]["vertices"][0]
	var hi=lo
	for p in pair:
		for v in p["vertices"]:
			lo=lo.min(v)
			hi=hi.max(v)
	var refs=[]
	for p in pair:
		var A=[]
		A.resize(Mesh.ARRAY_MAX)
		var V: PackedVector3Array=p["vertices"].duplicate()
		if mode=="common":
			V.append(lo)
			V.append(hi)
		A[Mesh.ARRAY_VERTEX]=V
		A[Mesh.ARRAY_INDEX]=p["indices"]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if mode!="float32" else 0)
	if mesh.get_surface_count()!=2:
		return {"label":label,"mode":mode,"surfaces":mesh.get_surface_count()}
	var info=[]
	for i in range(2):
		var B=mesh.surface_get_arrays(i)
		var V: PackedVector3Array=B[Mesh.ARRAY_VERTEX]
		var p=pair[i]
		var surface=RenderingServer.mesh_get_surface(mesh.get_rid(),i)
		var box: AABB=surface["aabb"]
		var maxerr=0.0
		var bad=0
		var max_area_rel=0.0
		for j in range(p["vertices"].size()):
			maxerr=max(maxerr,V[j].distance_to(p["vertices"][j]))
		for k in range(0,p["indices"].size(),3):
			var a=p["indices"][k]
			var b=p["indices"][k+1]
			var c=p["indices"][k+2]
			var e0: Vector3=(p["vertices"][b]-p["vertices"][a]).cross(p["vertices"][c]-p["vertices"][a])
			var e1: Vector3=(V[b]-V[a]).cross(V[c]-V[a])
			if e0.length()>0:
				if e1.dot(e0)<=0.0:
					bad+=1
				max_area_rel=max(max_area_rel,abs(e1.length()/e0.length()-1.0))
		info.append({"p":[vec(box.position),vec(box.size)],"format":str(mesh.surface_get_format(i)),"N":V.size(),"max_error":maxerr,"collapse_or_flip":bad,"max_relative_area_error":max_area_rel,"source":Array(p["vertices"]).map(func(v):return vec(v)),"decoded":Array(V).map(func(v):return vec(v)),"vertex_data_hex":surface["vertex_data"].hex_encode()})
		refs.append(V)
	var seam_d=[]
	var gap_signed=[]
	for i in range(6):
		seam_d.append(refs[0][i].distance_to(refs[1][i]))
		if i<5:
			var a: Vector3=pair[0]["vertices"][i]
			var b: Vector3=pair[0]["vertices"][i+1]
			var e=b-a
			var n=Vector3(e.y,-e.x,0).normalized()
			var d=((refs[1][i]-refs[0][i])+(refs[1][i+1]-refs[0][i+1]))*0.5
			gap_signed.append(n.dot(d))
	return {"label":label,"mode":mode,"seam_errors":seam_d,"normal_gap_proxy":gap_signed,"surfaces":info}

func _initialize() -> void:
	var scenarios=[["small",.1,0.0,Vector3.ZERO,.07],["ordinary",1.0,0.0,Vector3.ZERO,.11],["large",10.0,0.0,Vector3.ZERO,.13],["outlier20",1.0,20.0,Vector3.ZERO,.1],["outlier100",1.0,100.0,Vector3.ZERO,.1],["outlier1000",.05,1000.0,Vector3.ZERO,.1],["collapse",.005,1000.0,Vector3.ZERO,.1],["far_local",1.0,100.0,Vector3(10000,10000,0),.1],["very_far_local",1.0,100.0,Vector3(1e6,1e6,0),.1]]
	var rows=[]
	for s in scenarios:
		var pair=make_pair(s[0],s[1],s[2],s[3],s[4])
		for mode in ["float32","native","common"]:
			rows.append(test_mode(s[0],pair,mode))
	print("SEAM_JSON="+JSON.stringify({"version":Engine.get_version_info(),"rows":rows}))
	quit()
