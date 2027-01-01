extends SceneTree
# Contrast (standard deviation) inside the blended strip, relative to an untouched area.
# Uses 8-bit get_seamless_image() at 256x256; the strip starts at x = 128.
func _init() -> void:
	for type in [FastNoiseLite.TYPE_SIMPLEX_SMOOTH, FastNoiseLite.TYPE_VALUE, FastNoiseLite.TYPE_PERLIN]:
		for skirt in [0.1, 0.25]:
			for control in [false, true]:
				var n := FastNoiseLite.new()
				n.noise_type = type
				n.frequency = 0.06
				n.fractal_type = FastNoiseLite.FRACTAL_NONE
				var band := [0.0, 0.0, 0]
				var rest := [0.0, 0.0, 0]
				var mid := 128 + int(256 * skirt / 2)
				for s in 30:
					n.seed = s
					var img: Image = n.get_image(256, 256, false, false, false) if control else n.get_seamless_image(256, 256, false, false, skirt, false)
					for y in 120:
						for x in range(mid - 3, mid + 4):
							add(band, img.get_pixel(x, y).r)
						for x in range(20, 100, 4):
							add(rest, img.get_pixel(x, y).r)
				print("type ", type, " skirt ", skirt, " seamless=", not control, " band/rest contrast ", snappedf(sd(band) / sd(rest), 0.01))
	quit()

func add(a: Array, v: float) -> void:
	a[0] += v
	a[1] += v * v
	a[2] += 1

func sd(a: Array) -> float:
	return sqrt(a[1] / a[2] - pow(a[0] / a[2], 2))
