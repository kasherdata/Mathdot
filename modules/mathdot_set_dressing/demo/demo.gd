extends Node3D

var dark := Color("#5d3927")
var wood := Color("#ad7850")
var pale := Color("#b99e73")
var stone := Color("#919083")
var copper := Color("#647884")
var cloth := Color("#8f4c39")
var records: Array[Dictionary] = []
var room_root: Node3D
var installed := 0

func block(parent: Node3D, center: Vector3, size: Vector3, color: Color) -> void:
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = .85
	m.mesh = b
	m.material_override = mat
	parent.add_child(m)
	m.position = center
	var world := m.global_transform
	records.append({"position":[world.origin.x,world.origin.y,world.origin.z],"basis":[[world.basis.x.x,world.basis.x.y,world.basis.x.z],[world.basis.y.x,world.basis.y.y,world.basis.y.z],[world.basis.z.x,world.basis.z.y,world.basis.z.z]],"size":[size.x,size.y,size.z],"color":[color.r,color.g,color.b]})

func piece(parent: Node3D, kind: String, s: Vector3) -> void:
	var x := s.x
	var h := s.y
	var z := s.z
	if kind in ["table","counter","chair","bed"]:
		var top := h-.10 if kind != "chair" else h*.48
		if kind == "bed":
			top = h*.55
		for ix in [-1,1]:
			for iz in [-1,1]:
				block(parent,Vector3(ix*(x*.5-.055),top*.5,iz*(z*.5-.055)),Vector3(.065,top,.065),dark)
		block(parent,Vector3(0,top+.05,0),Vector3(x,.10,z),wood)
		if kind == "chair":
			block(parent,Vector3(0,(top+h)*.5,z*.5-.035),Vector3(x,h-top,.07),dark)
		elif kind == "bed":
			block(parent,Vector3(0,top+.18,0),Vector3(x-.08,.16,z-.08),cloth)
			block(parent,Vector3(0,top+.26,z*.3),Vector3(x-.2,.12,z*.24),pale)
			block(parent,Vector3(0,h/2,z*.5-.04),Vector3(x,h,.08),wood)
	elif kind == "cabinet":
		block(parent,Vector3(0,h/2,0),s,dark)
		for i in range(3):
			block(parent,Vector3(0,h*(i+.5)/3,-z*.5),Vector3(x-.05,h/3-.035,.04),wood)
	elif kind == "crate":
		block(parent,Vector3(0,h/2,0),s,wood)
		for ix in [-1,1]:
			block(parent,Vector3(ix*x*.39,h/2,-z*.49),Vector3(.05,h,.035),dark)
	else:
		var c := copper if kind in ["cup","pot","tool","puddle"] else cloth if kind in ["book","rug"] else stone if kind=="pebble" else Color("#65714b") if kind in ["moss","leaf"] else pale
		block(parent,Vector3(0,h/2,0),s,c)

func _ready() -> void:
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://layouts.json"))
	var args := OS.get_cmdline_user_args()
	var slot := 4
	var output := ""
	for a in args:
		if a.begins_with("--room="):
			slot = clampi(int(a.trim_prefix("--room=")),0,data.rooms.size()-1)
		if a.begins_with("--record="):
			output = a.trim_prefix("--record=")
	room_root = Node3D.new()
	add_child(room_root)
	block(room_root,Vector3(4,-.055,3.5),Vector3(8,.11,7),stone)
	# Back wall and open halves of two doorway walls.
	block(room_root,Vector3(4,1.3,7.05),Vector3(8,2.6,.10),pale)
	for x in [0.0,8.0]:
		for z in [1.35,5.65]:
			block(room_root,Vector3(x,1.1,z),Vector3(.1,2.2,2.7),pale)
	var room = data.rooms[slot]
	for p in room.placements:
		var prop: Dictionary = data.catalog[p.prop]
		var node := Node3D.new()
		room_root.add_child(node)
		node.position = Vector3(p.position[0],p.position[1],p.position[2])
		node.rotation.y = p.rotation*PI/2
		piece(node,prop.kind,Vector3(prop.size[0],prop.size[1],prop.size[2]))
		installed += 1
	var light := DirectionalLight3D.new()
	add_child(light)
	light.rotation_degrees = Vector3(-58,-38,0)
	var camera := Camera3D.new()
	add_child(camera)
	var close := "--close" in args
	camera.position = Vector3(8.8,6.3,-1.5) if close else Vector3(4,11,-5.3)
	camera.look_at(Vector3(4,.5,3.5))
	camera.fov = 40.0
	if not output.is_empty():
		var f := FileAccess.open(output,FileAccess.WRITE)
		f.store_string(JSON.stringify({"room":room.purpose,"seed":room.seed,"boxes":records,"props":installed}))
		print("Recorded ",installed," actual scene props, ",records.size()," mesh instances")
		get_tree().quit()
