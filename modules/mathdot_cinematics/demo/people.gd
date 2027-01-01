extends Node3D
var meshes:Array[MeshInstance3D]=[]
var materials:Dictionary={}
var sphere:SphereMesh
var box:BoxMesh
func _ready():
	sphere=SphereMesh.new();sphere.radial_segments=20;sphere.rings=12
	box=BoxMesh.new();box.size=Vector3.ONE
func material(c:Color)->StandardMaterial3D:
	if not materials.has(c):
		var m:=StandardMaterial3D.new();m.albedo_color=c;m.roughness=.62;materials[c]=m
	return materials[c]
func part(parent:Node3D,p:Vector3,s:Vector3,c:Color,shape:="sphere",angle:=Vector3.ZERO)->MeshInstance3D:
	var m:=MeshInstance3D.new();m.mesh=sphere if shape=="sphere" else box;m.material_override=material(c)
	parent.add_child(m);m.position=p;m.scale=s;m.rotation=angle;meshes.append(m);return m
func person(p:Vector3,yaw:float,idx:int,plus:=false)->Node3D:
	var body:=Node3D.new();add_child(body);body.position=p;body.rotation.y=yaw+(PI if plus else 0)
	var skin:Color=[Color(.60,.39,.24),Color(.34,.19,.12),Color(.74,.51,.37),Color(.49,.32,.22),Color(.65,.44,.28)][idx]
	var cloth:Color=[Color(.15,.25,.31),Color(.37,.18,.11),Color(.18,.33,.2),Color(.29,.22,.34),Color(.53,.42,.22)][idx]
	var linen:=Color(.55,.51,.38);var dark:=Color(.12,.09,.07);var zsign:=1.0 if plus else -1.0
	part(body,Vector3(0,.99,0),Vector3(.47,.64,.27),cloth)
	part(body,Vector3(0,.73,0),Vector3(.36,.34,.27),cloth)
	for sign in [-1,1]:
		part(body,Vector3(sign*.135,.40,0),Vector3(.20,.70,.21),Color(.18,.17,.15))
		part(body,Vector3(sign*.135,.095,zsign*.055),Vector3(.22,.15,.31),dark)
		part(body,Vector3(sign*.255,1.14,0),Vector3(.23,.38,.26),cloth, "sphere",Vector3(0,0,sign*.18))
		part(body,Vector3(sign*.32,.85,zsign*.015),Vector3(.16,.37,.17),cloth,"sphere",Vector3(0,0,sign*.08))
		part(body,Vector3(sign*.32,.65,zsign*.015),Vector3(.12,.16,.12),skin)
		part(body,Vector3(sign*.104,1.55,0),Vector3(.062,.11,.055),skin)
	part(body,Vector3(0,1.35,0),Vector3(.15,.15,.14),linen)
	part(body,Vector3(0,1.42,0),Vector3(.13,.17,.13),skin)
	part(body,Vector3(0,1.55,0),Vector3(.20,.275,.23),skin)
	part(body,Vector3(0,1.65,-zsign*.025),Vector3(.205,.16,.23),dark)
	part(body,Vector3(0,1.50,zsign*.072),Vector3(.14,.13,.14),skin)
	part(body,Vector3(0,1.56,zsign*.112),Vector3(.047,.068,.057),skin)
	for sign in [-1,1]:
		part(body,Vector3(sign*.047,1.585,zsign*.100),Vector3(.047,.023,.025),Color(.80,.76,.68))
		part(body,Vector3(sign*.047,1.585,zsign*.113),Vector3(.017,.019,.007),dark)
		part(body,Vector3(sign*.047,1.606,zsign*.105),Vector3(.050,.012,.009),dark)
	part(body,Vector3(0,1.505,zsign*.133),Vector3(.064,.010,.008),Color(.23,.12,.09))
	part(body,Vector3(0,1.09,zsign*.137),Vector3(.09,.27,.021),linen)
	part(body,Vector3(0,.78,0),Vector3(.39,.045,.28),dark,"box")
	var marker:=Node3D.new();body.add_child(marker);marker.position=Vector3(0,1.555,zsign*.157)
	# Face marker projects outside approximate head collider; collider prevents sightlines through other actors.
	var collider:=StaticBody3D.new();body.add_child(collider);collider.collision_layer=1;collider.collision_mask=0
	var shape:=CollisionShape3D.new();var b:=BoxShape3D.new();b.size=Vector3(.44,1.57,.205);shape.shape=b;collider.add_child(shape);shape.position.y=.86
	return marker
func room(mode:String):
	var floor_mesh:=PlaneMesh.new();floor_mesh.size=Vector2(14,14);floor_mesh.subdivide_width=28;floor_mesh.subdivide_depth=28
	var floor_node:=MeshInstance3D.new();floor_node.mesh=floor_mesh;floor_node.material_override=material(Color(.30,.24,.18));add_child(floor_node);meshes.append(floor_node)
	if mode=="tavern":
		part(self,Vector3(0,2,-4.3),Vector3(10,4,.35),Color(.27,.18,.11),"box")
		part(self,Vector3(-4,2,0),Vector3(.30,4,9),Color(.24,.18,.12),"box")
		for j in 5:part(self,Vector3(j*1.8-3.6,2,-4.08),Vector3(.10,4,.22),Color(.16,.10,.06),"box")
		var lamp:=OmniLight3D.new();add_child(lamp);lamp.position=Vector3(0,2.1,-1.4);lamp.light_color=Color(1,.56,.27);lamp.light_energy=2.2;lamp.omni_range=6.5
		part(self,lamp.position,Vector3(.11,.20,.11),Color(1,.65,.22),"sphere")
	else:
		for j in 6:
			var x:=j*2.1-5.3
			part(self,Vector3(x,.8,-4.5),Vector3(1.4,1.6,1.4),Color(.34,.35,.29),"box")
			part(self,Vector3(x,1.7,-4.5),Vector3(1.9,.22,1.9),Color(.29,.26,.22),"box")
	# Shared table and cups, outside actor ray sightlines.
	part(self,Vector3(0,.53,-.40),Vector3(1.18,.11,.59),Color(.29,.17,.085),"box")
	for sign in [-1,1]:
		part(self,Vector3(sign*.5,.25,-.40),Vector3(.08,.50,.07),Color(.19,.115,.065),"box")
		part(self,Vector3(sign*.29,.65,-.39),Vector3(.11,.16,.11),Color(.61,.56,.43))
func mesh_capture()->Array:
	var out=[]
	for m in meshes:
		var arrays=m.mesh.surface_get_arrays(0)
		var ps:Array=[];var ns:Array=[]
		for p in arrays[Mesh.ARRAY_VERTEX]:var w:Vector3=m.global_transform*p;ps.append([w.x,w.y,w.z])
		var normal_matrix:=m.global_basis.inverse().transposed()
		for n in arrays[Mesh.ARRAY_NORMAL]:var d:Vector3=(normal_matrix*n).normalized();ns.append([d.x,d.y,d.z])
		var c:Color=m.material_override.albedo_color
		out.append({"points":ps,"normals":ns,"indices":Array(arrays[Mesh.ARRAY_INDEX]),"color":[c.r,c.g,c.b]})
	return out
