extends Node3D
## Measures how bright a white matt surface gets in the light of windows, in linear numbers.
## Reads jobs.json: {"lights": [{"at", "x", "y", "size", "energy", "color", "texture", "range"}], "views": [{"name", "at", "x", "y", "size", "pixels"}]}
## x and y are the axes along width and height, so that x cross y points to the side that is lit or seen.

func _ready() -> void:
	var job: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://out/jobs.json"))
	ProjectSettings.set_setting("rendering/mathdot/correct_area_light_pictures", job.get("correct", false))
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	for l in job.lights:
		var light := AreaLight3D.new()
		light.transform = _facing(l, -1.0)
		light.area_size = Vector2(l.size[0], l.size[1])
		light.area_normalize_energy = false
		light.area_attenuation = l.get("attenuation", 2.0)
		light.area_range = l.range
		light.light_energy = l.energy
		light.light_color = Color(l.color[0], l.color[1], l.color[2]).linear_to_srgb()
		light.shadow_enabled = l.get("shadow", false)
		if l.has("texture"):
			light.area_texture = ImageTexture.create_from_image(Image.load_from_file("res://out/" + l.texture))
		add_child(light)
	for b in job.get("boxes", []):
		var box := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = Vector3(b.size[0], b.size[1], b.size[2])
		box.mesh = mesh
		box.position = Vector3(b.at[0], b.at[1], b.at[2])
		box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(box)
	var white := StandardMaterial3D.new()
	white.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
	white.metallic_specular = 0.0
	white.roughness = 1.0
	for v in job.views:
		var viewport := SubViewport.new()
		viewport.size = Vector2i(v.pixels[0], v.pixels[1])
		viewport.use_hdr_2d = true
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(viewport)
		var plane := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(v.size[0], v.size[1])
		plane.mesh = quad
		plane.material_override = white
		plane.transform = _facing(v, 1.0)
		plane.layers = 2 + 1024
		plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = v.size[1]
		camera.transform = plane.transform.translated_local(Vector3(0, 0, 0.05))
		camera.near = 0.01
		camera.far = 0.1
		viewport.add_child(camera)
		viewport.add_child(plane)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		image.convert(Image.FORMAT_RGBF)
		var file := FileAccess.open("res://out/%s.f32" % v.name, FileAccess.WRITE)
		file.store_buffer(image.get_data())
		file.close()
		viewport.free()
	get_tree().quit()


func _facing(at: Dictionary, side: float) -> Transform3D:
	var x := Vector3(at.x[0], at.x[1], at.x[2])
	var y := Vector3(at.y[0], at.y[1], at.y[2])
	return Transform3D(Basis(x * side, y, x.cross(y) * side), Vector3(at.at[0], at.at[1], at.at[2]))
