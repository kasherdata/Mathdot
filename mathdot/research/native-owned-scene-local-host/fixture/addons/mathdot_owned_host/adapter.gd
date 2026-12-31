@tool
extends RefCounted
## Fixed local trusted-fixture adapter. Not an RPC listener or authentication boundary.

const MAX_ENTRIES := 64
const BODIES := ["static_body3d", "character_body3d", "area3d"]

var _configured := false
var _owner := ""
var _project := ""
var _revision := 0
var _native_revision := 0
var _phase := "new"
var _token := ""
var _disk_sha := ""
var _entries: Array = []
var _service = null
var _readback_nodes := 0
var _discarded := false

func _reject(reason: String) -> Dictionary:
	return {"ok": false, "reason": reason}

func _hex(value: String, length: int) -> bool:
	if value.length() != length:
		return false
	for i in value.length():
		var c := value.unicode_at(i)
		if not ((c >= 48 and c <= 57) or (c >= 97 and c <= 102)):
			return false
	return true

func _exact_keys(value: Dictionary, wanted: Array) -> bool:
	if value.size() != wanted.size():
		return false
	for k in value:
		if typeof(k) != TYPE_STRING or not wanted.has(k):
			return false
	return true

func _finite_number(v: Variant, lo: float, hi: float) -> bool:
	return (typeof(v) == TYPE_INT or typeof(v) == TYPE_FLOAT) and is_finite(float(v)) and float(v) >= lo and float(v) <= hi

func _integer(v: Variant, lo: int, hi: int) -> bool:
	return _finite_number(v, lo, hi) and float(v) == floor(float(v))

func _vector(v: Variant, count: int, lo: float, hi: float) -> bool:
	if typeof(v) != TYPE_ARRAY or v.size() != count:
		return false
	for c in v:
		if not _finite_number(c, lo, hi):
			return false
	return true

func _name_ok(value: String) -> bool:
	if value.is_empty() or value.length() > 32:
		return false
	for i in value.length():
		var c := value.unicode_at(i)
		var letter := (c >= 65 and c <= 90) or (c >= 97 and c <= 122)
		if not letter and not (i > 0 and ((c >= 48 and c <= 57) or c == 95)):
			return false
	return true

func _text_ok(value: Variant) -> bool:
	if typeof(value) != TYPE_STRING or value.length() > 48:
		return false
	for i in value.length():
		var c: int = value.unicode_at(i)
		if c < 32 or c > 126:
			return false
	return true

func _opted_in() -> bool:
	var enabled: Variant = ProjectSettings.get_setting("mathdot/owned_authoring/host_enabled", false)
	var native_enabled: Variant = ProjectSettings.get_setting("mathdot/owned_authoring/enabled", false)
	var owner: Variant = ProjectSettings.get_setting("mathdot/owned_authoring/host_owner_id", "")
	var project: Variant = ProjectSettings.get_setting("mathdot/owned_authoring/project_id", "")
	return Engine.is_editor_hint() and typeof(enabled) == TYPE_BOOL and enabled and typeof(native_enabled) == TYPE_BOOL and native_enabled and typeof(owner) == TYPE_STRING and owner == _owner and typeof(project) == TYPE_STRING and project == _project

## Called only by the trusted local fixture launcher/plugin; not an operation available to dispatch().
func configure(trusted_owner: String, trusted_project: String) -> Dictionary:
	if not Thread.is_main_thread():
		return _reject("main_thread_required")
	if _configured or not _hex(trusted_owner, 32) or not _hex(trusted_project, 32):
		return _reject("configuration_refused")
	_owner = trusted_owner
	_project = trusted_project
	if not _opted_in():
		_owner = ""
		_project = ""
		return _reject("host_not_opted_in")
	if not ClassDB.class_exists("MathdotOwnedScene") or not ClassDB.can_instantiate("MathdotOwnedScene"):
		return _reject("native_editor_class_unavailable")
	# Fixed class name owned by this implementation, never supplied by caller.
	_service = ClassDB.instantiate("MathdotOwnedScene")
	if _service == null:
		return _reject("native_editor_class_unavailable")
	_configured = true
	return _snapshot(false)

