extends RefCounted
# Offline, explicit resource-copy tool. Never mutates source. No engine modification.
const MAX_POINTS := 16384
const MAX_DEPTH := 10
const RANGE := 4096.0
static func _v(v: Vector3) -> Array:
	return [float(v.x),float(v.y),float(v.z)]
static func _vec(v: Array) -> Vector3:
	return Vector3(v[0],v[1],v[2])
static func _add(a: Array,b: Array) -> Array:
	return [a[0]+b[0],a[1]+b[1],a[2]+b[2]]
static func _sub(a: Array,b: Array) -> Array:
	return [a[0]-b[0],a[1]-b[1],a[2]-b[2]]
static func _mul(a: Array,s: float) -> Array:
	return [a[0]*s,a[1]*s,a[2]*s]
static func _dot(a: Array,b: Array) -> float:
	return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
static func _len(a: Array) -> float:
	return sqrt(_dot(a,a))
static func _dist(a: Array,b: Array) -> float:
	return _len(_sub(a,b))
static func _mid(a: Array,b: Array) -> Array:
	return _mul(_add(a,b),0.5)
static func _valid(v: Vector3) -> bool:
	return v.is_finite() and absf(v.x)<=RANGE and absf(v.y)<=RANGE and absf(v.z)<=RANGE
static func _reject(reason: String) -> Dictionary:
	return {"ok":false,"reason":reason}
static func _leaf_split(p: Array, segment: int, t0: float, t1: float, depth: int, interval: float, err: float, leaves: Array, limit: int) -> bool:
	var chord := _dist(p[0],p[3])
	var upper := _dist(p[0],p[1])+_dist(p[1],p[2])+_dist(p[2],p[3])
	if upper<=interval*(1.0-0.000001) and upper-chord<=err*(t1-t0):
		if leaves.size()>=limit-1:
			return false
		leaves.append({"p":p,"segment":segment,"t0":t0,"t1":t1,"lower":chord,"upper":upper})
		return true
	if depth>=MAX_DEPTH or leaves.size()>=limit-1:
		return false
	var a := _mid(p[0],p[1])
	var b := _mid(p[1],p[2])
	var c := _mid(p[2],p[3])
	var d := _mid(a,b)
	var e := _mid(b,c)
	var m := _mid(d,e)
	var t := (t0+t1)*0.5
	return _leaf_split([p[0],a,d,m],segment,t0,t,depth+1,interval,err,leaves,limit) and _leaf_split([m,e,c,p[3]],segment,t,t1,depth+1,interval,err,leaves,limit)
static func _controls(c: Curve3D,i: int,j: int) -> Array:
	var p0 := c.get_point_position(i)
	var p3 := c.get_point_position(j)
	return [_v(p0),_v(p0+c.get_point_out(i)),_v(p3+c.get_point_in(j)),_v(p3)]
static func _raw_tangent(p: Array,t: float) -> Array:
	var u := 1.0-t
	return _add(_mul(_sub(p[1],p[0]),u*u),_add(_mul(_sub(p[2],p[1]),2.0*u*t),_mul(_sub(p[3],p[2]),t*t)))
static func _tangent(p: Array,t: float) -> Array:
	var d := _raw_tangent(p,t)
	if _len(d)<=1e-10:
		# Only allow true endpoint derivative fallback, matching the ordinary bake.
		if t==0.0:
			d=_sub(p[2],p[0])
			if _len(d)<=1e-10:
				d=_sub(p[3],p[0])
		elif t==1.0:
			d=_sub(p[3],p[1])
			if _len(d)<=1e-10:
				d=_sub(p[3],p[0])
	return d
static func _sample_tangent_ok(a: Array,b: Array,t: float) -> bool:
	var x := _tangent(a,t)
	var y := _tangent(b,t)
	var lx := _len(x)
	var ly := _len(y)
	return lx>1e-10 and ly>1e-10 and _dot(x,y)/(lx*ly)>=0.999
