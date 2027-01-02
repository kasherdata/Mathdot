@tool
extends RefCounted
## Offline planar-triangle detail. All math in world metres relative to a source origin.
const EPS := 0.0000001
static func bad(message: String) -> Dictionary:
	return {"ok": false, "error": message}
static func signed_area(a: Vector2, b: Vector2, c: Vector2) -> float:
	return (b-a).cross(c-a)
static func bary(p: Vector2, t: PackedVector2Array) -> Vector3:
	var d := signed_area(t[0], t[1], t[2])
	return Vector3(signed_area(p,t[1],t[2]),signed_area(t[0],p,t[2]),signed_area(t[0],t[1],p))/d
static func hash01(x: int, y: int, k: int, s: int) -> float:
	# Seeded bounded deterministic integer mixing; independent of iteration order.
	var n := (x * 73856093 ^ y * 19349663 ^ k * 83492791 ^ s * 2654435761) & 0x7fffffff
	n = ((n ^ (n >> 16)) * 1103515245 + 12345) & 0x7fffffff
	n = ((n ^ (n >> 13)) * 1664525 + 1013904223) & 0x7fffffff
	return float(n) / 2147483647.0
static func clip(poly: PackedVector3Array, t: PackedVector2Array) -> PackedVector3Array:
	# x,y in chart; z is height, linearly interpolated at clip boundaries.
	for j in 3:
		if poly.is_empty(): break
		var a := t[j]
		var b := t[(j+1)%3]
		var output := PackedVector3Array()
		var p := poly[-1]
		var pd := signed_area(a,b,Vector2(p.x,p.y))
		for q in poly:
			var qd := signed_area(a,b,Vector2(q.x,q.y))
			if (pd >= -EPS) != (qd >= -EPS):
				output.append(p.lerp(q,clampf(pd/(pd-qd),0,1)))
			if qd >= -EPS: output.append(q)
			p=q; pd=qd
		poly=output
	return poly
static func plane_vertex(p: Vector3, o: Vector3, u: Vector3, v: Vector3, n: Vector3) -> Vector3:
	return o+u*p.x+v*p.y+n*p.z
static func pixel_rect(t: PackedVector2Array, origin: Vector2, span: Vector2, res: int) -> Rect2i:
	var lo := Vector2(INF,INF)
	var hi := Vector2(-INF,-INF)
	for p in t:
		var q := (p-origin)/span*res
		lo=lo.min(q); hi=hi.max(q)
	var p0 := Vector2i(lo.floor()).clamp(Vector2i.ZERO,Vector2i(res-1,res-1))
	var p1 := Vector2i(hi.ceil()).clamp(Vector2i.ZERO,Vector2i(res-1,res-1))
	return Rect2i(p0,p1-p0+Vector2i.ONE)
static func mesh_from(vertices: PackedVector3Array, normals: PackedVector3Array, uvs: PackedVector2Array, material: Material) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=vertices; arrays[Mesh.ARRAY_NORMAL]=normals; arrays[Mesh.ARRAY_TEX_UV]=uvs
	var raw := ArrayMesh.new()
	raw.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	# Generate tangents for both original material normal maps and baked atlas.
	var st := SurfaceTool.new()
	st.create_from(raw,0)
	st.generate_tangents()
	var out := st.commit()
	out.surface_set_material(0,material)
	return out
