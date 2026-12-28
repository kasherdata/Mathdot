extends Node2D
const N = 48
const TOL = 0.01
var family = 0
var closed = true
var q = 0.995
var matrix = []
var curves = []
var sketch = {}
var preprocess_us = 0
var details: Label

func vec(n: int, fill: float = 0.0) -> PackedFloat64Array:
	var v = PackedFloat64Array()
	v.resize(n)
	v.fill(fill)
	return v

func dot(a: PackedFloat64Array, b: PackedFloat64Array) -> float:
	var s = 0.0
	for i in a.size():
		s += a[i] * b[i]
	return s

func axpy(a: PackedFloat64Array, b: PackedFloat64Array, scale_factor: float) -> PackedFloat64Array:
	var c = a.duplicate()
	for i in c.size():
		c[i] += scale_factor * b[i]
	return c

func mul(a: Array, x: PackedFloat64Array) -> PackedFloat64Array:
	var y = vec(x.size())
	for i in y.size():
		y[i] = dot(a[i], x)
	return y

func build(kind: int, is_closed: bool) -> Array:
	var a = []
	for i in N:
		a.append(vec(N))
	for i in N:
		for j in range(i + 1, N):
			var w = 0.0
			var d = min(j-i, N-(j-i))
			match kind:
				0: w = 0.2 + float((i*71+j*43)%97)/97.0
				1: w = 1.0 if d <= 2 else 0.0
				2: w = 1.0 if int(i/12.0) == int(j/12.0) else (0.02 if d == 1 else 0.0)
				3: w = 1.0 if d == N/2.0 else (0.0004 if d == 1 else 0.0)
			a[i][j] = w
			a[j][i] = w
	var rho = 0.0
	for i in N:
		var s = 0.0
		for j in N: s += a[i][j]
		rho = max(rho,s)
	for i in N:
		var s = 0.0
		for j in N:
			a[i][j] *= (0.80 if is_closed else 0.65) / rho
			s += a[i][j]
		if is_closed: a[i][i] = 1.0-s
	return a

# Independent partial-pivot dense oracle. Solves (I-qA)x=e_0.
func exact(a: Array, r: float) -> float:
	var n = a.size()
	var m = []
	for i in n:
		var row = vec(n+1)
		for j in n:
			row[j] = (1.0 if i==j else 0.0)-r*a[i][j]
		row[n] = 1.0 if i==0 else 0.0
		m.append(row)
	for k in n:
		var pivot = k
		for i in range(k+1,n):
			if abs(m[i][k]) > abs(m[pivot][k]): pivot = i
		var temp = m[k]
		m[k] = m[pivot]
		m[pivot] = temp
		if abs(m[k][k]) < 1e-15: return NAN
		for i in range(k+1,n):
			var f = m[i][k]/m[k][k]
			for j in range(k,n+1): m[i][j] -= f*m[k][j]
	var x = vec(n)
	for i in range(n-1,-1,-1):
		var s = m[i][n]
		for j in range(i+1,n): s -= m[i][j]*x[j]
		x[i] = s/m[i][i]
	return x[0]

func cf(al: Array, be: Array, r: float) -> float:
	var d = 1.0-r*al.back()
	for i in range(al.size()-2,-1,-1):
		if d <= 0.0: return NAN
		d = 1.0-r*al[i]-r*r*be[i]*be[i]/d
	return 1.0/d if d > 0.0 else NAN

func radau(al: Array, be: Array) -> Array:
	if al.size()==1: return [1.0]
	var d = al[0]-1.0
	for i in range(1,al.size()-1):
		if d >= 0.0: return []
		d = al[i]-1.0-be[i-1]*be[i-1]/d
	if d >= 0.0: return []
	var out = al.duplicate()
	out[-1] = 1.0+be.back()*be.back()/d
	return out

# Only the fixture-generated, connected, explicitly closed graph is deflated.
# This routine is not an arbitrary external-matrix API. Bounds are exact-arithmetic
# results; floating-point checks and breakdown are diagnostics, not certification.
func build_sketch(a: Array, is_closed: bool) -> Dictionary:
	var n = a.size()
	var pole = 1.0/float(n) if is_closed else 0.0
	var e = vec(n,-pole)
	e[0] += 1.0
	var norm2 = dot(e,e)
	var p = axpy(vec(n),e,1.0/sqrt(norm2))
	var prev = vec(n)
	var basis = []
	var al = []
	var be = []
	for j in min(32,n):
		basis.append(p)
		var w = mul(a,p)
		var alpha = dot(p,w)
		al.append(alpha)
		w = axpy(w,p,-alpha)
		if j>0: w = axpy(w,prev,-be[j-1])
		for pass_index in 2:
			for u in basis: w = axpy(w,u,-dot(u,w))
		var beta = sqrt(dot(w,w))
		if beta<1e-13 or j+1==min(32,n): break
		be.append(beta)
		prev=p
		p=axpy(vec(n),w,1.0/beta)
	return {"alpha":al,"beta":be,"pole":pole,"norm2":norm2}

