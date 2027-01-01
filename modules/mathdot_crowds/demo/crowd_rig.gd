extends RefCounted
# Original rigid-weight stylized humanoid. One mesh shared by close Skeleton3D instances
# and the VAT baker. Body transforms, not reanimated geometry, are the source of both.
const FRAMES:=48
const BONES:=16
const WALK:=0
const IDLE:=1
const TALK:=2
const SIT:=3
const CARRY:=4
var verts:=PackedVector3Array()
var norms:=PackedVector3Array()
var colors:=PackedColorArray()
var bone:=PackedInt32Array()
var inds:=PackedInt32Array()
var mesh: ArrayMesh
var static_mesh:ArrayMesh
var pos_texture:ImageTexture
var norm_texture:ImageTexture
var pos_frames:Array[PackedVector3Array]=[]
var normal_frames:Array[PackedVector3Array]=[]
func _init():
	# cylindrical eight-sided local shapes, Y-aligned, tapered and capped
	_tube(0,.15,.17,.29,Color(.41,.33,.19)) # pelvis
	_tube(1,.18,.22,.42,Color(.49,.38,.24)) # torso
	_tube(2,.105,.12,.21,Color(.74,.55,.40)) # head
	for i in [3,5]:_tube(i,.085,.095,.40,Color(.33,.38,.40))
	for i in [4,6]:_tube(i,.065,.083,.40,Color(.30,.31,.34))
	for i in [7,9]:_tube(i,.05,.067,.31,Color(.49,.38,.24))
	for i in [8,10]:_tube(i,.045,.05,.29,Color(.67,.49,.35))
	# Both feet live in bones 11/12 conceptually; use one custom dual foot by additional bone.
	_box(11,Vector3(.13,.10,.25),Vector3(0,.015,-.06),Color(.18,.14,.10))
	_box(12,Vector3(.13,.10,.25),Vector3(0,.015,-.06),Color(.18,.14,.10))
	_box(13,Vector3(.23,.19,.16),Vector3(0,0,0),Color(.36,.23,.11)) # carried basket
	_tube(14,.135,.105,.10,Color(.22,.19,.13)) # optional cap
	_box(14,Vector3(.27,.025,.28),Vector3(0,.006,0),Color(.22,.19,.13))
	_tube(15,.20,.18,.27,Color(.53,.34,.22)) # optional coat hem
	_build()
func _tri(a:int,b:int,c:int):
	inds.append_array([a,b,c])
func _tube(id:int,r0:float,r1:float,length:float,color:Color):
	var first:=verts.size()
	for j in 2:
		for k in 8:
			var angle:=TAU*k/8.0
			var r:=r0 if j==0 else r1
			verts.append(Vector3(cos(angle)*r,j*length,sin(angle)*r))
			norms.append(Vector3(cos(angle),0,sin(angle)))
			colors.append(color)
			bone.append(id)
	for k in 8:
		var a:=first+k
		var b:=first+(k+1)%8
		_tri(a,a+8,b);_tri(b,a+8,b+8)
	for j in 2:
		var c:=verts.size()
		verts.append(Vector3(0,j*length,0))
		norms.append(Vector3.UP if j else Vector3.DOWN)
		colors.append(color);bone.append(id)
		for k in 8:
			var q:=first+j*8+k
			var u:=first+j*8+(k+1)%8
			if j:_tri(c,u,q)
			else:_tri(c,q,u)
func _box(id:int,size:Vector3,center:Vector3,c:Color):
	var b:=BoxMesh.new()
	b.size=size
	var arr:=b.get_mesh_arrays()
	var offset:=verts.size()
	for i in arr[Mesh.ARRAY_VERTEX].size():
		verts.append(arr[Mesh.ARRAY_VERTEX][i]+center)
		norms.append(arr[Mesh.ARRAY_NORMAL][i]);colors.append(c);bone.append(id)
	for v in arr[Mesh.ARRAY_INDEX]:inds.append(offset+v)
