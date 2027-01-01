extends RefCounted
## Original opaque eight-segment mannequin tunic and two rigid fixtures.
const SIDES := 8
const H := 0.075
const BODY_RADIUS := 0.24
const Y0 := 0.78
const Y1 := 1.45

static func material(rgb: Color, metal := 0.0, roughness := 0.78) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = rgb
	m.metallic = metal
	m.roughness = roughness
	return m

static func body_arrays(width := 1.0, height := 1.0) -> Array:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var indices := PackedInt32Array()
	for ring in range(2):
		for j in range(SIDES):
			var angle := TAU * float(j) / SIDES
			v.push_back(Vector3(BODY_RADIUS * width * cos(angle), Y0 + (Y1-Y0) * float(ring) * height, BODY_RADIUS * 0.69 * width * sin(angle)))
			n.push_back(Vector3(cos(angle),0,sin(angle)/0.69).normalized())
			if ring == 0:
				bones.append_array(PackedInt32Array([0,1,0,0]))
				weights.append_array(PackedFloat32Array([0.8,0.2,0.0,0.0]))
			else:
				bones.append_array(PackedInt32Array([1,2,0,0]))
				weights.append_array(PackedFloat32Array([0.7,0.3,0.0,0.0]))
	for j in range(SIDES):
		var k := (j+1)%SIDES
		indices.append_array(PackedInt32Array([j,k,j+SIDES,k,k+SIDES,j+SIDES]))
	a[Mesh.ARRAY_VERTEX]=v
	a[Mesh.ARRAY_NORMAL]=n
	a[Mesh.ARRAY_INDEX]=indices
	a[Mesh.ARRAY_BONES]=bones
	a[Mesh.ARRAY_WEIGHTS]=weights
	return a

static func body(width := 1.0,height := 1.0) -> ArrayMesh:
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,body_arrays(width,height))
	m.surface_set_material(0, material(Color("363d4b")))
	return m

static func face_data(a: Array, face: int) -> Array[Vector3]:
	var indices: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	return [p[indices[face*3]],p[indices[face*3+1]],p[indices[face*3+2]]]

static func frame(a: Array,face: int) -> Basis:
	var p := face_data(a,face)
	var x := (p[1]-p[0]).normalized()
	var z := (p[2]-p[0]).cross(p[1]-p[0]).normalized()
	return Basis(x,z.cross(x),z)

static func anchor(a: Array, face: int, b: Vector3, h: float) -> Vector3:
	var p := face_data(a,face)
	return p[0]*b.x+p[1]*b.y+p[2]*b.z+frame(a,face).z*h

static func garment_surface(a: Array) -> Dictionary:
	var v := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var faces := PackedInt32Array()
	var bary := PackedVector3Array()
	var offset := PackedFloat32Array()
	var regions := PackedInt32Array()
	var rigid := PackedInt32Array()
	for col in range(SIDES+1):
		var j := col%SIDES
		for ring in range(2):
			var b := Vector3(0.5,0.5,0.0) if ring==0 else Vector3(0.0,0.5,0.5)
			var f := 2*j+ring
			v.push_back(anchor(a,f,b,H))
			var norm := frame(a,f).z
			normals.push_back(norm)
			uv.push_back(Vector2(float(col)/SIDES,float(ring)))
			uv2.push_back(Vector2(float(col)/SIDES*0.7+0.1, float(ring)*0.6+0.2))
			colors.push_back(Color(0.95,float(ring)*0.3+0.6,0.7,1.0))
			faces.push_back(f)
			bary.push_back(b)
			offset.push_back(H)
			regions.push_back(j)
			rigid.push_back(-1)
	for j in range(SIDES):
		var k := 2*j
		indices.append_array(PackedInt32Array([k,k+2,k+1,k+2,k+3,k+1]))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=v
	arr[Mesh.ARRAY_NORMAL]=normals
	arr[Mesh.ARRAY_TEX_UV]=uv
	arr[Mesh.ARRAY_TEX_UV2]=uv2
	arr[Mesh.ARRAY_COLOR]=colors
	arr[Mesh.ARRAY_INDEX]=indices
	return {"arrays": arr,"mapping":{"face":faces,"bary":bary,"offset":offset,"region":regions,"rigid_group":rigid}}

