extends SceneTree
# Fixed authored synthetic linear scalar patterns only. No arbitrary images.
const SIZE := 128
const TEX := 256
const LIMIT := 0.005
const RENDER_SLACK := 0.0015
const DERIV_ENCODED_TOL := 0.001
const PATTERNS := [
	{"name":"weave", "terms":[[80,0,0.09,0.3],[0,78,0.10,1.7],[80,78,0.04,2.2],[80,-78,0.025,4.1]], "accept":true},
	{"name":"brushed", "terms":[[4,95,0.12,0.7],[8,92,0.045,1.1],[9,71,0.02,3.0],[2,3,0.025,5.1]], "accept":true},
	{"name":"layered", "terms":[[2,3,0.08,0.2],[17,-11,0.07,0.4],[91,2,0.045,1.1],[5,87,0.04,2.5],[41,63,0.025,3.6],[77,-45,0.02,4.7],[80,91,0.015,5.0],[8,8,0.005,6.2],[89,-74,0.001,0.9],[43,22,0.001,2.1]], "accept":true},
	{"name":"dense_refusal", "terms":[[1,4,0.02,0.1],[4,11,0.02,0.3],[11,-5,0.02,0.5],[17,91,0.02,0.7],[23,-19,0.02,0.9],[31,51,0.02,1.3],[42,-37,0.02,1.7],[51,11,0.02,2.1],[62,-15,0.02,2.7],[73,21,0.02,3.1],[82,39,0.02,3.6],[95,-87,0.02,4.0]], "accept":false}
]
const CONDITIONS := [
	{"name":"magnify_exact_zero_sinc", "origin":Vector2(0.3,0.7), "dx":Vector2(0.0009765625,0), "dy":Vector2(0,0.0009765625)},
	{"name":"tiny_sinc_periodic_seam", "origin":Vector2(0.9998,1.0003), "dx":Vector2(0.0009765625,0.0000001), "dy":Vector2(-0.0000001,0.001953125)},
	{"name":"anisotropic", "origin":Vector2(-0.41,0.23), "dx":Vector2(0.015625,0), "dy":Vector2(0,0.001953125)},
	{"name":"rotated_sheared", "origin":Vector2(0.72,-0.68), "dx":Vector2(0.008,0.011), "dy":Vector2(-0.005,0.003)},
	{"name":"heavy_minify", "origin":Vector2(0.43,0.17), "dx":Vector2(0.125,0.03125), "dy":Vector2(-0.0625,0.09375)}
]
var failures := 0
var checks := 0
var rows: Array[Dictionary] = []
var diagnostic_rows: Array[Dictionary] = []
var timing_rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("SPECTRAL_FIXTURE_FAIL " + what)
func sinc(x: float) -> float:
	return 1.0 if absf(x) < 1e-10 else sin(x)/x
func value(terms: Array, x: float, y: float, dx: Vector2, dy: Vector2) -> float:
	var z: float = 0.5
	for t in terms:
		var kx: float = t[0]
		var ky: float = t[1]
		z += float(t[2])*cos(TAU*(kx*x+ky*y)+float(t[3]))*sinc(PI*(kx*float(dx.x)+ky*float(dx.y)))*sinc(PI*(kx*float(dy.x)+ky*float(dy.y)))
	return z
func select_terms(terms: Array) -> Dictionary:
	var sorted := terms.duplicate(true)
	sorted.sort_custom(func(a, b): return absf(float(a[2])) > absf(float(b[2])))
	var coeff := PackedVector4Array()
	coeff.resize(8)
	var count := mini(8, sorted.size())
	var quantized: Array = []
	var bound: float = 0.0
	var total_amplitude: float = 0.0
	var valid := true
	for i in range(sorted.size()):
		var t: Array = sorted[i]
		valid = valid and t.size() == 4
		for v in t:
			valid = valid and is_finite(float(v))
		valid = valid and float(t[0]) == roundf(float(t[0])) and float(t[1]) == roundf(float(t[1])) and absf(float(t[0])) <= 96 and absf(float(t[1])) <= 96
		total_amplitude += absf(float(t[2]))
		if i < count:
			# Explicit binary32 storage, even if this editor uses double real_t.
			var q := PackedFloat32Array(t)
			coeff[i] = Vector4(q[0],q[1],q[2],q[3])
			quantized.append([q[0],q[1],q[2],q[3]])
			bound += absf(float(t[2])-float(q[2])) + absf(float(q[2]))*minf(2.0,absf(float(t[3])-float(q[3])))
		else:
			bound += absf(float(t[2]))
	return {"terms":coeff,"quantized":quantized,"count":count,"bound":bound,"accepted":valid and total_amplitude <= 0.5 and bound <= LIMIT}