func _build():
	var arr:Array=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=verts
	arr[Mesh.ARRAY_NORMAL]=norms
	arr[Mesh.ARRAY_COLOR]=colors
	arr[Mesh.ARRAY_INDEX]=inds
	var uv:=PackedVector2Array()
	for i in verts.size():uv.append(Vector2((float(i)+.5)/verts.size(),0.0))
	arr[Mesh.ARRAY_TEX_UV2]=uv
	static_mesh=ArrayMesh.new()
	var custom:=PackedFloat32Array()
	for i in verts.size():custom.append((float(i)+.5)/verts.size())
	arr[Mesh.ARRAY_CUSTOM3]=custom
	var style:=PackedFloat32Array()
	for b in bone:style.append(1.0 if b==14 else 2.0 if b==15 else 0.0)
	arr[Mesh.ARRAY_CUSTOM2]=style
	static_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},(Mesh.ARRAY_CUSTOM_R_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)|(Mesh.ARRAY_CUSTOM_R_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT))
	arr[Mesh.ARRAY_CUSTOM3]=null;arr[Mesh.ARRAY_CUSTOM2]=null
	var weights:=PackedFloat32Array()
	var ids:=PackedInt32Array()
	for b in bone:
		weights.append_array([1,0,0,0]);ids.append_array([b,0,0,0])
	arr[Mesh.ARRAY_WEIGHTS]=weights
	arr[Mesh.ARRAY_BONES]=ids
	mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
func _segment(a:Vector3,b:Vector3)->Transform3D:
	var y:Vector3=(b-a).normalized()
	if y.length_squared()<.01:y=Vector3.UP
	var x:=Vector3.RIGHT-y*y.dot(Vector3.RIGHT)
	if x.length_squared()<.01:x=Vector3.FORWARD-y*y.dot(Vector3.FORWARD)
	x=x.normalized()
	return Transform3D(Basis(x,y,x.cross(y)).orthonormalized(),a)
func _foot(phi:float,side:float,walking:float)->Vector3:
	phi=fposmod(phi,1.0)
	var z:float
	var y:=.04
	if phi<.5:z=lerpf(-.225,.225,phi*2)
	else:
		var t:float=(phi-.5)*2
		z=lerpf(.225,-.225,smoothstep(0.0,1.0,t))
		y+=.13*sin(PI*t)
	return Vector3(side*.125,lerpf(.04,y,walking),z*walking)
