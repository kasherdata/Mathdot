extends SceneTree

# Diagnostic-only sibling of test.gd (blob 11c80a848e30ee4ada7a39a807d060059fae769c).
# Original gates and render schedule retained. Do not stop on phase gate failure; record all phases.
const SIZE := Vector2i(256, 192)
const BOX := Rect2i(60, 44, 128, 96)
const WORLD_HEIGHT := 3.0
var full: SubViewport
var crop: SubViewport
var camera: Camera3D
var crop_cam: Camera3D
var actor: MeshInstance3D
var occluder: MeshInstance3D
var transparent_object: MeshInstance3D
var failures: Array[String] = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)

func next_frames(count: int) -> void:
	for i in range(count):
		await process_frame
		await RenderingServer.frame_post_draw

func viewport(dim: Vector2i, own_world: bool) -> SubViewport:
	var v := SubViewport.new()
	v.size = dim
	v.own_world_3d = own_world
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale = 1.0
	v.msaa_3d = Viewport.MSAA_DISABLED
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	v.use_taa = false
	root.add_child(v)
	return v

func cam(v: SubViewport, height: float) -> Camera3D:
	var c := Camera3D.new()
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.projection = Camera3D.PROJECTION_ORTHOGONAL
	c.size = height
	c.near = 0.1
	c.far = 30.0
	v.add_child(c)
	c.current = true
	return c

