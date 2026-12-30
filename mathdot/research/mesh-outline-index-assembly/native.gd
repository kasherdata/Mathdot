extends SceneTree
func _initialize():
	call_deferred("run")
func tri(v: PackedVector3Array, idx: PackedInt32Array = PackedInt32Array(), typ: int = Mesh.PRIMITIVE_TRIANGLES) -> Array:
	var ar=[]
	ar.resize(Mesh.ARRAY_MAX)
	ar[Mesh.ARRAY_VERTEX]=v
	var n=PackedVector3Array()
	var uv=PackedVector2Array()
	var colors=PackedColorArray()
	for i in range(v.size()):
		n.append(Vector3(0,0,1))
		uv.append(Vector2(v[i].x*.03,v[i].y*.5))
		colors.append(Color(float(i%3)/2.0,.2,.4,1.0))
	ar[Mesh.ARRAY_NORMAL]=n
	ar[Mesh.ARRAY_TEX_UV]=uv
	ar[Mesh.ARRAY_COLOR]=colors
	if not idx.is_empty(): ar[Mesh.ARRAY_INDEX]=idx
	return [typ, ar]
func surf(kind:String, off:float)->Array:
	var p=PackedVector3Array()
	var id=PackedInt32Array()
	var typ=Mesh.PRIMITIVE_TRIANGLES
	match kind:
		"tri":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(0,1,0),Vector3(1,0,0)])
		"quad":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(0,1,0),Vector3(1,1,0),Vector3(1,0,0)])
			id=PackedInt32Array([0,1,2,0,2,3])
		"quad6":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(0,1,0),Vector3(1,1,0),Vector3(1,0,0),Vector3(2,0,0),Vector3(2,1,0)])
			id=PackedInt32Array([0,1,2,0,2,3])
		"idxtri":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(1,0,0),Vector3(0,1,0)])
			id=PackedInt32Array([0,2,1])
		"line":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(0,1,0)])
			typ=Mesh.PRIMITIVE_LINES
		"point":
			p=PackedVector3Array([Vector3(0,0,0)])
			typ=Mesh.PRIMITIVE_POINTS
		"strip":
			p=PackedVector3Array([Vector3(0,0,0),Vector3(0,1,0),Vector3(1,0,0),Vector3(1,1,0)])
			typ=Mesh.PRIMITIVE_TRIANGLE_STRIP
	for i in range(p.size()): p[i].x+=off
	return tri(p,id,typ)
func vk(v:Vector3)->String:
	return "%0.5f,%0.5f,%0.5f"%[v.x,v.y,v.z]
func key(a:Vector3,b:Vector3,c:Vector3)->String:
	var r=[vk(a)+"|"+vk(b)+"|"+vk(c),vk(b)+"|"+vk(c)+"|"+vk(a),vk(c)+"|"+vk(a)+"|"+vk(b)]
	r.sort()
	return r[0]
func actual(mesh:Mesh)->Array:
	var result=[]
	if mesh==null: return result
	for i in range(mesh.get_surface_count()):
		var a=mesh.surface_get_arrays(i)
		var p:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
		var ids:PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		if ids.is_empty():
			for j in range(p.size()): ids.append(j)
		for j in range(0,ids.size(),3):
			result.append(key(p[ids[j]],p[ids[j+1]],p[ids[j+2]]))
	result.sort()
	return result
func make(kinds:Array, margin:float)->void:
	var m=ArrayMesh.new()
	var proper=ArrayMesh.new()
	var normalized=ArrayMesh.new()
	var flat=PackedVector3Array()
	var proper_idx=PackedInt32Array()
	var expect=[]
	for i in range(kinds.size()):
		var s=surf(kinds[i],i*10.0)
		m.add_surface_from_arrays(s[0],s[1])
		if s[0]!=Mesh.PRIMITIVE_TRIANGLES: continue
		var p:PackedVector3Array=s[1][Mesh.ARRAY_VERTEX]
		var ids:PackedInt32Array=s[1][Mesh.ARRAY_INDEX] if s[1][Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		if ids.is_empty():
			for j in range(p.size()): ids.append(j)
		var normalized_ar=s[1].duplicate()
		normalized_ar[Mesh.ARRAY_INDEX]=ids
		normalized.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,normalized_ar)
		# Compact exact flatten preserving referenced corner positions, not dropping source topology.
		for j in range(0,ids.size(),3):
			var a=p[ids[j]]
			var b=p[ids[j+1]]
			var c=p[ids[j+2]]
			var d=Plane(a,b,c).normal*margin
			expect.append(key(a+d,c+d,b+d))
			flat.append_array(PackedVector3Array([a,b,c]))
	expect.sort()
	var actual_outline=m.create_outline(margin)
	var a=actual(actual_outline)
	var canonical_mesh=normalized.create_outline(margin)
	var canonical=actual(canonical_mesh)
	var attr_ok=true
	var attrs={}
	for i in range(normalized.get_surface_count()):
		var s=normalized.surface_get_arrays(i)
		for j in range(s[Mesh.ARRAY_VERTEX].size()):
			var pos:Vector3=s[Mesh.ARRAY_VERTEX][j]
			attrs[vk(pos)]=[s[Mesh.ARRAY_NORMAL][j],s[Mesh.ARRAY_TEX_UV][j],s[Mesh.ARRAY_COLOR][j]]
	var a2=canonical_mesh.surface_get_arrays(0)
	for j in range(a2[Mesh.ARRAY_VERTEX].size()):
		var pos:Vector3=a2[Mesh.ARRAY_VERTEX][j]
		pos.z=0.0
		var attr=attrs[vk(pos)]
		if attr[0].distance_to(a2[Mesh.ARRAY_NORMAL][j])>0.0002 or attr[1].distance_to(a2[Mesh.ARRAY_TEX_UV][j])>0.00001 or not attr[2].is_equal_approx(a2[Mesh.ARRAY_COLOR][j]): attr_ok=false
	var correct=[]
	if not flat.is_empty():
		proper.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,tri(flat)[1])
		correct=actual(proper.create_outline(margin))
	var missing=0
	var extra=0
	var remaining=a.duplicate()
	for e in expect:
		var found=remaining.find(e)
		if found<0: missing+=1
		else: remaining.remove_at(found)
	extra=remaining.size()
	print("CASE ",JSON.stringify({"surfaces":kinds,"margin":margin,"native_null":actual_outline==null,"expected":expect.size(),"actual":a.size(),"missing":missing,"extra":extra,"reference_flat_ok":correct==expect,"canonical_ok":canonical==expect,"canonical_attrs_ok":attr_ok,"expected_keys":expect,"actual_keys":a}))
func run():
	for kinds in [["tri"],["quad"],["quad6"],["tri","tri"],["quad","quad"],["idxtri","idxtri"],["line","tri"],["point","quad"],["strip","tri"],["line","point","quad"],["tri","line","quad"],["quad","point","tri"],["tri","quad"],["quad","tri"],["tri","quad6"],["quad6","tri"],["tri","idxtri"],["idxtri","tri"],["line","quad","tri"],["quad","quad6"],["tri","strip","tri"]]:
		for margin in [0.0,0.125]: make(kinds,margin)
	quit()
