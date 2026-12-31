extends SceneTree
var state:int=0x786bcab3
func randf0()->float:
	state=(state^(state<<13))&0xffffffff
	state=(state^(state>>17))&0xffffffff
	state=(state^(state<<5))&0xffffffff
	return float(state)/4294967296.0
func random_vec()->Vector3:
	var z:float=2.0*randf0()-1.0
	var phi:float=TAU*randf0()
	var r:float=sqrt(1.0-z*z)
	return Vector3(r*cos(phi),r*sin(phi),z)
func choices(v:Vector3, sign0:float, tangent:bool)->Array[Vector3]:
	var o:Vector2=v.octahedron_encode()
	if tangent:
		o.y=maxf(o.y,1.0/32767.0)*0.5+0.5
		if sign0<0.0:o.y=1.0-o.y
	var x0:int=int(o.x*65535.0)
	var y0:int=int(o.y*65535.0)
	var out:Array[Vector3]=[v]
	for i in range(2):
		for j in range(2):
			var x:int=mini(x0+i,65535)
			var y:int=mini(y0+j,65535)
			if tangent and ((y>=32768)!=(sign0>0.0)):continue
			if tangent and x==0 and y==65535:continue
			# Interior preimage to survive next native floor; endpoint remains endpoint.
			var q:=Vector2(minf(float(x)+0.3,65535.0)/65535.0,minf(float(y)+0.3,65535.0)/65535.0)
			if tangent:q.y=absf(2.0*q.y-1.0)
			out.append(Vector3.octahedron_decode(q))
	return out
func xyz(v:Vector3)->Array:
	return [v.x,v.y,v.z]
func _initialize()->void:
	var frames:Array=[]
	var pn:=PackedVector3Array()
	var pt:=PackedFloat32Array()
	var verts:=PackedVector3Array()
	var axis:Array[Vector3]=[Vector3.RIGHT,Vector3.UP,Vector3.BACK,Vector3.LEFT,Vector3.DOWN,Vector3.FORWARD]
	for i in range(4096):
		var n:Vector3=random_vec()
		if i<600:n=(axis[i%6]+0.0001*random_vec()).normalized()
		if i>=600 and i<1200:n=Vector3(cos(float(i)),sin(float(i)),(randf0()-0.5)*0.0001).normalized()
		var b:=random_vec()
		var t:Vector3=(b-n*n.dot(b)).normalized()
		if i%97==0:t=n.cross(Vector3.RIGHT if absf(n.x)<0.9 else Vector3.UP).normalized()
		var s:float=1.0 if i%2==0 else -1.0
		var nn:Array[Vector3]=choices(n,s,false)
		var tt:Array[Vector3]=choices(t,s,true)
		frames.append({"n":xyz(n),"t":xyz(t),"s":s,"nn":nn.size(),"tt":tt.size(),"start":pn.size(),"group":0 if i<600 else (1 if i<1200 else 2)})
		for nv in nn:
			for tv in tt:
				pn.append(nv)
				pt.append_array(PackedFloat32Array([tv.x,tv.y,tv.z,s]))
				verts.append(Vector3(float(pn.size()%256),float(pn.size()/256),0.0))
	var a:Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=verts
	a[Mesh.ARRAY_NORMAL]=pn
	a[Mesh.ARRAY_TANGENT]=pt
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS,a)
	var arr:Array=mesh.surface_get_arrays(0)
	var out:Array=[]
	for i in range(pn.size()):
		var n:Vector3=arr[Mesh.ARRAY_NORMAL][i]
		var t:=Vector3(arr[Mesh.ARRAY_TANGENT][4*i],arr[Mesh.ARRAY_TANGENT][4*i+1],arr[Mesh.ARRAY_TANGENT][4*i+2])
		out.append([xyz(n),xyz(t),arr[Mesh.ARRAY_TANGENT][4*i+3]])
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"frames":frames,"samples":out,"format":mesh.surface_get_format(0)}))
	print("frames=",frames.size()," samples=",pn.size()," format=",mesh.surface_get_format(0))
	quit()