static func create_copy(source: Curve3D, error_per_segment: float = 0.001, max_points: int = MAX_POINTS, position_tolerance: float = 0.0001) -> Dictionary:
	if source==null or not is_finite(error_per_segment) or error_per_segment<0.0001 or error_per_segment>1.0 or max_points<2 or max_points>MAX_POINTS or not is_finite(position_tolerance) or position_tolerance<=0.0 or position_tolerance>0.001:
		return _reject("arguments")
	var interval := float(source.bake_interval)
	if not is_finite(interval) or interval<0.00999999 or interval>512.0:
		return _reject("bake_interval")
	var n := source.point_count
	if n<2 or n>max_points or (source.closed and n<3):
		return _reject("point_count_or_topology")
	for i in range(n):
		var v := source.get_point_position(i)
		var a := source.get_point_in(i)
		var b := source.get_point_out(i)
		var tilt := source.get_point_tilt(i)
		if not _valid(v) or not _valid(a) or not _valid(b) or not _valid(v+a) or not _valid(v+b) or not is_finite(tilt) or absf(tilt)>RANGE:
			return _reject("raw_nonfinite_or_range")
	var seg_count := n if source.closed else n-1
	var leaves: Array = []
	var lower := 0.0
	var upper := 0.0
	for i in range(seg_count):
		var p := _controls(source,i,(i+1)%n)
		if not _leaf_split(p,i,0.0,1.0,0,interval,error_per_segment,leaves,max_points):
			return _reject("bounded_subdivision_refused")
	# One actual authored point per leaf start, with final endpoint for open only.
	var copy := Curve3D.new()
	copy.bake_interval=source.bake_interval
	copy.up_vector_enabled=source.up_vector_enabled
	var leaf_count := leaves.size()
	var count := leaf_count if source.closed else leaf_count+1
	for i in range(count):
		var start: Array
		var incoming := Vector3.ZERO
		var outgoing := Vector3.ZERO
		var tilt: float
		if i<leaf_count:
			var leaf: Dictionary = leaves[i]
			var p: Array = leaf.p
			start=p[0]
			var pos := _vec(start)
			outgoing=_vec(p[1])-pos
			var k: int = leaf.segment
			tilt=lerpf(source.get_point_tilt(k),source.get_point_tilt((k+1)%n),leaf.t0)
		else:
			start=leaves[-1].p[3]
			tilt=source.get_point_tilt(n-1)
		if i>0 or source.closed:
			var prev: Array = leaves[(i-1+leaf_count)%leaf_count].p
			incoming=_vec(prev[2])-_vec(start)
		if i==0 and not source.closed:
			incoming=source.get_point_in(0)
		if i==count-1 and not source.closed:
			outgoing=source.get_point_out(n-1)
		var point := _vec(start)
		if not _valid(point) or not _valid(incoming) or not _valid(outgoing) or not _valid(point+incoming) or not _valid(point+outgoing):
			return _reject("copy_nonfinite")
		copy.add_point(point,incoming,outgoing)
		copy.set_point_tilt(i,tilt)
	copy.closed=source.closed
	# Check reconstructed native controls against independently stored binary64 targets.
	var max_control_deviation := 0.0
	var max_chord := 0.0
	var geometry_chord_error := 0.0
	var expected_directions: Array[Vector3] = []
	for i in range(leaf_count):
		var leaf: Dictionary = leaves[i]
		var target: Array = leaf.p
		var actual := _controls(copy,i,(i+1)%count)
		var source_segment: int = leaf.segment
		var original := _controls(source,source_segment,(source_segment+1)%n)
		for boundary in [float(leaf.t0),float(leaf.t1)]:
			if boundary>0.0 and boundary<1.0 and _len(_raw_tangent(original,boundary))<=1e-10:
				return _reject("stationary_original_interior")
		for j in range(4):
			max_control_deviation=maxf(max_control_deviation,_dist(target[j],actual[j]))
		if max_control_deviation>position_tolerance:
			return _reject("copy_control_deviation")
		var axis := _sub(actual[3],actual[0])
		var chord := _len(axis)
		if chord<=0.000001 or chord>=interval:
			return _reject("native_chord_or_degenerate")
		# Positive projected Bernstein derivative controls: conservative no internal
		# reversal for represented cubic in exact arithmetic (finite roundoff caveat).
		for j in range(3):
			if _dot(_sub(actual[j+1],actual[j]),axis)<0.0:
				return _reject("nonmonotone_leaf")
		for t in [0.0,0.25,0.5,0.75,1.0]:
			if not _sample_tangent_ok(target,actual,t):
				return _reject("sampled_tangent_deviation")
			var direction := _tangent(actual,t)
			if not copy.up_vector_enabled and absf(direction[1])/_len(direction)>=0.99999:
				return _reject("world_up_parallel")
		if i==0:
			expected_directions.append(_vec(_tangent(actual,0.0)).normalized())
		expected_directions.append(_vec(_tangent(actual,1.0)).normalized())
		max_chord=maxf(max_chord,chord)
		geometry_chord_error+=absf(chord-float(leaf.lower))
		lower+=leaf.lower
		upper+=leaf.upper
	var baked := copy.get_baked_points()
	var length := copy.get_baked_length()
	# Existing ordinary bake sees every short chord, no hidden secondary growth.
	if baked.size()!=leaf_count+1 or baked.size()>max_points or not is_finite(length) or length<=0.0:
		return _reject("native_bake_count_or_length")
	var cumulative := 0.0
	var wide_chords := 0.0
	var offsets: Array[float] = [0.0]
	var baked_tilts := copy.get_baked_tilts()
	if baked_tilts.size()!=baked.size():
		return _reject("native_tilt_count")
	for i in range(baked.size()):
		if baked[i]!=copy.get_point_position(i%count) or absf(baked_tilts[i]-copy.get_point_tilt(i%count))>0.000001:
			return _reject("native_baked_knot_or_tilt")
		if i+1<baked.size():
			var d := baked[i].distance_to(baked[i+1])
			if not is_finite(d) or d<=0.000001 or d>=interval:
				return _reject("native_baked_degenerate")
			cumulative+=d
			wide_chords+=_dist(_v(baked[i]),_v(baked[i+1]))
			offsets.append(cumulative)
	var gap_budget := error_per_segment*seg_count
	var rounding_budget := geometry_chord_error+absf(wide_chords-length)+1e-9*maxf(1.0,wide_chords)
	if upper-lower>gap_budget+1e-9 or rounding_budget>gap_budget or length<lower-rounding_budget or length>upper+rounding_budget:
		return _reject("native_length_discrepancy")
	# Check all cached up vectors; sample each knot and additional offsets.
	if copy.up_vector_enabled:
		var ups := copy.get_baked_up_vectors()
		if ups.size()!=baked.size():
			return _reject("native_up_count")
		for up in ups:
			if not up.is_finite() or absf(up.length()-1.0)>0.001:
				return _reject("native_up_vector")
	for i in range(offsets.size()):
		var knot_pose := copy.sample_baked_with_rotation(clampf(offsets[i],0.0,length),false,true)
		if not knot_pose.is_finite() or (-knot_pose.basis.z).dot(expected_directions[i])<0.99:
			return _reject("native_knot_direction")
	for i in range(65):
		offsets.append(length*float(i)/64.0)
	for offset in offsets:
		var t := copy.sample_baked_with_rotation(clampf(offset,0.0,length),false,true)
		if not t.is_finite() or absf(t.basis.determinant()-1.0)>0.002:
			return _reject("native_frame")
	var parameter_map: Array[Dictionary] = []
	for i in range(leaf_count):
		var leaf: Dictionary = leaves[i]
		parameter_map.append({"copy_segment":i,"source_segment":leaf.segment,"t0":leaf.t0,"t1":leaf.t1})
	return {"ok":true,"curve":copy,"parameter_map":parameter_map,"authored_points":count,"baked_points":baked.size(),"length":length,"lower":lower,"upper":upper,"max_control_deviation":max_control_deviation,"max_chord":max_chord,"rounding_budget":rounding_budget}