func poses(phi:float,action:int,walking:float,overrides:Array=[],style:float=.5)->Array[Transform3D]:
	var out:Array[Transform3D]=[]
	out.resize(BONES)
	var sit:=1.0 if action==3 else 0.0
	var hip:=Vector3(0,lerpf(.77,.48,sit)+.015*sin(TAU*phi*2)*walking,0)
	# Bounded visual pelvis support correction; retained foot targets remain unchanged.
	if overrides.size()==2:
		for side in 2:
			if not overrides[side] is Vector3:continue
			var target:Vector3=overrides[side]
			var h:=hip+Vector3(-.125 if side==0 else .125,0,0)
			var horizontal:=Vector3(target.x-h.x,0,target.z-h.z)
			var vertical:=absf(h.y-target.y)
			var max_h:=sqrt(maxf(0.,.785*.785-vertical*vertical))
			if horizontal.length()>max_h:
				hip+=horizontal.normalized()*minf(.21,horizontal.length()-max_h)
				var left_h:=maxf(0.,horizontal.length()-.21)
				var allowed_v:=sqrt(maxf(0.,.785*.785-left_h*left_h))
				hip.y-=minf(.11,maxf(0.,vertical-allowed_v))
	out[0]=Transform3D(Basis.IDENTITY,hip-Vector3.UP*.08)
	out[1]=Transform3D(Basis.IDENTITY,hip+Vector3.UP*.16)
	out[2]=Transform3D(Basis.IDENTITY,hip+Vector3.UP*.61)
	for side in 2:
		var sign_value:float=-1.0 if side==0 else 1.0
		var foot:=_foot(phi+side*.5,sign_value,walking)
		if sit>0:foot.z=-.28
		if overrides.size()==2 and overrides[side] is Vector3:foot=overrides[side]
		var h:=hip+Vector3(sign_value*.125,0,0)
		var delta:=foot-h
		var d:=minf(delta.length(),.799)
		var direction:=delta.normalized()
		foot=h+direction*d
		var pole:=Vector3.FORWARD-direction*Vector3.FORWARD.dot(direction)
		var knee:=h+direction*d*.5+pole.normalized()*sqrt(maxf(0,.4*.4-d*d*.25))
		out[3+2*side]=_segment(h,knee)
		out[4+2*side]=_segment(knee,foot)
		out[11+side]=Transform3D(Basis.IDENTITY,foot)
		var shoulder:=hip+Vector3(sign_value*.22,.48,0)
		var swing:=sin(TAU*(phi+side*.5))*.28*walking
		var elbow:=shoulder+Vector3(sign_value*.055,-.29,swing)
		var hand:=elbow+Vector3(sign_value*.01,-.28,-swing*.22)
		if action==2:
			hand=elbow+Vector3(sign_value*.07,-.15,-.18+.05*sin(TAU*phi))
		if action==4:
			elbow=shoulder+Vector3(sign_value*.02,-.28,-.12)
			hand=elbow+Vector3(-sign_value*.025,-.03,-.27)
		out[7+2*side]=_segment(shoulder,elbow)
		out[8+2*side]=_segment(elbow,hand)
	# Non-carry basket is inside torso (tiny; never grows into view while moving).
	out[13]=Transform3D(Basis.IDENTITY if action==4 else Basis.IDENTITY.scaled(Vector3.ONE*.001),hip+Vector3(0,.19,-.38) if action==4 else hip+Vector3.UP*.2)
	out[14]=Transform3D(Basis.IDENTITY if style>.45 else Basis.IDENTITY.scaled(Vector3.ONE*.001),hip+Vector3.UP*.80 if style>.45 else hip+Vector3.UP*.70)
	out[15]=Transform3D(Basis.IDENTITY if style<.33 else Basis.IDENTITY.scaled(Vector3.ONE*.001),hip-Vector3.UP*.22 if style<.33 else hip+Vector3.UP*.10)
	return out
func bake():
	# Positions and normals are stored in real RGBA32F textures; UV2 selects vertex; row is clip and sample.
	var height:=FRAMES*5
	var p:=Image.create_empty(verts.size(),height,false,Image.FORMAT_RGBAF)
	var n:=Image.create_empty(verts.size(),height,false,Image.FORMAT_RGBAF)
	pos_frames.clear();normal_frames.clear()
	for a in 5:
		for f in FRAMES:
			var act:int=[0,7,2,3,4][a]
			var tr:=poses(float(f)/FRAMES,act,1.0 if a in [0,4] else 0.0)
			tr[15]=Transform3D(Basis.IDENTITY,tr[0].origin-Vector3.UP*.14)
			var row:=a*FRAMES+f
			var pp:=PackedVector3Array();var nn:=PackedVector3Array()
			for i in verts.size():
				var v:Vector3=tr[bone[i]]*verts[i]
				var normal:Vector3=(tr[bone[i]].basis*norms[i]).normalized()
				p.set_pixel(i,row,Color(v.x,v.y,v.z,1));n.set_pixel(i,row,Color(normal.x,normal.y,normal.z,1))
				pp.append(v);nn.append(normal)
			pos_frames.append(pp);normal_frames.append(nn)
	pos_texture=ImageTexture.create_from_image(p)
	norm_texture=ImageTexture.create_from_image(n)
func setup_near(parent:Node3D)->Skeleton3D:
	var s:=Skeleton3D.new()
	for i in BONES:
		s.add_bone("Body_%d"%i)
		s.set_bone_rest(i,Transform3D.IDENTITY)
	parent.add_child(s)
	var skin:=Skin.new()
	for i in BONES:skin.add_bind(i,Transform3D.IDENTITY)
	var mi:=MeshInstance3D.new()
	mi.mesh=mesh
	mi.skin=skin
	mi.skeleton=NodePath("..")
	s.add_child(mi)
	return s
