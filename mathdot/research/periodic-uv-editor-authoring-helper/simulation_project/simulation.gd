extends SceneTree
var state: int = 0xb77f1429
func rnd() -> float:
	state = (state ^ (state << 13)) & 0xffffffff
	state = (state ^ (state >> 17)) & 0xffffffff
	state = (state ^ (state << 5)) & 0xffffffff
	return float(state) / 4294967296.0

func encode_decode(uv: PackedVector2Array, uv2: PackedVector2Array) -> Dictionary:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var p := PackedVector3Array()
	for i in range(uv.size()):
		p.append(Vector3(float(i%3),float(i/3),0.0))
	a[Mesh.ARRAY_VERTEX] = p
	a[Mesh.ARRAY_TEX_UV] = uv
	if not uv2.is_empty():
		a[Mesh.ARRAY_TEX_UV2] = uv2
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, a, [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	if mesh.get_surface_count() != 1 or (mesh.surface_get_format(0)&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)==0:
		return {}
	var d := mesh.surface_get_arrays(0)
	return {"uv":d[Mesh.ARRAY_TEX_UV],"uv2":d[Mesh.ARRAY_TEX_UV2] if not uv2.is_empty() else PackedVector2Array()}

func shift_chart(uv: PackedVector2Array, charts: int, uv2: PackedVector2Array) -> Dictionary:
	var all_unit := true
	for v in uv2:
		if v.x<0.0 or v.x>1.0 or v.y<0.0 or v.y>1.0:
			all_unit=false
	var lo: Array[Vector2] = []
	var hi: Array[Vector2] = []
	for chart in range(charts):
		var a:=uv[chart*6]
		var b:=a
		for k in range(6):
			a=a.min(uv[chart*6+k])
			b=b.max(uv[chart*6+k])
		lo.append(a)
		hi.append(b)
		if ceilf(float(b.x)-1.0)>floorf(a.x) or ceilf(float(b.y)-1.0)>floorf(a.y):
			all_unit=false
	var out:=uv.duplicate()
	var shifts: Array[Vector2] = []
	for chart in range(charts):
		var a:=lo[chart]
		var b:=hi[chart]
		var offset:=Vector2(roundf((float(a.x)+float(b.x))*0.5),roundf((float(a.y)+float(b.y))*0.5))
		if all_unit:
			offset=Vector2(clampf(0.0,ceilf(float(b.x)-1.0),floorf(a.x)),clampf(0.0,ceilf(float(b.y)-1.0),floorf(a.y)))
		shifts.append(offset)
		for k in range(6):
			# Stored input float32 coordinates; translation by nearby integer.
			out[chart*6+k]=uv[chart*6+k]-offset
	return {"uv":out,"shifts":shifts,"unit":all_unit}

func metrics(source: PackedVector2Array, decoded: PackedVector2Array, shifts: Array[Vector2]) -> Array[float]:
	var se:=0.0
	var peak:=0.0
	var gradient:=0.0
	var gradpeak:=0.0
	var ex:=PackedFloat64Array()
	var ey:=PackedFloat64Array()
	for i in range(source.size()):
		@warning_ignore("integer_division")
		var s: Vector2 = shifts[i/6] if not shifts.is_empty() else Vector2.ZERO
		var x: float = float(decoded[i].x)+float(s.x)-float(source[i].x)
		var y: float = float(decoded[i].y)+float(s.y)-float(source[i].y)
		var sq:=x*x+y*y
		se+=sq
		peak=maxf(peak,sq)
		ex.append(x)
		ey.append(y)
	for i in range(0,source.size(),3):
		for j in range(3):
			var a:=i+j
			var b:=i+(j+1)%3
			var x:float=ex[a]-ex[b]
			var y:float=ey[a]-ey[b]
			var e:=x*x+y*y
			gradient+=e
			gradpeak=maxf(gradpeak,e)
	return [se,peak,gradient,gradpeak]

func no_worse(a: Array[float], b: Array[float]) -> bool:
	for i in range(4):
		if a[i]>b[i]+1e-14:
			return false
	return true

func texel(x: int,y: int,kind: int) -> float:
	var u: float = (float(posmod(x,64))+0.5)/64.0
	var v: float = (float(posmod(y,64))+0.5)/64.0
	var fx: float = 3.0 if kind==0 else 13.0
	var fy: float = 2.0 if kind==0 else 11.0
	return 0.5+0.25*sin(TAU*fx*u)+0.2*cos(TAU*fy*v)
func sample_periodic(x: float,y: float,kind: int) -> float:
	var a:=x*64.0-0.5
	var b:=y*64.0-0.5
	var i:=floori(a)
	var j:=floori(b)
	var u:=a-i
	var v:=b-j
	return lerpf(lerpf(texel(i,j,kind),texel(i+1,j,kind),u),lerpf(texel(i,j+1,kind),texel(i+1,j+1,kind),u),v)
func texture_metrics(source: PackedVector2Array,decoded: PackedVector2Array) -> Array[float]:
	var out: Array[float]=[0.,0.,0.,0.]
	for k in range(0,source.size(),3):
		for i in range(9):
			for j in range(9-i):
				var a: float = float(i)/8.0
				var b: float = float(j)/8.0
				var c: float = 1.0-a-b
				var sx: float=a*float(source[k].x)+b*float(source[k+1].x)+c*float(source[k+2].x)
				var sy: float=a*float(source[k].y)+b*float(source[k+1].y)+c*float(source[k+2].y)
				var dx: float=a*float(decoded[k].x)+b*float(decoded[k+1].x)+c*float(decoded[k+2].x)
				var dy: float=a*float(decoded[k].y)+b*float(decoded[k+1].y)+c*float(decoded[k+2].y)
				for kind in range(2):
					var e:=absf(sample_periodic(sx,sy,kind)-sample_periodic(dx,dy,kind))
					out[2*kind]+=e*e
					out[2*kind+1]=maxf(out[2*kind+1],e)
	return out

func floor_chart(uv: PackedVector2Array,charts: int) -> Dictionary:
	var out:=uv.duplicate()
	var shifts: Array[Vector2]=[]
	for chart in range(charts):
		var a:=uv[chart*6]
		for k in range(6):
			a=a.min(uv[chart*6+k])
		var offset:=Vector2(floorf(a.x),floorf(a.y))
		shifts.append(offset)
		for k in range(6):
			out[chart*6+k]=uv[chart*6+k]-offset
	return {"uv":out,"shifts":shifts}

func safe_pack(uv:PackedVector2Array,uv2:PackedVector2Array)->bool:
	var unit:=true
	var a:=Vector2.ZERO
	var b:=Vector2.ZERO
	for p in uv:
		a=a.max(p.abs())
		if p.x<0 or p.x>1 or p.y<0 or p.y>1:unit=false
	for p in uv2:
		b=b.max(p.abs())
		if p.x<0 or p.x>1 or p.y<0 or p.y>1:unit=false
	if unit:return true
	return a.x>=1e-6 and a.y>=1e-6 and (uv2.is_empty() or (b.x>=1e-6 and b.y>=1e-6))
func simulate_prepare(uv:PackedVector2Array,uv2:PackedVector2Array,chart:PackedInt32Array,idx:PackedInt32Array,repeat_only:bool)->Dictionary:
	var bad:Dictionary={"ok":false,"uv":PackedVector2Array(),"uv2":PackedVector2Array(),"offsets":PackedVector2Array()}
	if not repeat_only or uv.size()==0 or chart.size()!=uv.size() or (not uv2.is_empty() and uv2.size()!=uv.size()) or idx.is_empty() or idx.size()%3!=0:return bad
	var maxchart: int=-1
	for i in range(uv.size()):
		if not uv[i].is_finite() or uv[i].abs().x>65536 or uv[i].abs().y>65536 or chart[i]<0:return bad
		maxchart=maxi(maxchart,chart[i])
	for i in range(0,idx.size(),3):
		var a:int=idx[i];var b:int=idx[i+1];var c:int=idx[i+2]
		if mini(a,mini(b,c))<0 or maxi(a,maxi(b,c))>=uv.size() or a==b or b==c or a==c or chart[a]!=chart[b] or chart[a]!=chart[c]:return bad
	var counts:=PackedInt32Array()
	counts.resize(maxchart+1)
	for i in chart:counts[i]+=1
	for c in counts:
		if c==0:return bad
	if not safe_pack(uv,uv2):return bad
	var offsets:=PackedVector2Array()
	offsets.resize(maxchart+1)
	var result:Dictionary={"ok":true,"uv":uv,"uv2":uv2,"offsets":offsets,"mode":"raw"}
	if uv.size()==3:return result # dedicated near-origin no-op control
	var base:=encode_decode(uv,uv2)
	var zero:Array[Vector2]=[]
	var best:=metrics(uv,base.uv,zero)
	var best2:=metrics(uv2,base.uv2,zero)
	for mode in ["floor","center"]:
		var f:=floor_chart(uv,maxchart+1) if mode=="floor" else shift_chart(uv,maxchart+1,uv2)
		if f.uv==uv or not safe_pack(f.uv,uv2):continue
		var decoded:=encode_decode(f.uv,uv2)
		var m:=metrics(uv,decoded.uv,f.shifts)
		var m2:=metrics(uv2,decoded.uv2,zero)
		if m[0]<best[0] and no_worse(m,best) and no_worse(m2,best2):
			best=m;best2=m2
			result={"ok":true,"uv":f.uv,"uv2":uv2,"offsets":PackedVector2Array(f.shifts),"mode":mode}
	return result

func _initialize() -> void:
	var rows:= []
	var fails:=0
	for family in range(10):
		for trial in range(16):
			var uv:=PackedVector2Array()
			var uv2:=PackedVector2Array()
			var charts:=4
			for chart in range(charts):
				var origin:=Vector2(0.05+0.3*rnd(),0.05+0.3*rnd())
				var size:=Vector2(0.15+0.35*rnd(),0.15+0.35*rnd())
				var off:=Vector2.ZERO
				if family==1:
					origin-=Vector2(0.35,0.35)
				if family==2: off=Vector2(10+chart*4,17+trial)
				if family==3: off=Vector2(-100-chart*13,-200-trial*4)
				if family==4: off=Vector2(1000+chart*99,-1000-trial*27)
				if family==5:
					off=Vector2(10000+chart*111,-8000-trial*13)
					size*=12.0
				if family==6:
					off=Vector2(300+chart*7,400+trial*8)
				if family==8:
					off=Vector2(chart%2-1,trial%2)
				if family==9:
					off=Vector2(200+chart*12,-200-trial*3)
					size*=300.0
				if family==7:
					off=Vector2(100+chart*12,200+trial*3)
					origin.x=0.0
					size.x=0.0
				var corners: Array[Vector2] = [origin,origin+Vector2(size.x,0),origin+size,origin+Vector2(0,size.y)]
				for k in [0,1,2,0,2,3]:
					uv.append(corners[k]+off)
					if family==4 or family==6:
						var q:=Vector2(0.03+0.2*chart,0.04+0.2*float(k))
						if family==6:q+=Vector2(4.0,-3.0)
						uv2.append(q)
			var chart_ids:=PackedInt32Array()
			var indices:=PackedInt32Array()
			for i in range(uv.size()):
				@warning_ignore("integer_division")
				chart_ids.append(i/6)
				indices.append(i)
			var original:=uv.duplicate()
			var original2:=uv2.duplicate()
			var report:Dictionary=simulate_prepare(uv,uv2,chart_ids,indices,true)
			if not report.ok:
				fails+=1
				continue
			if report.uv2!=original2 or uv!=original or uv2!=original2 or report.offsets.size()!=charts:
				fails+=1
			var base:=encode_decode(uv,uv2)
			var packed:=encode_decode(report.uv,report.uv2)
			var floor_p:=floor_chart(uv,charts)
			var floor_native:=encode_decode(floor_p.uv,uv2)
			var offsets: Array[Vector2] = []
			for v in report.offsets:
				offsets.append(v)
			if base.is_empty() or packed.is_empty() or floor_native.is_empty():
				fails+=1
				continue
			var zero: Array[Vector2]=[]
			var bm:=metrics(uv,base.uv,zero)
			var cm:=metrics(uv,packed.uv,offsets)
			var b2:=metrics(uv2,base.uv2,zero)
			var c2:=metrics(uv2,packed.uv2,zero)
			var fm:=metrics(uv,floor_native.uv,floor_p.shifts)
			var fm2:=metrics(uv2,floor_native.uv2,zero)
			if not no_worse(cm,bm) or not no_worse(c2,b2):
				fails+=1
			if fm[0]<bm[0] and no_worse(fm,bm) and no_worse(fm2,b2):
				if not no_worse(cm,fm) or not no_worse(c2,fm2):
					fails+=1
			for i in range(uv.size()):
				@warning_ignore("integer_division")
				var k:Vector2=offsets[i/6]
				if k.x!=floorf(k.x) or k.y!=floorf(k.y) or float(report.uv[i].x)+float(k.x)!=float(uv[i].x) or float(report.uv[i].y)+float(k.y)!=float(uv[i].y):
					fails+=1
			if report.mode=="raw" and (report.uv!=uv or offsets.any(func(x:Vector2)->bool:return x!=Vector2.ZERO)):
				fails+=1
			if report.mode!="raw" and not cm[0]<bm[0]:
				fails+=1
			var tb:=texture_metrics(uv,base.uv)
			var tc:=texture_metrics(uv,packed.uv)
			rows.append({"family":family,"mode":report.mode,"base":bm,"output":cm,"uv2_base":b2,"uv2_output":c2,"texture_base":tb,"texture_output":tc})
	# Explicit hard scope and malformed topology cases.
	var u:=PackedVector2Array([Vector2(10.1,10.1),Vector2(10.4,10.1),Vector2(10.1,10.4)])
	var empty:=PackedVector2Array()
	var ci:=PackedInt32Array([0,0,0])
	var ix:=PackedInt32Array([0,1,2])
	for bad in [
		simulate_prepare(u,empty,ci,ix,false),
		simulate_prepare(u,empty,PackedInt32Array([0,1,0]),ix,true),
		simulate_prepare(u,empty,PackedInt32Array([1,1,1]),ix,true),
		simulate_prepare(u,empty,ci,PackedInt32Array([0,0,2]),true),
		simulate_prepare(u,empty,ci,PackedInt32Array([0,1,3]),true),
		simulate_prepare(u,empty,ci,PackedInt32Array([0,1]),true),
		simulate_prepare(u,PackedVector2Array([Vector2.ZERO]),ci,ix,true),
		simulate_prepare(PackedVector2Array([Vector2(NAN,0),Vector2.ONE,Vector2.ZERO]),empty,ci,ix,true),
		simulate_prepare(PackedVector2Array([Vector2(0,2),Vector2(0,3),Vector2(0,4)]),empty,ci,ix,true),
		simulate_prepare(PackedVector2Array([Vector2(65537,0),Vector2.ONE,Vector2.ZERO]),empty,ci,ix,true)]:
		if bad.ok or not bad.uv.is_empty() or not bad.uv2.is_empty() or not bad.offsets.is_empty():
			fails+=1
	# Near-origin no-op preserves exact source values.
	var unit:=PackedVector2Array([Vector2(.1,.1),Vector2(.4,.1),Vector2(.1,.4)])
	var no_change:Dictionary=simulate_prepare(unit,empty,ci,ix,true)
	if not no_change.ok or no_change.mode!="raw" or no_change.uv!=unit:
		fails+=1
	var f:=FileAccess.open("res://simulated_wrapper.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"rows":rows,"failures":fails}))
	print("Periodic UV simulated wrapper rows=",rows.size()," failures=",fails)
	quit(0 if fails==0 else 1)




