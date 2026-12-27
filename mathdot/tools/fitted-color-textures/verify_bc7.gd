extends SceneTree

# Native Godot DDS image load and CPU BC7 round-trip for an authored mip chain.
# Run --script verify_bc7.gd -- after placing it in a temporary project.
# Input/output arguments may be absolute paths. An optional third path saves
# a ready-to-load BC7 DDS, preserving the fitted mip chain.
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 and args.size() != 3:
		printerr("Usage: verify_bc7.gd -- texture.dds decoded-rgba.bin [new-bc7.dds]")
		quit(1)
		return
	if FileAccess.file_exists(args[1]) or (args.size() == 3 and (FileAccess.file_exists(args[2]) or args[1].simplify_path() == args[2].simplify_path())):
		printerr("Output paths must be distinct new files")
		quit(1)
		return
	var dds := FileAccess.get_file_as_bytes(args[0])
	var image := Image.new()
	if image.load_dds_from_buffer(dds) != OK or image.is_empty():
		printerr("DDS load failed")
		quit(2)
		return
	# Exact byte match, including every mip, independent of renderer access.
	if image.get_format() != Image.FORMAT_RGBA8 or image.get_data() != dds.slice(128):
		printerr("DDS data/mip mismatch")
		quit(3)
		return
	var width := image.get_width()
	var height := image.get_height()
	var mipmaps := image.get_mipmap_count()
	if image.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_SRGB) != OK or image.get_format() != Image.FORMAT_BPTC_RGBA:
		printerr("BC7 compression failed")
		quit(4)
		return
	if args.size() == 3:
		# DDS with DX10 extension, DXGI_FORMAT_BC7_UNORM_SRGB, 2D, one layer.
		if FileAccess.file_exists(args[2]):
			printerr("Refusing to overwrite BC7 DDS")
			quit(7)
			return
		var compressed := image.get_data()
		var header := "DDS ".to_ascii_buffer()
		header.resize(148)
		var fields := PackedInt32Array([124, 0xA1007 if mipmaps > 0 else 0x81007,
			height, width, maxi(1, (width + 3) / 4) * maxi(1, (height + 3) / 4) * 16, 0, mipmaps + 1,
			0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			32, 4, 0x30315844, 0, 0, 0, 0, 0, 0x401008 if mipmaps > 0 else 0x1000,
			0, 0, 0, 0, 99, 3, 0, 1, 0])
		for i in fields.size():
			header.encode_u32(4 + i * 4, fields[i])
		header.append_array(compressed)
		var roundtrip := Image.new()
		if roundtrip.load_dds_from_buffer(header) != OK or roundtrip.get_data() != compressed or roundtrip.get_mipmap_count() != mipmaps:
			printerr("BC7 DDS reload mismatch")
			quit(8)
			return
		var packed := FileAccess.open(args[2], FileAccess.WRITE)
		if packed == null:
			quit(9)
			return
		packed.store_buffer(header)
		packed.close()
	if image.decompress() != OK or image.get_width() != width or image.get_height() != height or image.get_mipmap_count() != mipmaps:
		printerr("BC7 decompression/mip preservation failed")
		quit(5)
		return
	image.convert(Image.FORMAT_RGBA8)
	var out := FileAccess.open(args[1], FileAccess.WRITE)
	if out == null:
		quit(6)
		return
	out.store_buffer(image.get_data())
	out.close()
	print("Native DDS bytes exact; BC7 round-trip ", width, "x", height, ", ", mipmaps + 1, " levels")
	quit(0)
