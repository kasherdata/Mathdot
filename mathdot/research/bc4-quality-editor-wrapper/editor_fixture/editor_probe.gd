extends SceneTree

var failures: Array[String] = []
var checks := 0

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)

func score(block: PackedByteArray, data: PackedByteArray, offset: int) -> Array[int]:
	var a: int = data[offset]
	var b: int = data[offset + 1]
	var palette: Array[int] = [35 * a, 35 * b]
	if a > b:
		for k in range(1, 7):
			palette.append(5 * ((7 - k) * a + k * b))
	else:
		for k in range(1, 5):
			palette.append(7 * ((5 - k) * a + k * b))
		palette.append(0)
		palette.append(8925)
	var indices: int = 0
	for k in range(6):
		indices |= int(data[offset + 2 + k]) << (8 * k)
	var out: Array[int] = [0, 0, 0, 0]
	for i in range(16):
		var p: int = palette[(indices >> (3 * i)) & 7]
		var e: int = absi(35 * int(block[i]) - p)
		@warning_ignore("integer_division")
		var f: int = absi(int(block[i]) - p / 35)
		out[0] += e * e
		out[1] = maxi(out[1], e)
		out[2] += f * f
		out[3] = maxi(out[3], f)
	return out

func no_worse(a: Array[int], b: Array[int]) -> bool:
	for i in range(4):
		if a[i] > b[i]:
			return false
	return true

func improved(a: Array[int], b: Array[int]) -> bool:
	return no_worse(a, b) and (a[0] < b[0] or a[2] < b[2])

func native_image(source: Image) -> Image:
	var copy := Image.create_from_data(source.get_width(), source.get_height(), false, Image.FORMAT_R8, source.get_data())
	if copy.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_GENERIC) != OK:
		return null
	return copy

func read_block(src: PackedByteArray, width: int, bx: int, by: int) -> PackedByteArray:
	var block := PackedByteArray()
	for y in range(4):
		for x in range(4):
			block.append(src[(by + y) * width + bx + x])
	return block

func cpu_decoded_score(block: PackedByteArray, pixels: PackedByteArray, width: int, bx: int, by: int) -> Array[int]:
	var s := 0
	var m := 0
	for y in range(4):
		for x in range(4):
			var e: int = absi(int(block[y * 4 + x]) - int(pixels[(by + y) * width + bx + x]))
			s += e * e
			m = maxi(m, e)
	return [s, m]

func decode_actual(img: Image) -> PackedByteArray:
	var copy := Image.create_from_data(img.get_width(), img.get_height(), false, Image.FORMAT_RGTC_R, img.get_data())
	var e := copy.decompress()
	check(e == OK and copy.get_format() == Image.FORMAT_R8, "native CPU decompression")
	return copy.get_data()

func aggregate(metrics: Array[int], s: Array[int]) -> void:
	metrics[0] += s[0]
	metrics[1] = maxi(metrics[1], s[1])
	metrics[2] += s[2]
	metrics[3] = maxi(metrics[3], s[3])

func metrics_equal(given: Dictionary, expected: Array[int]) -> bool:
	return given.get("ideal_sse_scaled_35_squared", -1) == expected[0] and given.get("ideal_max_scaled_35", -1) == expected[1] and given.get("cpu_floor_sse", -1) == expected[2] and given.get("cpu_floor_max", -1) == expected[3]

func validate_image(result: Dictionary, w: int, h: int, label: String) -> bool:
	check(result.get("ok", false), label + " succeeds")
	if not result.get("ok", false):
		return false
	var img: Image = result.get("image")
	var ok := img != null and img.get_format() == Image.FORMAT_RGTC_R and img.get_width() == w and img.get_height() == h and not img.has_mipmaps() and img.get_data().size() == (w * h >> 1)
	check(ok, label + " format and dimensions")
	return ok

