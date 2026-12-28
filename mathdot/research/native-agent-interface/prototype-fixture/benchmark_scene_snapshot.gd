extends SceneTree
const Service = preload("res://scene_snapshot.gd")
func as_map(nodes: Array) -> Dictionary:
	var result = {}
	for n in nodes:
		result[n.id] = n
	return result
func independent(root: Node) -> Dictionary:
	var result = {}
	var pending: Array[Node] = [root]
	while not pending.is_empty():
		var n = pending.pop_back()
		var parent = n.get_parent()
		var id = str(n.get_instance_id())
		result[id] = {"id":id,"parent":str(parent.get_instance_id()) if parent != null else "", "order":n.get_index() if parent != null else 0,"name":String(n.name),"class":String(n.get_class())}
		for child in n.get_children():
			pending.append(child)
	return result
func _initialize() -> void:
	var root = Node.new()
	root.name = "Scene"
	var nodes: Array[Node] = [root]
	for i in range(1,2048):
		var n = Node3D.new()
		n.name = "Fixture_%04d" % i
		nodes[(i-1)/4].add_child(n)
		nodes.append(n)
	var service = Service.new()
	if not service.capture(root).ok: quit(1); return
	var f = service.read()
	var mirror = as_map(f.nodes)
	var epoch = f.epoch
	var rev = f.revision
	var bytes_full = 0
	var bytes_delta = 0
	var checks = 0
	var capture_us = 0
	var read_us = 0
	var rng = RandomNumberGenerator.new()
	rng.seed = 197710
	for r in range(100):
		for j in range([1,5,10,20,50][r%5]):
			var i = rng.randi_range(1,nodes.size()-1)
			nodes[i].name = "Updated_%04d_%03d_%02d" % [i,r,j]
		var t = Time.get_ticks_usec()
		if not service.capture(root).ok: quit(1); return
		capture_us += Time.get_ticks_usec()-t
		t = Time.get_ticks_usec()
		var d = service.read(epoch,rev)
		read_us += Time.get_ticks_usec()-t
		f = service.read()
		bytes_full += JSON.stringify(f).to_utf8_buffer().size()
		bytes_delta += JSON.stringify(d).to_utf8_buffer().size()
		if d.mode == "delta":
			for id in d.removed: mirror.erase(id)
			for n in d.upserts: mirror[n.id] = n
		elif d.mode == "full":
			mirror = as_map(d.nodes)
		rev = f.revision
		if mirror != independent(root): push_error("mirror mismatch"); quit(1); return
		checks += mirror.size()
	print("BENCHMARK=",JSON.stringify({"checks":checks,"revisions":100,"full_bytes":bytes_full,"delta_bytes":bytes_delta,"capture_us":capture_us,"read_us":read_us,"ratio":float(bytes_full)/bytes_delta}))
	root.free()
	quit(0)
