# SPDX-License-Identifier: MIT
# Small-fixture stock Godot oracle; deliberately brute-force; not a gameplay fallback.
extends RefCounted

var _triangles: PackedVector3Array
var _normals: PackedVector3Array
var _rng: int

func _random() -> float:
	_rng = (_rng ^ (_rng << 13)) & 0xffffffff
	_rng = (_rng ^ (_rng >> 17)) & 0xffffffff
	_rng = (_rng ^ (_rng << 5)) & 0xffffffff
	return float(_rng) / 4294967296.0

func _orth(n: Vector3) -> Vector3:
	return n.cross(Vector3.UP if absf(n.y) < 0.8 else Vector3.RIGHT).normalized()

func _closest(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> Vector3:
	var ab := b-a
	var ac := c-a
	var ap := p-a
	var d1 := ab.dot(ap)
	var d2 := ac.dot(ap)
	if d1 <= 0 and d2 <= 0: return a
	var bp := p-b
	var d3 := ab.dot(bp)
	var d4 := ac.dot(bp)
	if d3 >= 0 and d4 <= d3: return b
	var vc := d1*d4-d3*d2
	if vc <= 0 and d1 >= 0 and d3 <= 0: return a+ab*d1/(d1-d3)
	var cp := p-c
	var d5 := ab.dot(cp)
	var d6 := ac.dot(cp)
	if d6 >= 0 and d5 <= d6: return c
	var vb := d5*d2-d1*d6
	if vb <= 0 and d2 >= 0 and d6 <= 0: return a+ac*d2/(d2-d6)
	var va := d3*d6-d5*d4
	if va <= 0 and d4-d3 >= 0 and d5-d6 >= 0: return b+(c-b)*(d4-d3)/(d4-d3+d5-d6)
	return a+ab*vb/(va+vb+vc)+ac*vc/(va+vb+vc)

func _nearest(p: Vector3) -> Dictionary:
	var hit := {"p": Vector3.ZERO, "n": Vector3.ZERO, "sq": 1.0e100}
	for i in _normals.size():
		if _normals[i].length_squared() < 0.5: continue
		var cp := _closest(p,_triangles[i*3],_triangles[i*3+1],_triangles[i*3+2])
		var q := cp.distance_squared_to(p)
		if q < hit.sq:
			hit = {"p":cp,"n":_normals[i],"sq":q}
	return hit

func _clear(a: Vector3, b: Vector3, r: float, depth := 0) -> bool:
	var m := (a+b)*0.5
	var d := sqrt(float(_nearest(m).sq))
	if d-a.distance_to(b)*0.5 >= r+0.0002: return true
	if d < r+0.0002 or depth>=10: return false
	return _clear(a,m,r,depth+1) and _clear(m,b,r,depth+1)

func generate(triangles: PackedVector3Array, start: Vector3, authored_normal: Vector3, settings: Dictionary) -> Dictionary:
	if triangles.size()<3 or triangles.size()%3 or triangles.size()>12000: return {"ok":false,"error":"Reference only: invalid or >4000 triangles"}
	_triangles = triangles
	_normals.resize(triangles.size()/3)
	for i in _normals.size(): _normals[i] = (triangles[i*3+2]-triangles[i*3]).cross(triangles[i*3+1]-triangles[i*3]).normalized()
	var s := {"length":5.0,"step":0.12,"radius":0.018,"upward":0.85,"branching":0.55,"age":0.8,"light":Vector3(0.5,1,0.3),"seed":3,"budget":6000,"roots":false}
	s.merge(settings,true)
	if s.length<0.2 or s.length>20 or s.step<0.05 or s.step>0.4 or s.radius<0.004 or s.radius>0.09 or s.radius>=s.step*0.45 or s.budget<64 or s.budget>120000 or s.age<0 or s.age>1 or s.branching<0 or s.branching>1 or s.upward<0 or s.upward>1: return {"ok":false,"error":"Invalid settings"}
	_rng = int(s.seed)&0xffffffff
	if _rng==0: _rng=0x6f32a27d
	var h := _nearest(start)
	if h.sq>s.step*s.step*4: return {"ok":false,"error":"Start not on a nearby triangle"}
	var n: Vector3 = h.n
	if authored_normal.length_squared()>0.5 and n.dot(authored_normal)<0: n=-n
	var p: Vector3 = h.p+n*(s.radius*1.8+0.004)
	if sqrt(float(_nearest(p).sq))<s.radius+0.0002: return {"ok":false,"error":"Start obstructed"}
	var up := Vector3.DOWN if s.roots else Vector3.UP
	var d := (up-n*up.dot(n)).normalized()
	if d.length_squared()<0.5: d=_orth(n)
	var out := {"ok":true,"error":"","stems":[],"triangles":0,"attached":0,"hanging":0,"main_length":0.0,"total_length":0.0,"truncated":false}
	var main := _make(p,n,d,s.radius,s.length,false,s,out)
	if main.points.size()<2: return {"ok":false,"error":"No collision-certified stem could grow"}
	out.stems.append(main)
	out.main_length=out.total_length
	var count := mini(10,int(s.branching*s.age*12))
	for k in count:
		var idx := mini(main.points.size()-2,maxi(1,int((0.15+0.7*(k+0.3)/(count+0.3))*main.points.size())))
		var nn: Vector3=main.normals[idx]
		var tangent: Vector3=(main.points[idx]-main.points[idx-1]).normalized()
		var side := nn.cross(tangent).normalized()*(-1 if k%2 else 1)
		var radius := maxf(0.004,s.radius*(0.42+0.16*_random()))
		var child := _make(main.points[idx],nn,(tangent*0.25+side*0.95).normalized(),radius,s.length*(0.10+0.15*_random())*(0.5+0.5*s.age),true,s,out)
		if child.points.size()>1: out.stems.append(child)
	return out

func _make(head: Vector3, normal: Vector3, direction: Vector3, radius: float, target: float, branch: bool, s: Dictionary, out: Dictionary) -> Dictionary:
	var st := {"points":PackedVector3Array([head]),"normals":PackedVector3Array([normal]),"radius":radius,"leaves":0,"attached":0,"hanging":0}
	if out.triangles+28>s.budget:
		out.truncated=true
		return st
	out.triangles+=12
	var length := 0.0
	var attached := true
	var d := direction
	var offset2 := radius*1.8+0.004
	var up := Vector3.DOWN if s.roots else Vector3.UP
	var light: Vector3=s.light.normalized()
	while length+0.00000001<target and st.points.size()<=1000:
		var leaf: bool=not s.roots and st.points.size()%2==0
		var cost := 16+(4 if leaf else 0)
		if out.triangles+cost>s.budget:
			out.truncated=true
			break
		var old: Vector3=st.points[-1]
		var oldn: Vector3=st.normals[-1]
		var ds:=minf(s.step,target-length)
		if ds<0.003: break
		var drive:=up*float(s.upward)+light*0.16+d*0.55
		if branch: drive+=d*0.2
		var tang: Vector3=(drive-oldn*drive.dot(oldn)).normalized()
		if tang.length_squared()<0.5: tang=_orth(oldn)
		var preferred: Vector3=(tang+oldn.cross(tang).normalized()*((_random()-0.5)*0.62)).normalized()
		var best := -1.0e30
		var chosen := Vector3.ZERO
		var next_normal := Vector3.ZERO
		var supported := false
		for a: float in [0.0,0.7,-0.7,1.3,-1.3,2.0,-2.0]:
			var tdir:=preferred*cos(a)+oldn.cross(preferred)*sin(a)
			for lift: float in [0.0,-0.85,0.85,-1.65,1.65]:
				var h:=_nearest(old+tdir*ds+oldn*(lift*ds))
				if h.sq>pow(ds*1.45+offset2,2): continue
				var nn: Vector3=h.n
				if nn.dot(oldn)<-0.95: nn=-nn
				var candidates:Array[Vector3]=[h.p+nn*offset2]
				var bonuses:Array[float]=[0.0]
				var alignment:=nn.dot(oldn)
				if attached and absf(alignment)<0.92:
					var oldh:=_nearest(old)
					var axis:=oldn-nn*alignment
					var edge:Vector3=h.p-axis*((h.p-oldh.p).dot(oldn)/axis.length_squared())
					if _nearest(edge).sq<0.00000001 and edge.distance_to(oldh.p)<ds*1.8:
						candidates.append(edge+(oldn+nn).normalized()*offset2)
						bonuses.append(0.65)
				for ci in candidates.size():
					var q:=candidates[ci]
					var delta:=q-old
					var l:=delta.length()
					if l<ds*0.18 or l>ds*1.85 or l>target-length+0.015 or delta.dot(d)<-ds*0.55: continue
					var score:=delta.normalized().dot(preferred)*1.6+delta.normalized().dot(d)*0.44+delta.normalized().dot(up)*float(s.upward)*0.42-absf(l-ds)/ds*0.6+nn.dot(oldn)*0.18+bonuses[ci]
					if score>best and _clear(old,q,radius):
						best=score
						chosen=q
						next_normal=nn
						supported=true
		if not supported or best<0.85 or (not attached and best<1.1):
			var fall:=Vector3.DOWN
			var free_dir: Vector3=(d*(0.8 if attached else 0.45)+fall*(0.38 if attached else 0.85)+oldn*0.16).normalized()
			if free_dir.length_squared()<0.5: free_dir=fall
			var q:=old+free_dir*ds
			if _clear(old,q,radius):
				chosen=q
				next_normal=oldn
				supported=false
			elif not supported:
				var found:=false
				for alt: Vector3 in [oldn,(fall+oldn).normalized(),_orth(oldn),-_orth(oldn)]:
					q=old+alt*ds
					if _clear(old,q,radius):
						chosen=q
						next_normal=oldn
						found=true
						break
				if not found:
					out.truncated=true
					break
		var delta:=chosen-old
		var l:=delta.length()
		if l<0.000001 or l>target-length+0.015:
			out.truncated=true
			break
		d=delta.normalized()
		st.points.append(chosen)
		st.normals.append(next_normal)
		length+=l
		out.triangles+=cost
		st.leaves+=1 if leaf else 0
		if supported: st.attached+=1
		else: st.hanging+=1
		attached=supported
	if st.points.size()<2: out.triangles-=12
	else:
		out.total_length+=length
		out.attached+=st.attached
		out.hanging+=st.hanging
	return st
