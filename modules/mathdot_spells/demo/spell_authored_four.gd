extends Node3D
## Optional authored visuals driven only by native elapsed phase/progress.
## No gameplay simulation, native light or global renderer changes.
const SPRITE=preload("spell_soft_sprite.gdshader")
const ICE=preload("spell_ice_facets.gdshader")
var batches: Array[MultiMeshInstance3D]=[]
var crystal_nodes: Array[MeshInstance3D]=[]
var ice_material: ShaderMaterial
var kind:int
var quality:int
var seed:int
var particle_count:int
var dust_count:int

func build(k:int,q:int)->void:
	kind=k;quality=q
	particle_count=12+q*8
	dust_count=6+q*5
	make_batch(0,particle_count,true)
	make_batch(1,dust_count,true)
	make_batch(2,6 if k==3 else 2,true)
	make_batch(3,2,false)
	if kind==8:
		ice_material=ShaderMaterial.new()
		ice_material.shader=ICE
		var crystal:=CylinderMesh.new()
		crystal.bottom_radius=.4;crystal.top_radius=.025;crystal.height=1.0
		crystal.radial_segments=5;crystal.rings=1
		for i in 5+q*3:
			var m:=MeshInstance3D.new()
			m.mesh=crystal;m.material_override=ice_material
			m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(m);crystal_nodes.append(m)
	hide()

func make_batch(shape:int,count:int,billboard:bool)->void:
	var node:=MultiMeshInstance3D.new()
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D;mm.use_custom_data=true
	var mesh:PrimitiveMesh
	if billboard:
		mesh=QuadMesh.new()
	else:
		mesh=PlaneMesh.new()
	mesh.size=Vector2.ONE
	mm.mesh=mesh;mm.instance_count=count
	# Local range covers all bounded authored positions and billboard extents,
	# preventing stale MultiMesh culling when manually advancing time.
	mm.custom_aabb=AABB(Vector3(-5,-1,-5),Vector3(10,8,10))
	node.multimesh=mm
	var material:=ShaderMaterial.new()
	material.shader=SPRITE;material.set_shader_parameter("billboard",billboard)
	material.set_shader_parameter("shape",shape)
	node.material_override=material;node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node);batches.append(node)

func sample(i:int,salt:int)->float:
	return fposmod(sin(float(i*171+seed%4093*17+salt*73)*0.01745329252)*43758.5453,1.0)
func particle(batch:int,i:int,point:Vector3,size:Vector3,tint:Color,opacity:float)->void:
	var mm:=batches[batch].multimesh
	mm.set_instance_transform(i,Transform3D(Basis.from_scale(size),point))
	mm.set_instance_custom_data(i,Color(tint.r,tint.g,tint.b,clampf(opacity,0.0,1.0)))
func clear_batch(batch:int)->void:
	for i in batches[batch].multimesh.instance_count:
		particle(batch,i,Vector3.ZERO,Vector3.ONE,Color.BLACK,0.0)
func color_for()->Color:
	match kind:
		3:return Color(2.0,.37,.025)
		8:return Color(.12,.85,1.75)
		10:return Color(1.9,1.3,.42)
		_:return Color(.32,1.25,1.7)
func radial(angle:float,radius:float,height:float)->Vector3:
	return Vector3(cos(angle)*radius,height,sin(angle)*radius)
