# SPDX-License-Identifier: MIT
@tool
extends RefCounted
const Reference = preload("geometry_reference.gd")
const Wind = preload("leaf.gdshader")
const SIDES := 8
const MAX_TRIANGLES := 250000

# Original LOD0 geometry, in a translated common world frame. No source edits.
func snapshot(root: Node3D, origin: Vector3) -> Dictionary:
	var stack: Array[Node] = [root]
	var tris := PackedVector3Array()
	var nodes := 0
	while not stack.is_empty():
		var n: Node=stack.pop_back()
		if n is MeshInstance3D and not n.has_meta("mathdot_overgrowth_bake"):
			var mi := n as MeshInstance3D
			if mi.mesh != null and mi.is_visible_in_tree():
				if mi.skin!=null or mi.get_blend_shape_count()>0: return {"ok":false,"error":"Only static mesh instances are supported: "+str(mi.get_path())}
				var xf:=mi.global_transform
				if absf(xf.basis.determinant())<0.00000001:
					return {"ok":false,"error":"Singular mesh transform: "+str(mi.get_path())}
				for surface in mi.mesh.get_surface_count():
					if not mi.mesh is PrimitiveMesh and mi.mesh.surface_get_primitive_type(surface)!=Mesh.PRIMITIVE_TRIANGLES: continue
					var arrays:=mi.mesh.surface_get_arrays(surface)
					if arrays.is_empty() or arrays[Mesh.ARRAY_VERTEX]==null: continue
					var v: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
					var idx:=PackedInt32Array() if arrays[Mesh.ARRAY_INDEX]==null else arrays[Mesh.ARRAY_INDEX] as PackedInt32Array
					var count:=v.size() if idx.is_empty() else idx.size()
					if count%3!=0: return {"ok":false,"error":"Invalid triangle indices"}
					if tris.size()+count>MAX_TRIANGLES*3: return {"ok":false,"error":"Selected geometry exceeds 250000 LOD0 triangles; select a smaller static subtree"}
					for i in range(0,count,3):
						var a:=xf*v[i if idx.is_empty() else idx[i]]-origin
						var b:=xf*v[i+1 if idx.is_empty() else idx[i+1]]-origin
						var c:=xf*v[i+2 if idx.is_empty() else idx[i+2]]-origin
						tris.append(a)
						if xf.basis.determinant()<0:
							tris.append(c)
							tris.append(b)
						else:
							tris.append(b)
							tris.append(c)
				nodes+=1
		if not n.has_meta("mathdot_overgrowth_bake"):
			for child in n.get_children(): stack.append(child)
	if tris.is_empty(): return {"ok":false,"error":"No visible static triangle meshes in selection"}
	return {"ok":true,"triangles":tris,"mesh_count":nodes}

func pick(tris: PackedVector3Array, ray_origin: Vector3, ray_direction: Vector3) -> Dictionary:
	var best:=INF
	var result: Dictionary={}
	for i in range(0,tris.size(),3):
		var p: Variant=Geometry3D.ray_intersects_triangle(ray_origin,ray_direction,tris[i],tris[i+1],tris[i+2])
		if p is Vector3:
			var d:=ray_origin.distance_squared_to(p)
			if d<best:
				best=d
				var normal:Vector3=(tris[i+2]-tris[i]).cross(tris[i+1]-tris[i]).normalized()
				if normal.dot(ray_direction)>0: normal=-normal
				result={"point":p,"normal":normal}
	return result

func generate(tris: PackedVector3Array, start: Vector3, normal: Vector3, settings: Dictionary, reference:=false) -> Dictionary:
	if ClassDB.class_exists("MathdotOvergrowth") and not reference:
		var engine: Object=ClassDB.instantiate("MathdotOvergrowth")
		return engine.generate(tris,start,normal,settings)
	if not reference: return {"ok":false,"error":"Native MathdotOvergrowth module is required (stock oracle is explicit test-only)"}
	return Reference.new().generate(tris,start,normal,settings)

func _frame(tangent: Vector3, previous: Vector3) -> Vector3:
	var side := (previous-tangent*previous.dot(tangent)).normalized()
	if side.length_squared()<0.5: side=tangent.cross(Vector3.UP if absf(tangent.y)<0.8 else Vector3.RIGHT).normalized()
	return side

func _connect(indices: PackedInt32Array, a: int, b: int) -> void:
	for j in SIDES:
		var k:=(j+1)%SIDES
		# Clockwise Godot faces, outward normals.
		indices.append_array(PackedInt32Array([a+j,b+j,a+k,a+k,b+j,b+k]))

func _cap(indices: PackedInt32Array, start: int, flip: bool) -> void:
	for j in range(1,SIDES-1):
		if flip: indices.append_array(PackedInt32Array([start,start+j+1,start+j]))
		else: indices.append_array(PackedInt32Array([start,start+j,start+j+1]))

