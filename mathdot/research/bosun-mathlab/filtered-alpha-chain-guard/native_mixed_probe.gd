extends SceneTree
# Locked authored Budget B; independent actual GPU grid/phase witness.
# No adaptive selection, refit, native/default changes, or user project access.
const SIDE:=137
const N:=SIDE*SIDE
const PHASES:=[Vector2(.19/64.0,-.31/64.0),Vector2(-.43/64.0,.27/64.0),Vector2(.33/64.0,.47/64.0)]
const LODS:=[1.0,2.0,3.0,.25,.5,.75,1.25,1.5,1.75,2.25,2.5,2.75,3.25,3.5,3.75]
const ALPHA_FILTER_BOUND:=.007
const LOCAL_MEAN_BUDGET:=.002
const LOCAL_MAX_BUDGET:=.02
const MOTION_BUDGET:=.01
const EPS:=1e-12
var failures:=0
var checks:=0
var rows:Array=[]
var viewports:Array[SubViewport]=[]
var materials:Array[ShaderMaterial]=[]
var tile_id:=PackedInt32Array()
var tile_counts:=PackedInt32Array()
func _initialize():
	call_deferred("run")
func need(ok:bool,label:String,detail:Variant=null):
	checks+=1
	if not ok:
		failures+=1
		push_error("BOSUN_MIXED_GPU_FAIL "+label+" "+str(detail))
func rgba(alpha:PackedByteArray)->PackedByteArray:
	var a:=PackedByteArray()
	a.resize(alpha.size()*4)
	a.fill(255)
	for i in range(alpha.size()):
		a[i*4+3]=alpha[i]
	return a
func build(base:PackedByteArray,mips:Array)->Image:
	if base.size()!=4096 or mips.size()!=6:
		need(false,"exact fixed authored mip input sizes")
		return null
	var alpha:=base.duplicate()
	for l in range(6):
		var n:=64>>(l+1)
		var bytes:=str(mips[l]).hex_decode()
		if bytes.size()!=n*n:
			need(false,"exact fixed mip level length",l)
			return null
		alpha.append_array(bytes)
	var data:=rgba(alpha)
	var im:=Image.create_from_data(64,64,true,Image.FORMAT_RGBA8,data)
	if im==null or im.get_data()!=data or im.get_mipmap_count()!=6 or data.size()!=21844:
		need(false,"native RGBA8 exact chain pack")
		return null
	return im
func levels(im:Image)->Array:
	var data:=im.get_data()
	var all:Array=[]
	for l in range(7):
		var n:=64>>l
		var a:=PackedFloat64Array()
		a.resize(n*n)
		var ofs:=im.get_mipmap_offset(l)
		for i in range(n*n):
			a[i]=float(data[ofs+i*4+3])/255.0
		all.append(a)
	return all
func sample_level(a:PackedFloat64Array,n:int,u:float,v:float)->float:
	var x:=u*n-.5
	var y:=v*n-.5
	var ix:=floori(x)
	var iy:=floori(y)
	var fx:=x-float(ix)
	var fy:=y-float(iy)
	var x0:int=posmod(ix,n)
	var x1:int=posmod(ix+1,n)
	var y0:int=posmod(iy,n)
	var y1:int=posmod(iy+1,n)
	return lerpf(lerpf(a[y0*n+x0],a[y0*n+x1],fx),lerpf(a[y1*n+x0],a[y1*n+x1],fx),fy)
func sample_tri(a:Array,u:float,v:float,lod:float)->float:
	var clamped:=clampf(lod,0,6)
	var l:=floori(clamped)
	var m:=mini(l+1,6)
	return lerpf(sample_level(a[l],64>>l,u,v),sample_level(a[m],64>>m,u,v),clamped-l)
