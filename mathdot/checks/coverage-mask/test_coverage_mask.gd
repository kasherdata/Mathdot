extends SceneTree

var checks: int = 0
var failures: int = 0

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)

func scaled_half(bits: int) -> int:
	var exponent: int = bits >> 10
	var fraction: int = bits & 1023
	return fraction if exponent == 0 else (1024 + fraction) << (exponent - 1)

# Independent exact oracle in units of 2^-24, binary search over all positive
# binary16 codes from zero to one. No call to engine half conversion.
func reference_half(count: int, shift: int) -> int:
	var target: int = count << (24 - shift)
	if target == (1 << 24):
		return 0x3c00
	var low: int = 0
	var high: int = 0x3c00
	while high - low > 1:
		var mid: int = (low + high) >> 1
		if scaled_half(mid) <= target:
			low = mid
		else:
			high = mid
	var left: int = target - scaled_half(low)
	var right: int = scaled_half(high) - target
	return low if left < right or (left == right and (low & 1) == 0) else high

func verify(mask: PackedByteArray, width: int, height: int, label: String) -> void:
	var image: Image = MathdotCoverageMask.prepare(mask, width, height)
	check(image != null, label + ": image returned")
	if image == null:
		return
	check(image.get_width() == width and image.get_height() == height and image.get_format() == Image.FORMAT_RH, label + ": metadata")
	var data: PackedByteArray = image.get_data()
	var offset: int = 0
	var w: int = width
	var h: int = height
	var bx: int = 1
	var by: int = 1
	var shift: int = 0
	var level: int = 0
	var mismatches: int = 0
	while true:
		for y in range(h):
			for x in range(w):
				var count: int = 0
				for dy in range(by):
					for dx in range(bx):
						count += int(mask[(y * by + dy) * width + x * bx + dx] == 255)
				if offset + 2 > data.size():
					check(false, label + ": short image")
					return
				if data.decode_u16(offset) != reference_half(count, shift):
					mismatches += 1
				offset += 2
		if w == 1 and h == 1:
			break
		if w > 1:
			w >>= 1
			bx <<= 1
			shift += 1
		if h > 1:
			h >>= 1
			by <<= 1
			shift += 1
		level += 1
	check(mismatches == 0, label + ": exact half bits, mismatches=" + str(mismatches))
	check(offset == data.size() and image.get_mipmap_count() == level, label + ": complete mip chain")

func _initialize() -> void:
	check(ClassDB.class_exists("MathdotCoverageMask"), "ClassDB")
	check(ClassDB.class_has_method("MathdotCoverageMask", "prepare"), "ClassDB static prepare")
	check(ClassDB.class_has_method("MathdotCoverageMask", "get_shader_code"), "ClassDB shader helper")
	var rng := RandomNumberGenerator.new()
	rng.seed = 0x6a413f21
	for dimensions in [Vector2i(1, 1), Vector2i(1, 4096), Vector2i(4096, 1), Vector2i(8, 32), Vector2i(32, 8), Vector2i(64, 64), Vector2i(512, 256), Vector2i(128, 1024)]:
		for pattern in range(4):
			var data := PackedByteArray()
			data.resize(dimensions.x * dimensions.y)
			for i in range(data.size()):
				var on := false
				match pattern:
					0:
						on = false
					1:
						on = true
					2:
						on = (((i % dimensions.x) + floori(float(i) / float(dimensions.x))) & 1) != 0
					3:
						on = rng.randi_range(0, 255) < 73
				data[i] = 255 if on else 0
			verify(data, dimensions.x, dimensions.y, str(dimensions) + "/" + str(pattern))
	for count in [2049, 2051, 4095]:
		var tie_mask := PackedByteArray()
		tie_mask.resize(4096)
		tie_mask.fill(0)
		for i in range(count):
			tie_mask[i] = 255
		verify(tie_mask, 64, 64, "tie " + str(count))
	# These are expected API rejection messages, not unexpected engine failures.
	check(MathdotCoverageMask.prepare(PackedByteArray(), 0, 1) == null, "reject zero")
	check(MathdotCoverageMask.prepare(PackedByteArray(), -1, 1) == null, "reject negative")
	check(MathdotCoverageMask.prepare(PackedByteArray(), 9223372036854775807, 9223372036854775807) == null, "reject huge")
	check(MathdotCoverageMask.prepare(PackedByteArray(), 8192, 1) == null, "reject axis")
	check(MathdotCoverageMask.prepare(PackedByteArray([0, 0, 0]), 3, 1) == null, "reject NPOT")
	check(MathdotCoverageMask.prepare(PackedByteArray([0]), 2, 1) == null, "reject size")
	check(MathdotCoverageMask.prepare(PackedByteArray([0, 128]), 2, 1) == null, "reject non-binary")
	check(MathdotCoverageMask.get_shader_code().contains("texelFetch"), "shader helper")
	if "--large" in OS.get_cmdline_user_args():
		var sparse := PackedByteArray()
		sparse.resize(4096 * 4096)
		sparse.fill(0)
		sparse[0] = 255
		var large: Image = MathdotCoverageMask.prepare(sparse, 4096, 4096)
		check(large != null, "max cap sparse")
		if large != null:
			var bytes: PackedByteArray = large.get_data()
			check(large.get_mipmap_count() == 12 and bytes.decode_u16(bytes.size() - 2) == 1, "max cap exact minimum subnormal")
	print("COVERAGE_MASK checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
