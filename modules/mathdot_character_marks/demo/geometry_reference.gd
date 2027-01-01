# Slow, portable reference used only for stock-Godot fixture validation.
# The shipped Mathdot runtime uses MathdotCharacterMarkGeometry.
extends RefCounted

func prepare(source: ArrayMesh) -> Dictionary:
	if source == null or source.get_surface_count() == 0:
		return {"ok": false, "error": "Expected nonempty triangle ArrayMesh."}
	var result := ArrayMesh.new()
	result.custom_aabb = source.custom_aabb
	result.lightmap_size_hint = source.lightmap_size_hint
	result.shadow_mesh = source.shadow_mesh
	var rest := PackedVector3Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var triangles := PackedInt32Array()
	var surfaces: Array = source.get("_surfaces")
	result.blend_shape_mode = source.blend_shape_mode
	for b in source.get_blend_shape_count():
		result.add_blend_shape(source.get_blend_shape_name(b))
	for s in source.get_surface_count():
		var fmt := source.surface_get_format(s)
		if source.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES or (fmt & Mesh.ARRAY_FORMAT_CUSTOM3) != 0 or (fmt & Mesh.ARRAY_FLAG_USE_2D_VERTICES) != 0:
			return {"ok": false, "error": "Unsupported surface/CUSTOM3 occupied."}
		var arrays := source.surface_get_arrays(s)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var index := PackedInt32Array() if arrays[Mesh.ARRAY_INDEX] == null else PackedInt32Array(arrays[Mesh.ARRAY_INDEX])
		var sb := PackedInt32Array() if arrays[Mesh.ARRAY_BONES] == null else PackedInt32Array(arrays[Mesh.ARRAY_BONES])
		var sw := PackedFloat32Array() if arrays[Mesh.ARRAY_WEIGHTS] == null else PackedFloat32Array(arrays[Mesh.ARRAY_WEIGHTS])
		var stride := 8 if (fmt & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) != 0 else 4
		var offset := rest.size()
		if verts.is_empty() or offset + verts.size() > 250000:
			return {"ok": false, "error": "Vertex budget."}
		if (not sb.is_empty() or not sw.is_empty()) and (sb.size() != verts.size() * stride or sw.size() != verts.size() * stride):
			return {"ok": false, "error": "Invalid skin arrays."}
		if index.is_empty():
			for j in verts.size():
				index.append(j)
		if index.size() % 3 != 0 or triangles.size() + index.size() > 1500000:
			return {"ok": false, "error": "Invalid triangle count."}
		var custom := PackedFloat32Array()
		for j in verts.size():
			var v := verts[j]
			if not v.is_finite():
				return {"ok": false, "error": "Invalid position."}
			custom.append_array(PackedFloat32Array([v.x,v.y,v.z,offset+j]))
			for k in 8:
				var b := sb[j*stride+k] if not sb.is_empty() and k < stride else 0
				var w := sw[j*stride+k] if not sw.is_empty() and k < stride else 0.0
				if b < 0 or not is_finite(w) or w < 0:
					return {"ok": false, "error": "Invalid weight."}
				bones.append(b)
				weights.append(w)
		for j in index:
			if j < 0 or j >= verts.size():
				return {"ok": false, "error": "Invalid index."}
			triangles.append(offset+j)
		rest.append_array(verts)
		arrays[Mesh.ARRAY_CUSTOM3] = custom
		fmt &= ~(Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)
		fmt |= Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT
		# Stock Godot has no public surface_get_lods() binding; reference-only
		# decoding of the engine's serializable _surfaces LOD pairs.
		var lods := {}
		var raw: Array = surfaces[s].get("lods", [])
		for l in range(0,raw.size(),2):
			var bytes: PackedByteArray = raw[l+1]
			var step := 2 if verts.size() <= 65536 else 4
			var idx := PackedInt32Array()
			for off in range(0,bytes.size(),step):
				idx.append(bytes.decode_u16(off) if step == 2 else bytes.decode_u32(off))
			lods[raw[l]] = idx
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,source.surface_get_blend_shape_arrays(s),lods,fmt)
		if result.get_surface_count() != s+1:
			return {"ok": false,"error": "Could not create surface."}
		result.surface_set_material(s, source.surface_get_material(s))
		result.surface_set_name(s, source.surface_get_name(s))
	return {"ok":true,"mesh":result,"rest":rest,"bones":bones,"weights":weights,"triangles":triangles}

