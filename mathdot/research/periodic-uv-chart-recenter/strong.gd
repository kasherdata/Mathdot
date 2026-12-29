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
	var ex: Array[Vector2] = []
	for i in range(source.size()):
		@warning_ignore("integer_division")
		var s: Vector2 = shifts[i/6] if not shifts.is_empty() else Vector2.ZERO
		var x: float = float(decoded[i].x)+float(s.x)-float(source[i].x)
		var y: float = float(decoded[i].y)+float(s.y)-float(source[i].y)
		var sq:=x*x+y*y
		se+=sq
		peak=maxf(peak,sqrt(sq))
		ex.append(Vector2(x,y))
	for i in range(0,source.size(),3):
		for j in [1,2]:
			var e:= (ex[i+j]-ex[i]).length_squared()
			gradient+=e
			gradpeak=maxf(gradpeak,sqrt(e))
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
			var base:=encode_decode(uv,uv2)
			var prepared:=shift_chart(uv,charts,uv2)
			var cand:=encode_decode(prepared.uv,uv2)
			var floor_p:=floor_chart(uv,charts)
			var floor_native:=encode_decode(floor_p.uv,uv2)
			if base.is_empty() or cand.is_empty() or base.uv.size()!=uv.size() or cand.uv.size()!=uv.size():
				fails+=1
				continue
			var zero: Array[Vector2] = []
			var fm:=metrics(uv,floor_native.uv,floor_p.shifts)
			var fm2:=metrics(uv2,floor_native.uv2,zero)
			var ft:=texture_metrics(uv,floor_native.uv)
			var b:=metrics(uv,base.uv,zero)
			var c:=metrics(uv,cand.uv,prepared.shifts)
			var b2:=metrics(uv2,base.uv2,zero)
			var c2:=metrics(uv2,cand.uv2,zero)
			# Strong strict comparison includes UV1 point/edge metrics and UV2 unchanged-or-better.
			var changed: bool = prepared.uv!=uv
			var choose: bool = changed and no_worse(c,b) and no_worse(c2,b2) and c[0]<b[0]-1e-14
			var tb:=texture_metrics(uv,base.uv)
			var tc:=texture_metrics(uv,cand.uv)
			var tex_choose:=choose and no_worse(tc,tb)
			var translation_error:=0.0
			for i in range(uv.size()):
				@warning_ignore("integer_division")
				var shift: Vector2 = prepared.shifts[i/6]
				var x: float = float(prepared.uv[i].x)+float(shift.x)-float(uv[i].x)
				var y: float = float(prepared.uv[i].y)+float(shift.y)-float(uv[i].y)
				translation_error=maxf(translation_error,sqrt(x*x+y*y))
			if translation_error!=0.0:
				choose=false
				tex_choose=false
			rows.append({"family":family,"trial":trial,"base":b,"candidate":c,"floor":fm,"floor_uv2":fm2,"floor_texture":ft,"uv2_base":b2,"uv2_candidate":c2,"accepted":choose,"accepted_texture":tex_choose,"texture_base":tb,"texture_candidate":tc,"unit":prepared.unit,"translation_error":translation_error,"changed":changed})
	var f:=FileAccess.open("res://strong.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"rows":rows,"failures":fails}))
	print("Periodic UV strong baseline rows=",rows.size()," failures=",fails)
	quit(0 if fails==0 else 1)



