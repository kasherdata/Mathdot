extends SceneTree
func _initialize():
	call_deferred("run")
func save(path:String,bytes:PackedByteArray):
	var f=FileAccess.open(path,FileAccess.WRITE);f.store_buffer(bytes);f.close()
func run():
	var args=OS.get_cmdline_user_args()
	if args.size()!=3 or RenderingServer.get_current_rendering_driver_name()!="vulkan" or DisplayServer.get_name()=="headless":
		printerr("args: shader dir, physical Vulkan required");quit(2);return
	var dir=args[1];var data=[[],[],[],[],[]]
	for i in range(4):
		var s=str(i);var base8=FileAccess.get_file_as_bytes(dir.path_join("base-r8-"+s+".bin"));var baseh=FileAccess.get_file_as_bytes(dir.path_join("base-rh-"+s+".bin"))
		if base8.size()!=1024 or baseh.size()!=2048:
			printerr("bad base size");quit(2);return
		var i8=Image.create_from_data(32,32,false,Image.FORMAT_R8,base8);var ih=Image.create_from_data(32,32,false,Image.FORMAT_RH,baseh)
		if i8.generate_mipmaps()!=OK or ih.generate_mipmaps()!=OK or i8.get_mipmap_count()!=5 or ih.get_mipmap_count()!=5:
			printerr("mip generation failed");quit(2);return
		var native8=i8.get_data();var nativeh=ih.get_data();save(dir.path_join("native-r8-"+s+".bin"),native8);save(dir.path_join("native-rh-"+s+".bin"),nativeh)
		data[0].append(FileAccess.get_file_as_bytes(dir.path_join("manual-r8-"+s+".bin")));data[1].append(native8);data[2].append(FileAccess.get_file_as_bytes(dir.path_join("manual-rh-"+s+".bin")));data[3].append(nativeh);data[4].append(FileAccess.get_file_as_bytes(dir.path_join("wrong-srgb-"+s+".bin")))
	var rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		printerr("No actual local RD");quit(2);return
	var ss=RDShaderSource.new();ss.source_compute=FileAccess.get_file_as_string(args[0]);var sp=rd.shader_compile_spirv_from_source(ss);var ce=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if ce!="":
		printerr(ce);quit(2);return
	var shader=rd.shader_create_from_spirv(sp);var pipe=rd.compute_pipeline_create(shader)
	var input=FileAccess.get_file_as_bytes(dir.path_join("query.bin" if args[2]=="validate" else "query-timing.bin"));var count=int(input.size()/16)
	if count!=(4096 if args[2]=="validate" else 262144):
		printerr("bad query count");quit(2);return
	var ib=rd.storage_buffer_create(input.size(),input);var ob=rd.storage_buffer_create(count*32)
	var u0=RDUniform.new();u0.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u0.binding=0;u0.add_id(ib)
	var u1=RDUniform.new();u1.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u1.binding=1;u1.add_id(ob)
	var uniforms:Array[RDUniform]=[u0,u1]
	var sampler=RDSamplerState.new();sampler.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;sampler.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;sampler.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;sampler.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT;sampler.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT;sampler.min_lod=0.;sampler.max_lod=5.;var sr=rd.sampler_create(sampler)
	var formats=[RenderingDevice.DATA_FORMAT_R8_UNORM,RenderingDevice.DATA_FORMAT_R8_UNORM,RenderingDevice.DATA_FORMAT_R16_SFLOAT,RenderingDevice.DATA_FORMAT_R16_SFLOAT,RenderingDevice.DATA_FORMAT_R8G8B8A8_SRGB];var sizes=[1365,1365,2730,2730,5460];var textures:Array[RID]=[]
	for i in range(5):
		var tf=RDTextureFormat.new();tf.format=formats[i];tf.width=32;tf.height=32;tf.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY;tf.array_layers=4;tf.mipmaps=6;tf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
		var layers:Array[PackedByteArray]=[]
		for layer in data[i]:
			if layer.size()!=sizes[i]:
				printerr("bad mip byte size");quit(2);return
			layers.append(layer)
		var tex=rd.texture_create(tf,RDTextureView.new(),layers)
		if not tex.is_valid():
			printerr("texture allocation failed ",i);quit(2);return
		textures.append(tex);var u=RDUniform.new();u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;u.binding=i+2;u.add_id(sr);u.add_id(tex);uniforms.append(u)
	var us=rd.uniform_set_create(uniforms,shader,0)
	if not us.is_valid() or not pipe.is_valid():
		printerr("bad uniform/pipeline");quit(2);return
	var push=PackedByteArray();push.resize(16);push.encode_u32(0,count)
	var records:Dictionary={}
	if args[2]=="validate":
		push.encode_u32(4,0)
		var cl=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,us,0);rd.compute_list_set_push_constant(cl,push,16);rd.compute_list_dispatch(cl,ceili(float(count)/64.),1,1);rd.compute_list_end();rd.submit();rd.sync()
		save(dir.path_join("gpu-mask-precise-po2.bin"),rd.buffer_get_data(ob))
	else:
		for mode in [1,2,3]:
			var q:=PackedFloat64Array()
			for i in 2:
				push.encode_u32(4,mode)
				var cl=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,us,0);rd.compute_list_set_push_constant(cl,push,16);rd.compute_list_dispatch(cl,ceili(float(count)/64.),1,1);rd.compute_list_end();rd.submit();rd.sync()
			records[str(mode)]=[]
		for i in range(18):
			for j in range(3):
				var mode:=(i+j)%3+1
				push.encode_u32(4,mode)
				var t:=Time.get_ticks_usec()
				var cl=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,us,0);rd.compute_list_set_push_constant(cl,push,16);rd.compute_list_dispatch(cl,ceili(float(count)/64.),1,1);rd.compute_list_end();rd.submit();rd.sync()
				records[str(mode)].append((Time.get_ticks_usec()-t)/1000.0)
		print("MASK_PRECISION_TIMING="+JSON.stringify({"count":count,"device":rd.get_device_name(),"records":records}))
	for rid in [us,pipe,ib,ob,sr,shader]:rd.free_rid(rid)
	for tex in textures:rd.free_rid(tex)
	rd.free();quit()
