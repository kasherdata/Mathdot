@tool
extends RefCounted
## Offline card build from explicit source-space polylines; output ordinary meshes.
func build(curves: Array, half_width: float, skip: int = 1) -> ArrayMesh:
	if half_width <= 0 or not is_finite(half_width) or skip < 1 or curves.size() > 100000:
		return null
	var mesh := ArrayMesh.new()
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var texcoords := PackedVector2Array()
	var indices := PackedInt32Array()
	for k in range(0,curves.size(),skip):
		var curve: PackedVector3Array = curves[k]
		if curve.size() < 2 or curve.size() > 10000:
			return null
		var length := 0.0
		for i in range(1,curve.size()):
			if not curve[i].is_finite() or curve[i].distance_to(curve[i-1]) < 0.0000001:
				return null
			length += curve[i].distance_to(curve[i-1])
		if not curve[0].is_finite():
			return null
		var prev_side := Vector3.ZERO
		var accumulated := 0.0
		var base := vertices.size()
		for i in curve.size():
			var tangent := (curve[mini(i+1,curve.size()-1)]-curve[maxi(0,i-1)]).normalized()
			if tangent.length_squared() < 0.5:
				return null
			if i == 0:
				var axis := Vector3.UP if absf(tangent.dot(Vector3.UP))<0.9 else Vector3.RIGHT
				prev_side = tangent.cross(axis).normalized()
			else:
				accumulated += curve[i].distance_to(curve[i-1])
				prev_side -= tangent*tangent.dot(prev_side)
				if prev_side.length_squared()<0.00001:
					var axis := Vector3.UP if absf(tangent.dot(Vector3.UP))<0.9 else Vector3.RIGHT
					prev_side=tangent.cross(axis)
				prev_side=prev_side.normalized()
			var v := accumulated/length
			var width := half_width*lerpf(1.0,0.2,v)
			var normal := tangent.cross(prev_side).normalized()
			vertices.append(curve[i]-prev_side*width)
			vertices.append(curve[i]+prev_side*width)
			normals.append(normal)
			normals.append(normal)
			# Godot hair anisotropy convention: length along texture V.
			texcoords.append(Vector2(0,v))
			texcoords.append(Vector2(1,v))
			if i > 0:
				var a := base + (i-1)*2
				indices.append_array(PackedInt32Array([a,a+2,a+1,a+1,a+2,a+3]))
	if indices.is_empty():
		return null
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=vertices
	a[Mesh.ARRAY_NORMAL]=normals
	a[Mesh.ARRAY_TEX_UV]=texcoords
	a[Mesh.ARRAY_INDEX]=indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return mesh

func strand_texture() -> ImageTexture:
	var image := Image.create_empty(64,128,false,Image.FORMAT_RGBA8)
	for y in 128:
		for x in 64:
			var f := float(x%9)/9.0
			var a := clampf(1.0-absf(f-0.5)*3.0,0.0,1.0)
			a *= clampf((128.0-y)/10.0,0.0,1.0)
			image.set_pixel(x,y,Color(0.19,0.075,0.035,a))
	return ImageTexture.create_from_image(image)

func material() -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	result.alpha_scissor_threshold=0.3
	result.cull_mode=BaseMaterial3D.CULL_DISABLED
	result.albedo_texture=strand_texture()
	result.roughness=0.6
	return result

func attach(s: Skeleton3D, bone: String, mesh: Mesh, material_override: Material, local_offset: Transform3D) -> BoneAttachment3D:
	if s==null or s.find_bone(bone)<0 or mesh==null:
		return null
	var attachment := BoneAttachment3D.new()
	s.add_child(attachment)
	attachment.bone_name=bone
	var instance := MeshInstance3D.new()
	attachment.add_child(instance)
	instance.mesh=mesh
	instance.material_override=material_override
	instance.transform=local_offset
	return attachment