func build(result: Dictionary, settings: Dictionary) -> Dictionary:
	if not result.get("ok",false): return result
	var vertices:=PackedVector3Array()
	var normals:=PackedVector3Array()
	var uv:=PackedVector2Array()
	var indices:=PackedInt32Array()
	var lod:=PackedInt32Array()
	var leaf_xfs:Array[Transform3D]=[]
	var light:Vector3=settings.get("light",Vector3(0.5,1,0.3))
	light=light.normalized()
	if light.length_squared()<0.5: light=Vector3.UP
	var rng:=RandomNumberGenerator.new()
	rng.seed=int(settings.get("seed",3))+77
	for st: Dictionary in result.stems:
		var pts:PackedVector3Array=st.points
		var support:PackedVector3Array=st.normals
		var radius:float=st.radius
		var base:=vertices.size()
		var side:=Vector3.ZERO
		var along:=0.0
		for i in pts.size():
			var tangent:Vector3=(pts[mini(i+1,pts.size()-1)]-pts[maxi(0,i-1)]).normalized()
			if tangent.length_squared()<0.5: tangent=Vector3.UP
			side=_frame(tangent,side)
			var binormal:=tangent.cross(side).normalized()
			var r:=radius*lerpf(1.0,0.45,float(i)/float(pts.size()-1))
			if i>0: along+=pts[i].distance_to(pts[i-1])
			for j in SIDES:
				var a:=TAU*float(j)/float(SIDES)
				var radial:=side*cos(a)+binormal*sin(a)
				vertices.append(pts[i]+radial*r)
				normals.append(radial)
				uv.append(Vector2(float(j)/SIDES,along))
			if i>0: _connect(indices,base+(i-1)*SIDES,base+i*SIDES)
			if i>0 and i%2==0 and not settings.get("roots",false):
				# Alternating petioles; orient leaf plane normal toward light.
				var left:=tangent.cross(support[i]).normalized()
				if left.length_squared()<0.5: left=side
				var outward:Vector3=(left*(1 if int(i/2.0)%2==0 else -1)+support[i]*0.55).normalized()
				var leaf_y:Vector3=(outward-light*outward.dot(light)).normalized()
				if leaf_y.length_squared()<0.5: leaf_y=_frame(light,outward)
				var leaf_x:=leaf_y.cross(light).normalized()
				var s:=lerpf(0.16,0.065,float(i)/float(pts.size()-1))*rng.randf_range(0.8,1.2)*lerpf(0.6,1.0,float(settings.get("age",0.8)))
				var pos:=pts[i]+support[i]*(r+0.012)+outward*0.04
				leaf_xfs.append(Transform3D(Basis(leaf_x*s,leaf_y*s,light*s),pos))
		_cap(indices,base,false)
		_cap(indices,base+(pts.size()-1)*SIDES,true)
		var prev:=0
		while prev<pts.size()-1:
			var target:=prev+1
			if prev+2<pts.size():
				var deviation:=pts[prev+1].distance_to(Geometry3D.get_closest_point_to_segment(pts[prev+1],pts[prev],pts[prev+2]))
				# Preserve bends near obstacles. New chord deviates from the certified
				# path by at most one quarter of its maximum tube radius.
				if deviation<=radius*0.25: target=prev+2
			_connect(lod,base+prev*SIDES,base+target*SIDES)
			prev=target
		_cap(lod,base,false)
		_cap(lod,base+(pts.size()-1)*SIDES,true)
	var actual:=int(indices.size()/3.0)+leaf_xfs.size()*4
	if actual>int(settings.get("budget",6000)) or actual!=int(result.triangles):
		return {"ok":false,"error":"Mesh triangle accounting mismatch"}
	var arrays: Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=vertices
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_INDEX]=indices
	var mesh:=ArrayMesh.new()
	var lods:Dictionary={}
	if lod.size()<indices.size(): lods[0.08]=lod
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],lods)
	var bark:=StandardMaterial3D.new()
	bark.albedo_color=Color(0.20,0.15,0.082) if not settings.get("roots",false) else Color(0.15,0.095,0.058)
	bark.roughness=0.92
	mesh.surface_set_material(0,bark)
	var leaf_mesh:=ArrayMesh.new()
	var la:Array=[]
	la.resize(Mesh.ARRAY_MAX)
	la[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(0,0,0),Vector3(-0.62,0.58,0),Vector3(0,1.45,0),Vector3(0.62,0.58,0),Vector3(0,0.62,0.12)])
	la[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK,Vector3.BACK,Vector3.BACK])
	la[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0.5,0),Vector2(0,0.4),Vector2(0.5,1),Vector2(1,0.4),Vector2(0.5,0.43)])
	la[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,4,1,2,4,2,3,4,3,0,4])
	leaf_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,la)
	var leaf_mat:=ShaderMaterial.new()
	leaf_mat.shader=Wind
	leaf_mesh.surface_set_material(0,leaf_mat)
	var leaves:=MultiMesh.new()
	leaves.transform_format=MultiMesh.TRANSFORM_3D
	leaves.mesh=leaf_mesh
	leaves.instance_count=leaf_xfs.size()
	for i in leaf_xfs.size(): leaves.set_instance_transform(i,leaf_xfs[i])
	var parent:=Node3D.new()
	parent.name="MathdotOvergrowth"
	parent.set_meta("mathdot_overgrowth_bake",true)
	var stems:=MeshInstance3D.new()
	stems.name="Stems"
	stems.mesh=mesh
	parent.add_child(stems)
	var inst:=MultiMeshInstance3D.new()
	inst.name="Leaves"
	inst.multimesh=leaves
	inst.custom_aabb=mesh.get_aabb().grow(0.5)
	parent.add_child(inst)
	return {"ok":true,"node":parent,"triangles":actual,"stem_mesh":mesh,"leaves":leaves,"lod_triangles":int(lod.size()/3.0)+leaf_xfs.size()*4}
