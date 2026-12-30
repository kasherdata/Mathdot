extends SceneTree
## How far the visible part of each mipmap is from the full picture: without help, with Godot's
## Preserve Alpha Test Coverage, with correct_cutout_coverage, and with match_filtered_cutout_area.
## Writes the mipmaps as raw files, so that measure.py can judge them with its own, finer reference.
##   engine --headless --path . -s res://cutouts.gd
const SIZE := 256

func alpha(kind: String, x: int, y: int) -> float:
	match kind:
		"grass": return y / 20.0 - absf(x % 32 - 15.5) + 0.5
		"leaves":
			var p := Vector2(fposmod(x + (y / 64) * 32, 64) - 32, fposmod(y, 64) - 32).rotated(0.6)
			return (1.0 - p.x * p.x / 800.0 - p.y * p.y / 120.0) * 8.0
		"wire": return 1.6 - minf(absf(fposmod(x + y, 32) - 16), absf(fposmod(x - y, 32) - 16))
		"twigs": return 1.3 - absf(fposmod(x + 9.0 * sin(y * 0.1), 21) - 10)
		"holes": return (Vector2(x % 32 - 15.5, y % 32 - 15.5).length() - 7.0)
		"soft": return 0.5 + 0.5 * sin(x * TAU / 64) * sin(y * TAU / 64) + 0.15 * sin(x * 0.9) * sin(y * 0.7)
	return 0.0

func _init() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://out"))
	for kind: String in ["grass", "leaves", "wire", "twigs", "holes", "soft"]:
		var source := Image.create_empty(SIZE, SIZE, false, Image.FORMAT_RGBA8)
		for y in SIZE:
			for x in SIZE:
				source.set_pixel(x, y, Color(0.3, 0.5, 0.2, clampf(alpha(kind, x, y), 0, 1)))
		for way: String in ["plain", "godot", "rows", "area"]:
			ProjectSettings.set_setting("rendering/mathdot/correct_cutout_coverage", way == "rows")
			ProjectSettings.set_setting("rendering/mathdot/match_filtered_cutout_area", way == "area")
			var image: Image = source.duplicate()
			var start := Time.get_ticks_usec()
			image.generate_mipmaps(false, way != "plain", 0.5)
			var time := Time.get_ticks_usec() - start
			save(image, kind, way)
			if way == "area":
				print(kind, " ", time / 1000.0, " ms")
			if way == "plain" or way == "area":
				var packed: Image = image.duplicate()
				packed.compress(Image.COMPRESS_S3TC)
				packed.decompress()
				packed.convert(Image.FORMAT_RGBA8)
				save(packed, kind, way + "_bc3")
	var big := Image.create_empty(2048, 2048, false, Image.FORMAT_RGBA8)
	for y in 2048:
		for x in 2048:
			big.set_pixel(x, y, Color(1, 1, 1, clampf(alpha("leaves", x, y), 0, 1)))
	for on: bool in [false, true]:
		ProjectSettings.set_setting("rendering/mathdot/match_filtered_cutout_area", on)
		var start := Time.get_ticks_usec()
		big.duplicate().generate_mipmaps(false, true, 0.5)
		print("2048 by 2048, ", "on" if on else "off", ": ", (Time.get_ticks_usec() - start) / 1000, " ms")
	quit()

func save(image: Image, kind: String, way: String) -> void:
	var file := FileAccess.open("res://out/%s_%s.raw" % [kind, way], FileAccess.WRITE)
	file.store_buffer(image.get_data())
