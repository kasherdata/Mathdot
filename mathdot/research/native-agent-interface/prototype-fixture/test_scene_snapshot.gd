extends SceneTree
const Service = preload("res://scene_snapshot.gd")
var checks = 0
var failed = 0
func expect(v: bool, why: String) -> void:
	checks += 1
	if not v:
		failed += 1
		push_error(why)
func mk(parent: Node, label: String) -> Node:
	var n = Node.new()
	n.name = label
	parent.add_child(n)
	return n
func as_map(nodes: Array) -> Dictionary:
	var result = {}
	for n in nodes:
		result[n.id] = n
	return result
func _initialize() -> void:
	var s = Service.new()
	var a = Node.new()
	a.name = "Root"
	var b = mk(a,"B")
	var c = mk(a,"C")
	var d = mk(b,"D")
	for i in range(100):
		mk(a,"Leaf"+str(i))
	var original = a.get_child_count()
	expect(s.capture(a).ok,"first capture")
	var full = s.read()
	var mirror = as_map(full.nodes)
	expect(full.mode == "full" and mirror.size() == 104,"all nodes")
	expect(a.get_child_count() == original and d.get_parent() == b,"capture no tree write")
	var e = full.epoch
	var r = full.revision
	var untouched = s.read()
	full.nodes[0].name = "tampered"
	mirror = as_map(untouched.nodes)
	expect(s.read() == untouched,"result isolation")
	expect(s.capture(a).revision == r and s.read(e,r).mode == "unchanged","no-op revision")
	var bid = str(b.get_instance_id())
	var did = str(d.get_instance_id())
	var cid = str(c.get_instance_id())
	b.name = "Renamed"
	b.remove_child(d)
	c.add_child(d)
	var leaf = a.get_child(a.get_child_count()-1)
	var lid = str(leaf.get_instance_id())
	leaf.free()
	var add = mk(c,"New")
	expect(s.capture(a).revision == r+1,"edit revision")
	var delta = s.read(e,r)
	expect(delta.mode == "delta" and delta.base == r,"sparse delta")
	for id in delta.removed:
		mirror.erase(id)
	for n in delta.upserts:
		mirror[n.id] = n
	expect(mirror == as_map(s.read().nodes),"mirror exact")
	expect(not mirror.has(lid) and mirror.has(str(add.get_instance_id())),"insert/delete")
	expect(mirror[bid].name == "Renamed" and mirror[did].parent == cid,"rename/reparent")
	expect(mirror[did].order == 0,"child order")
	a.move_child(c,0)
	expect(s.capture(a).revision == r+2,"reorder revision")
	expect(s.read(e,r).mode == "full","stale full resync")
	expect(as_map(s.read().nodes)[cid].order == 0,"new order")
	s.invalidate()
	expect(s.capture(a).epoch != e and s.read(e,r+2).mode == "full","scene_changed epoch")
	var other = Node.new()
	expect(s.capture(other).count == 1,"different root")
	var old_epoch = s.read().epoch
	for i in range(Service.MAX_NODES):
		mk(other,"N"+str(i))
	expect(not s.capture(other).ok and s.read(old_epoch,1).mode == "unavailable","hard node bound")
	other.free()
	var deep = Node.new()
	var tail = deep
	for i in range(Service.MAX_DEPTH+1):
		tail = mk(tail,"N")
	expect(not s.capture(deep).ok,"depth bound")
	deep.free()
	var long_name = Node.new()
	long_name.name = "A".repeat(Service.MAX_FIELD+1)
	expect(not s.capture(long_name).ok,"UTF-8 field limit")
	long_name.free()
	var many = Node.new()
	for i in range(Service.MAX_NODES-1):
		mk(many,"N"+str(i)+"X".repeat(240))
	expect(not s.capture(many).ok and s.read().mode == "unavailable","byte limit, no partial")
	many.free()
	expect(s.capture(a).ok,"resume after bounded failure")
	expect(not s.capture(null).ok and s.read().mode == "unavailable","closed scene no data")
	a.free()
	print("SCENE_SNAPSHOT_CHECKS=",checks," FAILED=",failed)
	quit(0 if failed == 0 else 1)