func material(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	return m

func box(pos: Vector3, extent: Vector3, mat: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = extent
	var n := MeshInstance3D.new()
	n.mesh = b
	n.position = pos
	n.material_override = mat
	full.add_child(n)
	return n

func setup() -> void:
	full = viewport(SIZE, true)
	crop = viewport(BOX.size, false)
	crop.world_3d = full.find_world_3d()
	camera = cam(full, WORLD_HEIGHT)
	crop_cam = cam(crop, WORLD_HEIGHT * float(BOX.size.y) / SIZE.y)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.08, 0.10, 0.16)
	full.add_child(env)

	# Explicitly opaque scene with fine detail on a rotating box,
	# non-character foreground and background geometry submitted before/after.
	var shader := Shader.new()
	shader.code = "shader_type spatial; render_mode unshaded; void fragment(){float p=0.5+0.42*cos(6.28318530718*(54.0*UV.x+19.0*UV.y)); ALBEDO=vec3(p*0.82,p*0.82,p*0.92);}"
	var proc := ShaderMaterial.new()
	proc.shader = shader
	box(Vector3(0,0,-1), Vector3(3.4,2.6,.15), material(Color(.12,.29,.53)))
	box(Vector3(-.84,.20,-.4),Vector3(.36,1.55,.25),material(Color(.05,.82,.09)))
	actor = box(Vector3(0,0,0),Vector3(1.05,1.08,.36),proc)
	box(Vector3(.98,-.25,-.55),Vector3(.28,1.2,.24),material(Color(.05,.82,.09)))
	occluder = box(Vector3(-.18,0,.68),Vector3(.18,1.38,.17),material(Color(.94,.03,.04)))
	box(Vector3(.39,-.29,.55),Vector3(.28,.18,.2),material(Color(.94,.03,.04)))
	var alpha := material(Color(1,.7,.1,.35))
	alpha.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	transparent_object = box(Vector3(.05,.08,.85),Vector3(.48,.55,.1),alpha)
	transparent_object.visible = false

func phase(k: int) -> void:
	camera.position = Vector3(-.32 + .105*k,.12*sin(.73*k),5)
	camera.look_at(Vector3(.06*cos(.8*k),0,0))
	actor.position.x = .06*sin(.87*k)
	actor.rotation_degrees = Vector3(8*sin(.5*k),-16+4*k,6*cos(.63*k))
	occluder.position.x = -.18+.035*sin(.94*k)
	var transform := camera.global_transform
	var units := WORLD_HEIGHT/float(SIZE.y)
	var delta := Vector2(BOX.position) + Vector2(BOX.size)*.5 - Vector2(SIZE)*.5
	transform.origin += transform.basis.x*delta.x*units-transform.basis.y*delta.y*units
	crop_cam.global_transform = transform

func linear(c: Color) -> Vector3:
	var a := c.srgb_to_linear()
	return Vector3(a.r,a.g,a.b)

func average(im: Image, pt: Vector2i, factor: int) -> Vector3:
	var v := Vector3.ZERO
	for j in range(factor):
		for i in range(factor):
			v += linear(im.get_pixel(pt.x*factor+i,pt.y*factor+j))
	return v/float(factor*factor)

func shot(v: SubViewport, extent: Vector2i) -> Image:
	v.size = extent
	await next_frames(8)
	var im := v.get_texture().get_image()
	check(im.get_size()==extent,"capture extent mismatch")
	return im

# This is explicitly a fixture allowlist, NOT a general engine scene classifier.
# A production dispatcher must establish camera/sample/state/dependency guarantees itself.
func admissible(known_opaque_scene: bool, orthographic: bool, independent_shading: bool) -> bool:
	return known_opaque_scene and orthographic and independent_shading and not transparent_object.visible

func composite(base: Image, enhanced: Image, eligible: bool) -> Image:
	var result := base.duplicate() as Image
	if not eligible:
		return result
	for y in range(BOX.size.y):
		for x in range(BOX.size.x):
			var p := Vector2i(x,y)
			var c := average(enhanced,p,2)
			result.set_pixelv(BOX.position+p,Color(c.x,c.y,c.z).linear_to_srgb())
	return result

func dominant(c: Vector3, cls: int, threshold: float) -> bool:
	if cls==0:
		return c.x>c.y+threshold and c.x>c.z+threshold
	return c.y>c.x+threshold and c.y>c.z+threshold

func rgb(c: Vector3) -> Array:
	return [c.x,c.y,c.z]

func count_samples(im: Image, p: Vector2i, factor: int, cls: int, threshold: float) -> int:
	var result := 0
	for y in range(factor):
		for x in range(factor):
			if dominant(linear(im.get_pixel(p.x*factor+x,p.y*factor+y)),cls,threshold):
				result += 1
	return result

func neighborhood_unanimous(im: Image, p: Vector2i, cls: int, threshold: float) -> bool:
	for y in range(-1,2):
		for x in range(-1,2):
			var q := p+Vector2i(x,y)
			if not Rect2i(Vector2i.ZERO,SIZE).has_point(q):
				return false
			if count_samples(im,q,4,cls,threshold)!=16:
				return false
	return true

func diagnostic_new() -> Dictionary:
	return {"reference_mixed":0,"reference_unanimous":0,"candidate_wrong_mixed":0,"candidate_wrong_unanimous":0,"candidate_wrong_neighborhood_unanimous":0,"baseline_wrong_mixed":0,"baseline_wrong_unanimous":0,"candidate_wrong_raw2_all_qualify":0,"candidate_wrong_raw2_none_qualify":0,"candidate_wrong_raw2_some_qualify":0,"candidate_wrong_refsubpixel_count_histogram":{},"candidate_wrong_ref_class_examples":[],"candidate_wrong_interior_examples":[]}

func diagnose_cell(d: Dictionary, cls: int, p: Vector2i, bp: Vector3, cp: Vector3, rp: Vector3, enhanced: Image, ref: Image) -> void:
	var strong := .45 if cls==0 else .40
	var weak := .30 if cls==0 else .25
	var count := count_samples(ref,BOX.position+p,4,cls,strong)
	var unanimous := count==16
	var group := "unanimous" if unanimous else "mixed"
	d["reference_"+group]+=1
	if not dominant(bp,cls,weak):
		d["baseline_wrong_"+group]+=1
	if dominant(cp,cls,weak):
		return
	d["candidate_wrong_"+group]+=1
	var raw_count := count_samples(enhanced,p,2,cls,weak)
	if raw_count==4:
		d["candidate_wrong_raw2_all_qualify"]+=1
	elif raw_count==0:
		d["candidate_wrong_raw2_none_qualify"]+=1
	else:
		d["candidate_wrong_raw2_some_qualify"]+=1
	var hist_key := str(count)
	d.candidate_wrong_refsubpixel_count_histogram[hist_key]=d.candidate_wrong_refsubpixel_count_histogram.get(hist_key,0)+1
	var interior := unanimous and neighborhood_unanimous(ref,BOX.position+p,cls,strong)
	if interior:
		d.candidate_wrong_neighborhood_unanimous+=1
	var examples: Array = d.candidate_wrong_interior_examples if interior else d.candidate_wrong_ref_class_examples
	if examples.size()<10:
		var refs: Array = []
		var raw: Array = []
		for y in range(4):
			for x in range(4):
				refs.append(rgb(linear(ref.get_pixel((BOX.position.x+p.x)*4+x,(BOX.position.y+p.y)*4+y))))
		for y in range(2):
			for x in range(2):
				raw.append(rgb(linear(enhanced.get_pixel(p.x*2+x,p.y*2+y))))
		examples.append({"pixel":[BOX.position.x+p.x,BOX.position.y+p.y],"reference_class_samples":count,"raw2_qualifying_samples":raw_count,"reference_rgb":rgb(rp),"baseline_rgb":rgb(bp),"composite_rgb":rgb(cp),"raw2_mean_rgb":rgb(average(enhanced,p,2)),"raw2_rgb":raw,"reference_samples_rgb":refs})

func run() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Visible Forward+ required")
		quit(2)
		return
	# Keep a fixed modest load and avoid timing or pressure claims.
	Engine.max_fps = 30
	setup()
	await next_frames(8)
	var rows: Array[Dictionary] = []
	var sum_base := 0.0
	var sum_candidate := 0.0
	var sum_align := 0.0
	var sum_motion_base := 0.0
	var sum_motion_candidate := 0.0
	var last_b := PackedVector3Array()
	var last_c := PackedVector3Array()
	var last_r := PackedVector3Array()
	var n := BOX.size.x*BOX.size.y
	for k in range(8):
		phase(k)
		var failures_before_capture := failures.size()
		var b := await shot(full,SIZE)
		var alignment := await shot(crop,BOX.size)
		var enhanced := await shot(crop,BOX.size*2)
		var ref := await shot(full,SIZE*4)
		check(admissible(true,true,true),"opaque fixture eligible")
		if failures.size()!=failures_before_capture:
			break
		var combined := composite(b,enhanced,admissible(true,true,true))
		for y in range(SIZE.y):
			for x in range(SIZE.x):
				var p := Vector2i(x,y)
				if not BOX.has_point(p):
					check(combined.get_pixelv(p)==b.get_pixelv(p),"outside crop must remain bit-identical")
		var e0 := 0.0
		var e2 := 0.0
		var ea := 0.0
		var border0 := 0.0
		var border2 := 0.0
		var red_refs := 0
		var red_candidate_wrong := 0
		var green_refs := 0
		var green_candidate_wrong := 0
		var red_d := diagnostic_new()
		var green_d := diagnostic_new()
		var temporal0 := 0.0
		var temporal2 := 0.0
		var cur_b := PackedVector3Array()
		var cur_c := PackedVector3Array()
		var cur_r := PackedVector3Array()
		for y in range(BOX.size.y):
			for x in range(BOX.size.x):
				var p := Vector2i(x,y)
				var bp := linear(b.get_pixelv(BOX.position+p))
				var ap := linear(alignment.get_pixelv(p))
				var cp := linear(combined.get_pixelv(BOX.position+p))
				var rp := average(ref,BOX.position+p,4)
				e0 += (bp-rp).length_squared()
				e2 += (cp-rp).length_squared()
				ea += (ap-bp).length_squared()
				if x<2 or y<2 or x>=BOX.size.x-2 or y>=BOX.size.y-2:
					border0 += (bp-rp).length_squared()
					border2 += (cp-rp).length_squared()
				# Saturated interior samples; edge mixtures are excluded from this ordering check.
				if rp.x>rp.y+.45 and rp.x>rp.z+.45:
					red_refs += 1
					diagnose_cell(red_d,0,p,bp,cp,rp,enhanced,ref)
					if not(cp.x>cp.y+.30 and cp.x>cp.z+.30):
						red_candidate_wrong += 1
				if rp.y>rp.x+.40 and rp.y>rp.z+.40:
					green_refs += 1
					diagnose_cell(green_d,1,p,bp,cp,rp,enhanced,ref)
					if not(cp.y>cp.x+.25 and cp.y>cp.z+.25):
						green_candidate_wrong += 1
				var idx := y*BOX.size.x+x
				if k>0:
					temporal0+=((bp-last_b[idx])-(rp-last_r[idx])).length_squared()
					temporal2+=((cp-last_c[idx])-(rp-last_r[idx])).length_squared()
				cur_b.append(bp)
				cur_c.append(cp)
				cur_r.append(rp)
		last_b=cur_b
		last_c=cur_c
		last_r=cur_r
		sum_base+=e0
		sum_candidate+=e2
		sum_align+=ea
		sum_motion_base+=temporal0
		sum_motion_candidate+=temporal2
		check(red_refs>50 and green_refs>50,"foreground/background visibility controls populated")
		check(red_candidate_wrong==0 and green_candidate_wrong==0,"saturated opaque depth controls agree")
		check(sqrt(ea/(3*n))<=.01,"1x crop registration")
		rows.append({"phase":k,"baseline_rmse":sqrt(e0/(3*n)),"crop2_rmse":sqrt(e2/(3*n)),"registered1_rmse":sqrt(ea/(3*n)),"border_error_ratio":sqrt(border2/maxf(border0,1e-20)),"foreground_samples":red_refs,"foreground_disagreements":red_candidate_wrong,"background_samples":green_refs,"background_disagreements":green_candidate_wrong,"foreground_class_diagnostics":red_d,"background_class_diagnostics":green_d})
	# Unsupported authored cases must refuse before attempting enhanced composition.
	transparent_object.visible=true
	check(not admissible(true,true,true),"visible translucent object refused")
	var unsupported_baseline := await shot(full,SIZE)
	var fallback := composite(unsupported_baseline,Image.new(),admissible(true,true,true))
	check(fallback.get_data()==unsupported_baseline.get_data(),"unsupported scene returns unchanged baseline")
	transparent_object.visible=false
	check(not admissible(false,true,true),"unknown world refused")
	check(not admissible(true,false,true),"perspective refused")
	check(not admissible(true,true,false),"screen/depth/history-dependent shading refused")
	check(rows.size()==8,"all phases completed")
	if rows.size()==8:
		check(sum_base>1e-7,"nontrivial reference error")
		check(sum_candidate<=.85*.85*sum_base,"local 2x reduces aggregate RMSE by 15%")
	print("FOCUS_WORLD_CROP_DIAGNOSTIC=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","rows":rows,"crop_rmse_ratio":sqrt(sum_candidate/maxf(sum_base,1e-20)),"motion_residual_ratio":sqrt(sum_motion_candidate/maxf(sum_motion_base,1e-20)),"registration_rmse":sqrt(sum_align/maxf(1.0,float(3*n*rows.size()))),"outside_crop":"verified bit-identical in CPU composite; not an engine composite","failures":failures}))
	quit(0 if failures.is_empty() else 1)