func setup()->bool:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		need(false,"actual nonheadless Forward+ Vulkan required")
		return false
	var shader:=Shader.new()
	shader.code="""shader_type spatial;
render_mode unshaded,cull_disabled,fog_disabled;
uniform sampler2D alpha_tex:source_color,filter_linear_mipmap,repeat_enable;
uniform float fixed_lod=0.0;
uniform vec2 phase=vec2(0.0);
void fragment(){
	vec2 authored_uv=(UV-vec2(.5))*1.1+vec2(.5)+phase;
	ALBEDO=vec3(1.0);
	ALPHA=textureLod(alpha_tex,authored_uv,fixed_lod).a;
	ALPHA_SCISSOR_THRESHOLD=.5;
}"""
	for j in range(2):
		var vp:=SubViewport.new()
		vp.size=Vector2i(SIDE,SIDE)
		vp.use_hdr_2d=true
		vp.own_world_3d=true
		vp.use_taa=false
		vp.use_debanding=false
		vp.msaa_3d=Viewport.MSAA_DISABLED
		vp.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
		vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
		root.add_child(vp)
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color.BLACK
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.glow_enabled=false
		env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
		env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
		var world:=WorldEnvironment.new()
		world.environment=env
		vp.add_child(world)
		var cam:=Camera3D.new()
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.keep_aspect=Camera3D.KEEP_HEIGHT
		cam.size=2.0
		cam.position=Vector3(0,0,5)
		vp.add_child(cam)
		cam.make_current()
		var quad:=MeshInstance3D.new()
		var qm:=QuadMesh.new()
		qm.size=Vector2(2.2,2.2)
		quad.mesh=qm
		quad.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
		var mat:=ShaderMaterial.new()
		mat.shader=shader
		quad.material_override=mat
		vp.add_child(quad)
		viewports.append(vp)
		materials.append(mat)
	tile_id.resize(N)
	tile_counts.resize(16)
	tile_counts.fill(0)
	for y in range(SIDE):
		for x in range(SIDE):
			var t:=mini(3,floori(4.0*(x+.5)/SIDE))+4*mini(3,floori(4.0*(y+.5)/SIDE))
			tile_id[y*SIDE+x]=t
			tile_counts[t]+=1
	return true
func capture_pair(raw:ImageTexture,mixed:ImageTexture,lod:float,phase:Vector2)->Array:
	for j in range(2):
		materials[j].set_shader_parameter("alpha_tex",raw if j==0 else mixed)
		materials[j].set_shader_parameter("fixed_lod",lod)
		materials[j].set_shader_parameter("phase",phase)
	for i in range(10):
		await process_frame
		await RenderingServer.frame_post_draw
	return [viewports[0].get_texture().get_image(),viewports[1].get_texture().get_image()]
