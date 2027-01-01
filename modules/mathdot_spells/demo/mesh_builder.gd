extends RefCounted
var vertices=PackedVector3Array()
var normals=PackedVector3Array()
var colors=PackedColorArray()
var pivots=PackedFloat32Array()
var ids=PackedInt32Array()
func append(primitive:PrimitiveMesh,t:Transform3D=Transform3D.IDENTITY,c:Color=Color.WHITE,pivot:Vector3=Vector3.ZERO):
	var a=primitive.get_mesh_arrays()
	var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
	var n:PackedVector3Array=a[Mesh.ARRAY_NORMAL]
	var index:PackedInt32Array=a[Mesh.ARRAY_INDEX]
	var base:=vertices.size()
	var normal_matrix:=t.basis.inverse().transposed()
	for i in v.size():
		vertices.append(t*v[i]);normals.append((normal_matrix*n[i]).normalized());colors.append(c)
		pivots.append_array([pivot.x,pivot.y,pivot.z,1.0])
	for i in index:ids.append(base+i)
func mesh()->ArrayMesh:
	var out:=ArrayMesh.new()
	var a:=[];a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=vertices;a[Mesh.ARRAY_NORMAL]=normals;a[Mesh.ARRAY_COLOR]=colors;a[Mesh.ARRAY_INDEX]=ids;a[Mesh.ARRAY_CUSTOM0]=pivots
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return out
func sphere()->SphereMesh:
	var m:=SphereMesh.new();m.radius=.5;m.height=1;m.radial_segments=12;m.rings=6;return m
func ring()->TorusMesh:
	var m:=TorusMesh.new();m.inner_radius=.44;m.outer_radius=.5;m.rings=24;m.ring_segments=6;return m
func cone()->CylinderMesh:
	var m:=CylinderMesh.new();m.top_radius=0.0;m.bottom_radius=.5;m.height=1;m.radial_segments=6;return m
func crystal()->CylinderMesh:
	var m:=CylinderMesh.new();m.top_radius=.25;m.bottom_radius=.5;m.height=1;m.radial_segments=6;return m
func box()->BoxMesh:return BoxMesh.new()
func place(x:Vector3,scale_vec:Vector3,b:Basis=Basis.IDENTITY)->Transform3D:
	return Transform3D(b*Basis.from_scale(scale_vec),x)
func make(kind:int,quality:int)->ArrayMesh:
	var count:=4+quality*4
	match kind:
		0:
			for i in 2+quality:
				append(ring(),place(Vector3.UP*.07,Vector3(1.0+.4*i,.22,1.0+.4*i)),Color(1,1,1,.75))
		1:
			append(sphere(),place(Vector3.UP*.65,Vector3(1.3,1.3,1.3)),Color(.55,.8,1,.18))
			for i in 3:append(ring(),place(Vector3.UP*.65,Vector3(1.35,.3,1.35),Basis(Vector3.RIGHT,i*PI/3)),Color.WHITE)
		2:
			append(cone(),place(Vector3(0,.55,-1.2),Vector3(.28,2.4,.28),Basis(Vector3.RIGHT,-PI/2)),Color.WHITE)
			append(sphere(),place(Vector3(0,.55,-2.4),Vector3.ONE*.48),Color(.7,.6,1))
		3:
			append(sphere(),place(Vector3.UP*.7,Vector3.ONE*.78),Color.WHITE)
			for i in 2+quality:append(ring(),place(Vector3.UP*.7,Vector3(1.1,.3,1.1),Basis(Vector3.RIGHT,i*PI/3)),Color(.5,.7,1))
		4:
			append(ring(),place(Vector3.UP*.04,Vector3(2.0,.2,2.0)),Color.WHITE)
			append(ring(),place(Vector3.UP*.05,Vector3(1.2,.2,1.2)),Color.WHITE)
			for i in 8+quality*4:
				var angle:=TAU*i/(8+quality*4)
				var p:=Vector3(cos(angle),.055,sin(angle))*.8
				append(box(),place(p,Vector3(.06,.025,.25),Basis(Vector3.UP,-angle)),Color(1,.8,.45))
		5:
			append(ring(),place(Vector3.UP*.85,Vector3(1.7,.45,1.7),Basis(Vector3.RIGHT,PI/2)),Color(.8,.4,1))
			append(ring(),place(Vector3.UP*.85,Vector3(1.35,.32,1.35),Basis(Vector3.RIGHT,PI/2)),Color(.35,.1,.65))
			append(sphere(),place(Vector3.UP*.85,Vector3(1.1,1.2,.15)),Color(.11,.04,.23,.70))
		6,7,11:
			for i in count:
				var angle:=TAU*i/count
				var p:=Vector3(cos(angle)*.65,.35+.07*i,sin(angle)*.65)
				var stretch:=Vector3(.14,.3,.14) if kind==6 else Vector3.ONE*(.12 if kind==7 else .20)
				append(sphere(),place(p,stretch),Color.WHITE,p)
			if kind==11:append(ring(),place(Vector3.UP*.06,Vector3(1.4,.2,1.4)),Color(.6,1,.3))
		8,9:
			for i in count:
				var angle:=TAU*i/count
				var offset:=Vector3(cos(angle)*.7,0,sin(angle)*.7)
				var height:=.6+.25*sin(i*1.8)
				var base:=offset+Vector3.UP*height*.5
				append(crystal() if kind==8 else cone(),place(base,Vector3(.22,height,.22)),Color(.7,.95,1) if kind==8 else Color(.55,.42,.23),offset)
				if kind==8:append(cone(),place(offset+Vector3.UP*(height+.12),Vector3(.11,.24,.11)),Color.WHITE,offset)
		10:
			append(cone(),place(Vector3.UP*.75,Vector3(.42,1.5,.42)),Color.WHITE)
			append(ring(),place(Vector3.UP*.05,Vector3(1.6,.24,1.6)),Color(1,.95,.75))
			for i in count:
				var angle:=TAU*i/count;var p:=Vector3(cos(angle)*.6,.7,sin(angle)*.6)
				append(sphere(),place(p,Vector3(.07,.5,.07)),Color.WHITE,p)
	return mesh()

