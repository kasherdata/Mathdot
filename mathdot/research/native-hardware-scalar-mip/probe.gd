extends SceneTree

const SHAPES = [Vector2i(32, 32), Vector2i(16, 64), Vector2i(1, 128), Vector2i(128, 8)]

func _initialize():
	call_deferred("run")

func fail(message: String):
	push_error(message)
	quit(2)

func save_bytes(path: String, data: PackedByteArray) -> bool:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return false
	f.store_buffer(data)
	f.close()
	return true

func run():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or DisplayServer.get_name() == "headless" or RenderingServer.get_current_rendering_driver_name() != "vulkan":
		fail("Actual Vulkan window and explicit synthetic fixture directory required")
		return
	if not ClassDB.class_exists("MathdotCoverageMask"):
		fail("MathdotCoverageMask missing")
		return
	var d := args[0]
	var vp := SubViewport.new()
	vp.size = Vector2i(64,64)
	vp.use_hdr_2d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.transparent_bg = false
	root.add_child(vp)
	var rect := ColorRect.new()
	rect.size = Vector2(64,64)
	var shader := Shader.new()
	shader.code = """shader_type canvas_item;
render_mode unshaded;
uniform sampler2D query_tex : filter_nearest, repeat_disable;
uniform sampler2D tex_a : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_b : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_c : filter_linear_mipmap, repeat_enable;
uniform sampler2D srgb_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform int pass_id;
void fragment() {
	vec4 q = texelFetch(query_tex, ivec2(FRAGCOORD.xy), 0);
	float a = textureLod(tex_a, q.xy, q.z).r;
	float b = textureLod(tex_b, q.xy, q.z).r;
	float c = textureLod(tex_c, q.xy, q.z).r;
	if (pass_id == 1) {
		b = textureLod(srgb_tex, q.xy, q.z).r;
	}
	COLOR = vec4(a,b,c,1.0);
}"""
	var mat := ShaderMaterial.new()
	mat.shader = shader
	rect.material = mat
	vp.add_child(rect)
	for k in range(SHAPES.size()):
		var shape: Vector2i = SHAPES[k]
		var base := FileAccess.get_file_as_bytes(d.path_join("base%d.bin" % k))
		var queries := FileAccess.get_file_as_bytes(d.path_join("query%d.bin" % k))
		if base.size() != shape.x*shape.y or queries.size() != 4096*16:
			fail("Unexpected input shape")
			return
		var r8 := Image.create_from_data(shape.x,shape.y,false,Image.FORMAT_R8,base)
		var rh := r8.duplicate() as Image
		rh.convert(Image.FORMAT_RH)
		if r8.generate_mipmaps() != OK or rh.generate_mipmaps() != OK:
			fail("Native mip generation failed")
			return
		var ex: Image = MathdotCoverageMask.prepare_linear(base,shape.x,shape.y)
		if ex == null or ex.get_format() != Image.FORMAT_RH or ex.get_mipmap_count() != rh.get_mipmap_count():
			fail("Coverage helper format/mip mismatch")
			return
		var packed := r8.get_data()
		var rgb := PackedByteArray()
		rgb.resize(packed.size()*4)
		for i in range(packed.size()):
			rgb[i*4]=packed[i]
			rgb[i*4+1]=packed[i]
			rgb[i*4+2]=packed[i]
			rgb[i*4+3]=255
		var rgba := Image.create_from_data(shape.x,shape.y,true,Image.FORMAT_RGBA8,rgb)
		if not save_bytes(d.path_join("r8%d.bin" % k),packed) or not save_bytes(d.path_join("rh%d.bin" % k),rh.get_data()) or not save_bytes(d.path_join("ex%d.bin" % k),ex.get_data()) or not save_bytes(d.path_join("rgba%d.bin" % k),rgba.get_data()):
			fail("Failed writing synthetic mip chain")
			return
		var qt := ImageTexture.create_from_image(Image.create_from_data(64,64,false,Image.FORMAT_RGBAF,queries))
		var t8 := ImageTexture.create_from_image(r8)
		var th := ImageTexture.create_from_image(rh)
		var te := ImageTexture.create_from_image(ex)
		var tc := ImageTexture.create_from_image(rgba)
		mat.set_shader_parameter("query_tex",qt)
		mat.set_shader_parameter("srgb_tex",tc)
		var channels := []
		for p in range(2):
			mat.set_shader_parameter("pass_id",p)
			mat.set_shader_parameter("tex_a",t8 if p==0 else tc)
			mat.set_shader_parameter("tex_b",th)
			mat.set_shader_parameter("tex_c",te if p==0 else t8)
			for i in range(20):
				await process_frame
				await RenderingServer.frame_post_draw
			var im := vp.get_texture().get_image()
			if im == null or im.get_size() != Vector2i(64,64) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
				fail("Expected native HDR RGBH/RGBAH readback, no substitute")
				return
			channels.append(3 if im.get_format()==Image.FORMAT_RGBH else 4)
			if not save_bytes(d.path_join("out%d-%d.bin" % [k,p]),im.get_data()):
				fail("Failed writing readback")
				return
		var f := FileAccess.open(d.path_join("meta%d.json" % k),FileAccess.WRITE)
		if f == null:
			fail("Failed metadata write")
			return
		f.store_string(JSON.stringify({"channels":channels,"device":RenderingServer.get_video_adapter_name()}))
		f.close()
	print("COVERAGE_HARDWARE_FIXTURE: 4 masks, 8 readbacks, 16384 distinct queries")
	quit(0)
