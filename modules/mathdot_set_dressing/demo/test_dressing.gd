extends SceneTree
const EditorAdapter = preload("res://dressing_editor.gd")
const PropResource = preload("res://catalog_item.gd")
var checks := 0
var failures := 0
func check(v: bool, message: String) -> void:
	checks += 1
	if not v:
		failures += 1
		push_error(message)
func nav(boxes: Array[AABB]) -> bool:
	var cell := .10
	var blocked := {}
	for x in range(4,76):
		for z in range(4,66):
			var pt := Vector3((x+.5)*cell,.1,(z+.5)*cell)
			for b in boxes:
				if b.end.y <= .025 or b.position.y >= 1.8: continue
				if pt.x>b.position.x-.35-cell/2 and pt.x<b.end.x+.35+cell/2 and pt.z>b.position.z-.35-cell/2 and pt.z<b.end.z+.35+cell/2:
					blocked[Vector2i(x,z)]=true
					break
	var visited := {}
	var queue: Array[Vector2i]=[Vector2i(40,35)]
	var i:=0
	while i<queue.size():
		var v:=queue[i];i+=1
		if v.x<4 or v.x>=76 or v.y<4 or v.y>=66 or blocked.has(v) or visited.has(v):continue
		visited[v]=true
		for delta in [Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1)]:
			queue.append(v+delta)
	return visited.has(Vector2i(4,35)) and visited.has(Vector2i(75,35))
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://layouts.json"))
	var data: Array = []
	for p in fixture.catalog:
		data.append({"id":p.id,"kind":p.kind,"size":Vector3(p.size[0],p.size[1],p.size[2]),"triangles":int(p.triangles)})
	var reference := "--reference" in OS.get_cmdline_user_args()
	var native = ClassDB.instantiate("MathdotSetDressing") if not reference and ClassDB.class_exists("MathdotSetDressing") else null
	if not reference and native == null:
		check(false,"Native MathdotSetDressing missing; use --reference only for stock comparison.")
		quit(1)
		return
	var unique := {}
	for room in fixture.rooms:
		var placements: Array = []
		if native != null:
			var r: Dictionary = native.bake({"width":8.0,"depth":7.0,"purpose":room.purpose,"doors":[Vector2(0,3.5),Vector2(8,3.5)],"low_spots":[Vector2(2.4,2.4)],"shade_spots":[Vector2(.35,1.3),Vector2(.35,2.5),Vector2(.35,5.2),Vector2(2.5,6.65),Vector2(5,6.65),Vector2(7.65,1.5)]},data,[],int(room.seed),[])
			check(r.ok and r.missing.is_empty(),"native fixture all fulfilled")
			check(r.placements.size()==room.placements.size(),"native count equals standalone fixture")
			for i in mini(r.placements.size(),room.placements.size()):
				var p: Dictionary = room.placements[i]
				check(r.placements[i].position.distance_to(Vector3(p.position[0],p.position[1],p.position[2]))<.0001,"native placement parity")
				check(r.placements[i].prop==int(p.prop) and r.placements[i].rotation==int(p.rotation),"native index/quarter parity")
			placements=r.placements
		else:
			for p in room.placements:
				placements.append({"prop":int(p.prop),"position":Vector3(p.position[0],p.position[1],p.position[2]),"rotation":int(p.rotation),"support":int(p.support)})
		var boxes: Array[AABB] = []
		var triangles:=0
		for p in placements:
			var sz: Vector3 = data[p.prop].size
			if p.rotation%2==1:
				sz=Vector3(sz.z,sz.y,sz.x)
			var b:=AABB(p.position-Vector3(sz.x*.5,0,sz.z*.5),sz)
			var end:=b.end
			check(b.position.x>=-.0001 and b.position.z>=-.0001 and end.x<=8.0001 and end.z<=7.0001,"inside room")
			if p.support>=0:
				var sup: AABB=boxes[p.support]
				check(absf(sup.end.y-b.position.y)<.0001 and sup.position.x<=b.position.x+.0001 and sup.position.z<=b.position.z+.0001 and sup.end.x>=end.x-.0001 and sup.end.z>=end.z-.0001,"supported")
			else:
				check(absf(b.position.y)<.0001,"floor support")
			for old in boxes:
				check(not old.grow(-.0001).intersects(b.grow(-.0001)),"no volumetric overlap")
			boxes.append(b)
			triangles+=data[p.prop].triangles
		check(triangles==int(room.triangles),"triangle accounting")
		check(nav(boxes),"independent finer grid reaches both doors")
		check(not unique.has(JSON.stringify(room.placements)),"distinct layout")
		unique[JSON.stringify(room.placements)]=true
	# Actual mesh resource test: two surfaces, indexed LOD, shared material,
	# nested scaled nodes and non-origin asset.
	var adapter := EditorAdapter.new()
	root.add_child(adapter)
	var asset:=Node3D.new()
	var child:=MeshInstance3D.new()
	var mesh:=ArrayMesh.new()
	var arrays:=[];arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(-1,0,-1),Vector3(1,0,-1),Vector3(1,1,1),Vector3(-1,1,1)])
	arrays[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{5.0:PackedInt32Array([0,1,2])})
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var shared:=StandardMaterial3D.new()
	mesh.surface_set_material(0,shared)
	mesh.surface_set_material(1,shared)
	child.mesh=mesh
	child.scale=Vector3(2,3,4)
	child.position=Vector3(3,.5,-2)
	asset.add_child(child)
	child.owner=asset
	var pack:=PackedScene.new()
	check(pack.pack(asset)==OK,"pack source")
	var res:=PropResource.new();res.id="source";res.kind="table";res.scene=pack
	adapter.catalog.assign([res])
	var result:=adapter._catalog_data()
	check(result.error.is_empty(),"multi-surface LOD catalog scan")
	if result.error.is_empty():
		check(result.data[0].size.is_equal_approx(Vector3(4,3,8)),"actual transformed bounds")
		check(result.data[0].triangles==4,"actual LOD0 triangle count")
	check(mesh.get_surface_count()==2 and mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size()==6 and mesh.surface_get_material(0)==shared and mesh.surface_get_material(1)==shared,"source resources unchanged")
	asset.free();adapter.queue_free()
	print("DRESSING ",checks," checks ",failures," failures; reference=",reference)
	quit(0 if failures==0 else 1)
