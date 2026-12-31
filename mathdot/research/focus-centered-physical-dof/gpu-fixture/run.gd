extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String)->void:
	if not ok:failures.append(label)
func _initialize()->void:call_deferred("_run")
func finish(info: Dictionary)->void:
	info["failures"]=failures
	print("PHYSICAL_DOF_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _run()->void:
	var rows: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(rows)!=TYPE_ARRAY or rows.size()!=326:
		check(false,"fixture malformed");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:
		check(false,"shader unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp);var pipeline:=rd.compute_pipeline_create(shader)
	if not shader.is_valid() or not pipeline.is_valid():
		check(false,"native pipeline unsupported");rd.free();finish({});return
	var count:=int(rows.size());var b:=PackedByteArray();b.resize(count*64)
	var depth:=PackedByteArray();depth.resize(count*4)
	var input_status: Array[int]=[]
	for i in range(count):
		var row: Dictionary=rows[i];var off:=i*64
		depth.encode_float(i*4,float(row.r))
		for j in range(4):b.encode_float(off+j*4,float(row.params[j]))
		for j in range(3):b.encode_float(off+16+j*4,float(row.root[j]))
		b.encode_float(off+32,1.0 if row.near else 0.0);b.encode_float(off+36,1.0 if row.far else 0.0)
		b.encode_float(off+40,float(row.mode))
		for j in range(2):b.encode_float(off+48+j*4,float(row.affine[j]))
		input_status.append(int(row.status))
	var ib:=rd.storage_buffer_create(b.size(),b);var ob:=rd.storage_buffer_create(count*32)
	var df:=RDTextureFormat.new()
	df.width=count;df.height=1;df.depth=1;df.array_layers=1;df.mipmaps=1
	df.format=RenderingDevice.DATA_FORMAT_R32_SFLOAT;df.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	df.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var dt:=rd.texture_create(df,RDTextureView.new(),[depth])
	var hf:=RDTextureFormat.new()
	hf.width=count;hf.height=1;hf.depth=1;hf.array_layers=1;hf.mipmaps=1
	hf.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT;hf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	hf.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	var ht:=rd.texture_create(hf,RDTextureView.new())
	var state:=RDSamplerState.new()
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST;state.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	var sampler:=rd.sampler_create(state)
	check(ib.is_valid() and ob.is_valid() and dt.is_valid() and ht.is_valid() and sampler.is_valid(),"native texture and buffers")
	if not failures.is_empty():
		rd.free();finish({});return
	var us: Array[RDUniform]=[]
	for k in range(4):
		var a:=RDUniform.new();a.binding=k
		if k==2:
			a.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;a.add_id(sampler);a.add_id(dt)
		elif k==3:
			a.uniform_type=RenderingDevice.UNIFORM_TYPE_IMAGE;a.add_id(ht)
		else:
			a.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;a.add_id(ib if k==0 else ob)
		us.append(a)
	var st:=rd.uniform_set_create(us,shader,0)
	var pc:=PackedByteArray();pc.resize(4);pc.encode_u32(0,count)
	var cl:=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipeline);rd.compute_list_bind_uniform_set(cl,st,0)
	rd.compute_list_set_push_constant(cl,pc,pc.size());rd.compute_list_dispatch(cl,ceili(count/64.0),1,1)
	rd.compute_list_end();rd.submit();rd.sync()
	var d:=rd.buffer_get_data(ob);var half:=rd.texture_get_data(ht,0)
	check(d.size()==count*32 and half.size()==count*8,"readback sizes")
	var accepted:=0;var refused:=0;var overflow:=0;var old_nonfinite:=0;var half_different:=0
	var maxerr:=0.0;var max_visible:=0.0;var group: Dictionary={}
	for i in range(count):
		var row: Dictionary=rows[i];var off:=i*32;var status:=int(d.decode_float(off+20));var chosen:=d.decode_float(off+16)
		check(status==input_status[i],"status %d"%i)
		check(d.decode_u32(off+28)==depth.decode_u32(i*4),"R32 sample exact %d"%i)
		var old:=d.decode_float(off);old_nonfinite+=0 if is_finite(old) else 1
		if status==1:
			accepted+=1
			var ref:=float(row.ref);var error:=absf(chosen-ref)
			check(is_finite(chosen) and error<=maxf(0.0001,absf(ref)*0.0000004),"split arithmetic %d"%i)
			check((chosen>=0.0 if ref>0.0 else chosen<=0.0) or absf(ref)<0.0000001,"physical sign %d"%i)
			maxerr=maxf(maxerr,error)
			if absf(ref)<=32.0:max_visible=maxf(max_visible,error)
			var stored:=half.decode_half(i*8+6)
			check(is_finite(stored),"finite RGBA16F output %d"%i)
			var actual_bits:=half.decode_u16(i*8+6);var expected_bits:=int(row.half_bits)
			var delta:=absi(actual_bits-expected_bits)
			if (actual_bits&32767)==0 and (expected_bits&32767)==0:delta=0
			half_different+=1 if delta>0 else 0
			check(delta<=1,"half rounding within one code %d"%i)
		else:
			refused+=1;overflow+=1 if status==2 else 0
			check(d.decode_float(off+24)==1.0,"fallback source exact bits %d"%i)
		var key:=str(row.label)
		if not group.has(key):group[key]={"rows":0,"accepted":0,"old_nonfinite":0}
		group[key]["rows"]+=1;group[key]["accepted"]+=1 if status==1 else 0
		group[key]["old_nonfinite"]+=0 if is_finite(old) else 1
	check(accepted==272 and refused==54 and overflow==36,"expected scope counts")
	check(max_visible<0.0001,"visible range precision")
	rd.free_rid(st);rd.free_rid(dt);rd.free_rid(ht);rd.free_rid(sampler);rd.free_rid(ib);rd.free_rid(ob);rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"accepted":accepted,"refused":refused,"overflow_refused":overflow,"source_nonfinite_telemetry":old_nonfinite,"max_raw_error":maxerr,"max_visible_raw_error":max_visible,"half_code_difference_telemetry":half_different,"groups":group})
