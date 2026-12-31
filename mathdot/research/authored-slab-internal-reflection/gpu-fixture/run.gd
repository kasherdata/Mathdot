extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String) -> void:
	if not ok: failures.append(label)
func _initialize() -> void: call_deferred("_run")
func finish(info: Dictionary) -> void:
	info["failures"]=failures
	print("AUTHORED_SLAB_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _run() -> void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or not f.has("queries") or f.queries.size()!=120:
		check(false,"bad fixture");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new()
	src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	var pipeline:=rd.compute_pipeline_create(shader)
	var input:=PackedByteArray();input.resize(f.taps.size()*16)
	for i in range(f.taps.size()):
		for j in range(4): input.encode_float(i*16+j*4,float(f.taps[i][j]))
	var plan_bytes:=PackedByteArray();plan_bytes.resize(f.plans.size()*16)
	for i in range(f.plans.size()):
		for j in range(4): plan_bytes.encode_u32(i*16+j*4,int(f.plans[i].desc[j]))
	var query_bytes:=PackedByteArray();query_bytes.resize(f.queries.size()*16)
	for i in range(f.queries.size()):
		query_bytes.encode_s32(i*16,int(f.queries[i].plan))
		query_bytes.encode_s32(i*16+4,int(f.queries[i].xy[0]))
		query_bytes.encode_s32(i*16+8,int(f.queries[i].xy[1]))
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(plan_bytes.size(),plan_bytes),rd.storage_buffer_create(query_bytes.size(),query_bytes),rd.storage_buffer_create(f.queries.size()*64)]
	var sampler_state:=RDSamplerState.new()
	sampler_state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	sampler_state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	sampler_state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	sampler_state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	sampler_state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	var sampler:=rd.sampler_create(sampler_state)
	var info: Array=[]
	for fmt in range(2):
		var tf:=RDTextureFormat.new()
		tf.width=int(f.size);tf.height=int(f.size);tf.depth=1;tf.array_layers=1;tf.mipmaps=1
		tf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
		tf.format=RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM if fmt==0 else RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
		tf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
		var bytes:=PackedByteArray()
		bytes.resize(int(f.size)*int(f.size)*4*(fmt+1))
		for i in range(int(f.size)*int(f.size)*4):
			if fmt==0: bytes[i]=int(f.tex8[i])
			else: bytes.encode_u16(i*2,int(f.tex16[i]))
		var tex:=rd.texture_create(tf,RDTextureView.new(),[bytes])
		var uniforms: Array[RDUniform]=[]
		for i in range(5):
			var u:=RDUniform.new();u.binding=i
			if i==3:
				u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;u.add_id(sampler);u.add_id(tex)
			else:
				u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(buffers[i if i<3 else 3])
			uniforms.append(u)
		var uset:=rd.uniform_set_create(uniforms,shader,0)
		var push:=PackedByteArray();push.resize(16)
		push.encode_u32(0,f.queries.size());push.encode_u32(4,int(f.size))
		var list:=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(list,pipeline)
		rd.compute_list_bind_uniform_set(list,uset,0)
		rd.compute_list_set_push_constant(list,push,push.size())
		rd.compute_list_dispatch(list,ceili(float(f.queries.size())/64.0),1,1)
		rd.compute_list_end();rd.submit();rd.sync()
		var data:=rd.buffer_get_data(buffers[3])
		var max_man:=0.0;var max_man_group:=0.0;var max_hw:=0.0;var max_hw_group:=0.0
		var max_hw_mass:=0.0;var max_group_mass:=0.0
		var max_by_plan: Dictionary={}
		for i in range(f.queries.size()):
			var q: Dictionary=f.queries[i];var p: Dictionary=f.plans[int(q.plan)]
			var mass:=float(p.mass)
			var manual_tol:=maxf(0.000002,0.000005*mass)
			# Separate desired hardware quality gate; not a promised Vulkan rounding theorem.
			var hw_tol:=0.005*mass+0.000002
			for c in range(4):
				var d:=data.decode_float(i*64+c*4);var g:=data.decode_float(i*64+16+c*4)
				var dm:=data.decode_float(i*64+32+c*4);var gm:=data.decode_float(i*64+48+c*4)
				var ref_d:=float(q.expected[fmt][0][c]);var ref_g:=float(q.expected[fmt][1][c])
				for v in [d,g,dm,gm]:
					check(is_finite(v) and v>=-manual_tol and v<=mass+manual_tol,"energy %d/%d/%d"%[fmt,i,c])
				var e:=maxf(absf(dm-ref_d),absf(gm-ref_g))
				max_man=maxf(max_man,e);max_man_group=maxf(max_man_group,absf(dm-gm))
				check(e<=manual_tol and absf(dm-gm)<=manual_tol,"manual %d/%d/%d"%[fmt,i,c])
				var he:=maxf(absf(d-ref_d),absf(g-ref_g));var ge:=absf(d-g)
				max_hw=maxf(max_hw,he);max_hw_group=maxf(max_hw_group,ge)
				max_hw_mass=maxf(max_hw_mass,he/maxf(mass,0.000001));max_group_mass=maxf(max_group_mass,ge/maxf(mass,0.000001))
				max_by_plan[p.name]=maxf(float(max_by_plan.get(p.name,0.0)),ge)
				check(he<=hw_tol and ge<=hw_tol,"hardware interpolation %d/%d/%d"%[fmt,i,c])
		info.append({"format":fmt,"manual_max":max_man,"manual_group_direct_max":max_man_group,"hardware_max":max_hw,"hardware_group_direct_max":max_hw_group,"hardware_normalized_max":max_hw_mass,"hardware_group_normalized_max":max_group_mass,"max_group_error_by_plan":max_by_plan})
		rd.free_rid(uset);rd.free_rid(tex)
	for b in buffers: rd.free_rid(b)
	rd.free_rid(sampler);rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"plans":f.plans,"formats":info,"queries":f.queries.size()})
