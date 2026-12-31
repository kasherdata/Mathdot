extends SceneTree
func make_case(family:String)->Dictionary:
	var n=32
	var v=PackedVector3Array()
	var uv=PackedVector2Array()
	var normals=PackedVector3Array()
	var indices=PackedInt32Array()
	for j in range(n+1):
		for i in range(n+1):
			var x=float(i)/n
			var y=float(j)/n
			var du=0.0
			var dv=0.0
			var envelope=sin(PI*x)*sin(PI*y)
			match family:
				"localized":
					var r=((x-.63)**2+(y-.43)**2)/.008
					du=.06*exp(-r)*envelope
					dv=.035*exp(-r)*envelope
				"smooth":
					du=.045*sin(2*PI*x)*sin(2*PI*y)
					dv=.025*sin(2*PI*y)*envelope
				"high_freq":
					du=.018*sin(10*PI*x)*sin(8*PI*y)
					dv=.018*sin(8*PI*x)*sin(10*PI*y)
				"diagonal":
					du=.045*sin(PI*(x+y))*envelope
			v.append(Vector3(x,y,0))
			uv.append(Vector2(x+du,y+dv))
			normals.append(Vector3(0,0,1))
	for j in n:
		for i in n:
			var p=j*(n+1)+i
			var a=p
			var b=p+1
			var c=p+n+1
			var d=c+1
			indices.append_array(PackedInt32Array([a,b,d,a,d,c]))
	var arrays=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=v
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_INDEX]=indices
	var im=ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES,arrays)
	im.generate_lods(60.0,0.0,[])
	var a2=im.get_surface_arrays(0)
	var pos=[]
	var tex=[]
	for p in a2[Mesh.ARRAY_VERTEX]:pos.append([p.x,p.y,p.z])
	for q in a2[Mesh.ARRAY_TEX_UV]:tex.append([q.x,q.y])
	var lods=[]
	for li in im.get_surface_lod_count(0):
		lods.append({"size":im.get_surface_lod_size(0,li),"indices":Array(im.get_surface_lod_indices(0,li))})
	return {"family":family,"positions":pos,"uvs":tex,"base_indices":Array(a2[Mesh.ARRAY_INDEX]),"lods":lods}
func _initialize():
	var results=[]
	for family in ["affine","localized","smooth","high_freq","diagonal"]:
		var r=make_case(family)
		results.append(r)
		print("NATIVE_LOD ",family," verts=",r.positions.size()," base_triangles=",r.base_indices.size()/3," lod_triangles=",r.lods.map(func(a):return a.indices.size()/3))
	var f=FileAccess.open("res://native_lod_dump.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(results))
	f.close()
	quit()
