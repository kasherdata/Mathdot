extends RefCounted
## Fixed-step decorative guide simulation in world metres. Root pose stays authoritative.
const STEP := 1.0/120.0
var rest := PackedVector3Array()
var lengths := PackedFloat32Array()
var x := PackedVector3Array()
var previous := PackedVector3Array()
var pose := Transform3D.IDENTITY
var elapsed := 0.0
var gravity := Vector3(0,-9.81,0)
var wind := Vector3.ZERO
var guide_strength := 16.0
var drag := 4.0
var collision_radius := 0.008
var teleport_distance := 1.5
var proxies: Array = []
var constraint_passes := 12
var world_a:=PackedVector3Array()
var world_b:=PackedVector3Array()
var world_ab:=PackedVector3Array()
var inv_len2:=PackedFloat32Array()
var radius_cache:=PackedFloat32Array()
var margin:=PackedFloat32Array()
var ticks := 0

func initialize(points: PackedVector3Array, target: Transform3D, capsules: Array) -> bool:
	if points.size()<2 or points.size()>128: return false
	if not target.basis.get_scale().is_equal_approx(Vector3.ONE) or target.basis.determinant()<=0:return false
	for point in points:
		if not point.is_finite():return false
	rest=points.duplicate()
	lengths.resize(points.size()-1)
	for k in lengths.size():
		lengths[k]=rest[k].distance_to(rest[k+1])
		if lengths[k]<0.001: return false
	proxies=capsules.duplicate(true)
	for proxy in proxies:
		if not proxy.has("a") or not proxy.has("b") or not proxy.has("radius") or not proxy.a is Vector3 or not proxy.b is Vector3 or not is_finite(float(proxy.radius)) or float(proxy.radius)<=0:return false
	world_a.resize(proxies.size());world_b.resize(proxies.size());world_ab.resize(proxies.size());inv_len2.resize(proxies.size());radius_cache.resize(proxies.size())
	margin.resize(rest.size())
	for i in range(1,rest.size()):
		margin[i]=maxf(lengths[i-1],lengths[i] if i<lengths.size() else 0.0)*0.52
	reset(target)
	return true

func reset(target: Transform3D) -> void:
	pose=target
	elapsed=0
	x.resize(rest.size())
	for i in rest.size(): x[i]=target*rest[i]
	previous=x.duplicate()

static func segment_nearest(p: Vector3,a: Vector3,b: Vector3) -> Vector3:
	var ab:=b-a
	return a+ab*clampf((p-a).dot(ab)/maxf(ab.length_squared(),1e-12),0,1)

func collide(p: Vector3,i: int,target: Transform3D) -> Vector3:
	# Inflate by half the longer adjacent segment, so ordinary between-node
	# interpolation remains outside a capsule when segment stretch stays bounded.
	var local_margin := margin[i]+collision_radius
	for j in proxies.size():
		var radius:=radius_cache[j]+local_margin
		var a:=world_a[j];var b:=world_b[j]
		# Broad phase rejects most lower strands without projection.
		if p.x<minf(a.x,b.x)-radius or p.x>maxf(a.x,b.x)+radius or p.y<minf(a.y,b.y)-radius or p.y>maxf(a.y,b.y)+radius or p.z<minf(a.z,b.z)-radius or p.z>maxf(a.z,b.z)+radius:
			continue
		var ab:=world_ab[j]
		var center:=a+ab*clampf((p-a).dot(ab)*inv_len2[j],0,1)
		var delta:=p-center
		if delta.length_squared()<radius*radius:
			if delta.length_squared()<1e-10:
				delta=(target*rest[i]-center)
				if delta.length_squared()<1e-10: delta=target.basis.z
			p=center+delta.normalized()*radius
	return p

func step(target: Transform3D) -> void:
	var decay:=exp(-drag*STEP)
	for j in proxies.size():
		world_a[j]=target*Vector3(proxies[j].a)
		world_b[j]=target*Vector3(proxies[j].b)
		world_ab[j]=world_b[j]-world_a[j]
		inv_len2[j]=1.0/maxf(world_ab[j].length_squared(),1e-12)
		radius_cache[j]=proxies[j].radius
	x[0]=target*rest[0]
	previous[0]=x[0]
	for i in range(1,x.size()):
		var p:=x[i]
		var guide:=target*rest[i]
		x[i]=p+(p-previous[i])*decay+(gravity+wind+(guide-p)*guide_strength)*STEP*STEP
		previous[i]=p
	for pass_idx in constraint_passes:
		x[0]=target*rest[0]
		for i in lengths.size():
			var d:=x[i+1]-x[i]
			var l:=d.length()
			if l<1e-9: continue
			var correction:=d*(1.0-lengths[i]/l)
			if i==0: x[i+1]-=correction
			else:
				x[i]+=correction*0.5
				x[i+1]-=correction*0.5
		for i in range(1,x.size()):
			x[i]=collide(x[i],i,target)
	ticks+=1

func advance(delta: float,target: Transform3D) -> void:
	if rest.is_empty() or delta<=0: return
	if delta>0.25 or pose.origin.distance_to(target.origin)>teleport_distance:
		reset(target)
		return
	var before:=elapsed
	elapsed+=delta
	var steps:=0
	while elapsed+1e-9>=STEP and steps<30:
		var fraction:=clampf((STEP-before+float(steps)*STEP)/delta,0,1)
		step(pose.interpolate_with(target,fraction))
		elapsed-=STEP
		steps+=1
	pose=target