static func rigid_surface(a: Array, id: int, f: int, b: Vector3, h: float, half_extent: Vector2, bind: int) -> Dictionary:
	var origin := anchor(a,f,b,h)
	var basis := frame(a,f)
	var local := [Vector3(-half_extent.x,-half_extent.y,0),Vector3(-half_extent.x,half_extent.y,0),Vector3(half_extent.x,-half_extent.y,0),Vector3(half_extent.x,half_extent.y,0)]
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var faces := PackedInt32Array()
	var bary := PackedVector3Array()
	var offsets := PackedFloat32Array()
	var region := PackedInt32Array()
	var group := PackedInt32Array()
	for p: Vector3 in local:
		v.push_back(origin+basis*p)
		n.push_back(basis.z)
		faces.push_back(f)
		bary.push_back(b)
		offsets.push_back(h)
		region.push_back(f/2)
		group.push_back(id)
	var aout := []
	aout.resize(Mesh.ARRAY_MAX)
	aout[Mesh.ARRAY_VERTEX]=v
	aout[Mesh.ARRAY_NORMAL]=n
	aout[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(0,1),Vector2(1,0),Vector2(1,1)])
	# In the proper body frame x cross y is +z; clockwise vertices are as below.
	aout[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,2,1,3])
	return {"arrays":aout,"mapping":{"face":faces,"bary":bary,"offset":offsets,"region":region,"rigid_group":group},"group":{"face":f,"bary":b,"offset":h,"region":int(f/2),"body_bind":bind}}

static func garment_and_recipe(source: ArrayMesh,width := 4) -> Dictionary:
	var a := source.surface_get_arrays(0)
	var shell := garment_surface(a)
	# Side 1 points toward +Z/+X. Two plates at distinct vertical anchors.
	var badge := rigid_surface(a,0,3,Vector3(0.1,0.55,0.35),0.095,Vector2(0.032,0.035),2)
	var buckle := rigid_surface(a,1,2,Vector3(0.45,0.4,0.15),0.095,Vector2(0.065,0.025),0)
	var m := ArrayMesh.new()
	for s: Dictionary in [shell,badge,buckle]:
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,s.arrays)
	m.surface_set_name(0,"Tunic cloth")
	m.surface_set_name(1,"Rigid badge")
	m.surface_set_name(2,"Rigid belt buckle")
	m.surface_set_material(0,material(Color("37676b")))
	m.surface_set_material(1,material(Color("e0b76c"),0.45,0.42))
	m.surface_set_material(2,material(Color("99713b"),0.55,0.38))
	var regions := PackedInt32Array()
	for j in range(SIDES):
		regions.append_array(PackedInt32Array([j,j]))
	return {"mesh":m,"recipe":{"source_face_regions":regions,"target_face_regions":regions.duplicate(),"surface_maps":[shell.mapping,badge.mapping,buckle.mapping],"rigid_groups":[badge.group,buckle.group],"target_bind_map":PackedInt32Array([2,0,1]),"destination_bind_count":3,"max_influences":width,"max_dropped_mass":0.005,"source_match_tolerance":0.0003,"max_rigid_radius":0.3}}

# Independent expected geometry using native ArrayMesh decoded positions, explicit recipe, and no production fitting class.
static func expected_vertex(source: Array, target: Array, garment: Array, recipe: Dictionary, si: int, i: int) -> Vector3:
	var m: Dictionary = recipe.surface_maps[si]
	var gi: int = m.rigid_group[i]
	if gi<0:
		return anchor(target,m.face[i],m.bary[i],m.offset[i])
	var g: Dictionary = recipe.rigid_groups[gi]
	var s := anchor(source,g.face,g.bary,g.offset)
	var t := anchor(target,g.face,g.bary,g.offset)
	var positions: PackedVector3Array = garment[Mesh.ARRAY_VERTEX]
	return t+frame(target,g.face)*frame(source,g.face).transposed()*(positions[i]-s)

static func expected_weight(target: Array, recipe: Dictionary, si: int, i: int) -> PackedFloat32Array:
	var m: Dictionary = recipe.surface_maps[si]
	var gi: int=m.rigid_group[i]
	var out := PackedFloat32Array([0,0,0])
	if gi>=0:
		out[recipe.target_bind_map[recipe.rigid_groups[gi].body_bind]]=1
		return out
	var ix: PackedInt32Array=target[Mesh.ARRAY_INDEX]
	var bones: PackedInt32Array=target[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array=target[Mesh.ARRAY_WEIGHTS]
	var b: Vector3=m.bary[i]
	for k in range(3):
		var vertex:=ix[3*m.face[i]+k]
		var sum:=0.0
		for j in range(4):
			sum+=weights[vertex*4+j]
		for j in range(4):
			out[recipe.target_bind_map[bones[vertex*4+j]]]+=b[k]*weights[vertex*4+j]/sum
	return out
