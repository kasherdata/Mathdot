extends SceneTree
const Solver=preload("res://addons/mathdot_hair_motion/chain_solver.gd")
var checks:=0
var fails:=0
var max_stretch:=0.0
var min_clearance:=INF
var rms:=0.0
var max_rate_delta:=0.0
var samples:=0
func check(ok: bool, msg: String) -> void:
	checks+=1
	if not ok:
		fails+=1
		if fails<20: printerr("FAIL ",msg)
func guides(offset: float) -> PackedVector3Array:
	var points:=PackedVector3Array()
	for i in 14:
		var t:=float(i)/13.0
		var root_z := sqrt(maxf(0.0,.14*.14-offset*offset-.075*.075))+.003
		points.append(Vector3(offset*(1.0+0.2*t),0.220-0.75*t,lerpf(root_z,0.24,minf(1.0,t*5.0))+0.07*sin(t*PI*0.8)))
	return points
func proxies() -> Array:
	return [{"a":Vector3(0,.095,0),"b":Vector3(0,.145,0),"radius":.14},{"a":Vector3(0,-.15,0),"b":Vector3(0,.035,0),"radius":.085},{"a":Vector3(-.22,-.265,0),"b":Vector3(.22,-.265,0),"radius":.105}]
func authored_pose(t: float) -> Transform3D:
	# Sprint; stop; then a cosmetic mannequin roll and settle.
	var stride:=0.0
	if t<1: stride=3.0*t*t
	elif t<2: stride=3+6*(t-1)-3*pow(t-1,2)
	else: stride=6
	var roll:=0.0
	if t>=2.5 and t<3.5: roll=TAU*(t-2.5)
	var yaw:=0.18*sin(t*4)
	return Transform3D(Basis(Vector3.UP,yaw)*Basis(Vector3.FORWARD,roll),Vector3(stride,0.08*sin(t*9)*clampf((2-t)*2,0,1),.12*sin(t*3)))
func audit_contacts(chain, pose: Transform3D, caps: Array) -> void:
	for i in range(1,chain.x.size()):
		var stretch:float=absf(chain.x[i].distance_to(chain.x[i-1])/chain.lengths[i-1]-1)
		max_stretch=maxf(max_stretch,stretch)
		for j in 9:
			var contact:Vector3=chain.x[i-1].lerp(chain.x[i],float(j)/8)
			for proxy in caps:
				var va:Vector3=pose*proxy.a
				var vb:Vector3=pose*proxy.b
				var clearance:float=contact.distance_to(Solver.segment_nearest(contact,va,vb))-proxy.radius
				min_clearance=minf(min_clearance,clearance)
				check(clearance>=-0.0001,"capsule clearance")
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	for idx in 5:
		var a=Solver.new()
		var b=Solver.new()
		var points:=guides(-.1+.05*idx)
		var caps:=proxies()
		check(a.initialize(points,authored_pose(0),caps),"init a")
		check(b.initialize(points,authored_pose(0),caps),"init b")
		a.collision_radius=.018
		b.collision_radius=.018
		a.wind=Vector3(1.5,0,0.5)
		b.wind=a.wind
		for frame in range(1,151):
			for j in 4:
				var pb:=authored_pose((4*(frame-1)+j+1)/120.0)
				b.advance(1.0/120,pb)
				audit_contacts(b,pb,caps)
			var p:=authored_pose(frame/30.0)
			a.advance(1.0/30,p)
			check(a.x[0].distance_to(p*points[0])<1e-5,"root exact")
			for i in a.x.size():
				var dist:float=a.x[i].distance_to(b.x[i])
				rms+=dist*dist; samples+=1; max_rate_delta=maxf(max_rate_delta,dist)
				check(a.x[i].is_finite(),"finite point")
			audit_contacts(a,p,caps)
			check(a.x.size()==points.size(),"shape cardinality")
		var jump:=Transform3D(Basis.IDENTITY,Vector3(100,5,-12))
		a.advance(1.0/30,jump)
		for i in a.x.size():check(a.x[i].distance_to(jump*points[i])<1e-5,"teleport reset")
	# Solver-only CPU timing; no mesh allocations, no renderer, no full characters.
	for population in [1,10,50]:
		var group: Array=[]
		for i in population:
			var chain=Solver.new()
			chain.initialize(guides(0.0),authored_pose(0),proxies())
			group.append(chain)
		var start_us:=Time.get_ticks_usec()
		for tick in range(1,121):
			var target:=authored_pose(tick/120.0)
			for chain in group:chain.advance(1.0/120,target)
		print("TIMING strands=",population," average_ms_per_tick=",(Time.get_ticks_usec()-start_us)/120000.0)
	print("CHECKS ",checks," FAILURES ",fails," max_stretch ",max_stretch," minimum_clearance_m ",min_clearance," frame_rate_RMS_m ",sqrt(rms/samples)," frame_rate_max_m ",max_rate_delta)
	quit(1 if fails else 0)