func decode_mask(im:Image,chain:Array,lod:float,phase:Vector2,tag:String)->Dictionary:
	if im==null or im.get_size()!=Vector2i(SIDE,SIDE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		need(false,tag+" actual HDR capture")
		return {}
	var mask:=PackedByteArray()
	mask.resize(N)
	var binary:=true
	var robust_wrong:=0
	var all_wrong:=0
	var ambiguous:=0
	for y in range(SIDE):
		for x in range(SIDE):
			var color:=im.get_pixel(x,y)
			binary=binary and is_finite(color.r) and is_finite(color.g) and is_finite(color.b) and absf(color.r-color.g)<.003 and absf(color.r-color.b)<.003 and (absf(color.r)<.003 or absf(color.r-1.0)<.003)
			var idx:=y*SIDE+x
			var actual:=1 if color.r>.5 else 0
			mask[idx]=actual
			var alpha:=sample_tri(chain,(float(x)+.5)/SIDE+phase.x,(float(y)+.5)/SIDE+phase.y,lod)
			var expected:=1 if alpha>=.5 else 0
			if absf(alpha-.5)<=ALPHA_FILTER_BOUND:
				ambiguous+=1
			if actual!=expected:
				all_wrong+=1
				if absf(alpha-.5)>ALPHA_FILTER_BOUND:
					robust_wrong+=1
	need(binary and robust_wrong==0,tag+" GPU robust binary cutoff",{"all_wrong":all_wrong,"robust_wrong":robust_wrong,"near_threshold":ambiguous})
	return {"mask":mask,"all_threshold_mismatches":all_wrong,"robust_threshold_mismatches":robust_wrong,"near_threshold_samples":ambiguous,"mask_hex_sha256":mask.hex_encode().sha256_text(),"readback_hex_sha256":im.get_data().hex_encode().sha256_text()}
func spatial(mask:PackedByteArray,ref:PackedByteArray)->Dictionary:
	var cnt:=0
	var refcnt:=0
	var intersect:=0
	var union_count:=0
	var tile:=PackedInt32Array()
	var rtile:=PackedInt32Array()
	tile.resize(16)
	rtile.resize(16)
	tile.fill(0)
	rtile.fill(0)
	for i in range(N):
		var a:=int(mask[i])
		var b:=int(ref[i])
		cnt+=a
		refcnt+=b
		intersect+=1 if a!=0 and b!=0 else 0
		union_count+=1 if a!=0 or b!=0 else 0
		tile[tile_id[i]]+=a
		rtile[tile_id[i]]+=b
	var local_mean:=0.0
	var local_max:=0.0
	for t in range(16):
		var e:=float(absi(tile[t]-rtile[t]))/tile_counts[t]
		local_mean+=e/16.0
		local_max=maxf(local_max,e)
	return {"coverage_error":float(absi(cnt-refcnt))/N,"coverage":float(cnt)/N,"base_coverage":float(refcnt)/N,"iou":float(intersect)/union_count if union_count>0 else 1.0,"local_mean":local_mean,"local_max":local_max}
func motion(a:PackedByteArray,b:PackedByteArray,ref0:PackedByteArray,ref1:PackedByteArray)->Dictionary:
	var mismatch:=0
	var changes:=0
	var ref_changes:=0
	for i in range(N):
		var c:=a[i]^b[i]
		var r:=ref0[i]^ref1[i]
		mismatch+=1 if c!=r else 0
		changes+=c
		ref_changes+=r
	return {"mismatch":float(mismatch)/N,"change":float(changes)/N,"base_change":float(ref_changes)/N}
func compare_budget(raw:Dictionary,mix:Dictionary)->Array:
	var why:Array=[]
	if float(mix.coverage_error)>float(raw.coverage_error)+EPS:
		why.append("global_coverage")
	if float(mix.iou)<float(raw.iou)-EPS:
		why.append("spatial_iou")
	if float(mix.local_mean)>float(raw.local_mean)+LOCAL_MEAN_BUDGET+EPS:
		why.append("local_mean")
	if float(mix.local_max)>float(raw.local_max)+LOCAL_MAX_BUDGET+EPS:
		why.append("local_max")
	return why
func fixed_expected(seed:int,name:String)->Array:
	var path:Array=["box","box","box","box","box","box","box"]
	if seed==1940229145 and name=="fence":
		path[2]="center"
	elif seed==1940229145 and name=="dense":
		path[1]="center"
	elif (seed==1940229145 or seed==2403078823) and name=="islands":
		path[2]="filtered"
	return path
func inspect_case(seed:int,name:String,row:Dictionary)->Dictionary:
	var label:=str(seed)+"_"+name
	var before:=failures
	var path:Array=row.get("methods",[])
	need(path==fixed_expected(seed,name),label+" exact locked fourth-grid path")
	if path!=fixed_expected(seed,name):
		return {"tag":label,"valid":false}
	var base:=str(row.get("base","")).hex_decode()
	var raw_mips:Array=row.get("box",[])
	var mixed_mips:Array=row.get("mixed",[])
	var raw:=build(base,raw_mips)
	var mixed:=build(base,mixed_mips)
	if raw==null or mixed==null:
		return {"tag":label,"valid":false}
	var change:=false
	for l in range(1,7):
		var diff:bool=raw_mips[l-1]!=mixed_mips[l-1]
		need(path.size()==7 and (diff==(path[l]!="box")),label+" exact changed level "+str(l))
		change=change or diff
	var raw_levels:=levels(raw)
	var mixed_levels:=levels(mixed)
	var a:=ImageTexture.create_from_image(raw)
	var b:=ImageTexture.create_from_image(mixed)
	var refs:Array=[]
	var structure_ok:=true
	for phase_value in PHASES:
		var phase:Vector2=phase_value
		var pair:=await capture_pair(a,b,0.0,phase)
		var m0:=decode_mask(pair[0],raw_levels,0.0,phase,label+" base raw")
		var m1:=decode_mask(pair[1],mixed_levels,0.0,phase,label+" base mixed")
		if m0.is_empty() or m1.is_empty():
			structure_ok=false
			break
		need(m0.readback_hex_sha256==m1.readback_hex_sha256,label+" identical native base raw bytes")
		refs.append(m0.mask)
	if not structure_ok or refs.size()!=3:
		return {"tag":label,"valid":false}
	if not change:
		need(raw.get_data()==mixed.get_data(),label+" refused/raw chain exact image parity")
		var pair:=await capture_pair(a,b,2.5,PHASES[0])
		var m0:=decode_mask(pair[0],raw_levels,2.5,PHASES[0],label+" raw control A")
		var m1:=decode_mask(pair[1],mixed_levels,2.5,PHASES[0],label+" raw control B")
		need(not m0.is_empty() and not m1.is_empty() and m0.readback_hex_sha256==m1.readback_hex_sha256,label+" refused/raw actual GPU raw parity")
		return {"tag":label,"valid":failures==before,"selected":false,"quality_accepted":false,"methods":path}
	var quality_failures:=0
	var observed_change_pixels:=0
	var raw_error_sum:=0.0
	var mixed_error_sum:=0.0
	var count:=0
	for lod_value in LODS:
		var lod:float=lod_value
		var raw_masks:Array=[]
		var mix_masks:Array=[]
		for j in range(3):
			var phase:Vector2=PHASES[j]
			var pair:=await capture_pair(a,b,lod,phase)
			var x:=decode_mask(pair[0],raw_levels,lod,phase,label+" raw lod"+str(lod)+" phase"+str(j))
			var y:=decode_mask(pair[1],mixed_levels,lod,phase,label+" mixed lod"+str(lod)+" phase"+str(j))
			if x.is_empty() or y.is_empty():
				structure_ok=false
				break
			var am:PackedByteArray=x.mask
			var bm:PackedByteArray=y.mask
			raw_masks.append(am)
			mix_masks.append(bm)
			for i in range(N):
				observed_change_pixels+=1 if am[i]!=bm[i] else 0
			var r:=spatial(am,refs[j])
			var m:=spatial(bm,refs[j])
			var why:=compare_budget(r,m)
			if not why.is_empty():
				quality_failures+=1
				need(false,label+" explicit B spatial budget",{"lod":lod,"phase":j,"violations":why})
			raw_error_sum+=float(r.coverage_error)
			mixed_error_sum+=float(m.coverage_error)
			count+=1
			x.erase("mask")
			y.erase("mask")
			rows.append({"tag":label,"lod":lod,"phase":j,"raw":r,"mixed":m,"violations":why,"raw_hardware":x,"mixed_hardware":y})
			# Unchanged adjacent source levels mean identical GPU chain at LOD.
			var lo:=floori(lod)
			var hi:=mini(6,lo+1)
			var unchanged:bool=(lo==0 or path[lo]=="box") and (lod==float(lo) or path[hi]=="box")
			if unchanged:
				need(x.readback_hex_sha256==y.readback_hex_sha256,label+" unchanged adjacent native raw parity",{"lod":lod,"phase":j})
		if not structure_ok:
			break
		for j in range(1,3):
			var r:=motion(raw_masks[j-1],raw_masks[j],refs[j-1],refs[j])
			var m:=motion(mix_masks[j-1],mix_masks[j],refs[j-1],refs[j])
			var ok:=float(m.mismatch)<=float(r.mismatch)+MOTION_BUDGET+EPS
			if not ok:
				quality_failures+=1
				need(false,label+" explicit B phase motion budget",{"lod":lod,"phase_pair":j})
			rows.append({"tag":label,"lod":lod,"phase_pair":[j-1,j],"raw_motion":r,"mixed_motion":m,"violation":not ok})
	need(structure_ok and count==45,label+" complete predetermined phase/LOD comparisons",count)
	need(observed_change_pixels>0,label+" native mixed silhouette difference positive",observed_change_pixels)
	return {"tag":label,"methods":path,"selected":true,"valid":failures==before,"quality_accepted":structure_ok and count==45 and quality_failures==0 and failures==before,"quality_failures":quality_failures,"observed_changed_pixels":observed_change_pixels,"samples":count,"raw_mae":raw_error_sum/maxi(1,count),"mixed_mae":mixed_error_sum/maxi(1,count)}
func run():
	if not setup():
		quit(2)
		return
	var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://mixed_locked_B.json"))
	if not (manifest is Dictionary) or manifest.get("source_blob")!="c797b38168d4f542e4836fc45ab1718b887330b9" or manifest.get("budget")!="B_exploratory_locked_fourth_grid_fail_closed":
		need(false,"exact locked manifest metadata")
		quit(2)
		return
	var outcomes:Array=[]
	var selected:=0
	var accepted:=0
	var raw_total:=0.0
	var mixed_fail_closed_total:=0.0
	for seed_row in manifest.get("seeds",[]):
		var seed:int=seed_row["seed"]
		var choices:Dictionary=seed_row["choices"]
		for name_value in ["kelp","fence","dense","islands"]:
			var name:String=name_value
			var r:Dictionary=await inspect_case(seed,name,choices[name])
			outcomes.append(r)
			if r.get("selected",false):
				selected+=1
				var raw_mae:float=r.get("raw_mae",0.0)
				raw_total+=raw_mae
				if r.get("quality_accepted",false):
					accepted+=1
					mixed_fail_closed_total+=float(r["mixed_mae"])
				else:
					mixed_fail_closed_total+=raw_mae
	need(outcomes.size()==8 and selected==4,"all locked authored cases including raw refusal controls",{"cases":outcomes.size(),"selected":selected})
	print("BOSUN_NATIVE_MIXED_B="+JSON.stringify({"checks":checks,"failures":failures,"device":RenderingServer.get_video_adapter_name(),"grid":SIDE,"selected":selected,"accepted_on_this_native_grid":accepted,"raw_selected_mae":raw_total/maxi(1,selected),"mixed_fail_closed_mae":mixed_fail_closed_total/maxi(1,selected),"outcomes":outcomes,"rows":rows}))
	quit(1 if failures else 0)
