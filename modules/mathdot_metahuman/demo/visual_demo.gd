extends Node3D
const Assemble = preload("../import/assemble_scene.gd")
const Hair = preload("../hair/cards.gd")
var actor: Node3D
var skeleton: Skeleton3D
var capture := false
var frame := 0
var frames: Array[Dictionary]=[]
func part(is_head: bool) -> PackedScene:
	var root:=Node3D.new()
	root.name="Source"
	var sk:=Skeleton3D.new()
	sk.name="Rig"
	root.add_child(sk)
	sk.owner=root
	sk.add_bone("root")
	sk.add_bone("pelvis")
	sk.set_bone_parent(1,0)
	sk.set_bone_rest(1,Transform3D(Basis.IDENTITY,Vector3(0,.95,0)))
	sk.add_bone("neck_01")
	sk.set_bone_parent(2,1)
	sk.set_bone_rest(2,Transform3D(Basis.IDENTITY,Vector3(0,.48,0)))
	if is_head:
		sk.add_bone("head")
		sk.set_bone_parent(3,2)
		sk.set_bone_rest(3,Transform3D(Basis.IDENTITY,Vector3(0,.15,0)))
		add_shape(root,sk,"Head",SphereMesh.new(),Vector3(0,1.61,0),Vector3(.3,.38,.30),3,Color(.64,.43,.3))
	else:
		sk.add_bone("upperarm_l")
		sk.set_bone_parent(3,2)
		sk.set_bone_rest(3,Transform3D(Basis.IDENTITY,Vector3(.21,-.02,0)))
		sk.add_bone("upperarm_r")
		sk.set_bone_parent(4,2)
		sk.set_bone_rest(4,Transform3D(Basis.IDENTITY,Vector3(-.21,-.02,0)))
		add_shape(root,sk,"Chest",SphereMesh.new(),Vector3(0,1.19,0),Vector3(.48,.6,.27),1,Color(.15,.3,.48))
		add_shape(root,sk,"Hip",SphereMesh.new(),Vector3(0,.91,0),Vector3(.37,.25,.25),1,Color(.12,.19,.21))
		add_shape(root,sk,"LeftArm",CapsuleMesh.new(),Vector3(.21,1.17,0),Vector3(.15,.55,.15),3,Color(.15,.3,.48))
		add_shape(root,sk,"RightArm",CapsuleMesh.new(),Vector3(-.21,1.17,0),Vector3(.15,.55,.15),4,Color(.15,.3,.48))
		for side in [-1,1]:
			add_shape(root,sk,"Leg"+str(side),CapsuleMesh.new(),Vector3(side*.1,.48,0),Vector3(.15,.91,.16),1,Color(.12,.19,.21))
	var packed:=PackedScene.new()
	packed.pack(root)
	for child in root.get_children():
		if child is MeshInstance3D: child.mesh=null
	root.free()
	return packed

func add_shape(root: Node3D, sk: Skeleton3D, name: String, primitive: PrimitiveMesh, center: Vector3, scale_vec: Vector3, bone: int, color: Color):
	# Extract actual primitive resource, then bake geometric scale/position into common skeleton space.
	var a:=primitive.get_mesh_arrays()
	var vertices: PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var n:=vertices.size()
	var normals: PackedVector3Array=a[Mesh.ARRAY_NORMAL]
	for i in n:
		vertices[i]=vertices[i]*scale_vec+center
		normals[i]=(normals[i]/scale_vec).normalized()
	a[Mesh.ARRAY_VERTEX]=vertices
	a[Mesh.ARRAY_NORMAL]=normals
	var bones:=PackedInt32Array()
	bones.resize(n*4)
	var weights:=PackedFloat32Array()
	weights.resize(n*4)
	for i in n: weights[i*4]=1.0
	a[Mesh.ARRAY_BONES]=bones
	a[Mesh.ARRAY_WEIGHTS]=weights
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	var m:=StandardMaterial3D.new();m.albedo_color=color
	mesh.surface_set_material(0,m)
	var child:=MeshInstance3D.new()
	child.name=name
	root.add_child(child);child.owner=root
	child.mesh=mesh
	child.skin=Skin.new()
	child.skin.add_bind(bone,sk.get_bone_global_rest(bone).affine_inverse())
	child.skeleton=child.get_path_to(sk)