func adaptive(sk: Dictionary, r: float) -> Dictionary:
	var base = float(sk.pole)/(1.0-r)
	var lower = NAN
	var upper = NAN
	for count in range(1,sk.alpha.size()+1):
		var al: Array = sk.alpha.slice(0,count)
		var be: Array = sk.beta.slice(0,count-1)
		lower = base + float(sk.norm2)*cf(al,be,r)
		var ar = radau(al,be)
		upper = base + float(sk.norm2)*cf(ar,be,r) if not ar.is_empty() else NAN
		# Only accept computed bounds, never accept numerical breakdown alone.
		if count>=4 and is_finite(lower) and is_finite(upper) and lower>0.0 and upper>=lower and (upper-lower)/lower<=TOL:
			return {"accepted":true,"lower":lower,"upper":upper,"steps":count}
	return {"accepted":false,"lower":lower,"upper":upper,"steps":sk.alpha.size()}

func self_test() -> void:
	var failures = 0
	var tested = 0
	var accepted = 0
	for kind in 4:
		for c in [false,true]:
			var a = build(kind,c)
			var sk = build_sketch(a,c)
			for r in [0.0,0.3,0.7,0.9,0.97,0.995,0.9999,0.999999]:
				var ex = exact(a,r)
				var res = adaptive(sk,r)
				var lo = float(res.lower)
				var hi = float(res.upper)
				var ok = is_finite(ex) and ex>=1.0-1e-8 and ex<=1.0/(1.0-r)+1e-7
				if is_finite(lo) and is_finite(hi):
					ok = ok and lo<=ex+1e-7*max(1.0,ex) and hi>=ex-1e-7*max(1.0,ex)
				if res.accepted:
					accepted += 1
					ok = ok and abs(lo-ex)/ex <= TOL+1e-7
				if not ok: failures += 1
				tested += 1
				print("kind=%d closed=%s q=%.6f steps=%d accept=%s reference=%.9f lower=%.9f upper=%.9f ok=%s" % [kind,str(c),r,res.steps,str(res.accepted),ex,lo,hi,str(ok)])
	print("CAVITY SELFTEST cases=%d accepted=%d failures=%d" % [tested,accepted,failures])
	get_tree().quit(1 if failures>0 else 0)

func _ready() -> void:
	if "--self-test" in OS.get_cmdline_user_args():
		self_test()
		return
	var top=Label.new()
	top.text="Reciprocal scalar cavity lab  |  not a directional glass renderer"
	top.position=Vector2(25,10)
	top.add_theme_font_size_override("font_size",22)
	add_child(top)
	var kinds=OptionButton.new()
	for label_name in ["Dense mixing","Local ring","Four clusters","Weakly coupled pairs"]: kinds.add_item(label_name)
	kinds.position=Vector2(25,54)
	kinds.custom_minimum_size=Vector2(230,32)
	add_child(kinds)
	kinds.item_selected.connect(func(idx):
		family=idx
		refresh(true))
	var check=CheckButton.new()
	check.text="Declared closed"
	check.button_pressed=true
	check.position=Vector2(270,54)
	add_child(check)
	check.toggled.connect(func(on):
		closed=on
		refresh(true))
	var slider=HSlider.new()
	slider.min_value=0.0
	slider.max_value=6.0
	slider.step=0.01
	slider.value=-log(1.0-q)/log(10.0)
	slider.position=Vector2(490,64)
	slider.size=Vector2(465,25)
	add_child(slider)
	slider.value_changed.connect(func(v):
		q=1.0-pow(10.0,-v)
		refresh(false))
	details=Label.new()
	details.position=Vector2(25,100)
	details.add_theme_font_size_override("font_size",16)
	add_child(details)
	refresh(true)