func _initialize() -> void:
	check(OS.has_feature("editor"), "editor feature")
	check(ClassDB.class_exists("MathdotBC4Quality"), "class present in editor")
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		check(false, "expected one exact heldout JSON argument")
		finish()
		return
	var file := FileAccess.get_file_as_string(args[0])
	var fixture: Variant = JSON.parse_string(file)
	if not (fixture is Dictionary) or not fixture.has("rows") or fixture.rows.size() != 384:
		check(false, "fixture 384 blocks")
		finish()
		return
	var width := 96
	var height := 64
	var src := PackedByteArray()
	src.resize(width * height)
	for index in range(384):
		@warning_ignore("integer_division")
		var by: int = (index / 24) * 4
		var bx: int = (index % 24) * 4
		for y in range(4):
			for x in range(4):
				src[(by + y) * width + bx + x] = int(fixture.rows[index].input[y * 4 + x])
	var source := Image.create_from_data(width, height, false, Image.FORMAT_R8, src)
	var old := native_image(source)
	check(old != null and old.get_format() == Image.FORMAT_RGTC_R, "native baseline")
	if old == null or old.get_format() != Image.FORMAT_RGTC_R:
		finish()
		return
	var local: Dictionary = MathdotBC4Quality.compress_r8(source, MathdotBC4Quality.QUALITY_LOCAL)
	var exact: Dictionary = MathdotBC4Quality.compress_r8(source, MathdotBC4Quality.QUALITY_EXACT)
	var cap: Dictionary = MathdotBC4Quality.compress_r8(source, MathdotBC4Quality.QUALITY_EXACT, 0)
	var cap_small: Dictionary = MathdotBC4Quality.compress_r8(source, MathdotBC4Quality.QUALITY_EXACT, 17)
	if not (validate_image(local, width, height, "local") and validate_image(exact, width, height, "exact") and validate_image(cap, width, height, "zero cap") and validate_image(cap_small, width, height, "small cap")):
		finish()
		return
	var base_data: PackedByteArray = old.get_data()
	var local_img: Image = local.image
	var exact_img: Image = exact.image
	var cap_img: Image = cap.image
	var small_img: Image = cap_small.image
	var local_data: PackedByteArray = local_img.get_data()
	var exact_data: PackedByteArray = exact_img.get_data()
	var cap_data: PackedByteArray = cap_img.get_data()
	var small_data: PackedByteArray = small_img.get_data()
	check(cap_data == local_data and cap.exact_nodes == 0 and cap.capped_blocks > 0, "zero cap exact local byte fallback")
	check(cap_small.exact_nodes <= 17 and cap_small.capped_blocks > 0, "global exact cap")
	check(local.exact_nodes == 0 and local.exact_blocks == 0 and local.capped_blocks == 0, "local mode no exact work")
	check(exact.exact_nodes <= MathdotBC4Quality.MAX_TOTAL_NODES, "exact global bound")
	check(source.get_data() == src and source.get_format() == Image.FORMAT_R8 and not source.is_compressed() and not source.has_mipmaps(), "source unchanged")
	var base_dec := decode_actual(old)
	var local_dec := decode_actual(local_img)
	var exact_dec := decode_actual(exact_img)
	var small_dec := decode_actual(small_img)
	var a: Array[int] = [0, 0, 0, 0]
	var b: Array[int] = [0, 0, 0, 0]
	var c: Array[int] = [0, 0, 0, 0]
	var d: Array[int] = [0, 0, 0, 0]
	var changed_local := 0
	var changed_exact := 0
	var changed_small := 0
	var exact_vs_local := 0
	var native_matches_sse := 0
	for index in range(384):
		@warning_ignore("integer_division")
		var by: int = (index / 24) * 4
		var bx: int = (index % 24) * 4
		var offset := index * 8
		var block := read_block(src, width, bx, by)
		var am := score(block, base_data, offset)
		var bm := score(block, local_data, offset)
		var cm := score(block, exact_data, offset)
		var dm := score(block, small_data, offset)
		var ab := base_data.slice(offset, offset + 8)
		var bb := local_data.slice(offset, offset + 8)
		var cb := exact_data.slice(offset, offset + 8)
		var db := small_data.slice(offset, offset + 8)
		if ab == PackedByteArray(fixture.rows[index].native):
			native_matches_sse += 1
		check(no_worse(bm, am) and no_worse(cm, bm) and no_worse(dm, bm), "per-block non-regression " + str(index))
		check((bb == ab) or improved(bm, am), "local byte promotion " + str(index))
		check((cb == bb) or improved(cm, bm), "exact byte promotion " + str(index))
		check((db == bb) or improved(dm, bm), "small cap byte promotion " + str(index))
		check(cpu_decoded_score(block, base_dec, width, bx, by) == [am[2], am[3]], "base actual CPU decode " + str(index))
		check(cpu_decoded_score(block, local_dec, width, bx, by) == [bm[2], bm[3]], "local actual CPU decode " + str(index))
		check(cpu_decoded_score(block, exact_dec, width, bx, by) == [cm[2], cm[3]], "exact actual CPU decode " + str(index))
		check(cpu_decoded_score(block, small_dec, width, bx, by) == [dm[2], dm[3]], "small cap actual CPU decode " + str(index))
		if bb != ab:
			changed_local += 1
		if cb != ab:
			changed_exact += 1
		if db != ab:
			changed_small += 1
		if cb != bb:
			exact_vs_local += 1
		aggregate(a, am)
		aggregate(b, bm)
		aggregate(c, cm)
		aggregate(d, dm)
	check(changed_local > 0 and exact_vs_local > 0, "nontrivial local and exact improvements")
	check(local.changed_blocks == changed_local and exact.changed_blocks == changed_exact and cap_small.changed_blocks == changed_small, "changed block accounting")
	check(exact.exact_blocks == exact_vs_local and local.local_blocks == changed_local, "mode counts")
	for result in [local, exact, cap, cap_small]:
		check(result.block_count == 384 and result.native_blocks + result.changed_blocks == 384 and result.local_blocks + result.exact_blocks == result.changed_blocks, "block counts")
		check(metrics_equal(result.native_metrics, a), "native metrics")
	check(metrics_equal(local.output_metrics, b) and metrics_equal(cap.output_metrics, b) and metrics_equal(exact.output_metrics, c) and metrics_equal(cap_small.output_metrics, d), "output metrics")
	if native_matches_sse == 384:
		check(a[0] == 221100525 and a[2] == 182060 and a[3] == 30, "recorded SSE native aggregate")
		check(b[0] == 83349107 and b[2] == 68378 and b[3] == 18, "recorded SSE local aggregate")
		check(c[0] == 75216765 and c[2] == 61821 and c[3] == 16, "recorded SSE exact aggregate")
	print("BC4 wrapper baseline=", a, " local=", b, " exact=", c, " native_sse_matches=", native_matches_sse, " exact_nodes=", exact.exact_nodes)
	# No-op and negative input calls; no source changes, no implicit conversion.
	var uniform := Image.create(4, 4, false, Image.FORMAT_R8)
	uniform.fill(Color(0.5, 0, 0, 1))
	var uniform_native := native_image(uniform)
	var uniform_quality := MathdotBC4Quality.compress_r8(uniform, MathdotBC4Quality.QUALITY_EXACT)
	check(uniform_quality.ok and uniform_quality.changed_blocks == 0 and uniform_quality.exact_nodes == 0 and uniform_quality.image.get_data() == uniform_native.get_data(), "uniform exact no-op bytes")
	for invalid in [null, Image.new(), Image.create(4, 4, false, Image.FORMAT_RGB8), Image.create(5, 4, false, Image.FORMAT_R8), Image.create(4, 4, true, Image.FORMAT_R8), Image.create(1028, 1028, false, Image.FORMAT_R8), old]:
		var refused: Dictionary = MathdotBC4Quality.compress_r8(invalid, MathdotBC4Quality.QUALITY_LOCAL)
		check(not refused.ok and refused.image == null, "invalid source refusal")
	for mode in [-1, 2]:
		check(not MathdotBC4Quality.compress_r8(source, mode).ok, "invalid mode")
	for budget in [-1, MathdotBC4Quality.MAX_TOTAL_NODES + 1]:
		check(not MathdotBC4Quality.compress_r8(source, MathdotBC4Quality.QUALITY_EXACT, budget).ok, "invalid budget")
	finish()

func finish() -> void:
	print("BC4 wrapper checks=", checks, " failures=", failures.size())
	for f in failures:
		push_error(f)
	quit(0 if failures.is_empty() else 1)
