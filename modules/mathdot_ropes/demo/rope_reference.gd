# Stock-only reference oracle of the native rope solver. Not production fallback.
extends Node3D
signal points_changed
const STEP := 1.0/120.0
var automatic := true
var n := 16
var length := 3.0
var acc := 0.0
var quiet := 0.0
var a := Vector3.ZERO
var b := Vector3.ZERO
var ta := Vector3.ZERO
var tb := Vector3.ZERO
var wind := Vector3.ZERO
var both := false
var asleep := false
var configured := false
var overstretched := false
var ticks := 0
var x := PackedVector3Array()
var old := PackedVector3Array()

func _ready() -> void:
	_processing()
func _processing() -> void:
	set_physics_process(automatic and configured and not asleep)
func _physics_process(dt: float) -> void:
	advance(dt)
func set_automatic(v: bool) -> void:
	automatic=v
	_processing()
func is_sleeping() -> bool:
	return asleep
func is_overstretched() -> bool:
	return overstretched
func get_ticks() -> int:
	return ticks
func get_points() -> PackedVector3Array:
	return x
func get_current_length() -> float:
	var s := 0.0
	for i in range(1, n+1):
		s+=x[i].distance_to(x[i-1])
	return s
func _wake() -> void:
	asleep=false
	quiet=0
	_processing()
func configure(A:Vector3,B:Vector3,pinned:bool,L:float,count:int=16) -> bool:
	if not A.is_finite() or not B.is_finite() or not is_finite(L) or L<.05 or L>100 or count<4 or count>32:
		return false
	n=count+(count%2)
	length=L
	both=pinned
	a=A
	ta=A
	b=B
	tb=B
	acc=0
	quiet=0
	configured=true
	asleep=false
	overstretched=both and A.distance_to(B)>L
	x.resize(n+1)
	if not both:
		for i in n+1:
			x[i]=A+Vector3.DOWN*L*i/n
	else:
		var chord:=B-A
		var span:=chord.length()
		var axis:=chord.normalized() if span>1e-12 else Vector3.RIGHT
		var direction:=(Vector3.DOWN-axis*Vector3.DOWN.dot(axis)).normalized()
		if direction.length_squared()<1e-12:
			direction=Vector3.RIGHT
		if absf(direction.dot(axis))>.999:
			direction=Vector3.BACK
		var mid:Vector3=(A+B)*.5+direction*.5*sqrt(maxf(0,L*L-span*span))
		for i in n+1:
			x[i]=A.lerp(mid,2.0*i/n) if i<=n/2 else mid.lerp(B,2.0*i/n-1)
	old=x.duplicate()
	_processing()
	points_changed.emit()
	return true
func set_anchor_positions(A:Vector3,B:Vector3)->bool:
	if not configured or not A.is_finite() or not B.is_finite():
		return false
	var dist:=maxf(A.distance_to(ta),B.distance_to(tb) if both else 0)
	if dist<1e-8:
		return true
	if dist>maxf(.25,length*.35):
		return configure(A,B,both,length,n)
	ta=A
	tb=B
	_wake()
	return true
func set_wind(v:Vector3)->bool:
	if not v.is_finite() or v.length()>100:
		return false
	if wind.distance_to(v)>1e-8:
		wind=v
		_wake()
	return true
func apply_impulse(point:Vector3,velocity:Vector3)->bool:
	if not configured or not point.is_finite() or not velocity.is_finite() or velocity.length()>100:
		return false
	var idx:=1
	var best:=point.distance_to(x[1])
	for i in range(2,n+1-(1 if both else 0)):
		var d:=point.distance_to(x[i])
		if d<best:
			best=d
			idx=i
	old[idx]-=velocity*STEP
	_wake()
	return true
func _constraint(i:int)->void:
	var d:=x[i+1]-x[i]
	var norm:=d.length()
	var dir:=d/norm if norm>1e-12 else Vector3.DOWN
	var wa:=0.0 if i==0 else 1.0
	var wb:=0.0 if both and i+1==n else 1.0
	var correction:=dir*(norm-length/n)/(wa+wb)
	x[i]+=correction*wa
	x[i+1]-=correction*wb