func update_visual(p:int,u:float,elapsed:float,alpha:float,new_seed:int)->void:
	seed=new_seed
	# Separate phase silhouettes, smooth stage endpoints. Native alpha owns fade.
	var q:=float(p)+smoothstep(0.0,1.0,u)
	var expansion:=clampf((q-1.0)*.55,0.0,1.0)
	var burst:=clampf(q-1.65,0.0,1.0)
	var fade:=1.0-clampf(q-3.0,0.0,1.0)
	var tint:=color_for()
	for j in batches.size():clear_batch(j)
	match kind:
		3:
			# Warm gathered sphere, then release into upward curling flame,
			# then expanding embers and rising smoke. No wire orbit or flat globe.
			var core:=Vector3.UP*(.72+.20*expansion)
			particle(2,0,core,Vector3(.65+.72*expansion,1.0+1.0*expansion,1),tint,alpha*(1.0-.70*burst)*fade)
			particle(0,0,core,Vector3.ONE*(.65+.55*expansion),Color(2.0,.69,.08),alpha*(1.0-.8*burst))
			for i in range(1,particle_count):
				var a:=TAU*sample(i,0)+elapsed*(2.0+sample(i,1)*2.0)
				var r:float=lerpf(.42,.21,minf(q,1.0))+burst*(.45+sample(i,3)*1.2)
				var h:float=.82+(sample(i,4)-.5)*(.65+burst*1.8)
				var size:float=.11+.11*sample(i,6)
				particle(0,i,radial(a,r,h),Vector3(size,size*1.45,size),tint,alpha*(.75+.25*sample(i,8))*fade)
			for i in dust_count:
				var a:=TAU*sample(i,9)+elapsed*.8
				var h:=.75+sample(i,10)*(.5+burst*1.65)
				var r:=.16+sample(i,11)*(.20+burst*.85)
				var size:=.45+.65*sample(i,12)+burst*.35
				particle(1,i,radial(a,r,h),Vector3(size,size*1.2,size),Color(.15,.085,.065),alpha*(.12+.28*burst)*fade)
			particle(3,0,Vector3.UP*.035,Vector3.ONE*(.8+burst*2.6),tint,alpha*.45*burst)
		8:
			# Non-emissive facet surfaces reveal shape; icy radial spray, not
			# uniform clipped-white cones. Gather reads as condensed ground frost.
			var growth:=smoothstep(.12,1.95,q)
			for i in crystal_nodes.size():
				var a:=TAU*i/crystal_nodes.size()+.2*sample(i,0)
				var height:float=(.44+1.0*sample(i,2))*growth*lerpf(1.0,.65,burst)
				var width:float=(.24+.18*sample(i,3))*maxf(.025,growth)
				var r:float=(.16+.74*sample(i,4))*growth+burst*.2
				var m:=crystal_nodes[i]
				m.position=radial(a,r,height*.48);m.rotation=Vector3(sin(a)*.28, a, -cos(a)*.28)
				m.scale=Vector3(maxf(.01,width),maxf(.01,height),maxf(.01,width))
			ice_material.set_shader_parameter("radiance",.25+.38*alpha)
			ice_material.set_shader_parameter("fade_amount",minf(1.0,fade*1.25))
			particle(3,0,Vector3.UP*.032,Vector3.ONE*(1.2+expansion*1.9),tint,alpha*.68)
			for i in particle_count:
				var a:=TAU*sample(i,5)
				var h:float=.12+growth*sample(i,6)+burst*.55*sample(i,7)
				var r:float=.17+sample(i,9)*(.65+burst*1.35)
				var size:=.11+.09*sample(i,8)
				particle(0,i,radial(a,r,h),Vector3(size,size*1.6,size),tint,alpha*(.6+burst*.4)*fade)
			for i in dust_count:
				var a:=TAU*sample(i,11)
				var r:=sample(i,12)*(.65+burst*1.3)
				var size:=.45+sample(i,13)*.48
				particle(1,i,radial(a,r,.12+burst*.2*sample(i,14)),Vector3(size,size*.65,size),Color(.2,.64,.85),alpha*.28*fade)
		10:
			# Vertical warm/white shafts with translucent penumbra, ascending
			# motes and a broad halo. It does not reuse ice geometry.
			var rise:=smoothstep(.2,1.7,q)
			particle(2,0,Vector3.UP*(.48+rise*.85),Vector3(.42+rise*.60,1.2+rise*2.25,1.0),Color(2.2,1.55,.65),alpha*(.7+.3*rise)*fade)
			particle(0,0,Vector3.UP*(.6+rise*.70),Vector3(.30+rise*.28,1.25+rise*1.8,1.0),Color(2.7,2.3,1.4),alpha*fade)
			particle(3,0,Vector3.UP*.036,Vector3.ONE*(1.1+rise*1.7),tint,alpha*.85*fade)
			particle(3,1,Vector3.UP*.045,Vector3.ONE*(.7+rise*.65),Color(1.9,1.7,1.0),alpha*.40*fade)
			for i in range(1,particle_count):
				var a:=TAU*sample(i,1)+elapsed*.9
				var r:float=.17+sample(i,3)*(.48+burst*.56)
				var h:float=.16+sample(i,2)*(.7+rise*2.4)+.20*elapsed
				var sz:=.095+.1*sample(i,5)
				particle(0,i,radial(a,r,h),Vector3(sz,sz*2.6,sz),tint,alpha*.8*fade)
			for i in dust_count:
				var a:=TAU*sample(i,7)
				var size:=.75+.25*sample(i,8)
				particle(1,i,radial(a,.35*sample(i,9),.3+rise*2.5*sample(i,10)),Vector3(size,size*2,size),Color(.8,.54,.22),alpha*.17*fade)
		_:
			# Single moving pressure front with trailing dust/sparks.
			var front:=.42+1.95*expansion
			particle(3,0,Vector3.UP*.036,Vector3.ONE*(front*2.2),tint,alpha*.92*fade)
			particle(3,1,Vector3.UP*.05,Vector3.ONE*(front*1.75),Color(.12,.65,1.2),alpha*.30*fade)
			for i in particle_count:
				var a:=TAU*sample(i,0)
				var r:float=front*(.74+.19*sample(i,1))
				var h:float=.12+burst*sample(i,2)*.42
				var sz:=.11+.10*sample(i,3)
				particle(0,i,radial(a,r,h),Vector3(sz,sz*1.4,sz),tint,alpha*.8*fade)
			for i in dust_count:
				var a:=TAU*sample(i,4)
				var r:float=front*(.60+.24*sample(i,5))
				var size:=.50+.38*sample(i,6)
				particle(1,i,radial(a,r,.17+expansion*.19*sample(i,7)),Vector3(size,size*.62,size),Color(.43,.34,.23),alpha*(.18+.25*burst)*fade)
