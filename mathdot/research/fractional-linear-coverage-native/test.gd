extends SceneTree

func _initialize() -> void:
	var image: Image = MathdotCoverageMask.prepare_linear(PackedByteArray([0, 1, 64, 127, 128, 191, 254, 255]), 4, 2)
	var good := image != null
	if good:
		good = image.get_format() == Image.FORMAT_RH and image.get_width() == 4 and image.get_height() == 2 and image.has_mipmaps()
	if good:
		var expected := PackedInt32Array([0x0000, 0x1c04, 0x3404, 0x37f8, 0x3804, 0x39fe, 0x3bf8, 0x3c00, 0x3505, 0x397d, 0x3800])
		var data := image.get_data()
		good = data.size() == expected.size() * 2
		if good:
			for i in expected.size():
				if data.decode_u16(i * 2) != expected[i]:
					good = false
	print("MATHDOT_FRACTIONAL_COVERAGE_SMOKE ", good)
	quit(0 if good else 1)
