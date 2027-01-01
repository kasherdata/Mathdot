extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String)->void:
	if not ok:failures.append(label)
func _initialize()->void:call_deferred("_run")
func finish(info: Dictionary)->void:
	info["failures"]=failures
	print("SSR_NESTED_MIP_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func shader_for(rd: RenderingDevice,path: String)->RID:
	var source:=RDShaderSource.new();source.source_compute=FileAccess.get_file_as_string(path)
	var spirv:=rd.shader_compile_spirv_from_source(source)
	if spirv==null:
		check(false,"compile null "+path);return RID()
	var err:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);return RID()
	return rd.shader_create_from_spirv(spirv)
func uniform_for(k: int,typ: int,rids: Array[RID])->RDUniform:
	var u:=RDUniform.new();u.binding=k;u.uniform_type=typ
	for id in rids:u.add_id(id)
	return u
func dispatch(rd: RenderingDevice,pipe: RID,setid: RID,count: int)->void:
	var pc:=PackedByteArray();pc.resize(4);pc.encode_u32(0,count)
	var cl:=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,setid,0)
	rd.compute_list_set_push_constant(cl,pc,pc.size());rd.compute_list_dispatch(cl,ceili(count/64.0),1,1);rd.compute_list_end();rd.submit();rd.sync()
