extends SceneTree
var checks := 0
var failures := 0
func check(label: String, ok: bool):
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)
func sd(x: float) -> Array:
	var z := x*x
	if absf(x)<0.1:
		return [1.0+z*(-1.0/6.0+z*(1.0/120.0+z*(-1.0/5040.0+z/362880.0))),x*(-1.0/3.0+z*(1.0/30.0+z*(-1.0/840.0+z/45360.0))),-1.0/3.0+z*(1.0/10.0+z*(-1.0/168.0+z/6480.0))]
	var s := sin(x)/x
	var d := (cos(x)-s)/x
	return [s,d,-s-2.0*d/x]
func phase(p: Array,u: float,v: float) -> float:
	return p[0]+p[1]*u+p[2]*v+(p[3]*u*u+2.0*p[4]*u*v+p[5]*v*v)/2.0
func bound_for(p: Array,n: int,k: int) -> float:
	var a: float=p[3]
	var b: float=p[4]
	var d: float=p[5]
	if k==0:
		return ((absf(a)+absf(d))/24.0+absf(b)/16.0)/(n*n)
	return ((a*a+d*d)/5.0+(4.0*b*b+2.0*a*d)/9.0)/(128.0*pow(n,4))
func estimate(p: Array,n: int,k: int) -> float:
	var out:=0.0
	for i in range(n):
		for j in range(n):
			var u := (i+.5)/n-.5
			var v := (j+.5)/n-.5
			var s := sd((p[1]+p[3]*u+p[4]*v)/(2.0*n))
			var t := sd((p[2]+p[4]*u+p[5]*v)/(2.0*n))
			var th := phase(p,u,v)
			var residual: float=-(p[3]*s[2]*t[0]+2.0*p[4]*s[1]*t[1]+p[5]*s[0]*t[2])/(8.0*n*n)
			out+=cos(th)*s[0]*t[0]-(sin(th)*residual if k==1 else 0.0)
	return out/(n*n)
func choose(p: Array) -> Array:
	var best: Array=[]
	var cost:=100
	for n in [1,2,4]:
		for k in [0,1]:
			var trial: int=n*n*(2 if k else 1)
			if trial<cost and bound_for(p,n,k)<=.02*.9999:
				best=[n,k]
				cost=trial
	return best
# Independent composite fourth order Gaussian quadrature, not shader algebra.
func ref(p: Array,n: int) -> float:
	var x := [-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526]
	var w := [.3478548451374538,.6521451548625461,.6521451548625461,.3478548451374538]
	var out:=0.0
	for i in range(n):
		for j in range(n):
			for a in range(4):
				for b in range(4):
					out+=w[a]*w[b]*cos(phase(p,(i+(1.0+x[a])/2.0)/n-.5,(j+(1.0+x[b])/2.0)/n-.5))
	return out/(4.0*n*n)
func _initialize():
	call_deferred("run")
func run():
	var shader := load("res://footprint.gdshader") as Shader
	check("resource",shader!=null)
	if shader==null:
		quit(1)
		return
	check("canvas mode",shader.get_mode()==Shader.MODE_CANVAS_ITEM)
	check("derivatives before branch",shader.code.find("dFdx(UV.x)")<shader.code.find("if(UV.x<0.5)"))
	var scene := load("res://main.tscn") as PackedScene
	check("scene",scene!=null)
	if scene==null:
		quit(1)
		return
	var node := scene.instantiate()
	root.add_child(node)
	var mat := node.get_node("Pattern").material as ShaderMaterial
	check("material",mat!=null and mat.shader==shader)
	check("parameters",is_equal_approx(mat.get_shader_parameter("frequency"),35.0) and is_equal_approx(mat.get_shader_parameter("curvature"),48.0) and mat.get_shader_parameter("show_refusal")==true)
	var names: Array[String]=[]
	for info in shader.get_shader_uniform_list():
		names.append(str(info["name"]))
	names.sort()
	check("reflection",names==["angle","animate","curvature","frequency","show_refusal"])
	var accepted:=0
	var refused:=0
	var corrected:=0
	var affine:=0
	var peak:=0.0
	var delta:=0.0
	var ss_base:=0.0
	var ss_hybrid:=0.0
	var routes: Dictionary={}
	for k in range(60):
		var c: float=[0.0,.8,4.0,16.0,48.0,180.0][k%6]
		var ang:=k*.731
		var freq: float=3.0 if k%2 else 90.0
		var p: Array=[k*.273,freq*cos(ang),freq*sin(ang),c*sin(ang),c*cos(ang),c*cos(ang*.7)]
		var b:=estimate(p,4,0)
		var g:=choose(p)
		var v:=b
		var key: String="fallback"
		if g.is_empty():
			refused+=1
			check("refusal",bound_for(p,4,0)>.02*.9999 and bound_for(p,4,1)>.02*.9999)
		else:
			accepted+=1
			corrected+=int(g[1]==1)
			affine+=int(g[1]==0)
			key=str(g[0])+"x"+str(g[0])+":"+str(g[1])
			check("cap",g[0]<=4 and bound_for(p,g[0],g[1])<=.02*.9999)
			v=estimate(p,g[0],g[1])
		routes[key]=routes.get(key,0)+1
		var ref1:=ref(p,20)
		var ref2:=ref(p,32)
		delta=maxf(delta,absf(ref1-ref2))
		if not g.is_empty():
			peak=maxf(peak,absf(v-ref2))
			check("bound",absf(v-ref2)<=bound_for(p,g[0],g[1])+.00002)
		else:
			check("explicit fallback",v==b)
		check("finite",is_finite(v) and absf(v)<=1.02)
		ss_base+=pow(b-ref2,2)
		ss_hybrid+=pow(v-ref2,2)
	check("reference convergence",delta<.00002)
	check("all pathways",accepted>0 and refused>0 and corrected>0 and affine>0)
	print(JSON.stringify({"checks":checks,"failures":failures,"accepted":accepted,"refused":refused,"corrected":corrected,"affine":affine,"routes":routes,"accepted_max_error":peak,"reference_delta":delta,"affine16_rms":sqrt(ss_base/60),"hybrid_rms":sqrt(ss_hybrid/60),"shader_reflected_uniforms":names,"renderer_name":RenderingServer.get_current_rendering_method(),"gpu_validated":false}))
	print("NATIVE_PHASE_CAPPED_CHECKS=",checks," FAILED=",failures)
	node.free()
	quit(0 if failures==0 else 1)
