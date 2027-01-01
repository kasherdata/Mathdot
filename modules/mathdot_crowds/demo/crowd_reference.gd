extends Node3D
# Explicit stock-only oracle. Same swept-segment invariant, independent implementation.
const DT := 0.05
var automatic := false
var people: Array[Dictionary] = []
var places: Array[Dictionary] = []
var half_extent := 16.0
var ticks := 0
var hero := Vector2.ZERO
var hv := Vector2.ZERO
var hero_on := false
var fear := Vector2.ZERO
var fear_r := 0.0
var fear_left := 0.0
var hero_overlaps := 0
var rng := RandomNumberGenerator.new()
var grid: Dictionary
signal snapshot_changed
func configure(count:int, extent:float, seed_value:int, points:=PackedVector3Array(), kinds:=PackedInt32Array(), weights:=PackedFloat32Array())->bool:
	if count<1 or count>512 or extent<4 or extent>128 or points.size()!=kinds.size() or points.size()!=weights.size(): return false
	half_extent=extent
	rng.seed=seed_value
	places.clear()
	for i in points.size():
		places.append({"p":Vector2(points[i].x,points[i].z),"kind":kinds[i],"weight":weights[i]})
	var slots:Array[Dictionary]=[]
	var z:float=-extent+.6
	while z<extent-.55:
		var x:float=-extent+.6
		while x<extent-.55:
			var p:=Vector2(x+rng.randf_range(-.06,.06),z+rng.randf_range(-.06,.06))
			var w:=1.0
			for m in places:
				if m.kind==4: w+=m.weight*exp(-p.distance_squared_to(m.p)/24.0)
			slots.append({"p":p,"key":-log(maxf(1e-10,rng.randf()))/w})
			x+=.9
		z+=.9
	if count>slots.size(): return false
	slots.sort_custom(func(a,b):return a.key<b.key)
	people.clear()
	for i in count:
		var size:=rng.randf_range(.87,1.11)
		var p:Vector2=slots[i].p
		var a={"p":p,"old":p,"goal":p,"home":p,"v":Vector2.ZERO,"phase":rng.randf(),"scale":size,"radius":.27*size,"yaw":rng.randf_range(-PI,PI),"body":rng.randf(),"tint":rng.randf(),"pace":rng.randf_range(.75,1.43),"action":0,"scheduled":0,"place":-1,"timer":0.0,"waiting":false,"afraid":false}
		_choose(a)
		people.append(a)
	ticks=0
	hero_overlaps=0
	snapshot_changed.emit()
	return true
func _bound(p:Vector2,r:float)->Vector2:
	return p.clamp(Vector2.ONE*(-half_extent+r),Vector2.ONE*(half_extent-r))
func _choose(a:Dictionary):
	a.waiting=false
	a.place=-1
	a.timer=0.0
	var w:=0.0
	for m in places:
		if m.kind!=4: w+=m.weight
	if w>0.0 and rng.randf()<.8:
		var n:=rng.randf()*w
		for k in places.size():
			var m=places[k]
			if m.kind==4: continue
			n-=m.weight
			if n>0: continue
			a.place=k
			a.scheduled=[0,1,2,3][m.kind] if m.kind<4 else 0
			if a.scheduled==0 and rng.randf()<.22:a.scheduled=4
			var radius:float=[.7,.65,.8,0.0][m.kind]
			a.goal=_bound(m.p+Vector2.from_angle(rng.randf()*TAU)*radius,a.radius)
			break
	if a.place<0:
		a.goal=Vector2(rng.randf_range(-.85,.85),rng.randf_range(-.85,.85))*half_extent
		a.scheduled=4 if rng.randf()<.25 else 0
	a.action=4 if a.scheduled==4 else 0
static func _point_segment(p:Vector2,a:Vector2,b:Vector2)->float:
	var d:=b-a
	return p.distance_squared_to(a+d*clampf((p-a).dot(d)/maxf(d.length_squared(),1e-15),0.0,1.0))
static func sweep(a:Vector2,b:Vector2,c:Vector2,d:Vector2)->float:
	var v:=b-a
	var w:=d-c
	var den:=v.cross(w)
	if absf(den)>1e-10:
		var t:float=(c-a).cross(w)/den
		var u:float=(c-a).cross(v)/den
		if t>=0 and t<=1 and u>=0 and u<=1:return 0.0
	return minf(minf(_point_segment(a,c,d),_point_segment(b,c,d)),minf(_point_segment(c,a,b),_point_segment(d,a,b)))
func _cell(p:Vector2)->Vector2i:
	return Vector2i(floori(p.x),floori(p.y))
func _clear(i:int,q:Vector2,nbr:Array)->bool:
	var a:=people[i]
	if q!=_bound(q,a.radius):return false
	for j in nbr:
		if j==i:continue
		var b:=people[j]
		var r:float=a.radius+b.radius+.015
		if sweep(a.old,q,b.old,b.p)<r*r: return false
	return true
func set_hero(p:Vector3,v:Vector3,enabled:bool=true)->bool:
	hero=Vector2(p.x,p.z)
	hv=Vector2(v.x,v.z)
	hero_on=enabled
	return true
