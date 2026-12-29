extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String)->void:
	if not ok:failures.append(label)
func _initialize()->void:call_deferred("_run")
func finish(info: Dictionary)->void:
	info["failures"]=failures
	print("BFN_FILTER_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _run()->void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or not f.has("cardinal") or f.cardinal.size()!=78 or f.queries.size()!=256:
		check(false,"fixture missing");finish({});return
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
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():
		check(false,"native shader unsupported");rd.free();finish({});return
	var pipeline:=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		check(false,"native pipeline unsupported");rd.free_rid(shader);rd.free();finish({});return
	var cardinal:=int(f.cardinal.size());var rows:=cardinal+int(f.queries.size());var w:=int(f.size[0]);var h:=int(f.size[1])
	var input:=PackedByteArray();input.resize(rows*48)
	for i in range(cardinal):
		for j in range(3):input.encode_float(i*48+j*4,float(f.cardinal[i].normal[j]))
	for i in range(f.queries.size()):
		var q: Dictionary=f.queries[i];var off:=(i+cardinal)*48
		for j in range(2):
			input.encode_float(off+j*4,float(q.uv[j]));input.encode_float(off+8+j*4,float(q.step[j]))
		for j in range(3):input.encode_float(off+16+j*4,float(q.query[j]))
		input.encode_float(off+28,float(q.layer))
	var labels:=PackedByteArray();labels.resize(w*h*4*4)
	for l in range(4):
		for y in range(h):
			for x in range(w):
				var id:=0
				if l==2:id=1 if x<w/2.0 else 0
				elif l==3:id=(int(x/3.0)+int(y/3.0))&1
				labels.encode_s32((l*w*h+y*w+x)*4,id)
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(rows*64),rd.storage_buffer_create(labels.size(),labels)]
	var lf:=RDTextureFormat.new()
	lf.width=1024;lf.height=1024;lf.depth=1;lf.array_layers=1;lf.mipmaps=1
	lf.format=RenderingDevice.DATA_FORMAT_R8_UNORM;lf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	lf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var lb:=PackedByteArray();lb.resize(1024*1024);lb.fill(255)
	for row in f.lut_cells:lb[int(row[0])]=int(row[1])
	var lut:=rd.texture_create(lf,RDTextureView.new(),[lb])
	var nf:=RDTextureFormat.new()
	nf.width=w;nf.height=h;nf.depth=1;nf.array_layers=4;nf.mipmaps=1
	nf.format=RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM;nf.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	nf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var normal_bytes: Array[PackedByteArray]=[]
	for line in f.normal_hex:normal_bytes.append(String(line).hex_decode())
	var normals:=rd.texture_create(nf,RDTextureView.new(),normal_bytes)
	var qf:=RDTextureFormat.new()
	qf.width=2;qf.height=cardinal;qf.depth=1;qf.array_layers=1;qf.mipmaps=1
	qf.format=RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM;qf.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	qf.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	var qi:=rd.texture_create(qf,RDTextureView.new())
	check(lut.is_valid() and normals.is_valid() and qi.is_valid(),"actual RGB8 texture support")
	if not failures.is_empty():
		rd.free();finish({});return
	var state:=RDSamplerState.new()
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE;state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST;state.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	var nearest:=rd.sampler_create(state)
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	var linear:=rd.sampler_create(state)
	var uniforms: Array[RDUniform]=[]
	for i in range(6):
		var u:=RDUniform.new();u.binding=i
		if i==2 or i==3:
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;u.add_id(nearest if i==2 else linear);u.add_id(lut if i==2 else normals)
		elif i==5:
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_IMAGE;u.add_id(qi)
		else:
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(buffers[i if i<2 else 2])
		uniforms.append(u)
	var uset:=rd.uniform_set_create(uniforms,shader,0)
	var push:=PackedByteArray();push.resize(16);push.encode_u32(0,rows);push.encode_u32(4,w);push.encode_u32(8,h);push.encode_u32(12,cardinal)
	var list:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list,pipeline);rd.compute_list_bind_uniform_set(list,uset,0);rd.compute_list_set_push_constant(list,push,push.size())
	rd.compute_list_dispatch(list,ceili(float(rows)/64.0),1,1)
	rd.compute_list_end();rd.submit();rd.sync()
	var data:=rd.buffer_get_data(buffers[1]);var bytes:=rd.texture_get_data(qi,0)
	check(bytes.size()==cardinal*8,"actual RGB8 readback size")
	var axis_count:=0;var old_uv_invalid:=0;var point_cpu_delta:=0
	for i in range(cardinal):
		var q: Dictionary=f.cardinal[i];var axis:=bool(q.axis)
		check(data.decode_float(i*64+12)==(1.0 if axis else 0.0),"axis status %d"%i)
		if axis:
			axis_count+=1
			old_uv_invalid+=1 if data.decode_float(i*64+28)==0 else 0
			for j in range(3):
				var byte:=int(bytes[i*8+4+j])
				if absf(float(q.normal[j]))==1.0:check(byte==(255 if q.normal[j]>0 else 0),"axis major %d"%i)
				else:check(byte==127 or byte==128,"axis tie %d"%i)
		else:
			for j in range(3):
				check(bytes[i*8+j]==bytes[i*8+4+j],"nonaxis actual RGB8 parity %d"%i)
				point_cpu_delta=maxi(point_cpu_delta,absi(int(bytes[i*8+4+j])-int(q.expected[j])))
		check(bytes[i*8+7]==255,"alpha control %d"%i)
	check(axis_count==6,"six axes")
	var guard_count:=0;var accepted_total:=0;var max_shared:=0.0;var raw_invalid:=0
	var raw_regret:=0.0;var selected_regret:=0.0;var matches_raw:=0;var matches_selected:=0
	var family: Dictionary={}
	for i in range(f.queries.size()):
		var q: Dictionary=f.queries[i];var off:=(i+cardinal)*64
		var raw:=int(data.decode_float(off+20));var selected:=int(data.decode_float(off+24));var independent:=int(data.decode_float(off+28))
		var d:=data.decode_float(off+32);var guard:=data.decode_float(off+36)==1.0
		var accepted:=int(data.decode_float(off+40));var expected:=int(data.decode_float(off+44));var unique:=int(data.decode_float(off+48))
		check(raw>=0 and raw<5 and selected>=0 and selected<5 and independent>=0 and independent<5,"selection range %d"%i)
		check(accepted==expected and d<0.000002,"shared independent %d"%i)
		check(selected==independent,"shared selected parity %d"%i)
		check(data.decode_float(off+52)==1.0,"raw fallback parity %d"%i)
		if guard:
			guard_count+=1;accepted_total+=accepted
			check(unique==12,"shared stencil %d"%i)
		else:check(unique==0 and accepted==0 and selected==raw,"coordinate refusal %d"%i)
		if i%64==63:check(not guard,"wrong texture size guard %d"%i)
		max_shared=maxf(max_shared,d);raw_invalid+=int(data.decode_float(off+56))
		var t:=int(q.truth)
		if raw>=0 and raw<5 and selected>=0 and selected<5:
			raw_regret+=float(q.scores[t])-float(q.scores[raw]);selected_regret+=float(q.scores[t])-float(q.scores[selected])
			matches_raw+=1 if raw==t else 0;matches_selected+=1 if selected==t else 0
		var k:=str(q.layer)
		if not family.has(k):family[k]={"accepted":0,"guarded":0}
		family[k]["accepted"]+=accepted;family[k]["guarded"]+=1 if guard else 0
	check(guard_count>=200,"meaningful shared accepted rows")
	check(accepted_total>400,"meaningful coherent footprints")
	rd.free_rid(uset);rd.free_rid(lut);rd.free_rid(normals);rd.free_rid(qi);rd.free_rid(nearest);rd.free_rid(linear)
	for b in buffers:rd.free_rid(b)
	rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"axes":axis_count,"old_axis_uv_invalid":old_uv_invalid,"nonaxis_cpu_max_code_delta_telemetry":point_cpu_delta,"guarded_queries":guard_count,"accepted_footprints":accepted_total,"max_shared_independent":max_shared,"raw_near_cancel_count":raw_invalid,"raw_matches":matches_raw,"selected_matches":matches_selected,"raw_regret":raw_regret,"selected_regret":selected_regret,"family":family})
