extends SceneTree
var checks := 0
var failures := 0
func check(label: String, ok: bool):
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label)
func sinc(x: float) -> float:
	if absf(x) < .001:
		return 1.0-x*x/6.0+x*x*x*x/120.0
	return sin(x)/x
# coefficients in radians on normalized pixel [-1/2,1/2]^2.
func phase(p: Array, u: float, v: float) -> float:
	return p[0]+p[1]*u+p[2]*v+p[3]*u*v
func local4(p: Array) -> float:
	var out := 0.0
	for i in range(2):
		for j in range(2):
			var u := (i+.5)/2.0-.5
			var v := (j+.5)/2.0-.5
			out+=cos(phase(p,u,v))*sinc((p[1]+p[3]*v)/4.0)*sinc((p[2]+p[3]*u)/4.0)/4.0
	return out
func midpoint(p: Array,n: int) -> float:
	var out := 0.0
	for i in range(n):
		for j in range(n):
			out+=cos(phase(p,(i+.5)/n-.5,(j+.5)/n-.5))
	return out/(n*n)
func _initialize():
	call_deferred("run")
func run():
	var shader := load("res://footprint.gdshader") as Shader
	check("shader resource loaded", shader != null)
	if shader == null:
		quit(1)
		return
	check("shader mode", shader.get_mode()==Shader.MODE_CANVAS_ITEM)
	check("shader source marker", shader.code.contains("sinc_safe") and shader.code.contains("dFdx(UV)"))
	var scene := load("res://main.tscn") as PackedScene
	check("scene loaded", scene != null)
	if scene == null:
		quit(1)
		return
	var control := scene.instantiate()
	root.add_child(control)
	var mat := control.get_node("Pattern").material as ShaderMaterial
	check("actual material shader resource",mat != null and mat.shader == shader)
	check("finite scene parameters",is_equal_approx(mat.get_shader_parameter("cycles"),420.0) and is_equal_approx(mat.get_shader_parameter("curvature"),280.0) and is_equal_approx(mat.get_shader_parameter("angle"),0.35))
	var uniforms := shader.get_shader_uniform_list()
	var names: Array[String] = []
	for uniform_info in uniforms:
		names.append(str(uniform_info["name"]))
	names.sort()
	# Dummy rendering backend may expose no reflected uniforms at all. Do not claim GPU parse.
	if not names.is_empty():
		check("shader reflection",names==["angle","animate","compare_point","curvature","cycles"])
	var affine_max := 0.0
	var reference_delta := 0.0
	var point_sq := 0.0
	var mid_sq := 0.0
	var analytic_sq := 0.0
	for k in range(24):
		var angle := k*.731
		var freq := [0.0,.000001,3.0,9.0,18.0,33.0][k%6] as float
		var p := [k*.273, freq*cos(angle),freq*sin(angle),0.0]
		var exact:=cos(p[0])*sinc(p[1]/2.0)*sinc(p[2]/2.0)
		var a:=local4(p)
		affine_max=maxf(affine_max,absf(a-exact))
		check("affine analytic "+str(k), absf(a-exact)<1e-10)
		p[1]=12.0+20.0*cos(angle)
		p[2]=12.0+20.0*sin(angle)
		p[3]=[.1,1.0,4.0][k%3]
		var ref := midpoint(p,192)
		var ref2 := midpoint(p,384)
		reference_delta=maxf(reference_delta,absf(ref-ref2))
		var app := local4(p)
		# ideal-arithmetic error bound for mixed phase, plus numerical quadrature allowance.
		check("curved bound "+str(k),absf(app-ref2) <= absf(p[3])/64.0+.0001)
		check("finite normalized result "+str(k),is_finite(app) and absf(app)<=1.0000001)
		point_sq += pow(cos(p[0])-ref2,2)
		mid_sq += pow(midpoint(p,4)-ref2,2)
		analytic_sq += pow(app-ref2,2)
	check("reference convergence",reference_delta<.0001)
	check("analytic aggregate benefit",analytic_sq<mid_sq and analytic_sq<point_sq)
	print(JSON.stringify({"checks":checks,"failures":failures,"affine_max_error":affine_max,"reference_midpoint_delta":reference_delta,"point_rms":sqrt(point_sq/24),"midpoint16_rms":sqrt(mid_sq/24),"analytic4_rms":sqrt(analytic_sq/24),"shader_mode":shader.get_mode(),"shader_reflected_uniforms":names,"renderer_name":RenderingServer.get_current_rendering_method(),"gpu_validated":false}))
	print("NATIVE_MICRODETAIL_REFERENCE_CHECKS=",checks," FAILED=",failures)
	control.free()
	quit(0 if failures==0 else 1)
