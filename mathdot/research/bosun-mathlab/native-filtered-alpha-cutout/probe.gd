extends SceneTree
const SIDE:=96
const N:=SIDE*SIDE
const THRESH:=.5
const ALPHA_FILTER_BOUND:=.007
const AUTHORED:=["kelp","fence","dense","islands"]
const METHODS:=["native_box","native_preserve","box","center","filtered"]
const PHASES:=[Vector2.ZERO,Vector2(.23/64.0,.37/64.0),Vector2(.61/64.0,.13/64.0)]
var checks:=0
var fails:=0
var rows:Array=[]
var vp:SubViewport
var quad:MeshInstance3D
var mat:ShaderMaterial
var observer:MeshInstance3D
func _initialize():
	call_deferred("run")
func need(ok:bool,label:String,detail:Variant=null):
	checks+=1
	if not ok:
		fails+=1
		push_error("BOSUN_ALPHA_GPU_FAIL "+label+" "+str(detail))
func rgba(alpha:PackedByteArray)->PackedByteArray:
	var data:=PackedByteArray()
	data.resize(alpha.size()*4)
	data.fill(255)
	for i in range(alpha.size()):
		data[i*4+3]=alpha[i]
	return data
func build_native(base:PackedByteArray,preserve:bool)->Image:
	var image:=Image.create_from_data(64,64,false,Image.FORMAT_RGBA8,rgba(base))
	if image==null or image.generate_mipmaps(false,preserve,.5,false,false)!=OK:
		need(false,"actual native alpha mip generation")
		return null
	return image
func build_bosun(base:PackedByteArray,mips:Array)->Image:
	var a:=base.duplicate()
	for level in range(6):
		var n:=64>>(level+1)
		var bytes:=str(mips[level]).hex_decode()
		if bytes.size()!=n*n:
			need(false,"exact Bosun chain dimensions")
			return null
		a.append_array(bytes)
	var packed:=rgba(a)
	var image:=Image.create_from_data(64,64,true,Image.FORMAT_RGBA8,packed)
	if image==null or image.get_data()!=packed:
		need(false,"exact Bosun native image pack")
		return null
	return image
func levels(image:Image)->Array:
	var data:=image.get_data()
	var out:Array=[]
	for level in range(image.get_mipmap_count()+1):
		var n:=64>>level
		var a:=PackedFloat64Array()
		a.resize(n*n)
		var ofs:=image.get_mipmap_offset(level)
		for i in range(n*n):
			a[i]=float(data[ofs+i*4+3])/255.0
		out.append(a)
	return out
func bilinear(values:PackedFloat64Array,n:int,u:float,v:float)->float:
	var x:=u*n-.5
	var y:=v*n-.5
	var ix:=floori(x)
	var iy:=floori(y)
	var fx:=x-ix
	var fy:=y-iy
	var x0:int=posmod(ix,n)
	var x1:int=posmod(ix+1,n)
	var y0:int=posmod(iy,n)
	var y1:int=posmod(iy+1,n)
	return lerpf(lerpf(values[y0*n+x0],values[y0*n+x1],fx),lerpf(values[y1*n+x0],values[y1*n+x1],fx),fy)
func sampled(a:Array,u:float,v:float,lod:float)->float:
	var l:=floori(clampf(lod,0.0,6.0))
	var m:=mini(6,l+1)
	var f:=clampf(lod,0.0,6.0)-l
	return lerpf(bilinear(a[l],64>>l,u,v),bilinear(a[m],64>>m,u,v),f)
func setup()->bool:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		need(false,"actual nonheadless Forward+ Vulkan")
		return false
	vp=SubViewport.new()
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
	var camera:=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.size=2.0
	camera.position=Vector3(0,0,5)
	vp.add_child(camera)
	camera.make_current()
	quad=MeshInstance3D.new()
	var qm:=QuadMesh.new()
	qm.size=Vector2(2.2,2.2)
	quad.mesh=qm
	quad.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	var s:=Shader.new()
	s.code="""shader_type spatial;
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
	mat=ShaderMaterial.new()
	mat.shader=s
	quad.material_override=mat
	vp.add_child(quad)
	# Fixed independent depth observer; enabled only for one depth witness.
	var ds:=Shader.new()
	ds.code="""shader_type spatial;