func alarm(p:Vector3,radius:float,seconds:float)->bool:
	fear=Vector2(p.x,p.z)
	fear_r=radius
	fear_left=seconds
	return true
func _step():
	grid={}
	for i in people.size():
		var a:=people[i]
		a.old=a.p
		var c:=_cell(a.p)
		if not grid.has(c):grid[c]=[]
		grid[c].append(i)
	for k in people.size():
		var i: int=(k+ticks*17)%people.size()
		var a:=people[i]
		a.timer-=DT
		if fear_left>0 and a.p.distance_to(fear)<fear_r:
			a.afraid=true
			a.waiting=false
			a.action=5
		elif a.afraid and fear_left<=0:
			a.afraid=false
			a.waiting=false
			a.action=6
			a.goal=a.home
		if a.action==6 and a.p.distance_to(a.goal)<.35:_choose(a)
		if not a.afraid and a.action!=6:
			if a.waiting and a.timer<=0:_choose(a)
			if not a.waiting and a.p.distance_to(a.goal)<(.12 if a.scheduled==3 else .42):
				a.waiting=true
				a.action=7 if a.scheduled in [0,4] else a.scheduled
				a.timer=rng.randf_range(4,12) if a.action in [2,3] else rng.randf_range(1.8,5.8)
		var goal:Vector2=_bound(a.p+(a.p-fear).normalized()*4,a.radius) if a.afraid else a.goal
		var direction:Vector2=(goal-a.p).normalized()
		var speed:float=0.0 if a.waiting else 2.15 if a.afraid else a.pace
		if hero_on:
			var ahead:=hero+hv*.36
			var r:=sqrt(_point_segment(a.p,hero,ahead))
			if r<1.7:
				var push:Vector2=(a.p-ahead).normalized()
				if push.length_squared()<1e-8:push=Vector2.RIGHT
				direction=(direction*.4+push*1.15+push.orthogonal()*(.25 if i%2 else -.25)).normalized()
				speed=maxf(speed,a.pace*clampf((1.7-r)/.8,0,1))
				if a.waiting and r<1.1:_choose(a)
		var nbr:Array=[]
		var c:=_cell(a.old)
		for yy in range(-2,3):
			for xx in range(-2,3):
				var key:=c+Vector2i(xx,yy)
				if grid.has(key):nbr.append_array(grid[key])
		var target:Vector2=a.p
		var best:=-1e20
		var found:=false
		if speed>.01 and direction.length_squared()>1e-8:
			for j in nbr:
				if j==i:continue
				var peer:=people[j]
				if a.old.distance_squared_to(peer.old)<1.44 and peer.v.length()>.1 and absf(wrapf(a.phase-peer.phase,-.5,.5))<.04 and absf(a.pace-peer.pace)<.18:
					speed*=.85 if i<j else 1.12
					break
			for f in [1.0,.5]:
				for angle in [0.0,.35,-.35,.7,-.7,1.1,-1.1,1.57,-1.57,2.2,-2.2]:
					var v:=direction.rotated(angle)*minf(.12,speed*DT*f)
					var q:Vector2=a.p+v
					if not _clear(i,q,nbr):continue
					if hero_on:
						var r:float=a.radius+.42
						var p0:=_point_segment(a.p,hero,hero+hv*.1)
						var p1:=_point_segment(q,hero,hero+hv*.1)
						if p1<r*r and p1<p0+1e-8:continue
					var score:float=v.dot(direction)+.16*v.dot(a.v.normalized())-.008*absf(angle)
					if score>best:
						best=score
						target=q
						found=true
					if angle==0 and f==1 and found:break
				if found and best>speed*DT*.75:break
			if not found and a.timer<-3.5 and not a.afraid and not a.waiting:_choose(a)
			elif found:a.timer=maxf(a.timer,-.25)
		a.p=target
		var m:Vector2=a.p-a.old
		a.v=m/DT
		a.phase=fposmod(a.phase+m.length()/(.9*a.scale),1.0)
		if m.length_squared()>1e-12:
			var desired:=atan2(-m.x,-m.y)
			a.yaw=wrapf(a.yaw+clampf(wrapf(desired-a.yaw,-PI,PI),-.25,.25),-PI,PI)
		elif a.waiting and a.place>=0:
			var look:Vector2=-a.p if a.action==3 else places[a.place].p-a.p
			if look.length_squared()>.01:a.yaw=wrapf(a.yaw+clampf(wrapf(atan2(-look.x,-look.y)-a.yaw,-PI,PI),-.1,.1),-PI,PI)
		if hero_on and a.p.distance_to(hero)<a.radius+.38:hero_overlaps+=1
	ticks+=1
	fear_left=maxf(0,fear_left-DT)
func advance(steps:int)->int:
	for n in steps:_step()
	snapshot_changed.emit()
	return steps
func get_count()->int:return people.size()
func get_ticks()->int:return ticks
func get_snapshot()->PackedFloat32Array:
	var out:=PackedFloat32Array()
	for a in people:
		out.append_array([a.p.x,a.p.y,a.yaw,a.phase,a.scale,a.body,a.tint,a.action,a.v.length(),a.radius,a.old.x,a.old.y])
	return out
func get_hero_overlap_samples()->int:return hero_overlaps
