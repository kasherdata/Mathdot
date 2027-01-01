extends RefCounted
const Graph=preload("res://surface_graph.gd")
var triangles:Array=[]
const WIDTH=2.4
const STEPS=7
const TOP_Z=-2.2
const TREAD=.38
const RISE=.23
const NX=12
func _height(y:float,x:float)->float:
	# A shallow stone joint in the central lane concentrates runoff.
	return y-.008*maxf(0.,1.-absf(x)/.19)
func _quad(a:Vector3,b:Vector3,c:Vector3,d:Vector3,n:Vector3,tag:int=0):
	triangles.append([a,b,c,n,tag]);triangles.append([a,c,d,n,tag])
func make_geometry()->ArrayMesh:
	triangles.clear()
	for j in STEPS:
		var y:float=(STEPS-j)*RISE
		var z:float=TOP_Z+j*TREAD
		for i in NX:
			var xl:float=-WIDTH/2+WIDTH*i/NX;var xr:float=-WIDTH/2+WIDTH*(i+1)/NX
			var tag:int=1 if i in [NX/2-1,NX/2] else 0
			for q in 2:
				var z0:float=z+TREAD*q/2;var z1:float=z+TREAD*(q+1)/2
				_quad(Vector3(xl,_height(y,xl),z0),Vector3(xr,_height(y,xr),z0),Vector3(xr,_height(y,xr),z1),Vector3(xl,_height(y,xl),z1),Vector3.UP,tag)
			var yy:=y-RISE
			# Some risers intentionally open into an airborne lip; automatic downward landing graph connects them.
			if j%3!=1:
				_quad(Vector3(xl,_height(y,xl),z+TREAD),Vector3(xr,_height(y,xr),z+TREAD),Vector3(xr,_height(yy,xr),z+TREAD),Vector3(xl,_height(yy,xl),z+TREAD),Vector3.BACK,tag)
	# Depressed floor catchment with gently raised outer rim; continuous triangles at stair base.
	var zbase:=TOP_Z+STEPS*TREAD
	for iz in 16:
		var z0:=zbase+iz*.20;var z1:=z0+.20
		for i in NX:
			var xl:float=-WIDTH/2+WIDTH*i/NX;var xr:float=-WIDTH/2+WIDTH*(i+1)/NX
			var ya:=_height(0.,xl)+(.05 if i==0 else 0.)+(.05 if iz==15 else 0.)
			var yb:=_height(0.,xr)+(.05 if i==NX-1 else 0.)+(.05 if iz==15 else 0.)
			var yc:=_height(0.,xr)+(.05 if i==NX-1 else 0.)+(.05 if iz==15 else 0.)
			var yd:=_height(0.,xl)+(.05 if i==0 else 0.)+(.05 if iz==15 else 0.)
			# Keep edges shared: define height by actual global vertex coordinates, not quad id.
			ya=_floor_y(xl,z0,zbase);yb=_floor_y(xr,z0,zbase);yc=_floor_y(xr,z1,zbase);yd=_floor_y(xl,z1,zbase)
			var tag:int=1 if i in [NX/2-1,NX/2] else 0
			_quad(Vector3(xl,ya,z0),Vector3(xr,yb,z0),Vector3(xr,yc,z1),Vector3(xl,yd,z1),Vector3.UP,tag)
	# Vertical hanging stone panel above basin; its lower lip has a real air gap.
	for row in 9:
		for i in 4:
			var x0:=.35+i*.20;var x1:=x0+.20;var y0:=.55+row*.18;var y1:=y0+.18
			_quad(Vector3(x0,y0,zbase+1.55),Vector3(x1,y0,zbase+1.55),Vector3(x1,y1,zbase+1.55),Vector3(x0,y1,zbase+1.55),Vector3.FORWARD,1 if i==1 else 0)
	var out:=ArrayMesh.new()
	for tag in 2:
		var p:=PackedVector3Array();var norm:=PackedVector3Array();var uv:=PackedVector2Array()
		for t in triangles:
			if t[4]!=tag:continue
			for j in 3:p.append(t[j]);norm.append(t[3]);uv.append(Vector2(t[j].x,t[j].z))
		var a:Array=[];a.resize(Mesh.ARRAY_MAX);a[Mesh.ARRAY_VERTEX]=p;a[Mesh.ARRAY_NORMAL]=norm;a[Mesh.ARRAY_TEX_UV]=uv
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		var mat:=StandardMaterial3D.new();mat.cull_mode=BaseMaterial3D.CULL_DISABLED;mat.albedo_color=Color(.46,.43,.37) if tag==0 else Color(.38,.35,.30);mat.roughness=.89
		mat.set_meta("liquid_joint",tag==1);out.surface_set_material(tag,mat)
	return out
func _floor_y(x:float,z:float,zbase:float)->float:
	var rim:float=maxf(0.,(absf(x)-1.0)/.2)*.055+maxf(0.,(z-zbase-2.95)/.25)*.055
	# Base seam exact at stair edge, rim gradually grows away from it.
	return _height(0.,x)+rim*clampf((z-zbase)/.25,0,1)
