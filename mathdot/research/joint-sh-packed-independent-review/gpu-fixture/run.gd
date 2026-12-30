extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String)->void:
	if not ok:failures.append(label)
func _initialize()->void:call_deferred("_run")
func finish(info: Dictionary)->void:
	info["failures"]=failures
	print("JOINT_SH_PACKED_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func texture_array(rd: RenderingDevice,size: int,mips: int,data: Array[PackedByteArray])->RID:
	var fmt:=RDTextureFormat.new()
	fmt.width=size;fmt.height=size;fmt.depth=1;fmt.array_layers=data.size();fmt.mipmaps=mips
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY;fmt.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return rd.texture_create(fmt,RDTextureView.new(),data)
func mip_offset(size: int,lev: int)->int:
	var off:=0
	for k in range(lev):
		var s:=size>>k;off+=s*s*8
	return off
func _run()->void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or f.queries.size()!=123 or f.maps.size()!=4 or f.metadata.size()!=3:
		check(false,"fixture malformed");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:check(false,"shader unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():check(false,"shader unsupported");rd.free();finish({});return
	var pipe:=rd.compute_pipeline_create(shader)
	if not pipe.is_valid():check(false,"pipeline unsupported");rd.free();finish({});return
	var n:=int(f.queries.size());var size:=int(f.size);var mips:=int(f.mips);var bytes_per_layer:=mip_offset(size,mips)
	var rows:=PackedByteArray();rows.resize(n*80);var taps:=PackedByteArray();taps.resize(n*8*32)
	var probes0: Array[PackedByteArray]=[];var probes1: Array[PackedByteArray]=[]
	for i in range(n):
		var q: Dictionary=f.queries[i];var off:=i*80
		for k in range(4):
			rows.encode_float(off+k*4,float([q.uv[0],q.uv[1],q.lod,q.layer][k]))
			rows.encode_float(off+16+k*4,float([q.d0,q.delta,q.L0,q.taps.size()][k]))
		for k in range(8):rows.encode_float(off+32+k*4,float(q.L[k]))
		rows.encode_float(off+64,1.0 if q.static else 0.0);rows.encode_float(off+68,1.0 if q.mismatch else 0.0)
		rows.encode_float(off+72,float(q.uv[0])+(1.0/size if q.mismatch else 0.0));rows.encode_float(off+76,float(q.uv[1]))
		var pa:=PackedByteArray();pa.resize(bytes_per_layer);var pb:=PackedByteArray();pb.resize(bytes_per_layer)
		for j in range(q.taps.size()):
			var t: Dictionary=q.taps[j];var o:=(i*8+j)*32
			for k in range(4):taps.encode_float(o+k*4,float([t.x,t.y,t.mip,t.weight][k]))
			taps.encode_float(o+16,float(t.raw))
			var lev:=int(t.mip);var ss:=size>>lev;var pos:=mip_offset(size,lev)+(int(t.y)*ss+int(t.x))*8+(j%4)*2
			if j<4:pa.encode_u16(pos,0x3c00)
			else:pb.encode_u16(pos,0x3c00)
		probes0.append(pa);probes1.append(pb)
	var meta:=PackedByteArray();meta.resize(f.metadata.size()*96)
	for i in range(f.metadata.size()):
		var m: Dictionary=f.metadata[i]
		for k in range(8):
			meta.encode_float(i*96+k*4,float(m.v1[k]))
			meta.encode_float(i*96+32+k*4,float(m.U0[k]))
			meta.encode_float(i*96+64+k*4,float(m.U1[k]))
	var tex: Array[RID]=[]
	for map in f.maps:
		var data: Array[PackedByteArray]=[]
		for layer in map:
			var b:=String(layer).hex_decode();check(b.size()==bytes_per_layer,"complete mip byte layout");data.append(b)
		tex.append(texture_array(rd,size,mips,data))
	tex.append(texture_array(rd,size,mips,probes0));tex.append(texture_array(rd,size,mips,probes1))
	for t in tex:check(t.is_valid(),"actual RGBA16F array mip texture")
	var bb: Array[RID]=[rd.storage_buffer_create(rows.size(),rows),rd.storage_buffer_create(taps.size(),taps),rd.storage_buffer_create(meta.size(),meta),rd.storage_buffer_create(n*80)]
	for b in bb:check(b.is_valid(),"storage buffer")
	var st:=RDSamplerState.new();st.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;st.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	st.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;st.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT;st.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	st.max_lod=float(mips-1);st.min_lod=0
	var samp:=rd.sampler_create(st);check(samp.is_valid(),"actual linear mip sampler")
	if not failures.is_empty():rd.free();finish({});return
	var us: Array[RDUniform]=[]
	for i in range(10):
		var u:=RDUniform.new();u.binding=i
		if i<4:u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(bb[i])
		else:u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;u.add_id(samp);u.add_id(tex[i-4])
		us.append(u)
	var setid:=rd.uniform_set_create(us,shader,0);check(setid.is_valid(),"uniform set")
	if not failures.is_empty():rd.free();finish({});return
	var pc:=PackedByteArray();pc.resize(12);pc.encode_u32(0,n);pc.encode_u32(4,size);pc.encode_u32(8,mips)
	var cl:=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,setid,0)
	rd.compute_list_set_push_constant(cl,pc,pc.size());rd.compute_list_dispatch(cl,ceili(n/32.0),1,1);rd.compute_list_end();rd.submit();rd.sync()
	var d:=rd.buffer_get_data(bb[3]);check(d.size()==n*80,"native result size")
	if not failures.is_empty():rd.free();finish({});return
	var mm:=0.0;var mh:=0.0;var ms:=0.0;var mw:=0.0;var maxmap:=0.0
	var rejected_metadata:=0;var static_count:=0;var stats: Dictionary={}
	for i in range(n):
		var q: Dictionary=f.queries[i];var off:=i*80
		var sum_m:=d.decode_float(off);var sum_h:=d.decode_float(off+4);var weight_delta:=d.decode_float(off+8);var map_delta:=d.decode_float(off+12)
		var mval:=d.decode_float(off+16);var mref:=d.decode_float(off+20);var mbound:=d.decode_float(off+24);var ma:=d.decode_float(off+28)==1.0
		var hval:=d.decode_float(off+32);var href:=d.decode_float(off+36);var hbound:=d.decode_float(off+40);var ha:=d.decode_float(off+44)==1.0
		var manual_ok:=d.decode_float(off+64)==1.0;var hw_ok:=d.decode_float(off+68)==1.0;var meta_ok:=d.decode_float(off+72)==1.0
		check(manual_ok and absf(sum_m-1.0)<0.00001 and weight_delta<0.000001,"manual common taps %d"%i)
		check(hw_ok and absf(sum_h-1.0)<0.00002 and map_delta<0.00002,"measured hardware weight parity %d"%i)
		maxmap=maxf(maxmap,map_delta)
		var me:=absf(mval-mref);var he:=absf(hval-href);mm=maxf(mm,me);mh=maxf(mh,he)
		check(is_finite(me) and me<=mbound+0.000001,"manual packed bound %d"%i)
		check(is_finite(he) and he<=hbound+0.000001,"measured hardware packed bound %d"%i)
		check(meta_ok==not bool(q.mismatch),"explicit shared-footprint metadata %d"%i)
		if q.mismatch:
			rejected_metadata+=1;check(not ma and not ha,"shifted UV refusal %d"%i)
			mw=maxf(mw,absf(d.decode_float(off+56)-mref))
		else:
			check(ma==(mbound<=0.001) and ha==(hbound<=0.001),"guard route %d"%i)
			if ma:check(me<=0.001001,"accepted manual error %d"%i)
			if ha:check(he<=0.001001,"accepted hardware error %d"%i)
			var k:=str(q.family)
			if not stats.has(k):stats[k]={"manual":0,"hardware":0,"rows":0}
			stats[k]["manual"]+=1 if ma else 0;stats[k]["hardware"]+=1 if ha else 0;stats[k]["rows"]+=1
		if q.static:
			static_count+=1
			var ste:=maxf(absf(d.decode_float(off+48)-mref),absf(d.decode_float(off+52)-href))
			ms=maxf(ms,ste);check(ste<0.001,"static half prebake control %d"%i)
	check(rejected_metadata==3 and static_count==24,"scope controls")
	check(mw>0.001,"meaningful shifted UV diagnostic")
	check(stats.fixed_classes.manual>=38 and stats.root_stripe.manual>=35 and stats.correlated_random.manual<25,"manual specialist scope")
	for t in tex:rd.free_rid(t)
	for b in bb:rd.free_rid(b)
	for rid in [samp,setid,pipe,shader]:rd.free_rid(rid)
	rd.free()
	finish({"manual_max_error":mm,"hardware_max_error":mh,"max_measured_map_delta":maxmap,"static_max_error":ms,"wrong_uv_max_error":mw,"metadata_refusals":rejected_metadata,"static_rows":static_count,"acceptance":stats})