static func shape(cx: float, cy: float, w: float, h: float, i: int, j: int, s: Dictionary, serial: int) -> Array:
	var outer := PackedVector3Array()
	var inner := PackedVector3Array()
	var r := float(s.depth)
	var seed: int = s.seed
	var typ: int = s.style
	var chamfer := 0.19 if typ in [0,1,4] else 0.055
	var corners := [Vector2(-0.5+chamfer,-0.5),Vector2(0.5-chamfer,-0.5),Vector2(0.5,-0.5+chamfer),Vector2(0.5,0.5-chamfer),Vector2(0.5-chamfer,0.5),Vector2(-0.5+chamfer,0.5),Vector2(-0.5,0.5-chamfer),Vector2(-0.5,-0.5+chamfer)]
	var jitter := 0.07 if typ in [0,1,4] else 0.017
	var worn := clampf(float(s.wear),0,1) * exp(-pow(cy/0.9,2.0))
	var peak := r * lerpf(0.6,1.22,hash01(i,j,11+serial,seed)) * (1.0-0.56*worn)
	var repair:bool=s.get("finish_repair",false)==true
	if repair and hash01(i,j,201+serial,seed)<.15: peak*=lerpf(.22,.38,hash01(i,j,202+serial,seed))
	var tilt := (hash01(i,j,12+serial,seed)-0.5)*peak*0.35
	for k in 8:
		var q: Vector2 = corners[k]
		q += Vector2(hash01(i,j,2*k+29+serial,seed)-0.5,hash01(i,j,2*k+30+serial,seed)-0.5)*jitter
		if repair and hash01(i,j,203+serial,seed)<.18:
			var chip_corner:=int(hash01(i,j,204+serial,seed)*4.0)%4
			if k==(2*chip_corner+1)%8 or k==(2*chip_corner+2)%8: q*=.68
		var z := peak*(0.8+0.15*hash01(i,j,70+k+serial,seed)) + tilt*q.x
		if typ == 2: z *= 0.65+0.7*(q.y+0.5) # overlapping roof tile look, no actual overlap
		var inset := 0.79 if typ in [0,4] else 0.9
		outer.append(Vector3(cx+q.x*w,cy+q.y*h,0.001))
		inner.append(Vector3(cx+q.x*w*inset,cy+q.y*h*inset,z))
	var center := Vector3(cx,cy,peak*(1.05 if typ in [0,4] else 0.94))
	var triangles: Array = []
	for k in 8:
		var e := (k+1)%8
		triangles.append(PackedVector3Array([outer[k],outer[e],inner[e]]))
		triangles.append(PackedVector3Array([outer[k],inner[e],inner[k]]))
		triangles.append(PackedVector3Array([inner[k],inner[e],center]))
	return triangles
# Geometry can preserve a richer source material unchanged. The abbreviated
# flat atlas cannot replace its extra material lobes/maps. Refuse that LOD.
static func fallback_supported(mat: StandardMaterial3D) -> bool:
	var unsupported := ["normal_enabled","ao_enabled","emission_enabled","detail_enabled","heightmap_enabled","subsurf_scatter_enabled","backlight_enabled","clearcoat_enabled","rim_enabled","anisotropy_enabled","refraction_enabled","uv1_triplanar","uv2_triplanar","vertex_color_use_as_albedo"]
	var textures := ["metallic_texture","roughness_texture"]
	for property in mat.get_property_list():
		if (property.name in unsupported or property.name in textures) and mat.get(property.name):
			return false
	return true

