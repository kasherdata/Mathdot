extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1 or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("Actual Vulkan window context and fixture path required");quit(2);return
	if not ClassDB.class_exists("MathdotCoverageMask"):
		push_error("Coverage-mask type not registered");quit(2);return
	var d:String=args[0]
	var query:=FileAccess.get_file_as_bytes(d.path_join("query.bin"))
	if query.size()!=4096*16:
		quit(2);return
	var qt:=ImageTexture.create_from_image(Image.create_from_data(64,64,false,Image.FORMAT_RGBAF,query))
	var shapes:Array=JSON.parse_string(FileAccess.get_file_as_string(d.path_join("shapes.json")))
	var masks:Array[ImageTexture]=[]
	for i in range(4):
		var b:=FileAccess.get_file_as_bytes(d.path_join("base-r8-"+str(i)+".bin"))
		var img:Image=MathdotCoverageMask.prepare_linear(b,int(shapes[i][0]),int(shapes[i][1]))
		if img==null or img.get_data()!=FileAccess.get_file_as_bytes(d.path_join("manual-rh-"+str(i)+".bin")):
			push_error("native mask bytes mismatch");quit(2);return
		masks.append(ImageTexture.create_from_image(img))
	var vp:=SubViewport.new()
	vp.size=Vector2i(64,64);vp.use_hdr_2d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	vp.transparent_bg=false;root.add_child(vp)
	var rect:=ColorRect.new();rect.size=Vector2(64,64)
	var shader:=Shader.new()
	shader.code="shader_type canvas_item; render_mode unshaded;\nuniform sampler2D query_tex : filter_nearest, repeat_disable;\nuniform sampler2D mask0 : repeat_enable, filter_nearest_mipmap;\nuniform sampler2D mask1 : repeat_enable, filter_nearest_mipmap;\nuniform sampler2D mask2 : repeat_enable, filter_nearest_mipmap;\nuniform sampler2D mask3 : repeat_enable, filter_nearest_mipmap;\n"+MathdotCoverageMask.get_shader_code()+ "\nvoid fragment(){ vec4 q=texelFetch(query_tex,ivec2(FRAGCOORD.xy),0); highp float p=0.; int layer=int(q.w+0.5); if(layer==0){p=mathdot_coverage_mask_sample(mask0,q.xy,q.z);}else if(layer==1){p=mathdot_coverage_mask_sample(mask1,q.xy,q.z);}else if(layer==2){p=mathdot_coverage_mask_sample(mask2,q.xy,q.z);}else{p=mathdot_coverage_mask_sample(mask3,q.xy,q.z);} COLOR=vec4(p,p,p,1.); }"
	var mat:=ShaderMaterial.new();mat.shader=shader;mat.set_shader_parameter("query_tex",qt)
	for i in range(4):mat.set_shader_parameter("mask"+str(i),masks[i])
	rect.material=mat;vp.add_child(rect)
	for i in range(20):
		await process_frame;await RenderingServer.frame_post_draw
	var image:=vp.get_texture().get_image()
	if image==null or image.get_width()!=64 or image.get_height()!=64:
		push_error("incorrect render size");quit(2);return
	var out:=FileAccess.open(d.path_join("class-shader-output.bin"),FileAccess.WRITE)
	out.store_buffer(image.get_data());out.close()
	print("COVERAGE_SHADER_NATIVE="+JSON.stringify({"width":64,"height":64,"format":image.get_format(),"bytes":image.get_data().size(),"device":RenderingServer.get_video_adapter_name()}))
	quit(0)
