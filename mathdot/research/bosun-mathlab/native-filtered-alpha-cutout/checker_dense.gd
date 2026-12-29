extends SceneTree
# Separate native checker negative control. Prior 96x96 lattice intentionally
# retained in original failed fixture; no moderate-mask changes.
const SIZES:=[128,192]
const PHASES:=[Vector2.ZERO,Vector2(.0625/64.0,.0625/64.0),Vector2(-.0625/64.0,.0625/64.0)]
var failures:=0
var checks:=0
var rows:Array=[]
var vp:SubViewport
var mat:ShaderMaterial
func _initialize():
	call_deferred("run")
func need(ok:bool,label:String,detail:Variant=null):
	checks+=1
	if not ok:
		failures+=1
		push_error("BOSUN_CHECKER_FAIL "+label+" "+str(detail))
func rgba(alpha:PackedByteArray)->PackedByteArray:
	var a:=PackedByteArray()
	a.resize(alpha.size()*4)
	a.fill(255)
	for i in range(alpha.size()):
		a[i*4+3]=alpha[i]
	return a
func setup()->bool:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		need(false,"actual Forward+ Vulkan required")
		return false
	vp=SubViewport.new()
	vp.size=Vector2i(128,128)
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
	var quad:=MeshInstance3D.new()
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
	return true
func capture(tex:ImageTexture,lod:float,phase:Vector2,n:int)->PackedByteArray:
	vp.size=Vector2i(n,n)
	mat.set_shader_parameter("alpha_tex",tex)
	mat.set_shader_parameter("fixed_lod",lod)
	mat.set_shader_parameter("phase",phase)
	for i in range(10):
		await process_frame
		await RenderingServer.frame_post_draw
	var image:=vp.get_texture().get_image()
	var result:=PackedByteArray()
	if image==null or image.get_size()!=Vector2i(n,n) or image.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		need(false,"actual HDR capture")
		return result
	result.resize(n*n)
	var valid:=true
	for y in range(n):
		for x in range(n):
			var c:=image.get_pixel(x,y)
			valid=valid and is_finite(c.r) and absf(c.r-c.g)<.003 and absf(c.r-c.b)<.003 and (absf(c.r)<.003 or absf(c.r-1.0)<.003)
			result[y*n+x]=1 if c.r>.5 else 0
	need(valid,"native binary checker silhouette")
	return result
func count_on(mask:PackedByteArray)->int:
	var t:=0
	for b in mask:
		t+=b
	return t
func exact_checker(x:int,y:int,n:int,phase:Vector2)->float:
	var X:=((float(x)+.5)/n+phase.x)*64.0-.5
	var Y:=((float(y)+.5)/n+phase.y)*64.0-.5
	var ix:=floori(X)
	var iy:=floori(Y)
	var fx:=X-float(ix)
	var fy:=Y-float(iy)
	# Closed bilinear checker formula with first corner parity.
	var sign_value:=1.0 if ((ix+iy)&1)!=0 else -1.0
	return .5+sign_value*.5*(1.0-2.0*fx)*(1.0-2.0*fy)
func constant_tex(code:int)->ImageTexture:
	var a:=PackedByteArray()
	a.resize(4)
	a.fill(code)
	return ImageTexture.create_from_image(Image.create_from_data(2,2,false,Image.FORMAT_RGBA8,rgba(a)))
func run():
	if not setup():
		quit(2)
		return
	var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://chains.json"))
	if not (manifest is Dictionary) or manifest.get("source_blob")!="c797b38168d4f542e4836fc45ab1718b887330b9":
		need(false,"exact pinned checker manifest")
		quit(2)
		return
	var c:Dictionary=manifest["chains"]["checker"]
	var alpha:=str(c["base"]).hex_decode()
	var valid_base:=alpha.size()==4096
	if valid_base:
		for y in range(64):
			for x in range(64):
				valid_base=valid_base and alpha[y*64+x]==(255 if ((x+y)&1)!=0 else 0)
	need(valid_base,"exact original checker base codes")
	var all_coarse_constant:=true
	for l in range(6):
		var bytes:=str(c["filtered"][l]).hex_decode()
		var n:=64>>(l+1)
		all_coarse_constant=all_coarse_constant and bytes.size()==n*n
		for b in bytes:
			all_coarse_constant=all_coarse_constant and b==128
		alpha.append_array(bytes)
	need(all_coarse_constant,"exact original filtered constant mip codes128")
	var data:=rgba(alpha)
	var image:=Image.create_from_data(64,64,true,Image.FORMAT_RGBA8,data)
	need(image!=null and image.get_data()==data,"actual original checker chain native bytes")
	if image==null:
		quit(2)
		return
	var tex:=ImageTexture.create_from_image(image)
	for size_value in SIZES:
		var n:int=size_value
		for phase_value in PHASES:
			var phase:Vector2=phase_value
			var m:=await capture(tex,0.0,phase,n)
			var coarse:=await capture(tex,5.0,phase,n)
			var wanted:=0
			var errors:=0
			var min_margin:=1.0
			if m.size()==n*n:
				for y in range(n):
					for x in range(n):
						var a:=exact_checker(x,y,n,phase)
						var keep:=1 if a>=.5 else 0
						wanted+=keep
						min_margin=minf(min_margin,absf(a-.5))
						errors+=1 if m[y*n+x]!=keep else 0
			need(wanted*2==n*n and min_margin>.007,"analytic phase lattice exact half, all robust",{"n":n,"phase":phase,"wanted":wanted,"margin":min_margin})
			need(m.size()==n*n and count_on(m)==wanted and errors==0,"actual base checker exact half and pixel parity",{"n":n,"actual":count_on(m),"errors":errors})
			need(coarse.size()==n*n and count_on(coarse)==n*n and absf(float(count_on(coarse)-count_on(m))/float(n*n))>.4,"actual coarse constant unresolved, original >.4 gate",{"n":n,"coarse":count_on(coarse)})
			rows.append({"grid":n,"phase":[phase.x,phase.y],"oracle_min_margin":min_margin,"oracle_coverage":float(wanted)/(n*n),"actual_base":float(count_on(m))/(n*n),"actual_coarse":float(count_on(coarse))/(n*n),"pixel_mismatches":errors})
	# Encoded hard threshold bracket checks actual all/none independently,
	# not a refit of the exact stored coarse chain.
	var below:=await capture(constant_tex(127),0.0,Vector2.ZERO,128)
	var above:=await capture(constant_tex(128),0.0,Vector2.ZERO,128)
	need(below.size()==128*128 and above.size()==128*128 and count_on(below)==0 and count_on(above)==128*128,"actual UNORM8 127/128 hard threshold all-or-none")
	print("BOSUN_NATIVE_CHECKER_DENSE="+JSON.stringify({"checks":checks,"failures":failures,"device":RenderingServer.get_video_adapter_name(),"rows":rows}))
	quit(1 if failures else 0)
