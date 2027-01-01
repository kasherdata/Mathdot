extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String)->void:
	if not ok:failures.append(label)
func _initialize()->void:call_deferred("_run")
func finish(info: Dictionary)->void:
	info["failures"]=failures
	print("HG_PHASE_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _run()->void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or f.rows.size()!=1149 or f.layers.size()!=7:
		check(false,"fixture malformed");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:
		check(false,"shader unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():check(false,"native shader unsupported");rd.free();finish({});return
	var pipeline:=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():check(false,"native pipeline unsupported");rd.free();finish({});return
	var n:=int(f.rows.size());var lay_count:=int(f.layers.size());var input:=PackedByteArray();input.resize(n*64)
	for i in range(n):
		var r: Dictionary=f.rows[i];var off:=i*64
		for j in range(3):
			input.encode_float(off+j*4,float(r.s[j]));input.encode_float(off+16+j*4,float(r.v[j]))
		for j in range(4):input.encode_float(off+32+j*4,float([r.g,r.alpha,r.layer,r.mode][j]))
		input.encode_float(off+48,float(r.revision))
	var layer_data:=PackedByteArray();layer_data.resize(lay_count*32);var bytes: Array[PackedByteArray]=[]
	for i in range(lay_count):
		var q: Dictionary=f.layers[i];var off:=i*32
		for j in range(4):layer_data.encode_float(off+j*4,float([q.a,q.alpha,q.lo,q.span][j]))
		for j in range(3):layer_data.encode_float(off+16+j*4,float([q.edge_lo,q.edge_hi,q.revision][j]))
		bytes.append(String(q.hex).hex_decode())
	var ib:=rd.storage_buffer_create(input.size(),input);var ob:=rd.storage_buffer_create(n*32);var lb:=rd.storage_buffer_create(layer_data.size(),layer_data)
	var tf:=RDTextureFormat.new()
	tf.width=512;tf.height=1;tf.depth=1;tf.array_layers=lay_count;tf.mipmaps=1
	tf.format=RenderingDevice.DATA_FORMAT_R16_UNORM;tf.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	tf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var tex:=rd.texture_create(tf,RDTextureView.new(),bytes)
	var st:=RDSamplerState.new();st.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;st.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	st.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE;st.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var samp:=rd.sampler_create(st)
	check(ib.is_valid() and ob.is_valid() and lb.is_valid() and tex.is_valid() and samp.is_valid(),"actual R16_UNORM format and buffers")
	if not failures.is_empty():rd.free();finish({});return
	var us: Array[RDUniform]=[]
	for i in range(4):
		var u:=RDUniform.new();u.binding=i
		if i==2:
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;u.add_id(samp);u.add_id(tex)
		else:
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id([ib,ob,lb][i if i<2 else 2])
		us.append(u)
	var setid:=rd.uniform_set_create(us,shader,0)
	check(setid.is_valid(),"native uniforms")
	if not failures.is_empty():rd.free();finish({});return
	var pc:=PackedByteArray();pc.resize(8);pc.encode_u32(0,n);pc.encode_u32(4,lay_count)
	var cl:=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipeline);rd.compute_list_bind_uniform_set(cl,setid,0)
	rd.compute_list_set_push_constant(cl,pc,pc.size());rd.compute_list_dispatch(cl,ceili(n/64.0),1,1);rd.compute_list_end();rd.submit();rd.sync()
	var d:=rd.buffer_get_data(ob)
	check(d.size()==n*32,"native output size")
	if not failures.is_empty():rd.free();finish({});return
	var npoint:=0;var ncap:=0;var refusals:=0;var old_bad:=0;var phase_above_half:=0
	var maxpoint:=0.0;var maxcap:=0.0;var maxmanual:=0.0;var maxfilter:=0.0;var family: Dictionary={}
	for i in range(n):
		var q: Dictionary=f.rows[i];var off:=i*32
		var accepted:=d.decode_float(off+16)==1.0;check(accepted==bool(q.valid),"metadata/endpoint admission %d"%i)
		if not accepted:
			refusals+=1
			check(d.decode_float(off)==0 and d.decode_float(off+4)==0 and d.decode_float(off+8)==0 and d.decode_float(off+12)==0,"refusal no evaluation %d"%i)
			continue
		var ref:=float(q.ref)
		if int(q.mode)==0:
			npoint+=1
			var old:=d.decode_float(off);var candidate:=d.decode_float(off+4);var cross_result:=d.decode_float(off+12)
			var er:=absf(candidate-ref)/ref;var ec:=absf(cross_result-ref)/ref
			check(is_finite(candidate) and candidate>0 and er<0.00003,"hybrid point parity to represented oracle %d"%i)
			check(is_finite(cross_result) and cross_result>0 and ec<0.00003,"compensated point reference %d"%i)
			maxpoint=maxf(maxpoint,er)
			var old_ok:=d.decode_float(off+20)==1.0
			old_bad+=0 if old_ok else 1;phase_above_half+=1 if d.decode_float(off+24)>0.5 else 0
			if absf(float(q.g))<=0.990001:
				check(old_ok and is_finite(old) and absf(old-ref)/ref<0.012,"ordinary source control %d"%i)
		else:
			ncap+=1;var sample_mass:=d.decode_float(off);var manual_mass:=d.decode_float(off+4)
			var err_actual:=absf(sample_mass-ref)/ref;var err_manual:=absf(manual_mass-ref)/ref
			check(is_finite(sample_mass) and sample_mass>0 and err_actual<0.01,"actual R16 cap lookup %d"%i)
			check(is_finite(manual_mass) and manual_mass>0 and err_manual<0.01,"manual R16 cap lookup %d"%i)
			var ferr:=absf(sample_mass-manual_mass)/ref
			check(ferr<0.007,"actual vs manual texture filtering %d"%i)
			maxcap=maxf(maxcap,err_actual);maxmanual=maxf(maxmanual,err_manual);maxfilter=maxf(maxfilter,ferr)
		var k:=str(q.label)
		if not family.has(k):family[k]=0
		family[k]+=1
	check(npoint==448 and ncap==672 and refusals==29,"scope counts")
	for rid in [setid,samp,tex,ib,ob,lb,pipeline,shader]:rd.free_rid(rid)
	rd.free()
	finish({"point_rows":npoint,"cap_rows":ncap,"refusals":refusals,"old_nonfinite_telemetry":old_bad,"phase_above_half_telemetry":phase_above_half,"max_point_relative":maxpoint,"max_cap_relative":maxcap,"max_manual_relative":maxmanual,"max_texture_vs_manual":maxfilter,"accepted_families":family})
