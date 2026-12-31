extends SceneTree

var checks: int = 0
var failures: Array[String] = []
var routes: Dictionary = {}

func _initialize() -> void:
	_run.call_deferred()

func verify(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)
		push_error(message)

func make_chain(n: int, zero_link: int = -1) -> Dictionary:
	var rows := PackedInt32Array([0])
	var col := PackedInt32Array()
	var weights := PackedFloat64Array()
	var mass := PackedFloat64Array()
	for i in n:
		mass.append(1.0)
		if i > 0:
			col.append(i-1)
			weights.append(0.0 if i-1 == zero_link else 1.0)
		if i+1 < n:
			col.append(i+1)
			weights.append(0.0 if i == zero_link else 1.0)
		rows.append(col.size())
	return {"rows":rows,"col":col,"w":weights,"mass":mass}

func make_star(n: int) -> Dictionary:
	var rows := PackedInt32Array([0])
	var col := PackedInt32Array()
	var weights := PackedFloat64Array()
	var mass := PackedFloat64Array()
	for i in n:
		mass.append(1.0)
		if i == 0:
			for j in range(1,n):
				col.append(j)
				weights.append(1.0)
		else:
			col.append(0)
			weights.append(1.0)
		rows.append(col.size())
	return {"rows":rows,"col":col,"w":weights,"mass":mass}

func rhs_zero(n: int) -> PackedFloat64Array:
	var b := PackedFloat64Array()
	b.resize(n)
	b.fill(0.0)
	return b

func configure(s: Object, g: Dictionary, tau: float) -> bool:
	return s.configure(g.rows,g.col,g.w,g.mass,tau)

func matvec(g: Dictionary, tau: float, x: PackedFloat64Array) -> PackedFloat64Array:
	var rhs := rhs_zero(x.size())
	for i in x.size():
		var v: float = g.mass[i]*x[i]
		for k in range(g.rows[i],g.rows[i+1]):
			v += tau*g.w[k]*(x[i]-x[g.col[k]])
		rhs[i] = v
	return rhs

func check_solve(s: Object, g: Dictionary, tau: float, b: PackedFloat64Array, label: String, expected_route: String, expected_reason: String = "") -> Dictionary:
	var d: Dictionary = s.solve(b,1e-4,false)
	routes[label] = {"route":d.get("route","none"),"fallback_reason":d.get("fallback_reason",""),"error_bound":d.get("error_bound",null),"local_edge_work":d.get("local_edge_work",0),"pcg_iterations":d.get("pcg_iterations",0)}
	verify(bool(d.get("ok",false)),label+" solve succeeds")
	if not bool(d.get("ok",false)):
		return d
	verify(str(d.route)==expected_route,label+" route")
	if expected_reason!="":
		verify(str(d.fallback_reason)==expected_reason,label+" fallback reason")
	verify(bool(d.used_local)==(expected_route=="local"),label+" local flag")
	verify(is_finite(float(d.error_bound)) and float(d.error_bound)<=1e-4,label+" finite certified tolerance")
	verify(float(d.error_bound)>=float(d.residual) and float(d.rounding_allowance)>=0.0,label+" residual enclosure")
	verify(int(d.local_edge_work)<=4*g.col.size() and int(d.edge_work)>=int(d.local_edge_work),label+" counted local budget")
	var x: PackedFloat64Array=d.solution
	verify(x.size()==b.size(),label+" solution length")
	if x.size()!=b.size():
		return d
	var ax:=matvec(g,tau,x)
	var actual:=0.0
	for i in x.size():
		actual=maxf(actual,absf(b[i]-ax[i])/g.mass[i])
	verify(actual<=float(d.error_bound)+1e-10,label+" independent residual check")
	var ref: Dictionary=s.solve(b,1e-11,true)
	verify(bool(ref.get("ok",false)),label+" tighter PCG")
	if bool(ref.get("ok",false)):
		verify(str(ref.route)=="pcg" or str(ref.route)=="zero",label+" forced PCG route")
		verify(not bool(ref.used_local),label+" forced local false")
		var y: PackedFloat64Array=ref.solution
		if y.size()==x.size():
			for i in x.size():
				verify(absf(x[i]-y[i])<=float(d.error_bound)+float(ref.error_bound)+1e-10,label+" pointwise "+str(i))
	return d

