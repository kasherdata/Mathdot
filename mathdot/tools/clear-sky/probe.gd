extends SceneTree
const ClearSky = preload("clear_sky.gd")
const TableData = preload("sky_table_data.gd")

func fail(msg: String) -> void:
	printerr(msg)
	quit(1)

func direction(degrees: float, azimuth: float = 0.0) -> Vector3:
	var e := deg_to_rad(degrees)
	var a := deg_to_rad(azimuth)
	return Vector3(cos(e)*sin(a),sin(e),-cos(e)*cos(a))

func _initialize() -> void:
	var bytes: PackedByteArray = TableData.bytes()
	if bytes.size() != 60320:
		fail("table bytes")
		return
	var max_node_error := 0.0
	var fields := 0
	for i in range(26):
		var height := bytes.decode_float(i*4)
		var data := ClearSky.sample(direction(height))
		if data.is_empty():
			fail("table node sample missing: %s" % height)
			return
		for part in range(2):
			var img: Image = data["air" if part==0 else "haze"]
			if img.get_width()!=16 or img.get_height()!=6 or img.get_format()!=Image.FORMAT_RGBF:
				fail("bad image shape or format")
				return
			var values: PackedFloat32Array=img.get_data().to_float32_array()
			for k in range(values.size()):
				var reference := bytes.decode_float((26+(i*2+part)*288+k)*4)
				max_node_error = maxf(max_node_error,absf(values[k]-reference))
				fields += 1
	if max_node_error>2e-6:
		fail("table node error: %s" % max_node_error)
		return
	var d := direction(9.5, 23)
	var material := ClearSky.create_material(d)
	if material==null or material.shader==null:
		fail("factory failed")
		return
	var env := Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	env.sky.sky_material=material
	if env.sky.sky_material!=material:
		fail("sky assignment failed")
		return
	var tex_air: ImageTexture=material.get_shader_parameter("air")
	var tex_haze: ImageTexture=material.get_shader_parameter("haze")
	if tex_air==null or tex_haze==null or tex_air.get_size()!=Vector2(16,6) or tex_haze.get_size()!=Vector2(16,6):
		fail("missing material textures")
		return
	if not ClearSky.apply(material,direction(9.5,120)) or material.get_shader_parameter("air")!=tex_air or material.get_shader_parameter("haze")!=tex_haze:
		fail("azimuth update did not preserve textures")
		return
	if not ClearSky.apply(material,direction(-5.5,120)) or material.get_shader_parameter("air")!=tex_air:
		fail("elevation update failed or reallocated")
		return
	var prior:Vector3=material.get_shader_parameter("sun_dir")
	if ClearSky.apply(material,Vector3.ZERO) or ClearSky.apply(material,direction(-30.0)) or material.get_shader_parameter("sun_dir")!=prior:
		fail("invalid sun did not preserve material")
		return
	if ClearSky.create_material(Vector3.UP,-1.0)!=null or not ClearSky.sample(Vector3.ZERO).is_empty():
		fail("invalid material parameters")
		return
	var other:=ClearSky.create_material(Vector3.UP)
	if other==null or other.get_shader_parameter("air")==tex_air:
		fail("material textures shared")
		return
	var sun_data:=ClearSky.sample(direction(0.0))
	var transmittance:Color=sun_data.sun_transmittance
	if transmittance.r<=transmittance.b or transmittance.b<=0 or transmittance.r>1:
		fail("sun transmittance")
		return
	print("SKY API PASS: ",fields," node values, max error=",max_node_error,", native ShaderMaterial/Sky assignment and HDR texture reuse, invalid inputs transactional; twilight sun linear transmittance ",transmittance)
	quit(0)
