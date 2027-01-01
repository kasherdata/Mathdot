@tool
extends RefCounted
## Explicit material semantic adapter. Ordinary material only unless optional class exists.
var last_error := ""

func flipped_normal(source: Texture2D) -> ImageTexture:
	if source == null:
		return null
	var image := source.get_image()
	if image==null or image.is_empty():
		return null
	image=image.duplicate()
	if image.is_compressed() and image.decompress()!=OK:
		return null
	image.convert(Image.FORMAT_RGBA8)
	for y in image.get_height():
		for x in image.get_width():
			var c:=image.get_pixel(x,y)
			c.g=1.0-c.g
			image.set_pixel(x,y,c)
	if image.has_mipmaps():
		image.clear_mipmaps()
		image.generate_mipmaps(true)
	return ImageTexture.create_from_image(image)

func make_material(spec: Dictionary) -> Material:
	last_error=""
	var m := StandardMaterial3D.new()
	var role := str(spec.get("role","cloth"))
	m.albedo_color=spec.get("color",Color.WHITE)
	m.albedo_texture=spec.get("base_color")
	m.roughness=clampf(float(spec.get("roughness",0.6)),0,1)
	m.metallic=clampf(float(spec.get("metallic",0)),0,1)
	if spec.has("roughness_texture"):
		m.roughness_texture=spec.roughness_texture
		m.roughness_texture_channel=int(spec.get("roughness_channel",BaseMaterial3D.TEXTURE_CHANNEL_GREEN))
	if spec.has("metallic_texture"):
		m.metallic_texture=spec.metallic_texture
		m.metallic_texture_channel=int(spec.get("metallic_channel",BaseMaterial3D.TEXTURE_CHANNEL_BLUE))
	if spec.has("occlusion_texture"):
		m.ao_enabled=true
		m.ao_texture=spec.occlusion_texture
		m.ao_texture_channel=int(spec.get("occlusion_channel",BaseMaterial3D.TEXTURE_CHANNEL_RED))
	if spec.has("normal"):
		var tex: Texture2D=spec.normal
		if spec.get("normal_y_down",false):
			tex=flipped_normal(tex)
		if tex==null:
			last_error="Normal texture unavailable for "+role
			return null
		m.normal_enabled=true
		m.normal_texture=tex
	if role in ["hair","brows","lashes","fuzz","beard"]:
		m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold=clampf(float(spec.get("alpha_threshold",0.3)),0,1)
		m.cull_mode=BaseMaterial3D.CULL_DISABLED
	var property_names: Dictionary={}
	for item in m.get_property_list():
		property_names[str(item.name)]=true
	var optional: Dictionary=spec.get("native_properties",{})
	for key in optional:
		if not property_names.has(key):
			last_error="Optional material property unavailable: "+str(key)
			continue
		m.set(key,optional[key])
	if role=="eyes" and spec.get("use_optional_eye",false) and ClassDB.class_exists("MathdotEyeMaterial"):
		# Only explicitly authored, known property mappings; no guessed API or renderer writes.
		var candidate=ClassDB.instantiate("MathdotEyeMaterial")
		if candidate is Material:
			var names: Dictionary={}
			for item in candidate.get_property_list():
				names[str(item.name)]=true
			var overrides: Dictionary=spec.get("eye_properties",{})
			for key in overrides:
				if not names.has(key):
					last_error="Unknown optional eye property: "+str(key)
					return m
			for key in overrides:
				candidate.set(key,overrides[key])
			if not overrides.is_empty():
				return candidate
	return m

func apply_surface_materials(instance: MeshInstance3D, specs: Array) -> bool:
	if instance==null or instance.mesh==null or specs.size()!=instance.mesh.get_surface_count():
		last_error="Expected one explicit material description per mesh surface"
		return false
	var materials: Array[Material]=[]
	for spec in specs:
		var m=make_material(spec)
		if m==null:
			return false
		materials.append(m)
	for i in materials.size():
		instance.set_surface_override_material(i,materials[i])
	return true

