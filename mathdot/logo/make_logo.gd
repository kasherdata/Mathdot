extends SceneTree
# Draws Mathdot's logo, and writes it over the Godot logos in the editor. Run it from the root folder of the source:
#     mathdot --headless -s mathdot/logo/make_logo.gd

const BACK := "#2d2654"
const LINE := "#ffffff"
const DOT := "#ffb03b"

# A square root sign with a dot under it, 64 by 64.
func mark(line := LINE, dot := DOT, width := 6) -> String:
	return '<path fill="none" stroke="%s" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round" d="M9 35l8-4 10 20 12-37h16"/><circle cx="46" cy="38" r="%d" fill="%s"/>' % [line, width, width + 1, dot]

func tile() -> String:
	return '<rect width="62" height="62" x="1" y="1" rx="12" fill="%s"/>%s' % [BACK, mark()]

func svg(width: int, height: int, content: String) -> String:
	return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">%s</svg>' % [width, height, content]

func square(size: int) -> String:
	return svg(size, size, '<g transform="scale(%s)">%s</g>' % [size / 64.0, tile()])

func xy(point: Vector2) -> String:
	return "%.2f %.2f" % [point.x, point.y]

# The outline of the name, and its length.
func word(size: float, color: String) -> Array:
	var ts := TextServerManager.get_primary_interface()
	var font := ts.create_font()
	ts.font_set_data(font, FileAccess.get_file_as_bytes("thirdparty/fonts/Inter_Bold.woff2"))
	const EM := 1024
	var scale := size / EM
	var path := ""
	var x := 0.0
	for letter in "Mathdot":
		var glyph := ts.font_get_glyph_index(font, EM, letter.unicode_at(0), 0)
		var outline := ts.font_get_glyph_contours(font, EM, glyph)
		var start := 0
		for end: int in outline["contours"]:
			var points: Array[Vector3] = []
			for i in range(start, end + 1):
				var p: Vector3 = outline["points"][i]
				var q := Vector3(p.x * scale + x, p.y * scale, p.z)
				# Between two control points in a row there is a point on the line that the font leaves out.
				if not points.is_empty() and points[-1].z == 0.0 and q.z == 0.0:
					var middle := (points[-1] + q) * 0.5
					points.append(Vector3(middle.x, middle.y, 1.0))
				points.append(q)
			start = end + 1
			while points[0].z != 1.0:
				points.append(points.pop_front())
			path += "M" + xy(Vector2(points[0].x, points[0].y))
			points.append(points[0])
			var i := 1
			while i < points.size():
				var p := Vector2(points[i].x, points[i].y)
				if points[i].z == 1.0:
					path += "L" + xy(p)
					i += 1
				elif points[i].z == 0.0:
					path += "Q%s %s" % [xy(p), xy(Vector2(points[i + 1].x, points[i + 1].y))]
					i += 2
				else:
					path += "C%s %s %s" % [xy(p), xy(Vector2(points[i + 1].x, points[i + 1].y)), xy(Vector2(points[i + 2].x, points[i + 2].y))]
					i += 3
			path += "z"
		x += ts.font_get_glyph_advance(font, EM, glyph).x * scale
	ts.free_rid(font)
	return ['<path fill="%s" d="%s"/>' % [color, path], x]

func banner(width: int, height: int, icon: float, text: float, color: String) -> String:
	var letters := word(text, color)
	var gap := icon * 0.2
	var left: float = (width - icon - gap - letters[1]) / 2
	return svg(width, height, '<g transform="translate(%s)scale(%s)">%s</g><g transform="translate(%s)">%s</g>' % [
			xy(Vector2(left, (height - icon) / 2)), icon / 64.0, tile(), xy(Vector2(left + icon + gap, height / 2.0 + text * 0.36)), letters[0]])

func write(path: String, text: String) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(text + "\n")

func picture(text: String) -> Image:
	var image := Image.new()
	image.load_svg_from_string(text)
	return image

func write_ico(path: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	var sizes := [16, 32, 48, 64, 128, 256]
	var pictures := sizes.map(func(size: int) -> PackedByteArray: return picture(square(size)).save_png_to_buffer())
	file.store_16(0)
	file.store_16(1)
	file.store_16(sizes.size())
	var offset := 6 + 16 * sizes.size()
	for i in sizes.size():
		file.store_8(sizes[i] % 256)
		file.store_8(sizes[i] % 256)
		file.store_16(0)
		file.store_16(1)
		file.store_16(32)
		file.store_32(pictures[i].size())
		file.store_32(offset)
		offset += pictures[i].size()
	for data: PackedByteArray in pictures:
		file.store_buffer(data)

func _init() -> void:
	write("mathdot/logo/icon.svg", square(256))
	write("editor/icons/DefaultProjectIcon.svg", square(128))
	write("editor/icons/Godot.svg", square(16))
	write("editor/icons/GodotFile.svg", square(64))
	write("editor/icons/GodotMonochrome.svg", svg(16, 16, '<g transform="scale(.25)">%s</g>' % mark("#fff", "#fff", 7)))
	write("editor/icons/Logo.svg", banner(187, 69, 48, 27, "#fff"))
	write("editor/icons/TitleBarLogo.svg", banner(100, 24, 20, 15, "#e0e0e0"))
	picture(square(128)).save_png("main/app_icon.png")
	picture(banner(800, 600, 170, 100, "#fff")).save_png("main/splash.png")
	write_ico("platform/windows/godot.ico")
	write_ico("platform/windows/godot_console.ico")
	quit()
