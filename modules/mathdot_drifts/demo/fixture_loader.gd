extends RefCounted
static func read_fixture()->Dictionary:
	var count:=FileAccess.get_file_as_string("res://fixture.parts").strip_edges().to_int()
	if count<1 or count>16:
		push_error("Invalid fixture part count")
		return {}
	var bytes:=PackedByteArray()
	for i in count:
		var path:="res://fixture.%02d.gzpart"%i
		if not FileAccess.file_exists(path):
			push_error("Missing fixture part: "+path)
			return {}
		bytes.append_array(FileAccess.get_file_as_bytes(path))
	var raw:=bytes.decompress_dynamic(16777216,FileAccess.COMPRESSION_GZIP)
	var parsed=JSON.parse_string(raw.get_string_from_utf8())
	if not parsed is Dictionary:
		push_error("Invalid drift fixture")
		return {}
	return parsed
