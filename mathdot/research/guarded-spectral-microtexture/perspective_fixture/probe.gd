extends SceneTree
const SIZE:=384
const TEX:=256
const TAN_FOV:=0.5773502691896258
const DEPTH:=3.0
const SCALE:=Vector2(0.65,0.65)
const LIMIT:=0.005
const REF_TOL:=0.0008
const W:=[[80,0,0.09,0.3],[0,78,0.10,1.7],[80,78,0.04,2.2],[80,-78,0.025,4.1]]
const L:=[[2,3,0.08,0.2],[17,-11,0.07,0.4],[91,2,0.045,1.1],[5,87,0.04,2.5],[41,63,0.025,3.6],[77,-45,0.02,4.7],[80,91,0.015,5.0],[8,8,0.005,6.2],[89,-74,0.001,0.9],[43,22,0.001,2.1]]
const DENSE:=[[1,4,0.02,0.1],[4,11,0.02,0.3],[11,-5,0.02,0.5],[17,91,0.02,0.7],[23,-19,0.02,0.9],[31,51,0.02,1.3],[42,-37,0.02,1.7],[51,11,0.02,2.1],[62,-15,0.02,2.7],[73,21,0.02,3.1],[82,39,0.02,3.6],[95,-87,0.02,4.0]]
const QUAD_JSON:='{"8":[[-0.48014492824876814,0.05061426814518839],[-0.3983332387068134,0.11119051722668723],[-0.2627662049581645,0.1568533229389437],[-0.09171732124782489,0.181341891689181],[0.09171732124782489,0.181341891689181],[0.2627662049581645,0.1568533229389437],[0.3983332387068134,0.11119051722668723],[0.48014492824876814,0.05061426814518839]],"16":[[-0.49470046749582497,0.013576229705875926],[-0.4722875115366163,0.031126761969323888],[-0.4328156011939159,0.04757925584124645],[-0.3777022041775015,0.06231448562776697],[-0.3089381222013219,0.07479799440828841],[-0.22900838882861368,0.08457825969750121],[-0.14080177538962946,0.0913017075224618],[-0.04750625491881872,0.09472530522753424],[0.04750625491881872,0.09472530522753424],[0.14080177538962946,0.0913017075224618],[0.22900838882861368,0.08457825969750121],[0.3089381222013219,0.07479799440828841],[0.3777022041775015,0.06231448562776697],[0.4328156011939159,0.04757925584124645],[0.4722875115366163,0.031126761969323888],[0.49470046749582497,0.013576229705875926]],"32":[[-0.4986319309247408,0.0035093050047347607],[-0.4928057557726342,0.008137197365452854],[-0.4823811277937532,0.01269603265463107],[-0.46745303796886983,0.017136931456510705],[-0.44816057788302605,0.021417949011113352],[-0.424683806866285,0.025499029631188077],[-0.3972418979839712,0.029342046739267564],[-0.36609105937014486,0.032911111388180904],[-0.3315221334651076,0.03617289705442431],[-0.29385787862038115,0.03909694789353522],[-0.2534499544661147,0.04165596211347336],[-0.21067563806531767,0.04382604650220187],[-0.16593430114106383,0.04558693934788195],[-0.11964368112606853,0.04692219954040221],[-0.07223598079139824,0.047819360039637424],[-0.024153832843869155,0.04827004425736393],[0.024153832843869155,0.04827004425736393],[0.07223598079139824,0.047819360039637424],[0.11964368112606853,0.04692219954040221],[0.16593430114106383,0.04558693934788195],[0.21067563806531767,0.04382604650220187],[0.2534499544661147,0.04165596211347336],[0.29385787862038115,0.03909694789353522],[0.3315221334651076,0.03617289705442431],[0.36609105937014486,0.032911111388180904],[0.3972418979839712,0.029342046739267564],[0.424683806866285,0.025499029631188077],[0.44816057788302605,0.021417949011113352],[0.46745303796886983,0.017136931456510705],[0.4823811277937532,0.01269603265463107],[0.4928057557726342,0.008137197365452854],[0.4986319309247408,0.0035093050047347607]]}'
const CASES:=[
	{"name":"weave_affine","terms":W,"slope":Vector2.ZERO,"offset":Vector2(0.17,0.29),"kind":0},
	{"name":"layered_oblique","terms":L,"slope":Vector2(0.35,0.1),"offset":Vector2(0.17,0.29),"kind":0},
	{"name":"weave_steep","terms":W,"slope":Vector2(0.8,0.3),"offset":Vector2(0.17,0.29),"kind":1},
	{"name":"weave_steep_moved","terms":W,"slope":Vector2(0.8,0.3),"offset":Vector2(0.17037,0.28979),"kind":1},
	{"name":"dense_refusal","terms":DENSE,"slope":Vector2(0.8,0.3),"offset":Vector2(0.17,0.29),"kind":2}
]
var failures:=0
var checks:=0
var rows:Array[Dictionary]=[]
var times:Array[Dictionary]=[]
var temporal:Dictionary={}
func _initialize()->void:
	call_deferred("_run")