func _ready():
	capture="--capture" in OS.get_cmdline_user_args()
	var result=Assemble.new().build([{"scene":part(false),"skeleton_path":"Rig","id":"body"},{"scene":part(true),"skeleton_path":"Rig","id":"head"}])
	if result.is_empty():
		get_tree().quit(1)
		return
	actor=result.root
	add_child(actor)
	skeleton=actor.get_child(0)
	var hair=Hair.new()
	var curves: Array=[]
	for i in 24:
		var theta:=TAU*i/24.0
		var d:=Vector3(cos(theta),0,sin(theta))
		curves.append(PackedVector3Array([Vector3.UP*.23+d*.045,Vector3.UP*.20+d*.12,Vector3.UP*.12+d*.156,Vector3.UP*.025+d*.15]))
	hair.attach(skeleton,"head",hair.build(curves,.017),hair.material(),Transform3D.IDENTITY)
	var camera:=Camera3D.new();add_child(camera)
	var dist:=3.0 if "--close" in OS.get_cmdline_user_args() else 14.0
	camera.position=Vector3(0,1.0+dist*.35,dist)
	camera.look_at(Vector3(0,1.0,0));camera.current=true;camera.fov=40
	var light:=DirectionalLight3D.new();add_child(light);light.rotation_degrees=Vector3(-40,-35,0)
	if capture:
		# Headless: no viewport pixels; serialize actual posed arrays.
		set_process(true)

func _process(_delta: float):
	var t:=float(frame)/60
	skeleton.set_bone_pose_rotation(skeleton.find_bone("upperarm_l"),Quaternion(Vector3.BACK,2.75*minf(t,1.0)))
	skeleton.set_bone_pose_rotation(skeleton.find_bone("head"),Quaternion(Vector3.UP,sin(t*5)*.6))
	skeleton.force_update_all_bone_transforms()
	if capture and frame in [0,20,40,60]:
		frames.append({"frame":frame,"meshes":capture_meshes(actor)})
	frame+=1
	if capture and frame==61:
		var output:=FileAccess.open("user://mathdot_character_pose_demo.json",FileAccess.WRITE)
		output.store_string(JSON.stringify(frames));output.close()
		for child in actor.get_children():
			if child is MeshInstance3D: child.mesh=null
		get_tree().quit()

func capture_meshes(parent:Node) -> Array:
	var result:Array=[]
	for child in parent.get_children():
		if child is MeshInstance3D and child.mesh!=null:
			for surf in child.mesh.get_surface_count():
				var a=child.mesh.surface_get_arrays(surf)
				var p: Array=[]
				# Real stock Skeleton3D poses and Skin binds, not redrawn motion.
				for i in a[Mesh.ARRAY_VERTEX].size():
					var v:Vector3=a[Mesh.ARRAY_VERTEX][i]
					if child.skin!=null:
						var bind:int=a[Mesh.ARRAY_BONES][4*i]
						v=skeleton.get_bone_global_pose(child.skin.get_bind_bone(bind))*child.skin.get_bind_pose(bind)*v
					var world:Vector3=child.global_transform*v
					p.append([world.x,world.y,world.z])
				var color:=Color(.2,.1,.05)
				var mat=child.get_active_material(surf)
				if mat is StandardMaterial3D and mat.albedo_texture==null: color=mat.albedo_color
				var ids:PackedInt32Array=a[Mesh.ARRAY_INDEX]
				result.append({"points":p,"indices":Array(ids),"color":[color.r,color.g,color.b]})
		if child.get_child_count()>0:
			result.append_array(capture_meshes(child))
	return result

