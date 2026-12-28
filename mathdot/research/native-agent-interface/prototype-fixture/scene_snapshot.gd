@tool
extends RefCounted
const MAX_NODES = 4096
const MAX_DEPTH = 128
const MAX_FIELD = 256
const MAX_BYTES = 1048576
var _session = Crypto.new().generate_random_bytes(16).hex_encode()
var _generation = 0
var _root_id = ""
var _revision = 0
var _current: Dictionary = {}
var _previous: Dictionary = {}
var _available = false

func epoch() -> String:
	return _session + ":" + str(_generation)

# Editor host MUST call this when scene_changed fires, even if switching back.
func invalidate() -> void:
	_generation += 1
	_root_id = ""
	_revision = 0
	_current = {}
	_previous = {}
	_available = false

func _fail(reason: String) -> Dictionary:
	invalidate()
	return {"ok": false, "reason": reason}

func capture(root: Node) -> Dictionary:
	if not is_instance_valid(root):
		return _fail("no edited scene")
	var rid = str(root.get_instance_id())
	if rid != _root_id:
		invalidate()
		_root_id = rid
	var records: Dictionary = {}
	var pending: Array = [[root, "", 0, 0]]
	while not pending.is_empty():
		var item: Array = pending.pop_back()
		var node: Node = item[0]
		if not is_instance_valid(node) or item[3] > MAX_DEPTH:
			return _fail("invalid node or depth limit")
		var id = str(node.get_instance_id())
		var name = String(node.name)
		var kind = String(node.get_class())
		if name.to_utf8_buffer().size() > MAX_FIELD or kind.to_utf8_buffer().size() > MAX_FIELD or records.has(id):
			return _fail("field limit or repeated identity")
		records[id] = {"id": id, "parent": item[1], "order": item[2], "name": name, "class": kind}
		var count = node.get_child_count(false)
		if records.size() + pending.size() + count > MAX_NODES:
			return _fail("node limit")
		for i in range(count - 1, -1, -1):
			pending.append([node.get_child(i, false), id, i, item[3] + 1])
	var proposal = {"mode": "full", "epoch": epoch(), "revision": _revision + 1, "nodes": records.values()}
	if JSON.stringify(proposal).to_utf8_buffer().size() > MAX_BYTES:
		return _fail("response byte limit")
	if not _available or records != _current:
		_previous = _current
		_current = records
		_revision += 1
	_available = true
	return {"ok": true, "epoch": epoch(), "revision": _revision, "count": records.size()}

func read(client_epoch: String = "", client_revision: int = -1) -> Dictionary:
	if not _available:
		return {"mode": "unavailable", "epoch": epoch()}
	if client_epoch == epoch() and client_revision == _revision:
		return {"mode": "unchanged", "epoch": epoch(), "revision": _revision}
	var full = {"mode": "full", "epoch": epoch(), "revision": _revision, "nodes": _current.values()}
	if client_epoch == epoch() and _revision > 1 and client_revision == _revision - 1:
		var upserts: Array = []
		var removed: Array = []
		for id in _current:
			if not _previous.has(id) or _previous[id] != _current[id]:
				upserts.append(_current[id])
		for id in _previous:
			if not _current.has(id):
				removed.append(id)
		var delta = {"mode": "delta", "epoch": epoch(), "base": client_revision, "revision": _revision, "upserts": upserts, "removed": removed}
		if JSON.stringify(delta).to_utf8_buffer().size() < JSON.stringify(full).to_utf8_buffer().size():
			return delta.duplicate(true)
	return full.duplicate(true)