func need(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error("SPECTRAL_PERSPECTIVE "+label)
func frames(n:int)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func capture(mesh:MeshInstance3D,mat:ShaderMaterial,mode:int=-1)->Image:
	mesh.material_override=mat
	if mode>=0:
		mat.set_shader_parameter("mode",mode)
	await frames(2)
	var im:=root.get_texture().get_image()
	if im==null or im.get_size()!=Vector2i(SIZE,SIZE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		need(false,"requires real "+str(SIZE)+" square HDR half")
		return null
	return im
func point(terms:Array,x:float,y:float)->float:
	var v:=0.5
	for t in terms:
		v+=float(t[2])*cos(TAU*(float(t[0])*x+float(t[1])*y)+float(t[3]))
	return v
func make_texture(terms:Array)->ImageTexture:
	var im:=Image.create_empty(TEX,TEX,false,Image.FORMAT_RGBAH)
	for y in range(TEX):
		for x in range(TEX):
			var v:=point(terms,(float(x)+0.5)/TEX,(float(y)+0.5)/TEX)
			im.set_pixel(x,y,Color(v,v,v,1))
	if im.generate_mipmaps()!=OK or im.get_mipmap_count()!=8:
		need(false,"native 256 texture mipmaps")
		return null
	return ImageTexture.create_from_image(im)
func choose(terms:Array)->Dictionary:
	var sorted:=terms.duplicate(true)
	sorted.sort_custom(func(a,b):return absf(float(a[2]))>absf(float(b[2])))
	var packed:=PackedVector4Array()
	packed.resize(8)
	var quantized:Array=[]
	var full:=PackedVector4Array()
	full.resize(12)
	var bound:=0.0
	var a_total:=0.0
	var valid:=terms.size()<=12
	for i in range(sorted.size()):
		var t:Array=sorted[i]
		var q:=PackedFloat32Array(t)
		full[i]=Vector4(q[0],q[1],q[2],q[3])
		for z in t:
			valid=valid and is_finite(float(z))
		valid=valid and float(t[0])==roundf(float(t[0])) and float(t[1])==roundf(float(t[1])) and absf(float(t[0]))<=96 and absf(float(t[1]))<=96
		a_total+=absf(float(t[2]))
		if i<8:
			packed[i]=full[i]
			quantized.append([q[0],q[1],q[2],q[3]])
			bound+=absf(float(t[2])-float(q[2]))+absf(float(q[2]))*minf(2.0,absf(float(t[3])-float(q[3])))
		else:
			bound+=absf(float(t[2]))
	return {"packed":packed,"full":full,"quantized":quantized,"count":mini(8,terms.size()),"bound":bound,"admitted":valid and a_total<=0.5 and bound<=LIMIT}
func geometry(slope:Vector2,offset:Vector2)->ArrayMesh:
	var vertices:=PackedVector3Array()
	var uv:=PackedVector2Array()
	# Oversized screen-space quadrilateral, true world plane z=-d+a*x+b*y.
	# Every vertex is in front of the camera for the fixed slopes in this fixture.
	for ndc in [Vector2(-1.05,-1.05),Vector2(1.05,-1.05),Vector2(1.05,1.05),Vector2(-1.05,1.05)]:
		var ray:Vector2=ndc*TAN_FOV
		var denominator:=1.0+slope.dot(ray)
		need(denominator>0.0,"projected plane positive depth")
		var depth_at:=DEPTH/denominator
		var world_xy:=ray*depth_at
		vertices.append(Vector3(world_xy.x,world_xy.y,-depth_at))
		uv.append(offset+SCALE*world_xy)
	var arrays:=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=vertices
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh
func setup(mat:ShaderMaterial,c:Dictionary)->void:
	mat.set_shader_parameter("slope",c.slope)
	mat.set_shader_parameter("uv_scale",SCALE)
	mat.set_shader_parameter("uv_offset",c.offset)
	mat.set_shader_parameter("depth",DEPTH)
	mat.set_shader_parameter("tan_half_fov",TAN_FOV)
	mat.set_shader_parameter("size_px",float(SIZE))
func color_for(v:float)->Color:
	return Color(0.10+0.65*v,0.12+0.42*v,0.14+0.31*v,1)
func maxrgb(a:Color,b:Color)->float:
	return maxf(absf(a.r-b.r),maxf(absf(a.g-b.g),absf(a.b-b.b)))
func finite_rgb(a:Color)->bool:
	return is_finite(a.r) and is_finite(a.g) and is_finite(a.b)
func luma(c:Color)->float:
	return 0.2126*c.r+0.7152*c.g+0.0722*c.b
func max_diff(a:Image,b:Image)->float:
	var err:=0.0
	for y in range(SIZE):
		for x in range(SIZE):
			err=maxf(err,maxrgb(a.get_pixel(x,y),b.get_pixel(x,y)))
	return err
func midpoint_reference(c:Dictionary,x:int,y:int)->float:
	# Independent CPU direct integration: no sinc or GPU Gauss nodes.
	var slope:Vector2=c.slope
	var offset:Vector2=c.offset
	var acc:=0.0
	const N:=128
	for j in range(N):
		var ry:=TAN_FOV*(1.0-2.0*(float(y)+(float(j)+0.5)/N)/SIZE)
		for i in range(N):
			var rx:=TAN_FOV*(2.0*(float(x)+(float(i)+0.5)/N)/SIZE-1.0)
			var den:float=1.0+float(slope.x)*rx+float(slope.y)*ry
			acc+=point(c.terms,float(offset.x)+float(SCALE.x)*DEPTH*rx/den,float(offset.y)+float(SCALE.y)*DEPTH*ry/den)
	return acc/float(N*N)
func ideal_bound(c:Dictionary,selection:Dictionary,x:int,y:int)->float:
	var slope:Vector2=c.slope
	var rx:=TAN_FOV*(2.0*(float(x)+0.5)/SIZE-1.0)
	var ry:=TAN_FOV*(1.0-2.0*(float(y)+0.5)/SIZE)
	var den:float=1.0+float(slope.x)*rx+float(slope.y)*ry
	var px:=float(SCALE.x)*DEPTH*rx/den
	var py:=float(SCALE.y)*DEPTH*ry/den
	var step:=2.0*TAN_FOV/SIZE
	var gx:=float(slope.x)*step/den
	var gy:=-float(slope.y)*step/den
	var jxx:=float(SCALE.x)*DEPTH*step/den-px*gx
	var jxy:=-py*gx
	var jyx:=-px*gy
	var jyy:=-float(SCALE.y)*DEPTH*step/den-py*gy
	var rho:=0.5*(absf(gx)+absf(gy))
	var bound:float=selection.bound
	for t in selection.quantized:
		var kx:float=t[0]
		var ky:float=t[1]
		var a:=0.5*(absf(kx*jxx+ky*jxy)+absf(kx*jyx+ky*jyy))
		bound+=absf(float(t[2]))*minf(2.0,TAU*a*rho/(1.0-rho))
	return bound
func gauss_capture(mesh:MeshInstance3D,mat:ShaderMaterial,n:int)->Image:
	var nodes:Dictionary=JSON.parse_string(QUAD_JSON)
	var arr:=PackedVector2Array()
	arr.resize(32)
	var list:Array=nodes[str(n)]
	for i in range(n):
		arr[i]=Vector2(list[i][0],list[i][1])
	mat.set_shader_parameter("quadrature",arr)
	mat.set_shader_parameter("quadrature_count",n)
	return await capture(mesh,mat)
func inspect(c:Dictionary,sel:Dictionary,got:Array,marker:Image,reference_image:Image,conv:float,order:int,cpu_err:float)->Dictionary:
	var mse:=[0.0,0.0,0.0]
	var lum_mae:=[0.0,0.0,0.0]
	var grad:=[0.0,0.0,0.0]
	var accepted:=0
	var rejected:=0
	var invalid:=0
	var mismatches:=0
	var deriv_fail:=0
	var bound_fail:=0
	var max_accepted_scalar:=0.0
	for y in range(SIZE):
		for x in range(SIZE):
			var m:=marker.get_pixel(x,y)
			var r:=reference_image.get_pixel(x,y)
			var values:=[got[0].get_pixel(x,y),got[1].get_pixel(x,y),got[2].get_pixel(x,y)]
			if not finite_rgb(m) or not finite_rgb(r) or not finite_rgb(values[0]) or not finite_rgb(values[1]) or not finite_rgb(values[2]):
				invalid+=1
				continue
			if absf(m.b-1.0)>0.001:
				deriv_fail+=1
			if m.r>0.5:
				accepted+=1
				var predicted:=ideal_bound(c,sel,x,y)
				var err:=absf(values[0].r-r.r)/0.65
				max_accepted_scalar=maxf(max_accepted_scalar,err)
				# Bound readback is half-float; slack includes shader arithmetic and
				# independently observed quadrature convergence (not a proof).
				if not sel.admitted or predicted>LIMIT+0.00005 or m.g>LIMIT+0.00001 or m.g+0.00005<predicted or err>m.g+0.0015+REF_TOL/0.65:
					bound_fail+=1
			else:
				rejected+=1
				if values[0].r!=values[2].r or values[0].g!=values[2].g or values[0].b!=values[2].b:
					mismatches+=1
			for j in range(3):
				var a:Color=values[j]
				mse[j]+=(pow(a.r-r.r,2)+pow(a.g-r.g,2)+pow(a.b-r.b,2))/3.0
				lum_mae[j]+=absf(luma(a)-luma(r))
				if x>0:
					var left:Color=got[j].get_pixel(x-1,y)
					grad[j]+=absf((luma(a)-luma(left))-(luma(r)-luma(reference_image.get_pixel(x-1,y))))
				if y>0:
					var up:Color=got[j].get_pixel(x,y-1)
					grad[j]+=absf((luma(a)-luma(up))-(luma(r)-luma(reference_image.get_pixel(x,y-1))))
	need(invalid==0,c.name+" finite")
	need(deriv_fail==0,c.name+" native derivatives within projective neighborhood bound")
	need(bound_fail==0,c.name+" admitted footprint bound")
	need(mismatches==0,c.name+" rejected exact anisotropic fallback")
	if c.kind==0:
		need(accepted>SIZE*SIZE*0.95,c.name+" admitted most")
	elif c.kind==1:
		need(accepted>0 and rejected>0,c.name+" mixed admitted/refused")
	else:
		need(accepted==0,c.name+" dense authored refusal")
	var psnr:Array=[]
	for j in range(3):
		mse[j]/=float(SIZE*SIZE)
		lum_mae[j]/=float(SIZE*SIZE)
		grad[j]/=float(2*SIZE*(SIZE-1))
		psnr.append(-10.0*log(maxf(1e-30,mse[j]))/log(10.0))
	return {"case":c.name,"accepted":accepted,"rejected":rejected,"invalid":invalid,"derivative_fail":deriv_fail,"bound_fail":bound_fail,"refusal_mismatch":mismatches,"ref_order":order,"ref_convergence_rgb":conv,"cpu_midpoint_rgb":cpu_err,"max_accepted_scalar":max_accepted_scalar,"psnr_candidate_tri_anis":psnr,"luma_mae_candidate_tri_anis":lum_mae,"gradient_mae_candidate_tri_anis":grad}
func motion_error(previous:Array,current:Array)->Array:
	var out:=[0.0,0.0,0.0]
	for y in range(SIZE):
		for x in range(SIZE):
			var ref_delta:=luma(current[3].get_pixel(x,y))-luma(previous[3].get_pixel(x,y))
			for j in range(3):
				var delta:=luma(current[j].get_pixel(x,y))-luma(previous[j].get_pixel(x,y))
				out[j]+=absf(delta-ref_delta)
	for j in range(3):
		out[j]/=float(SIZE*SIZE)
	return out
func timing(mesh:MeshInstance3D,candidate:ShaderMaterial,baseline:ShaderMaterial)->void:
	var vp:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	for mode in [0,1,2,2,1,0]:
		mesh.material_override=candidate if mode==0 else baseline
		candidate.set_shader_parameter("mode",0)
		baseline.set_shader_parameter("anisotropic",mode==2)
		await frames(12)
		var samples:Array[float]=[]
		for i in range(8):
			await frames(1)
			var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
			if is_finite(ms) and ms>0.0:
				samples.append(ms)
		times.append({"mode":mode,"viewport_gpu_ms":samples})
func _run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("visible Vulkan RenderingDevice required")
		quit(2)
		return
	root.use_hdr_2d=true
	root.use_taa=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	root.anisotropic_filtering_level=Viewport.ANISOTROPY_8X
	DisplayServer.window_set_size(Vector2i(SIZE,SIZE))
	var we:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.glow_enabled=false
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	we.environment=env
	root.add_child(we)
	var cam:=Camera3D.new()
	cam.fov=60.0
	cam.keep_aspect=Camera3D.KEEP_HEIGHT
	root.add_child(cam)
	cam.make_current()
	var plane:=MeshInstance3D.new()
	plane.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(plane)
	var candidate:=ShaderMaterial.new()
	candidate.shader=preload("res://candidate.gdshader")
	var refmat:=ShaderMaterial.new()
	refmat.shader=preload("res://reference.gdshader")
	var baseline:=ShaderMaterial.new()
	baseline.shader=preload("res://baseline.gdshader")
	await frames(20)
	var previous:Array=[]
	for c in CASES:
		var sel:=choose(c.terms)
		var tex:=make_texture(c.terms)
		if tex==null:
			quit(2)
			return
		plane.mesh=geometry(c.slope,c.offset)
		setup(candidate,c)
		setup(refmat,c)
		for m in [candidate,baseline]:
			m.set_shader_parameter("tri_tex",tex)
			m.set_shader_parameter("aniso_tex",tex)
		candidate.set_shader_parameter("coefficients",sel.packed)
		candidate.set_shader_parameter("term_count",sel.count)
		candidate.set_shader_parameter("asset_eligible",sel.admitted)
		candidate.set_shader_parameter("offline_bound",sel.bound)
		refmat.set_shader_parameter("full_terms",sel.full)
		refmat.set_shader_parameter("full_count",c.terms.size())
		var constant:Image=await capture(plane,candidate,4)
		if constant==null:
			quit(2)
			return
		var constant_error:=0.0
		for y in range(SIZE):
			for x in range(SIZE):
				constant_error=maxf(constant_error,maxrgb(constant.get_pixel(x,y),Color(0.25,0.25,0.25,1)))
		need(constant_error<0.0005,c.name+" full projected coverage and linear HDR constant")
		var got:Array=[]
		for mode in [0,1,2]:
			var im:Image=await capture(plane,candidate,mode)
			if im==null:
				quit(2)
				return
			got.append(im)
		var marker:Image=await capture(plane,candidate,3)
		if marker==null:
			quit(2)
			return
		var q8:Image=await gauss_capture(plane,refmat,8)
		var q16:Image=await gauss_capture(plane,refmat,16)
		if q8==null or q16==null:
			quit(2)
			return
		var conv:=max_diff(q8,q16)
		var order:=16
		var reference_image:=q16
		if conv>REF_TOL:
			var q32:Image=await gauss_capture(plane,refmat,32)
			if q32==null:
				quit(2)
				return
			conv=max_diff(q16,q32)
			reference_image=q32
			order=32
		need(conv<=REF_TOL,c.name+" full reference convergence")
		var cpu_err:=0.0
		for y in [16,SIZE/2,SIZE-17]:
			for x in [16,SIZE/2,SIZE-17]:
				var mid:=midpoint_reference(c,int(x),int(y))
				cpu_err=maxf(cpu_err,maxrgb(reference_image.get_pixel(int(x),int(y)),color_for(mid)))
		need(cpu_err<=0.0015,c.name+" independent CPU midpoint spot check")
		rows.append(inspect(c,sel,got,marker,reference_image,conv,order,cpu_err))
		got.append(reference_image)
		if c.name=="weave_steep":
			previous=got
		elif c.name=="weave_steep_moved":
			temporal={"luma_motion_mae_candidate_tri_anis":motion_error(previous,got)}
			previous=[]
		if c.name=="layered_oblique":
			await timing(plane,candidate,baseline)
	print("NATIVE_SPECTRAL_PERSPECTIVE="+JSON.stringify({"ok":failures==0,"checks":checks,"failures":failures,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"size":SIZE,"anisotropy":root.anisotropic_filtering_level,"rows":rows,"temporal":temporal,"timing":times}))
	quit(0 if failures==0 else 1)