func _run()->void:
	var fixture: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(fixture)!=TYPE_ARRAY or fixture.size()!=656:
		check(false,"fixture malformed");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var es:=shader_for(rd,"res://encode.glsl");var ds:=shader_for(rd,"res://decode.glsl")
	if not es.is_valid() or not ds.is_valid():
		rd.free();finish({});return
	var ep:=rd.compute_pipeline_create(es);var dp:=rd.compute_pipeline_create(ds)
	check(ep.is_valid() and dp.is_valid(),"native pipelines")
	var n:=int(fixture.size())
	var meta:=PackedByteArray();meta.resize(n*32)
	var consumer:=PackedByteArray();consumer.resize(n*48)
	var normal_bytes:=PackedByteArray();normal_bytes.resize(n*4)
	for i in range(n):
		var row: Dictionary=fixture[i];var off:=i*32
		for k in range(4):meta.encode_float(off+k*4,float([row.h,row.W,row.m,row.scale][k]))
		for k in range(4):meta.encode_float(off+16+k*4,float([row.H,row.k,i+1,row.bound][k]))
		for k in range(4):
			consumer.encode_float(i*48+k*4,float([row.scale,i+1,row.W,row.H][k]))
			consumer.encode_float(i*48+16+k*4,float([row.scale,i+1,row.W,row.H][k]))
			consumer.encode_float(i*48+32+k*4,float([14.0 if row.scale==7.0 else 7.0,i+2,row.W+1,row.H][k]))
		normal_bytes[i*4]=128;normal_bytes[i*4+1]=128;normal_bytes[i*4+2]=255;normal_bytes[i*4+3]=int(row.code)
	var cb:=rd.storage_buffer_create(consumer.size(),consumer);var mb:=rd.storage_buffer_create(meta.size(),meta);var eb:=rd.storage_buffer_create(n*32);var db:=rd.storage_buffer_create(n*32)
	var nf:=RDTextureFormat.new()
	nf.width=n;nf.height=1;nf.depth=1;nf.array_layers=1;nf.mipmaps=1
	nf.format=RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM;nf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	nf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var nt:=rd.texture_create(nf,RDTextureView.new(),[normal_bytes])
	var lf:=RDTextureFormat.new()
	lf.width=n;lf.height=3;lf.depth=1;lf.array_layers=1;lf.mipmaps=1
	lf.format=RenderingDevice.DATA_FORMAT_R8_UNORM;lf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	lf.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	var lt:=rd.texture_create(lf,RDTextureView.new())
	var ss:=RDSamplerState.new();ss.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST;ss.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	ss.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE;ss.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var samp:=rd.sampler_create(ss)
	check(cb.is_valid() and mb.is_valid() and eb.is_valid() and db.is_valid() and nt.is_valid() and lt.is_valid() and samp.is_valid(),"native UNORM textures/buffers")
	if not failures.is_empty():
		rd.free();finish({});return
	var eu: Array[RDUniform]=[uniform_for(0,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[mb]),uniform_for(1,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[eb]),uniform_for(2,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,nt]),uniform_for(3,RenderingDevice.UNIFORM_TYPE_IMAGE,[lt])]
	var du: Array[RDUniform]=[uniform_for(0,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[mb]),uniform_for(1,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[db]),uniform_for(2,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,lt]),uniform_for(3,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[cb])]
	var eset:=rd.uniform_set_create(eu,es,0);var dset:=rd.uniform_set_create(du,ds,0)
	check(eset.is_valid() and dset.is_valid(),"native uniform sets")
	if not failures.is_empty():
		rd.free();finish({});return
	dispatch(rd,ep,eset,n);dispatch(rd,dp,dset,n)
	var enc:=rd.buffer_get_data(eb);var dec:=rd.buffer_get_data(db);var bytes:=rd.texture_get_data(lt,0)
	check(enc.size()==n*32 and dec.size()==n*32 and bytes.size()==n*3,"readback sizes")
	if not failures.is_empty():
		rd.free();finish({});return
	var count_active:=0;var count_zero:=0;var old_nonfinite:=0;var old_changed:=0
	var worst_lod:=0.0;var worst_nested_error_delta:=0.0;var stale_wrong:=0;var nested_sum:=0.0;var fixed_sum:=0.0
	var near_tie_worse:=0
	for i in range(n):
		var row: Dictionary=fixture[i];var off:=i*32
		var r:=enc.decode_float(off+8);var code:=mini(int(row.code),255-int(row.code))
		var expected_active:=code>0 and code<=88
		check((enc.decode_float(off+24)==1.0)==expected_active,"source cutoff %d"%i)
		check(absf(r-float(code)/127.0)<0.000002,"folded R8 roughness %d"%i)
		var stable:=enc.decode_float(off+4);var supported:=enc.decode_float(off+28)==1.0
		var scale:=float(row.scale);var ref:=float(row.ref_lod)
		check(supported and is_finite(stable) and stable>=0.0 and stable<=scale,"metadata bound %d"%i)
		check(absf(stable-ref)<0.00003,"sine represented reference %d"%i)
		worst_lod=maxf(worst_lod,absf(stable-ref));count_active+=1 if expected_active else 0
		if float(row.h)==0.0 or not expected_active:
			check(stable==0.0 and bytes[n+i]==0 and bytes[2*n+i]==0,"zero limit or cutoff %d"%i);count_zero+=1
		var full:=dec.decode_float(off);var half_level:=dec.decode_float(off+4);var fixed:=dec.decode_float(off+8);var legacy:=dec.decode_float(off+12)
		check(dec.decode_float(off+28)==1.0 and dec.decode_u32(off)==dec.decode_u32(off+4),"full half decoder exact %d"%i)
		check(absf(full-float(bytes[2*n+i])/255.0*scale)<0.000002,"nested sampled byte %d"%i)
		check(absf(fixed-float(bytes[n+i])/255.0*14.0)<0.000002,"fixed sampled byte %d"%i)
		check(absf(legacy-float(bytes[i])/255.0*14.0)<0.000002,"legacy sampled byte %d"%i)
		var se:=absf(full-stable);var oe:=absf(fixed-stable);var delta:=se-oe
		worst_nested_error_delta=maxf(worst_nested_error_delta,delta);near_tie_worse+=1 if delta>0.0 else 0
		check(se<=scale/510.0+0.000003 and oe<=14.0/510.0+0.000003,"nearest UNORM bound %d"%i)
		check(delta<=0.000002,"nested coordinate dominance within FP32 rounding %d"%i)
		nested_sum+=se*se;fixed_sum+=oe*oe
		check(dec.decode_float(off+24)==0.0,"explicit stale revision refusal %d"%i)
		if absf(dec.decode_float(off+16)-full)>0.01:stale_wrong+=1
		var old_valid:=enc.decode_float(off+12)==1.0
		if old_valid:old_changed+=1 if bytes[i]!=bytes[n+i] else 0
		else:old_nonfinite+=1
	check(count_active>300 and count_zero>100 and stale_wrong>100,"meaningful source/cutoff/stale controls")
	check(nested_sum<fixed_sum,"aggregate nested improvement")
	for id in [eset,dset,nt,lt,samp,cb,mb,eb,db,ep,dp,es,ds]:rd.free_rid(id)
	rd.free()
	finish({"active_rows":count_active,"zero_rows":count_zero,"old_nonfinite_telemetry":old_nonfinite,"old_fixed_byte_changes_telemetry":old_changed,"max_sine_reference_error":worst_lod,"max_nested_adverse_coordinate":worst_nested_error_delta,"tiny_adverse_rows_telemetry":near_tie_worse,"stale_wrong_rows":stale_wrong,"fixed_rms":sqrt(fixed_sum/n),"nested_rms":sqrt(nested_sum/n)})
