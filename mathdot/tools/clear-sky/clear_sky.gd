extends RefCounted
## Optional clear-sky material factory. The game decides sun motion, brightness,
## the ground/horizon convention, and direct-light energy. No scene is changed.
const SKY_SHADER = preload("clear_sky.gdshader")
const DATA = preload("sky_table_data.gd")
const SUNS := 26
const WIDTH := 16
const HEIGHT := 6
const PART_FLOATS := WIDTH * HEIGHT * 3
const FLOATS := SUNS + SUNS * 2 * PART_FLOATS + SUNS * 3
const MIN_SUN_DEGREES := -12.0
static var _table: PackedFloat32Array

static func _get_table() -> PackedFloat32Array:
	if not _table.is_empty():
		return _table
	var raw: PackedByteArray = DATA.bytes()
	if raw.size() != FLOATS * 4:
		return PackedFloat32Array()
	var candidate := PackedFloat32Array()
	candidate.resize(FLOATS)
	# PackedByteArray.decode_float reads the supplied little-endian byte format.
	for i in range(FLOATS):
		var x := raw.decode_float(i * 4)
		if not is_finite(x) or (i >= SUNS and x < 0.0):
			push_error("Clear-sky LUT contains an invalid value.")
			return PackedFloat32Array()
		if i > 0 and i < SUNS and x <= candidate[i - 1]:
			push_error("Clear-sky LUT sun angles are not ordered.")
			return PackedFloat32Array()
		candidate[i] = x
	if candidate[0] != MIN_SUN_DEGREES or candidate[SUNS - 1] != 90.0:
		push_error("Clear-sky LUT sun range is invalid.")
		return PackedFloat32Array()
	_table = candidate
	return _table

static func _unit_sun(direction: Vector3) -> Vector3:
	if not direction.is_finite():
		return Vector3.ZERO
	# Scale before normalization to avoid overflow with large finite inputs.
	var largest := maxf(absf(direction.x), maxf(absf(direction.y), absf(direction.z)))
	if largest == 0.0:
		return Vector3.ZERO
	return (direction / largest).normalized()

static func _row(table: PackedFloat32Array, sun: Vector3) -> Vector2:
	var degrees := clampf(rad_to_deg(asin(clampf(sun.y, -1.0, 1.0))), table[0], table[SUNS - 1])
	var i := 0
	while i < SUNS - 2 and table[i + 1] <= degrees:
		i += 1
	return Vector2(i, (degrees - table[i]) / (table[i + 1] - table[i]))

static func _log_lerp(a: float, b: float, t: float) -> float:
	# Preserve original texels exactly at LUT nodes, including zeros.
	if t <= 0.0: return a
	if t >= 1.0: return b
	if a == 0.0 and b == 0.0: return 0.0
	return exp(lerpf(log(maxf(a, 1e-12)), log(maxf(b, 1e-12)), t))

## Returns two linear RGBF Images, normalized direction and linear RGB
## direct-sun transmittance. Invalid or below-model-range directions return {}.
static func sample(direction: Vector3) -> Dictionary:
	var sun := _unit_sun(direction)
	if sun == Vector3.ZERO or rad_to_deg(asin(clampf(sun.y, -1.0, 1.0))) < MIN_SUN_DEGREES - 0.0001:
		return {}
	var table := _get_table()
	if table.is_empty():
		return {}
	var row := _row(table, sun)
	var images: Array[Image] = []
	for part in range(2):
		var values := PackedFloat32Array()
		values.resize(PART_FLOATS)
		var p := SUNS + (int(row.x) * 2 + part) * PART_FLOATS
		for k in range(PART_FLOATS):
			values[k] = _log_lerp(table[p + k], table[p + k + 2 * PART_FLOATS], row.y)
		var image := Image.create_from_data(WIDTH, HEIGHT, false, Image.FORMAT_RGBF, values.to_byte_array())
		if image == null or image.is_empty():
			return {}
		images.append(image)
	var c := SUNS + SUNS * 2 * PART_FLOATS + int(row.x) * 3
	var transmittance := Color(lerpf(table[c], table[c + 3], row.y), lerpf(table[c + 1], table[c + 4], row.y), lerpf(table[c + 2], table[c + 5], row.y), 1.0)
	return {"air": images[0], "haze": images[1], "sun_dir": sun, "sun_transmittance": transmittance}

static func _usable_texture(value: Variant) -> bool:
	return value is ImageTexture and value.get_width() == WIDTH and value.get_height() == HEIGHT and value.get_format() == Image.FORMAT_RGBF and not value.has_mipmaps()

## Update an existing factory material without replacing its texture resources
## each time. Angle changes outside the model range leave it unchanged.
static func apply(material: ShaderMaterial, direction: Vector3) -> bool:
	if material == null or material.shader != SKY_SHADER:
		return false
	var sun := _unit_sun(direction)
	if sun == Vector3.ZERO or rad_to_deg(asin(clampf(sun.y, -1.0, 1.0))) < MIN_SUN_DEGREES - 0.0001:
		return false
	var old_dir: Variant = material.get_shader_parameter("sun_dir")
	var old_air: Variant = material.get_shader_parameter("air")
	var old_haze: Variant = material.get_shader_parameter("haze")
	# At fixed solar elevation the table stays the same as the azimuth changes.
	if old_dir is Vector3 and _usable_texture(old_air) and _usable_texture(old_haze) and is_equal_approx(old_dir.y, sun.y):
		material.set_shader_parameter("sun_dir", sun)
		return true
	var data := sample(sun)
	if data.is_empty():
		return false
	for key in ["air", "haze"]:
		var texture: Variant = material.get_shader_parameter(key)
		if _usable_texture(texture):
			texture.update(data[key])
		else:
			texture = ImageTexture.create_from_image(data[key])
			if texture == null:
				return false
			material.set_shader_parameter(key, texture)
	material.set_shader_parameter("sun_dir", data.sun_dir)
	return true

## Create an independent ShaderMaterial ready to assign to Sky.sky_material.
## Does not alter an Environment, a DirectionalLight3D, or global settings.
static func create_material(direction: Vector3, exposure: float = 10.0, haze_amount: float = 1.0) -> ShaderMaterial:
	if not is_finite(exposure) or not is_finite(haze_amount) or exposure < 0.0 or haze_amount < 0.0:
		return null
	var material := ShaderMaterial.new()
	material.shader = SKY_SHADER
	material.set_shader_parameter("sun_dir", Vector3.UP)
	material.set_shader_parameter("exposure", exposure)
	material.set_shader_parameter("haze_amount", haze_amount)
	return material if apply(material, direction) else null
