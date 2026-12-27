class_name ClearSky
# Blends the table for one sun height and hands two 16x6 pictures to the sky shader. Call it when the sun moves.
const SUNS = 26
const TEXELS = 96
static var _t: PackedFloat32Array

static func table() -> PackedFloat32Array:
	if _t.is_empty():
		_t = FileAccess.get_file_as_bytes("res://sky_table.bin").to_float32_array()
	return _t

static func _row(sun: Vector3) -> Vector2:
	var t := table()
	var e := clampf(rad_to_deg(asin(clampf(sun.y, -1.0, 1.0))), t[0], t[SUNS - 1])
	var i := 0
	while i < SUNS - 2 and t[i + 1] <= e:
		i += 1
	return Vector2(i, (e - t[i]) / (t[i + 1] - t[i]))

static func apply(mat: ShaderMaterial, sun: Vector3) -> void:
	var t := table()
	var r := _row(sun)
	for part in 2:
		var o := PackedFloat32Array()
		o.resize(TEXELS * 3)
		var p := SUNS + (int(r.x) * 2 + part) * TEXELS * 3
		for k in TEXELS * 3:
			# Blend on a log scale: around sunset the light changes many times over between rows.
			o[k] = exp(lerpf(log(maxf(t[p + k], 1e-12)), log(maxf(t[p + k + 2 * TEXELS * 3], 1e-12)), r.y))
		mat.set_shader_parameter("air" if part == 0 else "haze", ImageTexture.create_from_image(Image.create_from_data(16, 6, false, Image.FORMAT_RGBF, o.to_byte_array())))
	mat.set_shader_parameter("sun_dir", sun)

# Colour for the DirectionalLight3D, so sunlight and sky agree.
static func sun_color(sun: Vector3) -> Color:
	var t := table()
	var r := _row(sun)
	var p := SUNS + SUNS * 2 * TEXELS * 3 + int(r.x) * 3
	return Color(lerpf(t[p], t[p + 3], r.y), lerpf(t[p + 1], t[p + 4], r.y), lerpf(t[p + 2], t[p + 5], r.y)).linear_to_srgb()
