# Entirely original, fully clothed, small procedural armored humanoid.
extends RefCounted
const DATA := preload("character_mark_data.gd")
const RECEIVER := preload("character_marks.gd")
const SHADER := preload("demo_material.gdshader")
const BONE_NAMES := ["body","head","arm_l","arm_r","leg_l","leg_r","shin_l","shin_r"]
const PARENTS := [-1,0,0,0,0,0,4,5]
const ORIGINS := [Vector3(0,0.99,0),Vector3(0,0.56,0),Vector3(-0.28,0.42,0),Vector3(0.28,0.42,0),Vector3(-0.14,-0.05,0),Vector3(0.14,-0.05,0),Vector3(0,-0.40,0),Vector3(0,-0.40,0)]

func _mat(col:Color,metal:=0.0)->ShaderMaterial:
	var m:=ShaderMaterial.new()
	m.shader=SHADER
	m.set_shader_parameter("base_color",col)
	m.set_shader_parameter("base_metallic",metal)
	return m

func _empty_arrays()->Array:
	var a:=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array()
	a[Mesh.ARRAY_NORMAL]=PackedVector3Array()
	a[Mesh.ARRAY_TEX_UV]=PackedVector2Array()
	a[Mesh.ARRAY_INDEX]=PackedInt32Array()
	a[Mesh.ARRAY_BONES]=PackedInt32Array()
	a[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array()
	return a

func _part(a:Array,center:Vector3,size:Vector3,bone:int)->void:
	var primitive:=BoxMesh.new()
	primitive.size=size
	primitive.subdivide_width=3
	primitive.subdivide_height=9
	primitive.subdivide_depth=3
	var src:=primitive.get_mesh_arrays()
	var vv:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var nn:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
	var uv:PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
	var idx:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var bones:PackedInt32Array=a[Mesh.ARRAY_BONES]
	var weights:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
	var offset:=vv.size()
	for v:Vector3 in src[Mesh.ARRAY_VERTEX]:
		vv.append(v+center)
		bones.append_array(PackedInt32Array([bone,0,0,0]))
		weights.append_array(PackedFloat32Array([1.0,0.0,0.0,0.0]))
	nn.append_array(src[Mesh.ARRAY_NORMAL])
	uv.append_array(src[Mesh.ARRAY_TEX_UV])
	for i:int in src[Mesh.ARRAY_INDEX]:
		idx.append(i+offset)
	a[Mesh.ARRAY_VERTEX]=vv
	a[Mesh.ARRAY_NORMAL]=nn
	a[Mesh.ARRAY_TEX_UV]=uv
	a[Mesh.ARRAY_INDEX]=idx
	a[Mesh.ARRAY_BONES]=bones
	a[Mesh.ARRAY_WEIGHTS]=weights

func make_source()->ArrayMesh:
	var cloth:=_empty_arrays()
	var armor:=_empty_arrays()
	_part(cloth,Vector3(0,1.19,0),Vector3(0.46,0.49,0.25),0)
	_part(cloth,Vector3(-0.29,1.22,0),Vector3(0.17,0.43,0.18),2)
	_part(cloth,Vector3(0.29,1.22,0),Vector3(0.17,0.43,0.18),3)
	_part(cloth,Vector3(-0.14,0.73,0),Vector3(0.21,0.40,0.22),4)
	_part(cloth,Vector3(0.14,0.73,0),Vector3(0.21,0.40,0.22),5)
	_part(cloth,Vector3(-0.14,0.33,0),Vector3(0.20,0.40,0.20),6)
	_part(cloth,Vector3(0.14,0.33,0),Vector3(0.20,0.40,0.20),7)
	_part(armor,Vector3(0,1.65,0),Vector3(0.28,0.27,0.28),1)
	_part(armor,Vector3(0,1.22,0.148),Vector3(0.36,0.30,0.06),0)
	_part(armor,Vector3(-0.14,0.14,0.04),Vector3(0.22,0.17,0.32),6)
	_part(armor,Vector3(0.14,0.14,0.04),Vector3(0.22,0.17,0.32),7)
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,cloth)
	m.surface_set_name(0,"Dyed linen")
	m.surface_set_material(0,_mat(Color(0.63,0.54,0.36)))
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,armor)
	m.surface_set_name(1,"Brass and leather")
	m.surface_set_material(1,_mat(Color(0.66,0.57,0.33),0.35))
	return m

func add_character(parent:Node,prepared:Resource,position:Vector3,reference:=false)->Dictionary:
	var root:=Node3D.new()
	parent.add_child(root)
	root.position=position
	var sk:=Skeleton3D.new()
	sk.name="Skeleton3D"
	root.add_child(sk)
	for i in BONE_NAMES.size():
		sk.add_bone(BONE_NAMES[i])
		sk.set_bone_parent(i,PARENTS[i])
		sk.set_bone_rest(i,Transform3D(Basis.IDENTITY,ORIGINS[i]))
	sk.reset_bone_poses()
	var mesh:=MeshInstance3D.new()
	mesh.name="Character"
	mesh.mesh=prepared.mesh
	mesh.skeleton=NodePath("../Skeleton3D")
	mesh.skin=sk.create_skin_from_rest_transforms()
	root.add_child(mesh)
	var receiver:=RECEIVER.new()
	root.add_child(receiver)
	var ok:=receiver.attach(mesh,prepared,reference)
	return {"root":root,"skeleton":sk,"mesh":mesh,"receiver":receiver,"ok":ok}

func animate(c:Dictionary,t:float)->void:
	var sk:Skeleton3D=c.skeleton
	var wave:=sin(t*7.1)
	var other:=sin(t*7.1+PI)
	sk.set_bone_pose_rotation(2,Quaternion(Vector3.RIGHT,wave*0.55))
	sk.set_bone_pose_rotation(3,Quaternion(Vector3.RIGHT,other*0.55))
	sk.set_bone_pose_rotation(4,Quaternion(Vector3.RIGHT,other*0.48))
	sk.set_bone_pose_rotation(5,Quaternion(Vector3.RIGHT,wave*0.48))
	sk.set_bone_pose_rotation(6,Quaternion(Vector3.RIGHT,maxf(0.0,wave)*0.40))
	sk.set_bone_pose_rotation(7,Quaternion(Vector3.RIGHT,maxf(0.0,other)*0.40))
	sk.set_bone_pose_rotation(0,Quaternion(Vector3.UP,sin(t*3.55)*0.09))