render_mode unshaded,cull_disabled,depth_draw_never,depth_test_disabled;
uniform sampler2D depth_tex:hint_depth_texture,filter_nearest,repeat_disable;
void vertex(){POSITION=vec4(VERTEX.xy,1.0,1.0);}
void fragment(){ALBEDO=vec3(texture(depth_tex,SCREEN_UV).r>.001?1.0:0.0);}
"""
	var dm:=ShaderMaterial.new()
	dm.shader=ds
	observer=MeshInstance3D.new()
	var om:=QuadMesh.new()
	om.size=Vector2(2,2)
	observer.mesh=om
	observer.material_override=dm
	observer.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	observer.visible=false
	vp.add_child(observer)
	return true
func capture(tex:ImageTexture,lod:float,phase:Vector2,depth:bool=false)->Image:
	mat.set_shader_parameter("alpha_tex",tex)
	mat.set_shader_parameter("fixed_lod",lod)
	mat.set_shader_parameter("phase",phase)
	observer.visible=depth
	for i in range(10):
		await process_frame
		await RenderingServer.frame_post_draw
	var image:=vp.get_texture().get_image()
	if image==null or image.get_size()!=Vector2i(SIDE,SIDE) or image.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		need(false,"actual HDR native alpha viewport")
		return null
	return image
func mask_from(image:Image)->PackedByteArray:
	var m:=PackedByteArray()
	if image==null:
		return m
	m.resize(N)
	var valid:=true
	for y in range(SIDE):
		for x in range(SIDE):
			var color:=image.get_pixel(x,y)
			valid=valid and is_finite(color.r) and is_finite(color.g) and is_finite(color.b) and absf(color.r-color.g)<.003 and absf(color.r-color.b)<.003
			valid=valid and (absf(color.r)<.003 or absf(color.r-1.0)<.003)
			m[y*SIDE+x]=1 if color.r>.5 else 0
	need(valid,"actual binary unshaded silhouette")
	return m
func coverage(m:PackedByteArray)->float:
	var n:=0
	for b in m:
		n+=b
	return float(n)/maxi(1,m.size())
func iou(a:PackedByteArray,b:PackedByteArray)->float:
	var I:=0
	var U:=0
	if a.size()!=N or b.size()!=N:
		return -1.0
	for i in range(N):
		I+=1 if a[i]!=0 and b[i]!=0 else 0
		U+=1 if a[i]!=0 or b[i]!=0 else 0
	return float(I)/U if U>0 else 1.0
func changed(a:PackedByteArray,b:PackedByteArray)->float:
	var n:=0
	if a.size()!=N or b.size()!=N:
		return -1.0
	for i in range(N):
		n+=1 if a[i]!=b[i] else 0
	return float(n)/N
func measured(tex:ImageTexture,a:Array,lod:float,phase:Vector2,tag:String,reference:PackedByteArray)->PackedByteArray:
	var im:=await capture(tex,lod,phase)
	var m:=mask_from(im)
	if m.size()!=N:
		return m
	var robust_wrong:=0
	var all_wrong:=0
	var ambiguous:=0
	var expected_count:=0
	for y in range(SIDE):
		for x in range(SIDE):
			var alpha:=sampled(a,(float(x)+.5)/SIDE+phase.x,(float(y)+.5)/SIDE+phase.y,lod)
			var expected:=1 if alpha>=THRESH else 0
			expected_count+=expected
			if absf(alpha-THRESH)<=ALPHA_FILTER_BOUND:
				ambiguous+=1
			if m[y*SIDE+x]!=expected:
				all_wrong+=1
				if absf(alpha-THRESH)>ALPHA_FILTER_BOUND:
					robust_wrong+=1
	need(robust_wrong==0,tag+" actual alpha-scissor robust oracle",{"wrong":all_wrong,"robust_wrong":robust_wrong,"near_threshold":ambiguous})
	var ref_cov:=coverage(reference) if reference.size()==N else coverage(m)
	rows.append({"tag":tag,"lod":lod,"phase":[phase.x,phase.y],"coverage":coverage(m),"ideal_discrete_coverage":float(expected_count)/N,"base_coverage":ref_cov,"abs_coverage_error":absf(coverage(m)-ref_cov),"iou":iou(m,reference) if reference.size()==N else 1.0,"all_threshold_mismatches":all_wrong,"robust_threshold_mismatches":robust_wrong,"near_threshold_samples":ambiguous,"binary_mask_hex_sha256":m.hex_encode().sha256_text()})
	return m
func run():
	if not setup():
		quit(2)
		return
	var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://chains.json"))
	if not (manifest is Dictionary) or manifest.get("source_blob")!="c797b38168d4f542e4836fc45ab1718b887330b9":
		need(false,"exact pinned Bosun chain manifest")
		quit(2)
		return
	var chains:Dictionary=manifest.get("chains",{})
	var moderate_box:=0.0
	var moderate_filtered:=0.0
	var moderate_native:=0.0
	var moderate_rows:=0
	for name in AUTHORED:
		var row:Dictionary=chains.get(name,{})
		var base:=str(row.get("base","")).hex_decode()
		if base.size()!=4096:
			need(false,"exact authored base "+name)
			continue
		var images:Dictionary={}
		images["native_box"]=build_native(base,false)
		images["native_preserve"]=build_native(base,true)
		for method in ["box","center","filtered"]:
			images[method]=build_bosun(base,row.get(method,[]))
		var textures:Dictionary={}
		var dec:Dictionary={}
		for method in METHODS:
			var image:=images[method] as Image
			if image==null:
				need(false,name+" image "+method)
				continue
			need(image.get_format()==Image.FORMAT_RGBA8 and image.get_data().size()==21844 and image.get_mipmap_count()==6,name+" same actual storage "+method)
			textures[method]=ImageTexture.create_from_image(image)
			dec[method]=levels(image)
		if textures.size()!=METHODS.size():
			continue
		var base_masks:Array=[]
		for phase in PHASES:
			var ref:=await measured(textures["box"],dec["box"],0.0,phase,name+" base",PackedByteArray())
			base_masks.append(ref)
		for method in METHODS:
			for l in [1.0,2.0,3.0]:
				var m:=await measured(textures[method],dec[method],l,PHASES[0],name+" "+method,base_masks[0])
				var err:=absf(coverage(m)-coverage(base_masks[0]))
				if method=="box":
					moderate_box+=err
					moderate_rows+=1
				elif method=="filtered":
					moderate_filtered+=err
				elif method=="native_box":
					moderate_native+=err
		for method in ["native_box","box","filtered"]:
			var motion:Array=[]
			for j in range(3):
				var phase:Vector2=PHASES[j]
				motion.append(await measured(textures[method],dec[method],2.5,phase,name+" fractional "+method,base_masks[j]))
			var cov_min:=1.0
			var cov_max:=0.0
			for m in motion:
				cov_min=minf(cov_min,coverage(m))
				cov_max=maxf(cov_max,coverage(m))
			rows.append({"tag":name+" phase variation "+method,"lod":2.5,"coverage_range":cov_max-cov_min,"observed_phase_change":[changed(motion[0],motion[1]),changed(motion[1],motion[2])],"base_phase_change":[changed(base_masks[0],base_masks[1]),changed(base_masks[1],base_masks[2])]})
		if name=="kelp":
			var surface:=await capture(textures["filtered"],2.0,PHASES[0])
			var depth:=await capture(textures["filtered"],2.0,PHASES[0],true)
			var sm:=mask_from(surface)
			var dm:=mask_from(depth)
			need(sm.size()==N and dm.size()==N and coverage(sm)>.01 and coverage(sm)<.99 and sm==dm,"actual native alpha-scissor depth silhouette identity",{"surface":coverage(sm),"depth":coverage(dm)})
			observer.visible=false
		if name=="dense":
			for method in ["box","filtered"]:
				await measured(textures[method],dec[method],5.0,PHASES[0],name+" coarse negative "+method,base_masks[0])
	# Full/empty native controls and impossible coarse checker control.
	for name in ["full","empty","checker"]:
		var row:Dictionary=chains.get(name,{})
		var base:=str(row.get("base","")).hex_decode()
		var img:=build_bosun(base,row["filtered"])
		if img==null:
			continue
		var tex:=ImageTexture.create_from_image(img)
		var a:=levels(img)
		var ref:=await measured(tex,a,0.0,PHASES[0],name+" base control",PackedByteArray())
		var coarse:=await measured(tex,a,5.0,PHASES[0],name+" coarse control",ref)
		if name=="full":
			need(coverage(ref)==1.0 and coverage(coarse)==1.0,"full alpha positive")
		elif name=="empty":
			need(coverage(ref)==0.0 and coverage(coarse)==0.0,"empty alpha negative")
		else:
			need(absf(coverage(coarse)-coverage(ref))>.4,"checker unresolved coarse impossibility positive",{"base":coverage(ref),"coarse":coverage(coarse)})
	need(moderate_rows==12,"all moderate 32/16/8 rows actual",moderate_rows)
	need(moderate_filtered<moderate_box*.5,"actual moderate filtered coverage improves vs exact Bosun box",{"box":moderate_box,"filtered":moderate_filtered,"native_box":moderate_native})
	print("BOSUN_NATIVE_ALPHA_GPU="+JSON.stringify({"checks":checks,"failures":fails,"device":RenderingServer.get_video_adapter_name(),"moderate_rows":moderate_rows,"moderate_box_mae":moderate_box/maxi(1,moderate_rows),"moderate_filtered_mae":moderate_filtered/maxi(1,moderate_rows),"moderate_native_box_mae":moderate_native/maxi(1,moderate_rows),"rows":rows}))
	quit(1 if fails else 0)