func _native_entries(input: Variant) -> Dictionary:
	if typeof(input) != TYPE_ARRAY or input.is_empty() or input.size() > MAX_ENTRIES:
		return _reject("entry_schema")
	var output: Array = []
	for i in input.size():
		var d = input[i]
		if typeof(d) != TYPE_DICTIONARY or typeof(d.get("kind")) != TYPE_STRING or typeof(d.get("name")) != TYPE_STRING or not _integer(d.get("parent"), -1, MAX_ENTRIES - 1):
			return _reject("entry_schema")
		var kind: String = d["kind"]
		var parent: int = int(d["parent"])
		if not _name_ok(d["name"]) or (i == 0 and parent != -1) or (i > 0 and (parent < 0 or parent >= i)):
			return _reject("entry_schema")
		var typed := {"kind": kind, "name": d["name"], "parent": parent}
		var keys := ["kind", "name", "parent"]
		if kind == "group":
			if i != 0:
				return _reject("entry_schema")
		elif kind == "node3d":
			keys.append("position")
			if not _vector(d.get("position"), 3, -100.0, 100.0):
				return _reject("entry_schema")
			var p: Array = d["position"]
			typed["position"] = Vector3(p[0], p[1], p[2])
		elif kind in BODIES or kind in ["mesh3d", "collision3d", "camera3d", "light3d"]:
			keys.append_array(["position", "rotation"])
			if not _vector(d.get("position"), 3, -100.0, 100.0) or not _vector(d.get("rotation"), 3, -6.2832, 6.2832):
				return _reject("entry_schema")
			var p: Array = d["position"]
			typed["position"] = Vector3(p[0], p[1], p[2])
			var r: Array = d["rotation"]
			typed["rotation"] = Vector3(r[0], r[1], r[2])
			if kind in ["mesh3d", "collision3d"]:
				keys.append_array(["shape", "size"])
				# Native code checks which sizes fit which shape.
				if d.get("shape") not in ["box", "sphere", "capsule", "cylinder", "plane"] or not _vector(d.get("size"), 3, 0.0, 100.0):
					return _reject("entry_schema")
				typed["shape"] = d["shape"]
				var s: Array = d["size"]
				typed["size"] = Vector3(s[0], s[1], s[2])
			if kind in ["mesh3d", "light3d"]:
				keys.append("color")
				if not _vector(d.get("color"), 4, 0.0, 1.0):
					return _reject("entry_schema")
				var c: Array = d["color"]
				typed["color"] = Color(c[0], c[1], c[2], c[3])
		elif kind in ["node2d", "rect2d", "control", "label", "button", "color_rect"]:
			keys.append("position")
			if not _vector(d.get("position"), 2, -4096.0, 4096.0):
				return _reject("entry_schema")
			var p: Array = d["position"]
			typed["position"] = Vector2(p[0], p[1])
			if kind != "node2d":
				keys.append("size")
				if not _vector(d.get("size"), 2, 1.0, 1024.0):
					return _reject("entry_schema")
				var s: Array = d["size"]
				typed["size"] = Vector2(s[0], s[1])
			if kind in ["rect2d", "color_rect"]:
				keys.append("color")
				if not _vector(d.get("color"), 4, 0.0, 1.0):
					return _reject("entry_schema")
				var c: Array = d["color"]
				typed["color"] = Color(c[0], c[1], c[2], c[3])
			if kind in ["label", "button"]:
				keys.append("text")
				if not _text_ok(d.get("text")):
					return _reject("entry_schema")
				typed["text"] = d["text"]
		else:
			return _reject("entry_schema")
		if not _exact_keys(d, keys):
			return _reject("entry_schema")
		output.append(typed)
	# Native code remains authoritative for allowed parent types, depth, duplicates, ownership, and editor/disk state.
	return {"ok": true, "entries": output}

func _json_entries(input: Variant) -> Dictionary:
	if typeof(input) != TYPE_ARRAY or input.size() > MAX_ENTRIES:
		return _reject("native_protocol_refused")
	var output: Array = []
	for row in input:
		if typeof(row) != TYPE_DICTIONARY:
			return _reject("native_protocol_refused")
		var d: Dictionary = row.duplicate(true)
		for k in ["position", "rotation", "size", "color"]:
			if not d.has(k):
				continue
			var v: Variant = d[k]
			match typeof(v):
				TYPE_VECTOR2: d[k] = [v.x, v.y]
				TYPE_VECTOR3: d[k] = [v.x, v.y, v.z]
				TYPE_COLOR: d[k] = [v.r, v.g, v.b, v.a]
				_: return _reject("native_protocol_refused")
		output.append(d)
	if not output.is_empty() and not _native_entries(output).get("ok", false):
		return _reject("native_protocol_refused")
	return {"ok": true, "entries": output}

func _snapshot(live_verified: bool) -> Dictionary:
	return {"ok": true, "project_id": _project, "revision": _revision, "native_revision": _native_revision, "phase": _phase, "live_verified": live_verified, "entries": _entries.duplicate(true), "disk_sha256": _disk_sha, "saved": _phase == "saved", "discarded": _discarded, "terminal": _phase in ["saved", "sealed"], "readback_nodes": _readback_nodes}

func _seal() -> void:
	if _phase not in ["sealed", "saved"]:
		_revision += 1
		_phase = "sealed"
	_token = ""
	_entries = []

