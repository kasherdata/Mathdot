extends SceneTree
## Checks MathdotTexture.height_from_normal on a surface that is known exactly:
##   godot --headless --path project --script heights.gd


func _init() -> void:
	var bad := 0
	for size: Vector2i in [Vector2i(256, 256), Vector2i(300, 200)]:
		for flip in [false, true]:
			# Two waves, in pixels of the image.
			var normal := Image.create(size.x, size.y, false, Image.FORMAT_RGBF)
			var kx := TAU / size.x
			var ky := TAU / size.y
			for y in size.y:
				for x in size.x:
					var dx := 6.0 * kx * 3.0 * cos(3.0 * kx * x)
					var dy := -4.0 * ky * 2.0 * sin(2.0 * ky * y)
					var n := Vector3(-dx, -dy if flip else dy, 1.0).normalized()
					normal.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5))
			var made := MathdotTexture.height_from_normal(normal, flip)
			var image: Image = made.image
			var worst := 0.0
			for y in range(0, size.y, 7):
				for x in range(0, size.x, 7):
					var truth := (6.0 * sin(3.0 * kx * x) + 4.0 * cos(2.0 * ky * y) + 10.0) / 20.0
					var at := Vector2i(Vector2(x + 0.5, y + 0.5) / Vector2(size) * Vector2(image.get_size()))
					worst = maxf(worst, absf(image.get_pixelv(at.clamp(Vector2i.ZERO, image.get_size() - Vector2i.ONE)).r - truth))
			var depth: float = made.depth * size.x
			var ok := absf(depth - 20.0) < 0.4 and worst < 0.05
			bad += 0 if ok else 1
			print("%s size %s, flip_y %s: depth %.2f of 20 pixels, worst height off by %.3f" % ["PASS" if ok else "FAIL", size, flip, depth, worst])
	quit(bad)
