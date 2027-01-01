extends SceneTree
# Future actual-GPU parity runner; not a timing benchmark.
# Run with an RD-backed renderer and explicit user PC authorization, NOT on a dummy headless renderer.
func srgb_encode(x:float)->float:
	return 12.92*x if x<=0.0031308 else 1.055*pow(x,1.0/2.4)-0.055

func make_texture_data(d:Vector3i,mode:String,fmt:String)->PackedByteArray:
	var bpc:int=4 if fmt=="float32" else (2 if fmt=="half" else 1)
	var data=PackedByteArray()
	data.resize(d.x*d.y*d.z*4*bpc)
	var rng=RandomNumberGenerator.new()
	rng.seed=5284901
	for z in range(d.z):
		for y in range(d.y):
			for x in range(d.x):
				var c=Vector3((x+0.5)/d.x,(y+0.5)/d.y,(z+0.5)/d.z)
				if mode=="random":
					c=Vector3(rng.randf(),rng.randf(),rng.randf())
				else:
					var h=maxf(c.x,maxf(c.y,c.z))
					c=Vector3(c.x+0.37*(h-c.x),c.y+0.22*(h-c.y),c.z+0.46*(h-c.z))
				var j:int=4*bpc*(x+d.x*(y+d.y*z))
				for k in range(4):
					var v:float=c[k] if k<3 else 1.0
					var off:int=j+k*bpc
					if fmt=="float32": data.encode_float(off,v)
					elif fmt=="half": data.encode_half(off,v)
					else: data[off]=clampi(roundi(255.0*(srgb_encode(v) if fmt=="srgb8" and k<3 else v)),0,255)
	return data

func make_inputs(d:Vector3i)->PackedFloat32Array:
	var rng=RandomNumberGenerator.new()
	rng.seed=941780
	var a=PackedFloat32Array()
	for i in range(2048):
		var c=Vector3(rng.randf(),rng.randf(),rng.randf())
		if i%8==0: c=Vector3(0,c.y,1)
		elif i%8==1: c=Vector3(c.x,c.x,c.x)
		elif i%8==2: c=Vector3((floor(c.x*d.x)+0.5)/d.x,(floor(c.y*d.y)+0.5)/d.y,(floor(c.z*d.z)+0.5)/d.z)
		elif i%8==3: c=Vector3(1,1,1) if i%16==3 else Vector3.ZERO
		elif i%8==4:
			var q=(floor(c.x*maxi(1,d.x-1))+0.5)/d.x
			c=Vector3(q,q,clampf(q+0.00001,0,1))
		a.append_array(PackedFloat32Array([c.x,c.y,c.z,1.0]))
	return a

func uniform(kind:int,binding:int,ids:Array[RID])->RDUniform:
	var u=RDUniform.new()
	u.uniform_type=kind
	u.binding=binding
	for rid in ids: u.add_id(rid)
	return u

func _initialize():
	var rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		push_error("No local RenderingDevice; do not substitute a dummy/CPU sampler for the GPU acceptance test.")
		quit(2)
		return
	var source=RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://tetra_pair.glsl").replace("#[compute]\n","")
	var spirv=rd.shader_compile_spirv_from_source(source)
	var err=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		push_error(err)
		rd.free()
		quit(3)
		return
	var sh=rd.shader_create_from_spirv(spirv)
	if not sh.is_valid():
		push_error("Shader creation failed")
		rd.free()
		quit(3)
		return
	var pipe=rd.compute_pipeline_create(sh)
	if not pipe.is_valid():
		push_error("Pipeline creation failed")
		rd.free_rid(sh)
		rd.free()
		quit(3)
		return
	var ss=RDSamplerState.new()
	ss.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	ss.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	ss.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	ss.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	ss.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	ss.repeat_w=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var sampler=rd.sampler_create(ss)
	var formats:Dictionary={"unorm8":RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM,"srgb8":RenderingDevice.DATA_FORMAT_R8G8B8A8_SRGB,"half":RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT}
	# Explicitly include float32 only after confirming the device supports linear sampling of it.
	if "--include-rgba32f" in OS.get_cmdline_user_args(): formats["float32"]=RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT
	var failures:int=0
	for name in formats:
		var usage=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
		if not rd.texture_is_format_supported_for_usage(formats[name],usage):
			print(JSON.stringify({"status":"unsupported_format","format":name}))
			continue
		for d in [Vector3i(1,7,4),Vector3i(3,5,7),Vector3i(17,17,17),Vector3i(33,33,33)]:
			for mode in ["random","order_max"]:
				var data=make_texture_data(d,mode,name)
				var tf=RDTextureFormat.new()
				tf.format=formats[name]
				tf.texture_type=RenderingDevice.TEXTURE_TYPE_3D
				tf.width=d.x
				tf.height=d.y
				tf.depth=d.z
				tf.array_layers=1
				tf.mipmaps=1
				tf.usage_bits=usage
				var tex=rd.texture_create(tf,RDTextureView.new(),[data])
				if not tex.is_valid():
					print(JSON.stringify({"status":"texture_create_refused","format":name,"dims":[d.x,d.y,d.z],"mode":mode}))
					failures+=1
					continue
				var ins=make_inputs(d).to_byte_array()
				var count:int=ins.size()/16
				var ib=rd.storage_buffer_create(ins.size(),ins)
				var ob=rd.storage_buffer_create(count*3*16)
				var u0=uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[sampler,tex])
				var u1=uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,1,[ib])
				var u2=uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[ob])
				var us=rd.uniform_set_create([u0,u1,u2],sh,0)
				if not us.is_valid():
					print(JSON.stringify({"status":"uniform_refused","format":name,"dims":[d.x,d.y,d.z],"mode":mode}))
					failures+=1
					for rid in [ob,ib,tex]: rd.free_rid(rid)
					continue
				var list=rd.compute_list_begin()
				rd.compute_list_bind_compute_pipeline(list,pipe)
				rd.compute_list_bind_uniform_set(list,us,0)
				var push=PackedInt32Array([count,0,0,0]).to_byte_array()
				rd.compute_list_set_push_constant(list,push,push.size())
				rd.compute_list_dispatch(list,(count+63)/64,1,1)
				rd.compute_list_end()
				rd.submit()
				rd.sync()
				var out=rd.buffer_get_data(ob)
				if out.size()!=count*3*16: failures+=1
				print(JSON.stringify({"status":"ok","format":name,"dims":[d.x,d.y,d.z],"mode":mode,"count":count,"texture_bytes":Marshalls.raw_to_base64(data),"input_bytes":Marshalls.raw_to_base64(ins),"output_bytes":Marshalls.raw_to_base64(out)}))
				for rid in [us,ob,ib,tex]: rd.free_rid(rid)
	for rid in [sampler,pipe,sh]: rd.free_rid(rid)
	print(JSON.stringify({"status":"complete","failures":failures,"engine":Engine.get_version_info(),"adapter":RenderingServer.get_video_adapter_name()}))
	rd.free()
	quit(0 if failures==0 else 1)
