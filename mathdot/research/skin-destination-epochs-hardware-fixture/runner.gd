extends SceneTree
# Isolated local RenderingDevice correctness runner. No scene/game/engine edits.
# CLI: --path <scratch_project> --script runner.gd -- <fixture-dir> <generated-native.glsl> <generated-offset.glsl>
var rd: RenderingDevice
var native_shader: RID
var offset_shader: RID
var native_pipe: RID
var offset_pipe: RID
var n: int
var k: int
var base_dst: Array[RID] = [RID(),RID()]
var test_dst: Array[RID] = [RID(),RID()]
var same_pipe_dst: Array[RID] = [RID(),RID()]
var bad: int = 0
var checks: int = 0
var dispatches: int = 0
func fail(s: String) -> void:
	push_error(s)
	quit(1)
func load_bytes(path: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(path)
func checked(dir: String, item: Dictionary) -> PackedByteArray:
	var bytes: PackedByteArray = load_bytes(dir.path_join(str(item["file"])))
	if bytes.size() != int(item["bytes"]):
		fail("size mismatch: "+str(item["file"]))
	var h = HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(bytes)
	if h.finish().hex_encode() != str(item["sha256"]):
		fail("hash mismatch: "+str(item["file"]))
	return bytes
func compile_file(path: String) -> RID:
	var source = RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string(path)
	var spirv = rd.shader_compile_spirv_from_source(source)
	if spirv == null or spirv.compile_error_compute != "":
		fail("compile error "+path+" "+str(spirv.compile_error_compute if spirv != null else "null"))
		return RID()
	return rd.shader_create_from_spirv(spirv)
func uniform(binding: int, buf: RID) -> RDUniform:
	var u = RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = binding
	u.add_id(buf)
	return u
func create_set(shader: RID, index: int, bindings: Array[RDUniform]) -> RID:
	return rd.uniform_set_create(bindings,shader,index)
func push(has_morph: bool, first: int, offset: bool) -> PackedByteArray:
	var p = PackedByteArray()
	p.resize(100 if offset else 96)
	p.fill(0)
	p.encode_u32(0,1) # has_normal
	p.encode_u32(4,1) # has_tangent
	p.encode_u32(8,1) # has_skeleton
	p.encode_u32(12,1 if has_morph else 0)
	p.encode_u32(16,n)
	p.encode_u32(20,3)
	p.encode_u32(24,k)
	p.encode_u32(28,int(k/2.0))
	p.encode_u32(32,1) # one blend shape, only active when requested
	p.encode_u32(36,1) # normalized shape
	p.encode_u32(40,2)
	p.encode_u32(44,0) # keep_volume false
	# 2D transform fields unused by generated MODE_3D branch.
	if offset:
		p.encode_u32(96,first)
	return p
func buffer(bytes: PackedByteArray) -> RID:
	return rd.storage_buffer_create(bytes.size(),bytes)
func zero_dst() -> RID:
	var b = PackedByteArray()
	b.resize(n*20)
	# Poison uninitialized allocation. Every selected new destination must receive full native dispatch.
	b.fill(165)
	return buffer(b)
func dispatch_surface(shader: RID, pipe: RID, dst: RID, source: RID, skin: RID, shapes: RID, matrix: RID, weight: RID, intervals: Array, has_morph: bool, is_offset: bool) -> Array[RID]:
	var s0 = create_set(shader,0,[uniform(1,dst),uniform(2,weight)])
	var s1 = create_set(shader,1,[uniform(0,source),uniform(1,skin),uniform(2,shapes)])
	var s2 = create_set(shader,2,[uniform(0,matrix)])
	var l = rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(l,pipe)
	rd.compute_list_bind_uniform_set(l,s0,0)
	rd.compute_list_bind_uniform_set(l,s1,1)
	rd.compute_list_bind_uniform_set(l,s2,2)
	for span in intervals:
		var a: int = int(span[0])
		var b: int = int(span[1])
		if b <= a:
			continue
		if not is_offset and a != 0:
			fail("native full dispatch offset must be zero")
		var pc = push(has_morph,a,is_offset)
		rd.compute_list_set_push_constant(l,pc,pc.size())
		rd.compute_list_dispatch(l,b-a,1,1)
		dispatches += 1
	rd.compute_list_end()
	# Disjoint intervals are independent writes; submit+sync before dependent readback or resource update.
	return [s0,s1,s2]
func compare_bytes(a: PackedByteArray,b: PackedByteArray,tag: String) -> void:
	checks += 1
	if a.size()!=b.size():
		bad+=1
		push_error("size mismatch "+tag)
		return
	for i in range(a.size()):
		if a[i]!=b[i]:
			bad+=1
			push_error("byte mismatch "+tag+" offset "+str(i)+" native "+str(a[i])+" candidate "+str(b[i]))
			return
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size()<3:
		fail("expected fixture-dir native.glsl offset.glsl")
		return
	var dir: String = args[0]
	var manifest = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("manifest.json")))
	if typeof(manifest)!=TYPE_DICTIONARY:
		fail("invalid manifest")
		return
	n=int(manifest["N"])
	k=int(manifest["K"])
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("No local RenderingDevice. Use actual target renderer/backend, not a dummy/headless compatibility driver.")
		return
	native_shader=compile_file(args[1]);offset_shader=compile_file(args[2])
	if not native_shader.is_valid() or not offset_shader.is_valid():
		return
	native_pipe=rd.compute_pipeline_create(native_shader);offset_pipe=rd.compute_pipeline_create(offset_shader)
	var groups: int=int(manifest["groups"])
	for row in manifest["events"]:
		var d: int=int(row["cur"])
		var prev: int=int(row["prev"])
		var epoch: int=int(row["epoch"])
		if bool(row["reallocated"]) or not base_dst[d].is_valid():
			for a in [base_dst,test_dst,same_pipe_dst]:
				if a[d].is_valid():
					rd.free_rid(a[d])
				a[d]=zero_dst()
		var source=buffer(checked(dir,row["source"]))
		var skin=buffer(checked(dir,row["skin"]))
		var shapes=buffer(checked(dir,row["morph"]))
		var matrix=buffer(checked(dir,row["matrix"]))
		var weight=buffer(checked(dir,row["weight"]))
		var has_morph: bool=bool(row["hasMorph"])
		var sets: Array[RID]=[]
		sets.append_array(dispatch_surface(native_shader,native_pipe,base_dst[d],source,skin,shapes,matrix,weight,[[0,groups]],has_morph,false))
		# Same offset pipeline for full baseline and selective; exact native comparator separately.
		sets.append_array(dispatch_surface(offset_shader,offset_pipe,same_pipe_dst[d],source,skin,shapes,matrix,weight,[[0,groups]],has_morph,true))
		sets.append_array(dispatch_surface(offset_shader,offset_pipe,test_dst[d],source,skin,shapes,matrix,weight,row["intervals"],has_morph,true))
		rd.submit()
		rd.sync()
		for j in range(2):
			if base_dst[j].is_valid():
				var native=rd.buffer_get_data(base_dst[j])
				compare_bytes(native,rd.buffer_get_data(same_pipe_dst[j]),"epoch "+str(epoch)+" offset full buffer "+str(j))
				compare_bytes(native,rd.buffer_get_data(test_dst[j]),"epoch "+str(epoch)+" selective buffer "+str(j))
		for handle in sets:rd.free_rid(handle)
		for v in [source,skin,shapes,matrix,weight]:rd.free_rid(v)
		print(JSON.stringify({"epoch":epoch,"current":d,"previous":prev,"intervals":row["intervals"],"dirty":row["dirty"],"actualGroups":row["actualGroups"],"bad":bad}))
		if bad>0:
			fail("native GPU parity failure; stop")
			return
	for a in [base_dst,test_dst,same_pipe_dst]:
		for v in a:
			if v.is_valid():rd.free_rid(v)
	for v in [native_pipe,offset_pipe,native_shader,offset_shader]:rd.free_rid(v)
	rd.free()
	print(JSON.stringify({"checks":checks,"bad":bad,"dispatches":dispatches,"note":"correctness readback, not timing"}))
	quit(0)
