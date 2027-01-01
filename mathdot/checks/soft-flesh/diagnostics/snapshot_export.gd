extends RefCounted
## Helper to copy into the isolated fixture project for the diagnostic build.
## One request in a static hold and one poll per frame until ready.

static func encode_bytes(value: Variant) -> Variant:
	if value is PackedByteArray:
		return Marshalls.raw_to_base64(value)
	if value is Dictionary:
		var result := {}
		for key: Variant in value:
			result[str(key)] = encode_bytes(value[key])
		return result
	if value is Array:
		var result := []
		for item: Variant in value:
			result.push_back(encode_bytes(item))
		return result
	return value

static func write_snapshot(path: String, fixture: Dictionary, snapshot: Dictionary) -> Error:
	if snapshot.is_empty():
		return ERR_BUSY
	if not snapshot.has("body") or not snapshot.has("push") or not snapshot.has("front_rows"):
		return ERR_INVALID_DATA
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify({"fixture": fixture, "snapshot": encode_bytes(snapshot)}, "  "))
	file.close()
	return OK