func pose_vertices(rest: PackedVector3Array, bones: PackedInt32Array, weights: PackedFloat32Array, pose: Array, world: Transform3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	if rest.is_empty() or rest.size() > 250000 or bones.size() != rest.size()*8 or weights.size() != rest.size()*8 or not world.is_finite():
		return out
	for i in rest.size():
		var p := rest[i]
		for k in 8:
			var w := weights[i*8+k]
			if not is_finite(w) or w < 0:
				return PackedVector3Array()
			if w > 0:
				var b := bones[i*8+k]
				if b < 0 or b >= pose.size():
					return PackedVector3Array()
				p += (pose[b] * rest[i] - rest[i])*w
		p = world*p
		if not p.is_finite():
			return PackedVector3Array()
		out.append(p)
	return out

func _segment_bary(p: Vector3, a: Vector3, b: Vector3, wa: Vector3, wb: Vector3) -> Vector3:
	var e := b-a
	var len2 := e.length_squared()
	return wa.lerp(wb,clampf((p-a).dot(e)/len2,0,1) if len2 > 1e-10 else 0.0)

func _bary(p:Vector3,a:Vector3,b:Vector3,c:Vector3)->Vector3:
	var e:=b-a
	var f:=c-a
	var v:=p-a
	var ee:=e.dot(e)
	var ff:=f.dot(f)
	var ef:=e.dot(f)
	var den:=ee*ff-ef*ef
	if den>0:
		var u:=(ff*v.dot(e)-ef*v.dot(f))/den
		var w:=(ee*v.dot(f)-ef*v.dot(e))/den
		if u>=0 and w>=0 and u+w<=1:
			return Vector3(1-u-w,u,w)
	var candidates := [_segment_bary(p,a,b,Vector3(1,0,0),Vector3(0,1,0)),_segment_bary(p,b,c,Vector3(0,1,0),Vector3(0,0,1)),_segment_bary(p,c,a,Vector3(0,0,1),Vector3(1,0,0))]
	var best:=INF
	var result:=Vector3.ZERO
	for q: Vector3 in candidates:
		var dist:=p.distance_squared_to(a*q.x+b*q.y+c*q.z)
		if dist<best:
			best=dist
			result=q
	return result

func splash(rest:PackedVector3Array,posed:PackedVector3Array,triangles:PackedInt32Array,point:Vector3,direction:Vector3,radius:float)->Dictionary:
	if rest.is_empty() or rest.size()!=posed.size() or not point.is_finite() or not direction.is_finite() or direction.length_squared()<1e-10 or not is_finite(radius) or radius<=0 or radius>10 or triangles.size()%3 != 0:
		return {"ok":false,"error":"Invalid splash input."}
	direction=direction.normalized()
	var best:=radius*radius
	var hit_weights:=Vector3.ZERO
	var chosen:=-1
	for t in range(0,triangles.size(),3):
		var i:=triangles[t]
		var j:=triangles[t+1]
		var k:=triangles[t+2]
		if mini(i,mini(j,k))<0 or maxi(i,maxi(j,k))>=rest.size():
			return {"ok":false,"error":"Invalid triangle."}
		var a:=posed[i]
		var b:=posed[j]
		var c:=posed[k]
		var n:=(c-a).cross(b-a)
		if n.length_squared()<1e-20 or n.dot(direction)>=0 or (rest[k]-rest[i]).cross(rest[j]-rest[i]).length_squared()<1e-20:
			continue
		var w:=_bary(point,a,b,c)
		var dist:=point.distance_squared_to(a*w.x+b*w.y+c*w.z)
		if dist<best:
			best=dist
			chosen=t
			hit_weights=w
	if chosen<0:
		return {"ok":false,"error":"No front-facing posed triangle inside splash radius."}
	var i:=triangles[chosen]
	var j:=triangles[chosen+1]
	var k:=triangles[chosen+2]
	var e:=rest[j]-rest[i]
	var f:=rest[k]-rest[i]
	var u:=posed[j]-posed[i]
	var v:=posed[k]-posed[i]
	var rn:=f.cross(e).normalized()
	var pn:=v.cross(u).normalized()
	var rb:=Basis(e,f,rn)
	if absf(rb.determinant())<1e-12:
		return {"ok":false,"error":"Ill-conditioned rest triangle."}
	var mapping:=Basis(u,v,pn*sqrt(v.cross(u).length()/f.cross(e).length()))*rb.inverse()
	var tangent:=direction-pn*direction.dot(pn)
	if tangent.length_squared()<1e-6:
		tangent=u
	tangent=tangent.normalized()
	var side:=pn.cross(tangent).normalized()
	var minor:=radius*clampf(-direction.dot(pn),0.45,1.0)
	return {"ok":true,"center":rest[i]*hit_weights.x+rest[j]*hit_weights.y+rest[k]*hit_weights.z,
		"down":atan2((Vector3.DOWN+pn*pn.y).dot(side),(Vector3.DOWN+pn*pn.y).dot(tangent)) if (Vector3.DOWN+pn*pn.y).length()>0.5 else 9.0,"row_x":mapping.transposed()*tangent/radius,"row_y":mapping.transposed()*side/minor,"row_z":mapping.transposed()*pn/(radius*0.7),
		"triangle":Vector3i(i,j,k),"barycentric":hit_weights}

func soak(posed:PackedVector3Array,height:float,previous:PackedByteArray,retained:float)->PackedByteArray:
	var out:=PackedByteArray()
	if posed.is_empty() or (not previous.is_empty() and previous.size()!=posed.size()) or not is_finite(height) or not is_finite(retained) or retained<0 or retained>1:
		return out
	for i in posed.size():
		if not posed[i].is_finite():
			return PackedByteArray()
		var old:=0 if previous.is_empty() else roundi(previous[i]*retained)
		out.append(maxi(old,roundi(clampf((height-posed[i].y)*50.0,0.0,1.0)*255.0)))
	return out