func _substep(A:Vector3,B:Vector3)->void:
	ticks+=1
	a=A
	b=B
	overstretched=both and A.distance_to(B)>length
	if overstretched:
		var move:=0.0
		for i in n+1:
			var next:=A.lerp(B,float(i)/n)
			move=maxf(move,next.distance_to(x[i]))
			x[i]=next
			old[i]=x[i]
		if move<STEP*.025 and ta.distance_to(A)<1e-7 and tb.distance_to(B)<1e-7:
			quiet+=STEP
		else:
			quiet=0
		if quiet>.75:
			asleep=true
		return
	var before:=x.duplicate()
	x[0]=A
	old[0]=A
	if both:
		x[n]=B
		old[n]=B
	var acceleration:=Vector3(0,-9.81,0)+wind
	for i in range(1,n+1-(1 if both else 0)):
		var prev:=x[i]
		x[i]+=(x[i]-old[i])*.97+acceleration*STEP*STEP
		old[i]=prev
	for k in 48:
		for i in n:
			_constraint(i)
		for i in range(n-1,-1,-1):
			_constraint(i)
		var err:=0.0
		for i in n:
			err=maxf(err,absf(x[i+1].distance_to(x[i])-length/n))
		if err<length/n*.002:
			break
	var movement:=0.0
	for i in n+1:
		movement=maxf(movement,x[i].distance_to(before[i]))
	if movement<STEP*.025 and ta.distance_to(A)<1e-7 and (not both or tb.distance_to(B)<1e-7):
		quiet+=STEP
	else:
		quiet=0
	if quiet>.75:
		asleep=true
		old=x.duplicate()
func advance(dt:float)->int:
	if not configured or asleep or not is_finite(dt) or dt<=0:
		return 0
	acc+=minf(dt,.1)
	var steps:=mini(12,int(floor((acc+1e-10)/STEP)))
	if steps==0:
		return 0
	acc=maxf(0,acc-steps*STEP)
	var start_a:=a
	var start_b:=b
	var done:=0
	for k in range(1,steps+1):
		_substep(start_a.lerp(ta,float(k)/steps),start_b.lerp(tb,float(k)/steps))
		done+=1
		if asleep:
			acc=0
			break
	_processing()
	points_changed.emit()
	return done
func tube_arrays(sides:int,radius:float,twist:float)->Dictionary:
	if not configured or sides<3 or sides>16 or not is_finite(radius) or radius<=0 or radius>1 or not is_finite(twist):
		return {}
	var verts:=PackedVector3Array()
	var normals:=PackedVector3Array()
	var uv:=PackedVector2Array()
	var indices:=PackedInt32Array()
	var frame:=Vector3.RIGHT
	var prev_t:=Vector3.DOWN
	var stride:=sides+1
	for i in n+1:
		var t:=(x[mini(i+1,n)]-x[maxi(i-1,0)]).normalized()
		if t.length_squared()<1e-8:
			t=prev_t
		if i:
			var axis:=prev_t.cross(t)
			var l:=axis.length()
			if l>1e-6:
				frame=frame.rotated(axis/l,atan2(l,prev_t.dot(t)))
		frame=(frame-t*frame.dot(t)).normalized()
		if frame.length_squared()<1e-8:
			frame=t.cross(Vector3.RIGHT if absf(t.x)<.9 else Vector3.UP).normalized()
		var other:=t.cross(frame).normalized()
		prev_t=t
		for j in sides+1:
			var theta:=TAU*j/sides+twist*float(i)/n
			var normal:=frame*cos(theta)+other*sin(theta)
			verts.append(x[i]+normal*radius)
			normals.append(normal)
			uv.append(Vector2(float(j)/sides,float(i)/n))
			if i<n and j<sides:
				var k:=i*stride+j
				indices.append_array(PackedInt32Array([k,k+stride,k+1,k+1,k+stride,k+stride+1]))
	var arrays:=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_INDEX]=indices
	return {"arrays":arrays}
