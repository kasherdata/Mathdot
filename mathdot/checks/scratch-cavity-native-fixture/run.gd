extends SceneTree
var rd: RenderingDevice
var rids: Array[RID]=[]
func _initialize()->void:
	call_deferred("run")
func track(r: RID)->RID:
	if r.is_valid(): rids.append(r)
	return r
func storage(binding: int,r: RID)->RDUniform:
	var u:=RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding=binding
	u.add_id(r)
	return u
func finish(code: int,reason: String)->void:
	print("SCRATCH_FIXTURE_RESULT code=",code," ",reason)
	if rd!=null:
		for i in range(rids.size()-1,-1,-1): rd.free_rid(rids[i])
		rd.free()
	quit(code)
func run()->void:
	var input:=FileAccess.get_file_as_bytes("res://input.bin")
	var ref:=FileAccess.get_file_as_bytes("res://expected.bin")
	if input.is_empty() or input.size()%176!=0 or ref.size()!=input.size()/176*48:
		finish(2,"generate input.bin and expected.bin first")
		return
	var count:=int(input.size()/176)
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		finish(2,"RenderingDevice unavailable")
		return
	var gpu:=rd.get_device_name()
	print("SCRATCH_DEVICE ",gpu," vendor=",rd.get_device_vendor_name()," api=",rd.get_device_api_version())
	var low:=gpu.to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		finish(2,"software renderer refused")
		return
	var ib:=track(rd.storage_buffer_create(input.size(),input))
	var ob:=track(rd.storage_buffer_create(count*48))
	var shfile:=load("res://fixture.glsl") as RDShaderFile
	if shfile==null or not ib.is_valid() or not ob.is_valid():
		finish(2,"shader/buffer missing")
		return
	var spirv:=shfile.get_spirv()
	var error:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		finish(2,error)
		return
	var shader:=track(rd.shader_create_from_spirv(spirv))
	var un: Array[RDUniform]=[storage(0,ib),storage(1,ob)]
	var uset:=track(rd.uniform_set_create(un,shader,0))
	var pipe:=track(rd.compute_pipeline_create(shader))
	if not shader.is_valid() or not uset.is_valid() or not pipe.is_valid():
		finish(2,"pipeline/uniform failure")
		return
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipe)
	rd.compute_list_bind_uniform_set(cl,uset,0)
	rd.compute_list_dispatch(cl,ceili(float(count)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var raw:=rd.buffer_get_data(ob)
	if raw.size()!=ref.size():
		finish(2,"readback size")
		return
	var v:=raw.to_float32_array()
	var e:=ref.to_float32_array()
	var q:=input.to_float32_array()
	var bad:=0
	var worst:=0.0
	var groups: Dictionary={}
	for i in range(count):
		var j:=i*12
		var tag:=int(e[j+3])
		if not groups.has(tag): groups[tag]=0
		groups[tag]+=1
		if v[j+3]!=e[j+3] or v[j+11]!=e[j+11]:
			bad+=1
		if tag>=0 and absf(v[j+7]-e[j+7])>maxf(0.000001,absf(e[j+7])*0.000002): bad+=1
		for t in range(12):
			if not is_finite(v[j+t]): bad+=1
			if t%4==3: continue
			var delta:=absf(v[j+t]-e[j+t])
			worst=maxf(worst,delta)
			if delta>0.0007:
				bad+=1
				if bad<20: print("NUMERIC ",i," ",t," ",v[j+t]," expected ",e[j+t])
	var dump:=FileAccess.open("user://scratch_cavity_readback.bin",FileAccess.WRITE)
	if dump: dump.store_buffer(raw)
	else: bad+=1
	print("SCRATCH_COUNTERS ",JSON.stringify({"count":count,"groups":groups,"bad":bad,"max_abs":worst,"gpu":gpu}))
	print("SCRATCH_READBACK ",ProjectSettings.globalize_path("user://scratch_cavity_readback.bin"))
	finish(0 if bad==0 else 1,"readback acceptance")
