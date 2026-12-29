extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String) -> void:
	if not ok: failures.append(label)
func _initialize() -> void: call_deferred("_run")
func finish(info: Dictionary) -> void:
	info["failures"]=failures
	print("ANISO_GGX_FP16_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _run() -> void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or not f.has("rows") or f.rows.size()!=383:
		check(false,"fixture missing");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual RenderingDevice required");finish({});return
	# Explicit FP16 support is checked by native shader compile; capability is not script-exposed.
	var src:=RDShaderSource.new()
	src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:
		check(false,"shader compiler unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():
		check(false,"explicit half shader unsupported on actual device");rd.free();finish({});return
	var pipeline:=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		check(false,"compute pipeline unsupported");rd.free_rid(shader);rd.free();finish({});return
	var input:=PackedByteArray();input.resize(f.rows.size()*96)
	for i in range(f.rows.size()):
		for j in range(24): input.encode_float(i*96+j*4,float(f.rows[i].input[j]))
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(f.rows.size()*48)]
	var uniforms: Array[RDUniform]=[]
	for i in range(2):
		var u:=RDUniform.new();u.binding=i;u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(buffers[i]);uniforms.append(u)
	var uset:=rd.uniform_set_create(uniforms,shader,0)
	var push:=PackedByteArray();push.resize(16);push.encode_u32(0,f.rows.size())
	var list:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list,pipeline)
	rd.compute_list_bind_uniform_set(list,uset,0)
	rd.compute_list_set_push_constant(list,push,push.size())
	rd.compute_list_dispatch(list,ceili(float(f.rows.size())/64.0),1,1)
	rd.compute_list_end();rd.submit();rd.sync()
	var data:=rd.buffer_get_data(buffers[1])
	var strict_counts: Array[int]=[0,0,0,0,0]
	var diagnostics: Array[int]=[0,0,0,0,0]
	var raw_invalid:=0;var raw_invalid_on_rescue:=0;var d_invalid:=0;var g_invalid:=0
	var max_rel:=0.0;var max_wide_rel:=0.0;var ordinary_rel:=0.0
	var arithmetic_alpha_zero:=0;var diagnostic_changed:=0
	for i in range(f.rows.size()):
		var q: Dictionary=f.rows[i];var off:=i*48;var s:=data.decode_float(off+20)
		var want:=int(q.status);var valid_status: bool=is_finite(s) and s==floor(s) and s>=0 and s<=4
		check(valid_status,"valid status %d"%i)
		if not valid_status:continue
		var actual:=int(s)
		var out:=data.decode_float(off+16);var wide:=data.decode_float(off+24)
		var raw:=data.decode_float(off+12)
		if not is_finite(data.decode_float(off)):d_invalid+=1
		if not is_finite(data.decode_float(off+4)):g_invalid+=1
		if not is_finite(raw):
			raw_invalid+=1
			if want==1:raw_invalid_on_rescue+=1
		if data.decode_float(off+32)==0.0 and float(q.input[0])>0.0:arithmetic_alpha_zero+=1
		if bool(q.diagnostic):
			diagnostics[actual]+=1
			if actual==4:
				diagnostic_changed+=1
				check(out==-1.0,"FTZ input-change sentinel %d"%i)
				continue
		else:strict_counts[actual]+=1
		check(actual==want,"expected status %d got %d want %d"%[i,actual,want])
		if actual==1:
			var ref:=float(q.wanted)
			var rel:=absf(out-ref)/maxf(absf(ref),0.000001)
			var wr:=absf(wide-float(q.wide))/maxf(absf(float(q.wide)),0.000001)
			max_rel=maxf(max_rel,rel);max_wide_rel=maxf(max_wide_rel,wr)
			check(is_finite(out) and out>=0 and out<=65504 and rel<0.002 and wr<0.0001,"promoted %d"%i)
		elif actual==2:
			check(data.decode_u32(off+16)==data.decode_u32(off+12) and is_finite(raw),"ordinary parity %d"%i)
			var rel:=absf(raw-float(q.wide))/maxf(float(q.wide),0.000001)
			ordinary_rel=maxf(ordinary_rel,rel)
			check(rel<0.015,"ordinary represented error %d"%i)
		elif actual==3:
			check(out==-1.0 and (not is_finite(wide) or wide>65504.0),"above range unresolved %d"%i)
		elif actual==0:
			check(out==-1.0,"invalid domain sentinel %d"%i)
	check(strict_counts==[4,162,121,78,0],"strict count")
	check(diagnostics.reduce(func(a,b):return a+b,0)==18,"diagnostic count")
	for b in buffers: rd.free_rid(b)
	rd.free_rid(uset);rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"strict_counts":strict_counts,"diagnostics":diagnostics,"raw_D_invalid":d_invalid,"raw_G_invalid":g_invalid,"raw_total_invalid":raw_invalid,"raw_invalid_on_rescue":raw_invalid_on_rescue,"alpha_zero":arithmetic_alpha_zero,"diagnostic_inputs_changed":diagnostic_changed,"promoted_max_rel":max_rel,"promoted_wide_max_rel":max_wide_rel,"ordinary_max_rel":ordinary_rel})