func image_for(terms: Array) -> Image:
	var im := Image.create_empty(TEX,TEX,false,Image.FORMAT_RGBAH)
	for y in range(TEX):
		for x in range(TEX):
			var z := value(terms,(float(x)+0.5)/TEX,(float(y)+0.5)/TEX,Vector2.ZERO,Vector2.ZERO)
			im.set_pixel(x,y,Color(z,z,z,1.0))
	if im.generate_mipmaps() != OK or not im.has_mipmaps() or im.get_mipmap_count() != 8:
		check(false,"native high-resolution Image mip generation")
		return null
	return im
func frames(n: int) -> void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func capture(mat: ShaderMaterial, mode: int) -> Image:
	mat.set_shader_parameter("mode",mode)
	await frames(4)
	var im := root.get_texture().get_image()
	if im == null or im.get_size() != Vector2i(SIZE,SIZE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		check(false,"native 128x128 HDR half readback")
		return null
	return im
func diagnostics(mat: ShaderMaterial, condition: Dictionary) -> bool:
	var dx: Vector2 = condition.dx
	var dy: Vector2 = condition.dy
	var scale := maxf(maxf(absf(dx.x),absf(dx.y)),maxf(absf(dy.x),absf(dy.y)))
	mat.set_shader_parameter("diagnostic_scale",scale)
	var worst: Array[float] = []
	for mode in [1,2,3,7]:
		var im: Image = await capture(mat, mode)
		if im == null:
			return false
		var err := 0.0
		for y in range(SIZE):
			for x in range(SIZE):
				var c := im.get_pixel(x,y)
				var expect := Vector2.ZERO
				if mode == 1:
					expect = Vector2((x+0.5)/SIZE,(y+0.5)/SIZE)
				elif mode == 2:
					expect = Vector2(0.5,0.5)+0.25*dx/scale
				elif mode == 3:
					expect = Vector2(0.5,0.5)+0.25*dy/scale
				if mode == 7:
					err = maxf(err,absf(c.r-c.g))
				else:
					err = maxf(err,maxf(absf(c.r-expect.x),absf(c.g-expect.y)))
				err = maxf(err,absf(c.b-0.25))
				if not is_finite(c.r) or not is_finite(c.g) or not is_finite(c.b):
					err = INF
		worst.append(err)
		check(err <= DERIV_ENCODED_TOL,condition.name + " diagnostic mode " + str(mode) + " max " + str(err))
	diagnostic_rows.append({"condition":condition.name,"uv_du_dv_implicit_grad_max":worst,"encoded_tolerance":DERIV_ENCODED_TOL})
	return true
func compare_pixels(im: Image, condition: Dictionary, pattern: Dictionary, selection: Dictionary) -> Dictionary:
	var dx: Vector2 = condition.dx
	var dy: Vector2 = condition.dy
	var origin_uv: Vector2 = condition.origin
	var sums := [0.0,0.0,0.0]
	var maxima := [0.0,0.0,0.0]
	var worst_shader := 0.0
	var worst_tail := 0.0
	var violations := 0
	var refusal_mismatch := 0
	for y in range(SIZE):
		for x in range(SIZE):
			var cx: float = float(origin_uv.x)+(float(x)+0.5-SIZE*0.5)*float(dx.x)+(float(y)+0.5-SIZE*0.5)*float(dy.x)
			var cy: float = float(origin_uv.y)+(float(x)+0.5-SIZE*0.5)*float(dx.y)+(float(y)+0.5-SIZE*0.5)*float(dy.y)
			var truth := value(pattern.terms,cx,cy,dx,dy)
			var c := im.get_pixel(x,y)
			var actual := [c.r,c.g,c.b]
			for j in range(3):
				if not is_finite(actual[j]):
					violations += 1
				var error := absf(float(actual[j])-truth)
				sums[j] += error
				maxima[j] = maxf(maxima[j],error)
			if selection.accepted:
				var quantized_truth := value(selection.quantized,cx,cy,dx,dy)
				var tail_error := absf(quantized_truth-truth)
				var render_error := absf(c.r-quantized_truth)
				worst_shader = maxf(worst_shader,render_error)
				worst_tail = maxf(worst_tail,tail_error)
				if render_error > RENDER_SLACK or tail_error > float(selection.bound) + 1e-12 or absf(c.r-truth) > float(selection.bound)+RENDER_SLACK:
					violations += 1
			elif c.r != c.g:
				refusal_mismatch += 1
	check(violations == 0,pattern.name+" "+condition.name+" finite/candidate bounds")
	check(refusal_mismatch == 0,pattern.name+" "+condition.name+" refusal identity")
	for j in range(3):
		sums[j] /= float(SIZE*SIZE)
	return {"pattern":pattern.name,"condition":condition.name,"accepted":selection.accepted,"bound":selection.bound,"mae_candidate_tri_anis":sums,"max_candidate_tri_anis":maxima,"shader_max":worst_shader,"tail_max":worst_tail,"violations":violations,"refusal_mismatch":refusal_mismatch}
func timing(mat: ShaderMaterial) -> void:
	var vp := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	# Tiny full-viewport pass timing is diagnostic, not an isolated shader timer.
	for mode in [4,5,6,6,5,4]:
		mat.set_shader_parameter("mode",mode)
		await frames(12)
		var samples: Array[float] = []
		for i in range(8):
			await frames(1)
			var ms := RenderingServer.viewport_get_measured_render_time_gpu(vp)
			if is_finite(ms) and ms > 0:
				samples.append(ms)
		timing_rows.append({"mode":mode,"gpu_ms":samples})
func _run() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("Requires visible Vulkan RenderingDevice; no headless substitution")
		quit(2)
		return
	root.use_hdr_2d = true
	root.anisotropic_filtering_level = Viewport.ANISOTROPY_8X
	check(root.anisotropic_filtering_level == Viewport.ANISOTROPY_8X,"viewport anisotropy configured 8x")
	DisplayServer.window_set_size(Vector2i(SIZE,SIZE))
	var rect := ColorRect.new()
	rect.size = Vector2(SIZE,SIZE)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://spectral.gdshader")
	rect.material = mat
	root.add_child(rect)
	mat.set_shader_parameter("size_px",float(SIZE))
	await frames(30)
	for pattern in PATTERNS:
		var selection := select_terms(pattern.terms)
		check(selection.accepted == pattern.accept, pattern.name + " authored guard")
		var im := image_for(pattern.terms)
		if im == null:
			quit(2)
			return
		var tex := ImageTexture.create_from_image(im)
		if tex == null:
			quit(2)
			return
		mat.set_shader_parameter("tri_tex",tex)
		mat.set_shader_parameter("aniso_tex",tex)
		mat.set_shader_parameter("term_count",selection.count)
		mat.set_shader_parameter("terms",selection.terms)
		mat.set_shader_parameter("eligible",selection.accepted)
		for condition in CONDITIONS:
			mat.set_shader_parameter("origin",condition.origin)
			mat.set_shader_parameter("axis_x",condition.dx)
			mat.set_shader_parameter("axis_y",condition.dy)
			# Diagnostics per condition against actual native derivatives (one pattern).
			if pattern.name == "weave":
				var diagnostic_ok: bool = await diagnostics(mat,condition)
				if not diagnostic_ok:
					quit(2)
					return
			var got: Image = await capture(mat,0)
			if got == null:
				quit(2)
				return
			rows.append(compare_pixels(got,condition,pattern,selection))
			if pattern.name == "layered" and condition.name == "rotated_sheared":
				await timing(mat)
	print("NATIVE_SPECTRAL_MICROTEXTURE="+JSON.stringify({"ok":failures==0,"checks":checks,"failures":failures,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"texture_size":TEX,"mip_count":8,"anisotropy_viewport":root.anisotropic_filtering_level,"anisotropy_project_setting":ProjectSettings.get_setting("rendering/textures/default_filters/anisotropic_filtering_level"),"candidate_arithmetic_slack":RENDER_SLACK,"diagnostics":diagnostic_rows,"rows":rows,"viewport_timing":timing_rows}))
	quit(0 if failures==0 else 1)
