extends SceneTree
const POS_EPS := 0.00003
const NORMAL_EPS := 0.00006
var checks := 0
var failures: Array[String] = []
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
func vec(a: Array) -> Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))
func put_vec(data: PackedByteArray, off: int, a: Array) -> void:
	for i in range(3):
		data.encode_float(off+i*4,float(a[i]))
	data.encode_float(off+12,0.0)
func get_vec(data: PackedByteArray, off: int) -> Vector3:
	return Vector3(data.decode_float(off),data.decode_float(off+4),data.decode_float(off+8))
func finish(info: Dictionary) -> void:
	info["checks"]=checks
	info["failures"]=failures
	print("AFFINE_CHART_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(fixture)!=TYPE_DICTIONARY:
		check(false,"fixture missing")
		finish({})
		return
	var charts: Array=fixture.charts
	var points: Array=fixture.points
	var expected: Array=fixture.expected
	var seams: Array=fixture.seams
	if charts.size()!=14 or points.size()!=340 or expected.size()!=340 or seams.size()!=20:
		check(false,"fixed authored fixture shape")
		finish({})
		return
	var rd := RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"no local RenderingDevice")
		finish({})
		return
	var source := RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var spirv := rd.shader_compile_spirv_from_source(source)
	var err := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,"shader compile "+err)
		rd.free()
		finish({})
		return
	var shader := rd.shader_create_from_spirv(spirv)
	var pipeline := rd.compute_pipeline_create(shader)
	var bones := PackedByteArray()
	var poly := PackedByteArray()
	var coords := PackedByteArray()
	bones.resize(charts.size()*8*80)
	poly.resize(charts.size()*6*16)
	coords.resize(points.size()*16)
	for j in range(charts.size()):
		for i in range(8):
			var q: Dictionary=charts[j]["bones"][i]
			var off := (j*8+i)*80
			put_vec(bones,off,q.p)
			put_vec(bones,off+16,q.u)
			put_vec(bones,off+32,q.v)
			put_vec(bones,off+48,q.n)
			for k in range(4):
				bones.encode_s32(off+64+k*4,int(q.w[k]))
		for i in range(6):
			put_vec(poly,(j*6+i)*16,charts[j]["poly"][i])
	for i in range(points.size()):
		for j in range(4):
			coords.encode_s32(i*16+j*4,int(points[i][j]))
	var buffers: Array[RID]=[rd.storage_buffer_create(bones.size(),bones),rd.storage_buffer_create(poly.size(),poly),rd.storage_buffer_create(coords.size(),coords),rd.storage_buffer_create(points.size()*64)]
	var uniforms: Array[RDUniform]=[]
	for i in range(buffers.size()):
		var u := RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.binding=i
		u.add_id(buffers[i])
		uniforms.append(u)
	var set0 := rd.uniform_set_create(uniforms,shader,0)
	var push := PackedByteArray()
	push.resize(16)
	push.encode_u32(0,points.size())
	var list := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list,pipeline)
	rd.compute_list_bind_uniform_set(list,set0,0)
	rd.compute_list_set_push_constant(list,push,push.size())
	rd.compute_list_dispatch(list,ceili(float(points.size())/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var out := rd.buffer_get_data(buffers[3])
	var accepted := 0
	var max_position := 0.0
	var max_normal := 0.0
	var max_ordinary := 0.0
	var max_direct := 0.0
	var normal_gain := 0.0
	var pos_cache: Array[Vector3]=[]
	var n_cache: Array[Vector3]=[]
	for i in range(points.size()):
		var off := i*64
		var q: Dictionary=expected[i]
		var p := get_vec(out,off)
		var normal := get_vec(out,off+16)
		var p2 := get_vec(out,off+32)
		var n2 := get_vec(out,off+48)
		var valid := out.decode_float(off+44)==1.0
		check(valid==bool(q.ok),"eligibility %d"%i)
		check(p.is_finite() and normal.is_finite() and p2.is_finite() and n2.is_finite(),"finite %d"%i)
		var pe := p.distance_to(vec(q.p))
		max_position=maxf(max_position,maxf(pe,p2.distance_to(p)))
		check(pe<=POS_EPS,"ordinary quantized position %d"%i)
		# Near-degenerate cofactor is not independently compared, because the ordinary fallback
		# threshold itself is tiny and its orientation is not meaningful there.
		if absf(float(q.det))>0.05:
			var ne := normal.distance_to(vec(q.ordinary))
			max_ordinary=maxf(max_ordinary,ne)
			check(ne<=NORMAL_EPS,"ordinary cofactor %d"%i)
		if valid:
			accepted+=1
			var ne := n2.distance_to(vec(q.normal))
			max_normal=maxf(max_normal,ne)
			max_direct=maxf(max_direct,out.decode_float(off+60))
			normal_gain=maxf(normal_gain,normal.distance_to(n2))
			check(ne<=NORMAL_EPS and p2.distance_to(p)<=POS_EPS and out.decode_float(off+60)<=NORMAL_EPS,"cached vs independent exact derivative %d"%i)
		else:
			check(p2==p and n2==normal,"exact bypass %d"%i)
		pos_cache.append(p2)
		n_cache.append(n2)
	for s in seams:
		var a := int(s[0])
		var b := int(s[1])
		check(pos_cache[a].distance_to(pos_cache[b])<=POS_EPS and n_cache[a].distance_to(n_cache[b])<=NORMAL_EPS,"seam %d/%d"%[a,b])
	check(accepted==190,"expected eligible count")
	check(normal_gain>0.01,"nontrivial art normal correction")
	rd.free_rid(set0)
	for b in buffers:
		rd.free_rid(b)
	rd.free_rid(pipeline)
	rd.free_rid(shader)
	rd.free()
	finish({"accepted":accepted,"refused":points.size()-accepted,"max_position":max_position,"max_normal":max_normal,"max_ordinary":max_ordinary,"max_direct":max_direct,"max_art_normal_gain":normal_gain})