func _consume(reply: Dictionary, operation: String) -> Dictionary:
	if not reply.get("ok", false):
		if reply.get("sealed", false) or reply.get("commit_attempted", false) or reply.get("disk_write_attempted", false):
			_seal()
		var failure := _reject(str(reply.get("reason", "native_refusal")))
		for k in ["commit_attempted", "rolled_back", "disk_write_attempted"]:
			if reply.has(k):
				failure[k] = bool(reply[k])
		failure["phase"] = _phase
		failure["revision"] = _revision
		return failure
	var decoded := _json_entries(reply.get("entries"))
	var phase: Variant = reply.get("phase")
	var expected_phase := {"begin": "blank", "apply": "applied", "undo": "undone", "save": "saved", "discard": "sealed", "capture": _phase}
	var revision: Variant = reply.get("revision")
	var expected_native_revision := _native_revision + (0 if operation == "capture" else 1)
	if operation == "discard" and _phase != "applied":
		expected_native_revision = _native_revision
	var terminal: bool = phase in ["saved", "sealed"]
	var token: Variant = reply.get("token")
	if reply.get("project_id") != _project or typeof(phase) != TYPE_STRING or phase != expected_phase.get(operation) or not _integer(revision, 1, 8) or int(revision) != expected_native_revision or not decoded.get("ok", false) or typeof(reply.get("disk_sha256")) != TYPE_STRING or not _hex(reply["disk_sha256"], 64) or typeof(token) != TYPE_STRING or (terminal and not token.is_empty()) or (not terminal and not _hex(token, 32)):
		_seal()
		return _reject("native_protocol_refused")
	if operation == "capture" and token != _token:
		_seal()
		return _reject("native_protocol_refused")
	if operation in ["apply", "undo"] and token == _token:
		_seal()
		return _reject("native_protocol_refused")
	if (phase in ["blank", "undone", "sealed"] and not decoded["entries"].is_empty()) or (phase in ["applied", "saved"] and decoded["entries"].is_empty()):
		_seal()
		return _reject("native_protocol_refused")
	if operation == "save" and (not reply.get("saved", false) or not reply.get("terminal", false) or not _integer(reply.get("readback_nodes"), 2, MAX_ENTRIES + 1) or int(reply["readback_nodes"]) != decoded["entries"].size() + 1):
		_seal()
		return _reject("native_protocol_refused")
	if operation == "discard" and not reply.get("discarded", false):
		_seal()
		return _reject("native_protocol_refused")
	if operation != "capture":
		_revision += 1
	_native_revision = int(revision)
	_phase = phase
	_token = token
	_disk_sha = reply["disk_sha256"]
	_entries = decoded["entries"]
	_readback_nodes = int(reply.get("readback_nodes", 0))
	_discarded = bool(reply.get("discarded", false))
	return _snapshot(not terminal)

## Explicit fixed local operations. No generic calls, paths, code, commands, resources, or sockets.
func dispatch(request: Dictionary) -> Dictionary:
	if not Thread.is_main_thread():
		return _reject("main_thread_required")
	if not _configured:
		return _reject("host_not_configured")
	if not _opted_in():
		_seal()
		return _reject("host_not_opted_in")
	if typeof(request.get("owner_id")) != TYPE_STRING or request.get("owner_id") != _owner or typeof(request.get("project_id")) != TYPE_STRING or request.get("project_id") != _project:
		return _reject("ownership_refused")
	if typeof(request.get("operation")) != TYPE_STRING:
		return _reject("request_schema")
	var operation: String = request["operation"]
	if operation not in ["status", "begin", "capture", "apply", "undo", "save", "discard"]:
		return _reject("operation_refused")
	var keys := ["owner_id", "project_id", "operation"]
	if operation != "status":
		keys.append("expected_revision")
	if operation == "apply":
		keys.append("entries")
	if not _exact_keys(request, keys):
		return _reject("request_schema")
	if operation != "status" and (not _integer(request["expected_revision"], 0, 8) or int(request["expected_revision"]) != _revision):
		return _reject("stale_revision")
	match operation:
		"status":
			if _phase in ["new", "saved", "sealed"]:
				return _snapshot(false)
			return _consume(_service.capture(), "capture")
		"begin":
			if _phase != "new":
				return _reject("wrong_phase")
			return _consume(_service.begin(_project), "begin")
		"capture":
			if _phase not in ["blank", "applied", "undone"]:
				return _reject("wrong_phase")
			return _consume(_service.capture(), "capture")
		"apply":
			if _phase != "blank":
				return _reject("wrong_phase")
			var converted := _native_entries(request["entries"])
			if not converted.get("ok", false):
				return converted
			return _consume(_service.apply(_token, converted["entries"]), "apply")
		"undo":
			if _phase != "applied":
				return _reject("wrong_phase")
			return _consume(_service.undo(_token), "undo")
		"save":
			if _phase != "applied":
				return _reject("wrong_phase")
			return _consume(_service.save(_token), "save")
		"discard":
			if _phase not in ["blank", "applied", "undone"]:
				return _reject("wrong_phase")
			return _consume(_service.discard(_token), "discard")
	return _reject("operation_refused")