static func generate(source: MeshInstance3D, s: Dictionary) -> Dictionary:
	if source == null or source.mesh == null or not source.is_inside_tree(): return bad("Source must be a static mesh in the scene tree.")
	if source.get_skin()!=null or not source.skeleton.is_empty() and source.get_node_or_null(source.skeleton) is Skeleton3D: return bad("Skinned sources unsupported.")
	var mesh := source.mesh
	var si: int=s.surface
	if si<0 or si>=mesh.get_surface_count(): return bad("Select triangle surface index.")
	if mesh is ArrayMesh and mesh.surface_get_primitive_type(si)!=Mesh.PRIMITIVE_TRIANGLES: return bad("Select triangle surface index.")
	if not (mesh is ArrayMesh or mesh is PrimitiveMesh): return bad("Use an ArrayMesh or PrimitiveMesh.")
	if mesh is ArrayMesh and mesh.get_blend_shape_count()>0: return bad("Blend-shaped sources unsupported.")
	var transform := source.global_transform
	if absf(transform.basis.determinant())<EPS: return bad("Singular transform.")
	var arr := mesh.surface_get_arrays(si)
	var vs: PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array=arr[Mesh.ARRAY_TEX_UV] if arr[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
	if uv.size()!=vs.size(): return bad("Surface requires authored UVs.")
	var ind: PackedInt32Array=arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
	if ind.is_empty():
		for i in vs.size(): ind.append(i)
	if ind.size()%3!=0 or ind.size()<3 or ind.size()>300000: return bad("Unsupported index count; select smaller planar patch.")
	var wp := PackedVector3Array()
	for p in vs: wp.append(transform*p)
	var o := wp[ind[0]]
	var normal := Vector3.ZERO
	for i in range(0,ind.size(),3):
		normal=(wp[ind[i+2]]-wp[ind[i]]).cross(wp[ind[i+1]]-wp[ind[i]])
		if normal.length_squared()>EPS: break
	if normal.length_squared()<EPS: return bad("Degenerate patch.")
	normal=normal.normalized()
	# Preserve authored facing after mirrored transform by consulting imported normals.
	var input_normals = arr[Mesh.ARRAY_NORMAL]
	if input_normals != null and input_normals.size()==wp.size():
		var expected: Vector3 = transform.basis.inverse().transposed()*input_normals[ind[0]]
		if expected.dot(normal)<0: normal=-normal
	var axis := Vector3.RIGHT if absf(normal.x)<0.9 else Vector3.FORWARD
	var u := (axis-normal*normal.dot(axis)).normalized().rotated(normal,float(s.grain))
	var v := normal.cross(u).normalized()
	var projected := PackedVector2Array()
	for p in wp:
		projected.append(Vector2((p-o).dot(u),(p-o).dot(v)))
	var faces: Array=[]
	var lo := Vector2(INF,INF)
	var hi := Vector2(-INF,-INF)
	for i in range(0,ind.size(),3):
		var ids := [ind[i],ind[i+1],ind[i+2]]
		for k in ids:
			if absf((wp[k]-o).dot(normal))>0.002: return bad("Nonplanar selected surface: split the source into planar patches (curved arch strips, stairs).")
		var t := PackedVector2Array([projected[ids[0]],projected[ids[1]],projected[ids[2]]])
		var st := PackedVector2Array([uv[ids[0]],uv[ids[1]],uv[ids[2]]])
		if absf(signed_area(t[0],t[1],t[2]))<EPS: continue
		if signed_area(t[0],t[1],t[2])<0:
			var tmp:=t[1]; t[1]=t[2]; t[2]=tmp
			tmp=st[1]; st[1]=st[2]; st[2]=tmp
		var f0 := t[0].min(t[1]).min(t[2]); var f1 := t[0].max(t[1]).max(t[2])
		faces.append({"t":t,"uv":st,"bounds":Rect2(f0,f1-f0)})
		lo=lo.min(f0); hi=hi.max(f1)
	if faces.is_empty(): return bad("No face.")
	var span := hi-lo
	if minf(span.x,span.y)<0.01: return bad("Tiny chart.")
	var material := source.get_active_material(si)
	if not material is StandardMaterial3D: return bad("Use an opaque StandardMaterial3D; custom or nonstandard materials need explicit adapter.")
	var mat := material as StandardMaterial3D
	if mat.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED: return bad("Transparent source unsupported.")
	var width := float(s.width); var height := float(s.height); var gap := float(s.gap)
	if width<0.05 or height<0.05 or gap>=minf(width,height)*0.35 or gap<0.001 or float(s.depth)<=0 or float(s.depth)>0.15: return bad("Invalid piece dimensions or gap.")
	var i0:=floori(lo.x/width)-2; var i1:=ceili(hi.x/width)+2
	var j0:=floori(lo.y/height)-1; var j1:=ceili(hi.y/height)+1
	if (i1-i0)*(j1-j0)*faces.size()>3000000: return bad("Offline work bound exceeded: split patch or use larger pieces.")
	var vertices:=PackedVector3Array(); var normals:=PackedVector3Array(); var tex:=PackedVector2Array()
	var chart_tris: Array=[]
	var inv:=transform.affine_inverse()
	var local_normal_xform:=transform.basis.transposed()
	var pieces:=0
	var omitted:=0
	var clipped:=0
	var budget:int=s.triangle_limit
	var res:int=s.res
	if res<64 or res>1024: return bad("Normal resolution outside authored bounds.")
	# Conservative estimate: 3 vertices * (position, normal, uv, tangent) × GPU+CPU copies, and three atlas images.
	var image_bytes:=res*res*4*3*2
	var reserve:=image_bytes+faces.size()*3*96
	if reserve>int(s.memory_limit): return bad("Atlas/flat mesh exceed memory limit.")
	for j in range(j0,j1):
		for i in range(i0,i1):
			var stagger:=0.5*float(j&1) if int(s.style)!=5 else 0.0
			var cx:float=(i+0.5+stagger)*width
			var cy:float=(j+0.5)*height
			if cx+width<lo.x or cx-width>hi.x or cy+height<lo.y or cy-height>hi.y: continue
			if hash01(i,j,1,s.seed)<float(s.missing):
				omitted+=1
				continue
			var w:=width-gap; var h:=height-gap
			# Split some stones into two independently beveled faces to create genuine cracks.
			var cracked:=int(s.style) in [0,1,4,5] and hash01(i,j,2,s.seed)<0.09
			var list: Array=[]
			if cracked:
				var frac:=lerpf(0.35,0.65,hash01(i,j,3,s.seed))
				list.append_array(shape(cx-w*(1-frac)*0.5,cy,w*frac-gap*0.4,h,i,j,s,0))
				list.append_array(shape(cx+w*frac*0.5,cy,w*(1-frac)-gap*0.4,h,i,j,s,101))
			else:
				list=shape(cx,cy,w,h,i,j,s,0)
			var before:=vertices.size()
			var rect:=Rect2(Vector2(cx-width*0.6,cy-height*0.6),Vector2(width*1.2,height*1.2))
			for f in faces:
				if not rect.intersects(f.bounds,true): continue
				for raw in list:
					var polygon:=clip(raw,f.t)
					if polygon.size()<3: continue
					if polygon.size()!=3: clipped+=1
					for kk in range(1,polygon.size()-1):
						var a:Vector3=polygon[0]; var b:Vector3=polygon[kk]; var c:Vector3=polygon[kk+1]
						var cr:Vector3=(b-a).cross(c-a)
						if cr.z<EPS: continue
						if vertices.size()/3>=budget or reserve+(vertices.size()+3)*96>int(s.memory_limit): return bad("Triangle/memory budget exceeded; increase piece size or split patch. Existing bake untouched.")
						var ln:= (local_normal_xform*(u*cr.x+v*cr.y+normal*cr.z)).normalized()
						# Godot expects clockwise front faces. A mirror transform reverses local winding.
						var pts:=[a,c,b] if transform.basis.determinant()>0 else [a,b,c]
						for p:Vector3 in pts:
							vertices.append(inv*plane_vertex(p,o,u,v,normal))
							normals.append(ln)
							var weights:=bary(Vector2(p.x,p.y),f.t)
							tex.append(f.uv[0]*weights.x+f.uv[1]*weights.y+f.uv[2]*weights.z)
						chart_tris.append({"p":PackedVector3Array([a,b,c]),"n":cr.normalized()})
			if vertices.size()>before: pieces+=1
	if vertices.is_empty(): return bad("No covered pieces.")
	var detail:=mesh_from(vertices,normals,tex,material)
	var flatv:=PackedVector3Array(); var flatn:=PackedVector3Array(); var flat_uv:=PackedVector2Array()
	var flat_normal:Vector3=(local_normal_xform*normal).normalized()
	var normal_img:=Image.create_empty(res,res,false,Image.FORMAT_RGBA8); normal_img.fill(Color(0.5,0.5,1,1))
	var albedo_img:=Image.create_empty(res,res,false,Image.FORMAT_RGBA8); albedo_img.fill(mat.albedo_color)
	var texture:Image=mat.albedo_texture.get_image() if mat.albedo_texture else null
	if texture and texture.is_compressed():
		if texture.decompress()!=OK: return bad("Cannot decode source texture for atlas.")
	var covered:=PackedByteArray(); covered.resize(res*res)
	for f in faces:
		var t:PackedVector2Array=f.t
		var order:=[0,2,1] if transform.basis.determinant()>0 else [0,1,2]
		for k:int in order:
			flatv.append(inv*plane_vertex(Vector3(t[k].x,t[k].y,0.002),o,u,v,normal))
			flatn.append(flat_normal)
			flat_uv.append((t[k]-lo)/span)
		var box:=pixel_rect(t,lo,span,res)
		for py in range(box.position.y,box.end.y):
			for px in range(box.position.x,box.end.x):
				var p:=lo+Vector2(px+0.5,py+0.5)/res*span
				var lam:=bary(p,t)
				if minf(lam.x,minf(lam.y,lam.z))<-EPS:continue
				covered[py*res+px]=1
				if texture:
					var q:Vector2=f.uv[0]*lam.x+f.uv[1]*lam.y+f.uv[2]*lam.z
					q=q*Vector2(mat.uv1_scale.x,mat.uv1_scale.y)+Vector2(mat.uv1_offset.x,mat.uv1_offset.y)
					q=Vector2(fposmod(q.x,1),fposmod(q.y,1))
					albedo_img.set_pixel(px,py,texture.get_pixel(mini(int(q.x*texture.get_width()),texture.get_width()-1),mini(int(q.y*texture.get_height()),texture.get_height()-1))*mat.albedo_color)
	# Bake actual highest face normal, not an unrelated height/noise texture.
	var heights:=PackedFloat32Array(); heights.resize(res*res); heights.fill(-INF)
	for f in chart_tris:
		var t3:PackedVector3Array=f.p
		var t:=PackedVector2Array([Vector2(t3[0].x,t3[0].y),Vector2(t3[1].x,t3[1].y),Vector2(t3[2].x,t3[2].y)])
		var box:=pixel_rect(t,lo,span,res)
		for py in range(box.position.y,box.end.y):
			for px in range(box.position.x,box.end.x):
				var p:=lo+Vector2(px+0.5,py+0.5)/res*span
				var lam:=bary(p,t); var idx:=py*res+px
				if minf(lam.x,minf(lam.y,lam.z))<-EPS or not covered[idx]: continue
				var z:=t3[0].z*lam.x+t3[1].z*lam.y+t3[2].z*lam.z
				if z<=heights[idx]:continue
				heights[idx]=z
				var nn:Vector3=f.n
				normal_img.set_pixel(px,py,Color(nn.x*0.5+0.5,nn.y*0.5+0.5,nn.z*0.5+0.5,1))
	normal_img.generate_mipmaps(true); albedo_img.generate_mipmaps()
	var flat_material:=StandardMaterial3D.new()
	flat_material.albedo_texture=ImageTexture.create_from_image(albedo_img)
	flat_material.normal_enabled=true; flat_material.normal_texture=ImageTexture.create_from_image(normal_img)
	flat_material.roughness=mat.roughness; flat_material.metallic=mat.metallic
	var flat:=mesh_from(flatv,flatn,flat_uv,flat_material)
	return {"ok":true,"detail":detail,"flat":flat,"fallback_supported":fallback_supported(mat),"normal_image":normal_img,"albedo_image":albedo_img,"stats":{"triangles":vertices.size()/3,"flat_triangles":flatv.size()/3,"pieces":pieces,"omitted":omitted,"clipped":clipped,"estimated_bytes":reserve+vertices.size()*96,"source_triangles":faces.size()},"chart": {"origin":o,"u":u,"v":v,"n":normal,"lo":lo,"span":span}}
static func install(parent: Node3D, result: Dictionary, fallback: bool, distance: float, owner_node: Node=null) -> void:
	var high:=MeshInstance3D.new()
	high.name="MasonryDetail"
	high.mesh=result.detail
	high.set_meta("mathdot_masonry_bake",true)
	parent.add_child(high)
	high.owner=owner_node
	if fallback and result.get("fallback_supported",false):
		var low:=MeshInstance3D.new()
		low.name="MasonryNormalFallback"
		low.mesh=result.flat
		low.set_meta("mathdot_masonry_bake",true)
		low.visibility_range_begin=distance
		low.visibility_range_begin_margin=4.0
		low.visibility_range_fade_mode=GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		high.visibility_range_end=distance
		high.visibility_range_end_margin=4.0
		high.visibility_range_fade_mode=GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		parent.add_child(low)
		low.owner=owner_node