func _run() -> void:
	if not ClassDB.class_exists("MathdotLocalDiffusion"):
		push_error("Missing registered MathdotLocalDiffusion")
		quit(2)
		return
	var s: Object = ClassDB.instantiate("MathdotLocalDiffusion")
	verify(s!=null,"ClassDB instantiation")
	if s==null:
		quit(2)
		return
	verify(not bool(s.is_configured()),"fresh instance unconfigured")
	verify(not bool(s.solve(PackedFloat64Array([1.0])).get("ok",false)),"solve before configure")
	var g:=make_chain(64)
	verify(configure(s,g,0.15),"configure chain")
	var b:=rhs_zero(64)
	b[32]=1.0
	check_solve(s,g,0.15,b,"point","local")
	b[31]=-0.5
	b[33]=0.25
	check_solve(s,g,0.15,b,"cluster","local")
	b.fill(0.0)
	b[0]=0.5
	b[63]=1.0
	check_solve(s,g,0.15,b,"dispersed","pcg","locality")
	b.fill(1.0)
	var dense:=check_solve(s,g,0.15,b,"dense","pcg","support")
	if bool(dense.get("ok",false)):
		for v in dense.solution:
			verify(absf(v-1.0)<=float(dense.error_bound)+1e-10,"dense analytic constant")
	b.fill(0.0)
	var zero: Dictionary=s.solve(b)
	verify(bool(zero.get("ok",false)) and str(zero.get("route",""))=="zero","zero RHS")
	verify(float(zero.get("error_bound",-1.0))==0.0,"zero exact bound")
	verify(configure(s,g,25.0),"configure stiff chain")
	b[32]=1.0
	check_solve(s,g,25.0,b,"stiff","pcg","coupling")
	var star:=make_star(129)
	verify(configure(s,star,0.15),"configure high-degree star")
	b=rhs_zero(129)
	b[0]=1.0
	check_solve(s,star,0.15,b,"high_degree","pcg","budget")

	g=make_chain(64,31)
	verify(configure(s,g,0.15),"configure zero-weight bridge")
	b=rhs_zero(64)
	b[31]=1.0
	b[32]=1.0
	check_solve(s,g,0.15,b,"zero_bridge","pcg","locality")

	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([0.5,0.6]),PackedFloat64Array([1,1]),0.1)),"reject asymmetric")
	verify(not bool(s.is_configured()),"invalid configure invalidates old graph")
	verify(not bool(s.solve(b).get("ok",false)),"no stale graph solution")
	verify(not bool(s.configure(PackedInt32Array([0,2,4]),PackedInt32Array([1,1,0,0]),PackedFloat64Array([1,1,1,1]),PackedFloat64Array([1,1]),0.1)),"reject duplicates")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([-1,-1]),PackedFloat64Array([1,1]),0.1)),"reject negative weights")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([1,1]),PackedFloat64Array([0,1]),0.1)),"reject zero mass")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([2,0]),PackedFloat64Array([1,1]),PackedFloat64Array([1,1]),0.1)),"reject out-of-range neighbor")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([NAN,NAN]),PackedFloat64Array([1,1]),0.1)),"reject NaN weights")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([1,1]),PackedFloat64Array([1,1]),INF)),"reject infinite tau")
	verify(not bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([1,1]),PackedFloat64Array([1,1]),-1.0)),"reject negative tau")
	verify(configure(s,g,0.15),"valid reconfigure")
	var bad: Dictionary=s.solve(PackedFloat64Array([1.0]))
	verify(not bool(bad.get("ok",false)) and not bad.has("solution"),"wrong RHS returns no partial solution")
	b=rhs_zero(64)
	b[0]=NAN
	bad=s.solve(b)
	verify(not bool(bad.get("ok",false)) and not bad.has("solution"),"NaN RHS returns no partial solution")
	b[0]=1e-100
	bad=s.solve(b)
	verify(not bool(bad.get("ok",false)) and not bad.has("solution"),"extreme RHS refused")
	b[0]=1.0
	bad=s.solve(b,1e-70)
	verify(not bool(bad.get("ok",false)) and not bad.has("solution"),"extreme tolerance refused")

	# Analytic two-node direct solve, non-dyadic tau and weight.
	verify(bool(s.configure(PackedInt32Array([0,1,2]),PackedInt32Array([1,0]),PackedFloat64Array([0.2,0.2]),PackedFloat64Array([0.7,1.3]),0.3)),"configure analytic pair")
	var d: Dictionary=s.solve(PackedFloat64Array([1.0,-0.4]),1e-11,true)
	verify(bool(d.get("ok",false)),"analytic pair global solve")
	if bool(d.get("ok",false)):
		var c:=0.3*0.2
		var det:=0.7*1.3+c*(0.7+1.3)
		var x: PackedFloat64Array=d.solution
		verify(absf(x[0]-((1.3+c)-0.4*c)/det)<=float(d.error_bound)+1e-12,"analytic pair first")
		verify(absf(x[1]-(c-0.4*(0.7+c))/det)<=float(d.error_bound)+1e-12,"analytic pair second")
	# Valid but uncertifiable because tolerance is below binary64 residual rounding margin.
	bad=s.solve(PackedFloat64Array([1.0,-0.4]),1e-35,true)
	verify(not bool(bad.get("ok",false)) and not bad.has("solution"),"uncertifiable tighter tolerance refused")

	print("LOCAL_DIFFUSION_NATIVE ",JSON.stringify({"checks":checks,"failures":failures,"routes":routes}))
	quit(0 if failures.is_empty() else 1)