func refresh(rebuild: bool) -> void:
	if rebuild:
		matrix=build(family,closed)
		var prep_start=Time.get_ticks_usec()
		sketch=build_sketch(matrix,closed)
		preprocess_us=Time.get_ticks_usec()-prep_start
		curves=[]
		# Sample logarithmically in residual loss (1-q), not linearly in q.
		for i in 33:
			var r=1.0-pow(10.0,-6.0*float(i)/32.0)
			var result=adaptive(sketch,r)
			result["ex"]=exact(matrix,r)
			curves.append(result)
	var a0=Time.get_ticks_usec()
	var result=adaptive(sketch,q)
	var candidate_us=Time.get_ticks_usec()-a0
	var b0=Time.get_ticks_usec()
	var ref=exact(matrix,q)
	var ref_us=Time.get_ticks_usec()-b0
	var value=(result.lower+result.upper)*.5 if result.accepted else ref
	var status="ACCEPTED (1% interval)" if result.accepted else "REJECTED / direct reference fallback"
	details.text="q %.6f  |  %s  |  %d transport steps\nDisplayed %.7f   direct %.7f   bracket [%.7f, %.7f]\nCPU sample: sketch setup %d us; query %d us / direct %d us (illustrative only)" % [q,status,result.steps,value,ref,result.lower,result.upper,preprocess_us,candidate_us,ref_us]
	queue_redraw()

func _draw() -> void:
	if curves.is_empty(): return
	var font=ThemeDB.fallback_font
	var origin=Vector2(70,210)
	var sz=Vector2(870,330)
	draw_rect(Rect2(origin,sz),Color("182131"))
	for k in 7:
		var x=origin.x+sz.x*float(k)/6.0
		var y=origin.y+sz.y*(1.0-float(k)/6.0)
		draw_line(Vector2(x,origin.y),Vector2(x,origin.y+sz.y),Color("303d50"))
		draw_line(Vector2(origin.x,y),Vector2(origin.x+sz.x,y),Color("303d50"))
		draw_string(font,Vector2(x-10,origin.y+sz.y+19),str(k),HORIZONTAL_ALIGNMENT_LEFT,-1,13,Color.LIGHT_GRAY)
		draw_string(font,Vector2(origin.x-30,y+4),str(k),HORIZONTAL_ALIGNMENT_LEFT,-1,13,Color.LIGHT_GRAY)
	var prev_ref=Vector2.ZERO
	var prev_est=Vector2.ZERO
	for i in curves.size():
		var row=curves[i]
		var x=origin.x+sz.x*float(i)/float(curves.size()-1)
		var ey=origin.y+sz.y*(1.0-clamp(log(max(1.0,float(row.ex)))/log(10.0)/6.0,0.0,1.0))
		var good=is_finite(row.lower) and is_finite(row.upper) and row.lower>0.0 and row.upper>=row.lower
		var ly=ey
		if good:
			ly=origin.y+sz.y*(1.0-clamp(log(max(1.0,float(row.lower)))/log(10.0)/6.0,0.0,1.0))
			var uy=origin.y+sz.y*(1.0-clamp(log(max(1.0,float(row.upper)))/log(10.0)/6.0,0.0,1.0))
			draw_line(Vector2(x,ly),Vector2(x,uy),Color("527eaf"),3.0)
		var refp=Vector2(x,ey)
		var estp=Vector2(x,ly)
		if i>0:
			draw_line(prev_ref,refp,Color("55d4ff"),2.0)
			draw_line(prev_est,estp,Color("ffd269"),1.5)
		draw_circle(refp,3.0,Color("62dc91") if row.accepted else Color("fb6973"))
		prev_ref=refp
		prev_est=estp
	var selected=origin.x+sz.x*(-log(1.0-q)/log(10.0))/6.0
	draw_line(Vector2(selected,origin.y),Vector2(selected,origin.y+sz.y),Color.WHITE,1.0)
	draw_string(font,Vector2(70,198),"log10 of same-mode return",HORIZONTAL_ALIGNMENT_LEFT,-1,15,Color.WHITE)
	draw_string(font,Vector2(70,580),"x: -log10(1-q)   cyan: direct   gold: lower   blue: interval   green/red: accepted/fallback",HORIZONTAL_ALIGNMENT_LEFT,-1,14,Color.WHITE)
	draw_string(font,Vector2(70,607),"Scalar toy model, constructed reciprocal passive transport; no physical glass geometry or GPU result.",HORIZONTAL_ALIGNMENT_LEFT,-1,14,Color.LIGHT_GRAY)
