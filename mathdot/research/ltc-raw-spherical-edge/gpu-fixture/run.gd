extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String) -> void:
	if not ok:failures.append(label)
func _initialize() -> void:call_deferred("_run")
func finish(info: Dictionary) -> void:
	info["failures"]=failures
	print("LTC_RAW_EDGE_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func vec(data: PackedByteArray, off: int) -> Vector3:
	return Vector3(data.decode_float(off),data.decode_float(off+4),data.decode_float(off+8))
func _run() -> void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or not f.has("rows") or f.rows.size()!=381:
		check(false,"fixture missing");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:
		check(false,"shader compiler unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():
		check(false,"native shader unsupported");rd.free();finish({});return
	var pipeline:=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		check(false,"native pipeline unsupported");rd.free_rid(shader);rd.free();finish({});return
	var input:=PackedByteArray();input.resize(f.rows.size()*64)
	for i in range(f.rows.size()):
		for j in range(16):input.encode_float(i*64+j*4,float(f.rows[i].input[j]))
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(f.rows.size()*80)]
	var uniforms: Array[RDUniform]=[]
	for i in range(2):
		var u:=RDUniform.new();u.binding=i;u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(buffers[i]);uniforms.append(u)
	var uset:=rd.uniform_set_create(uniforms,shader,0)
	var push:=PackedByteArray();push.resize(16);push.encode_u32(0,f.rows.size())
	var list:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list,pipeline);rd.compute_list_bind_uniform_set(list,uset,0)
	rd.compute_list_set_push_constant(list,push,push.size())
	rd.compute_list_dispatch(list,ceili(float(f.rows.size())/64.0),1,1)
	rd.compute_list_end();rd.submit();rd.sync()
	var data:=rd.buffer_get_data(buffers[1])
	var edge_counts: Array[int]=[0,0,0]
	var edge_old_invalid:=0;var poly_old_invalid:=0;var near_poly:=0
	var max_near:=0.0;var max_exact:=0.0;var max_ordinary:=0.0;var max_ff:=0.0;var max_uv:=0.0
	var diagnostic_uv_max:=0.0;var diagnostic_uv_refused:=0;var diagnostic_clip_max:=0.0;var diagnostic_clip_refused:=0
	for i in range(f.rows.size()):
		var q: Dictionary=f.rows[i];var off:=i*80
		var old:=vec(data,off);var candidate:=vec(data,off+16);var exact:=vec(data,off+32)
		var os:=data.decode_float(off+12);var cs:=data.decode_float(off+28);var es:=data.decode_float(off+44)
		if q.type=="edge":
			var wanted:=int(q.status)
			check(cs==float(wanted),"edge status %d"%i)
			if cs>=0 and cs<=2 and cs==floor(cs):edge_counts[int(cs)]+=1
			if os==0.0:edge_old_invalid+=1
			if wanted==0:
				check(es==0.0,"exact refusal %d"%i);continue
			var ref:=Vector3(float(q.expected[0]),float(q.expected[1]),float(q.expected[2]))
			var e:=candidate.distance_to(ref);var ee:=exact.distance_to(ref)
			max_exact=maxf(max_exact,ee)
			check(es==1.0 and exact.is_finite() and ee<0.00002,"exact edge %d"%i)
			if wanted==1:
				max_near=maxf(max_near,e)
				check(candidate.is_finite() and e<0.00002,"near antipodal edge %d"%i)
			else:
				max_ordinary=maxf(max_ordinary,e)
				for j in range(3):check(data.decode_u32(off+j*4)==data.decode_u32(off+16+j*4),"ordinary identical %d"%i)
				check(os==1.0 and candidate.is_finite() and e<0.00006,"ordinary approximant %d"%i)
		else:
			var refuv:=Vector2(float(q.uv[0]),float(q.uv[1]))
			var gotuv:=Vector2(data.decode_float(off+56),data.decode_float(off+60))
			var ref:=Vector3(float(q.expected[0]),float(q.expected[1]),float(q.expected[2]))
			if os==0.0:poly_old_invalid+=1
			if bool(q.strict):
				near_poly+=1
				var e:=candidate.distance_to(ref);var u:=gotuv.distance_to(refuv)
				max_ff=maxf(max_ff,e);max_uv=maxf(max_uv,u)
				check(cs>0 and candidate.is_finite() and e<0.00006,"near quad FF %d"%i)
				check(gotuv.is_finite() and u<0.00002,"near quad UV %d"%i)
				check(es==1.0 and exact.distance_to(ref)<0.00002,"near quad exact %d"%i)
			else:
				# Broad FF/UV and clipped near-coplanar are deliberately unsupported diagnostics.
				if gotuv==Vector2(-999,-999) or not gotuv.is_finite():diagnostic_uv_refused+=1
				else:diagnostic_uv_max=maxf(diagnostic_uv_max,gotuv.distance_to(refuv))
				var cv:=data.decode_float(off+68)
				if cv<0 or not is_finite(cv):diagnostic_clip_refused+=1
				elif q.clipped!=null:diagnostic_clip_max=maxf(diagnostic_clip_max,absf(cv-float(q.clipped)))
	check(edge_counts==[6,152,97] and near_poly==64,"strict counts")
	rd.free_rid(uset)
	for b in buffers:rd.free_rid(b)
	rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"edge_counts":edge_counts,"near_quads":near_poly,"edge_old_invalid":edge_old_invalid,"polygon_old_invalid":poly_old_invalid,"near_edge_max":max_near,"ordinary_max":max_ordinary,"exact_edge_max":max_exact,"near_quad_FF_max":max_ff,"near_quad_UV_max":max_uv,"broad_UV_diagnostic_max":diagnostic_uv_max,"broad_UV_refused":diagnostic_uv_refused,"near_clip_diagnostic_max":diagnostic_clip_max,"near_clip_refused":diagnostic_clip_refused})
