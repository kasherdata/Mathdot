extends SceneTree
var failures: Array[String] = []
func check(ok: bool,label: String) -> void:
	if not ok: failures.append(label)
func _initialize() -> void: call_deferred("_run")
func finish(info: Dictionary) -> void:
	info["failures"]=failures
	print("REFLECTION_PROBE_EXIT_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func vec_result(data: PackedByteArray, off: int) -> Vector3:
	return Vector3(data.decode_float(off),data.decode_float(off+4),data.decode_float(off+8))
func _run() -> void:
	var fixture: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(fixture)!=TYPE_DICTIONARY or not fixture.has("rows"):
		check(false,"fixture missing");finish({});return
	var rows: Array=fixture.rows
	if rows.size()!=234:
		check(false,"fixture size");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual RenderingDevice required");finish({});return
	var src:=RDShaderSource.new()
	src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	var pipeline:=rd.compute_pipeline_create(shader)
	var input:=PackedByteArray()
	input.resize(rows.size()*80)
	for i in range(rows.size()):
		for j in range(12): input.encode_float(i*80+j*4,float(rows[i].input[j]))
		for j in range(8): input.encode_u32(i*80+48+j*4,int(rows[i].directions[j]))
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(rows.size()*112)]
	var uniforms: Array[RDUniform]=[]
	for i in range(2):
		var u:=RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.binding=i;u.add_id(buffers[i]);uniforms.append(u)
	var set0:=rd.uniform_set_create(uniforms,shader,0)
	var push:=PackedByteArray()
	push.resize(16);push.encode_u32(0,rows.size())
	var list:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list,pipeline)
	rd.compute_list_bind_uniform_set(list,set0,0)
	rd.compute_list_set_push_constant(list,push,push.size())
	rd.compute_list_dispatch(list,ceili(float(rows.size())/64.0),1,1)
	rd.compute_list_end();rd.submit();rd.sync()
	var data:=rd.buffer_get_data(buffers[1])
	check(data.size()==rows.size()*112,"readback size")
	var valid:=0
	var refused:=0
	var baseline_invalid:=0
	var baseline_invalid_family: Dictionary={}
	var max_angle:=0.0
	var base_max:=0.0
	var color_max:=0.0
	var oct_max:=0.0
	for i in range(rows.size()):
		for j in range(2):
			var off:=i*112
			var want: Variant=rows[i].expected[j]
			var status:=data.decode_float(off+32+j*16+12)
			if want==null:
				refused+=1
				check(status==0.0,"refusal %d %d"%[i,j])
				continue
			valid+=1
			check(status==1.0,"valid %d %d"%[i,j])
			var ref:=Vector3(float(want[0]),float(want[1]),float(want[2]))
			var got:=vec_result(data,off+32+j*16)
			var angle:=atan2(got.cross(ref).length(),got.dot(ref))
			max_angle=maxf(max_angle,angle)
			check(got.is_finite() and absf(got.length()-1.0)<0.000002 and angle<0.00002,"angular %d %d"%[i,j])
			var b:=vec_result(data,off+j*16)
			if data.decode_float(off+j*16+12)==1.0:
				base_max=maxf(base_max,atan2(b.cross(ref).length(),b.dot(ref)))
			else:
				baseline_invalid+=1
				var f: String=rows[i].family
				baseline_invalid_family[f]=int(baseline_invalid_family.get(f,0))+1
			var rgb:=Vector3(.5+.45*sin(11*ref.x+3*ref.y),.5+.45*sin(9*ref.y-2*ref.z),.5+.45*cos(7*ref.z+5*ref.x))
			var measured:=vec_result(data,off+80+j*16)
			var color_err:=measured.distance_to(rgb)
			color_max=maxf(color_max,color_err)
			check(measured.is_finite() and color_err<0.0001,"radiance surrogate %d %d"%[i,j])
			# The south pole has multiple seam-equivalent oct coordinates, so decode.
			var uv:=Vector2(data.decode_float(off+64+j*8),data.decode_float(off+68+j*8))*2-Vector2.ONE
			var v:=Vector3(uv.x,uv.y,1-absf(uv.x)-absf(uv.y))
			var t:=maxf(-v.z,0.0)
			v.x+=-t if v.x>=0 else t
			v.y+=-t if v.y>=0 else t
			v=v.normalized()
			var oe:=atan2(v.cross(ref).length(),v.dot(ref))
			oct_max=maxf(oct_max,oe)
			check(uv.is_finite() and absf(uv.x)<=1.000001 and absf(uv.y)<=1.000001 and oe<0.00002,"oct %d %d"%[i,j])
	check(valid==458 and refused==10,"fixture counts")
	rd.free_rid(set0)
	for b in buffers: rd.free_rid(b)
	rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"valid":valid,"refused":refused,"max_angle":max_angle,"oct_max_angle":oct_max,"color_max":color_max,"baseline_max_angle":base_max,"baseline_invalid_telemetry":baseline_invalid,"baseline_invalid_family":baseline_invalid_family})
