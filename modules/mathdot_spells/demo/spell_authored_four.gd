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
	make_batch(5 if k==8 else 0,particle_count,true)
	make_batch(6 if k==0 else 1,dust_count,true)
	make_batch(4 if k==3 else (7 if k==10 else 2),6 if k==3 else 2,true)
	make_batch(3,2,false)
	if kind==8:
		ice_material=ShaderMaterial.new()
		ice_material.shader=ICE
		for i in 5+q*3:
			var m:=MeshInstance3D.new()
			m.mesh=crystal_mesh(i%3);m.material_override=ice_material
			m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(m);crystal_nodes.append(m)
	hide()

## Three closed, flat-faceted prism shapes. Ring vertices share spatial
## positions but separate normals per face; tips and bevels vary by variant.
func crystal_mesh(variant:int)->ArrayMesh:
	var n:=5+variant%2
	var rings: Array[PackedVector3Array]=[]
	var shoulder_y:float=.13+.12*variant
	for j in 3:
		var ring:=PackedVector3Array()
		var radius:float=[.34,.51,.30][j]
		var y:float=[-.5,shoulder_y,.37][j]
		for i in n:
			var angle:=TAU*i/n
			var scale:float=1.0+.16*sin(i*2.43+variant)
			ring.append(Vector3(cos(angle)*radius*scale,y,sin(angle)*radius*scale))
		rings.append(ring)
	var surface:=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	for j in 2:
		for i in n:
			var next:=(i+1)%n
			crystal_face(surface,rings[j][i],rings[j+1][i],rings[j+1][next])
			crystal_face(surface,rings[j][i],rings[j+1][next],rings[j][next])
	var tip:=Vector3(.09*sin(variant*2.0),.5,.08*cos(variant*2.0))
	var base:=Vector3(0,-.5,0)
	for i in n:
		var next:=(i+1)%n
		crystal_face(surface,rings[2][i],tip,rings[2][next])
		crystal_face(surface,rings[0][next],base,rings[0][i])
	surface.generate_normals()
	return surface.commit()
func crystal_face(surface:SurfaceTool,a:Vector3,b:Vector3,c:Vector3)->void:
	# Godot uses clockwise front faces; opposite winding to mathematical
	# right-hand outward cross product. Force expected outward orientation
	# using positive local radial or end-cap direction, independent of ring.
	var center:=(a+b+c)/3.0
	var outward:=Vector3(center.x,0,center.z)
	if absf(center.y+.5)<.0001: outward=Vector3.DOWN
	elif center.y>.39: outward=Vector3.UP
	if (b-a).cross(c-a).dot(outward)>0:
		var temp:=b;b=c;c=temp
	for v in [a,b,c]:
		surface.set_uv(Vector2(.5+v.x,v.y+.5));surface.add_vertex(v)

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
	for j in batches.size():
		clear_batch(j)
		(batches[j].material_override as ShaderMaterial).set_shader_parameter("elapsed",elapsed)
	match kind:
		3:
			# Compact luminous sphere grows during gathering/release. Only on hit
			# does it collapse into an outward spark burst and darker rising smoke.
			var gathered:=smoothstep(.0,1.8,q)
			var explosion:=smoothstep(1.85,2.65,q)
			var tail:=clampf((q-2.65)/1.35,0.0,1.0)
			var core:=Vector3.UP*(.79+.08*gathered)
			var core_size:=.50+.55*gathered
			var core_alpha:=alpha*(1.0-.92*explosion)*fade
			particle(2,0,core,Vector3.ONE*core_size,tint,core_alpha)
			particle(2,1,core+Vector3.UP*.03,Vector3.ONE*(core_size*.77),Color(2.8,.82,.14),core_alpha*.72)
			for i in particle_count:
				var a:=TAU*sample(i,0)+elapsed*(1.8+sample(i,1)*2.0)
				var r:float=core_size*(.34+.18*sample(i,2))+explosion*(.30+sample(i,3)*1.10)+tail*.32
				var h:float=.83+(sample(i,4)-.5)*core_size*.75+explosion*(.18+sample(i,5)*.95)-tail*.42
				var size:float=.055+.10*sample(i,6)
				particle(0,i,radial(a,r,maxf(.11,h)),Vector3(size,size*(1.15+.9*explosion),size),tint,alpha*(.37+.52*explosion)*fade)
			for i in dust_count:
				var a:=TAU*sample(i,9)+elapsed*.7
				var h:=.90+sample(i,10)*(.18+explosion*1.18+tail*.7)
				var r:=.18+sample(i,11)*(.10+explosion*.64+tail*.22)
				var size:=.36+.35*sample(i,12)+explosion*.35+tail*.42
				particle(1,i,radial(a,r,h),Vector3(size,size*1.17,size),Color(.16,.09,.05),alpha*(.07+.31*explosion)*fade)
			# No shared glowing ritual ring: low short-lived contact embers only.
			particle(3,0,Vector3.UP*.032,Vector3.ONE*(.64+explosion*1.75),tint,alpha*.13*explosion*(1.0-tail))
		8:
			# Non-emissive facet surfaces reveal shape; icy radial spray, not
			# uniform clipped-white cones. Gather reads as condensed ground frost.
			var growth:=smoothstep(.12,1.95,q)
			for i in crystal_nodes.size():
				var a:=TAU*i/crystal_nodes.size()+.2*sample(i,0)
				var height:float=(.48+.90*sample(i,2))*growth*lerpf(1.0,.70,burst)
				var width:float=(.25+.34*sample(i,3))*maxf(.025,growth)
				var r:float=(.16+.74*sample(i,4))*growth+burst*.2
				var m:=crystal_nodes[i]
				m.position=radial(a,r,height*.48);m.rotation=Vector3(sin(a)*(.08+.44*sample(i,1)), a+sample(i,5), -cos(a)*(.08+.44*sample(i,1)))
				m.scale=Vector3(maxf(.01,width),maxf(.01,height),maxf(.01,width))
			ice_material.set_shader_parameter("radiance",.25+.38*alpha)
			ice_material.set_shader_parameter("fade_amount",minf(1.0,fade*1.25)*smoothstep(.0,.08,alpha))
			particle(3,0,Vector3.UP*.032,Vector3.ONE*(1.2+expansion*1.9),tint,alpha*.68)
			for i in particle_count:
				var a:=TAU*sample(i,5)
				var h:float=.12+growth*sample(i,6)+burst*.65*sample(i,7)-maxf(q-3.0,0.0)*.45
				var r:float=.17+sample(i,9)*(.65+burst*1.35)
				var size:=.11+.09*sample(i,8)
				particle(0,i,radial(a,r,maxf(.08,h)),Vector3(size,size*(1.4+.6*sample(i,15)),size),tint,alpha*(.55+burst*.4)*fade)
			for i in dust_count:
				var a:=TAU*sample(i,11)
				var r:=sample(i,12)*(.65+burst*1.3)
				var size:=.45+sample(i,13)*.48
				particle(1,i,radial(a,r,.12+burst*.2*sample(i,14)),Vector3(size,size*.65,size),Color(.2,.64,.85),alpha*.28*fade)
		10:
			# Distinct gather, release shaft, hit flash and uplift. Upper limit
			# keeps strongest shaft close to avatar scale instead of top clipping.
			var rise:=smoothstep(.2,1.78,q)
			var hit_flash:=smoothstep(1.84,2.18,q)*(1.0-smoothstep(2.18,2.68,q))
			var dissolve:=smoothstep(2.25,3.72,q)
			var live:=1.0-.82*dissolve
			var shaft_h:=.68+rise*1.30
			var shaft_w:=.32+rise*.27+.32*hit_flash
			particle(2,0,Vector3.UP*(shaft_h*.51),Vector3(shaft_w,shaft_h,1.0),Color(2.2,1.55,.65),alpha*live*fade)
			particle(2,1,Vector3.UP*(shaft_h*.43),Vector3(.21+hit_flash*.68,shaft_h*.75,1.0),Color(2.7,2.3,1.4),alpha*(.18+.68*hit_flash)*fade)
			particle(0,0,Vector3.UP*(.22+.23*rise),Vector3.ONE*(.20+.68*hit_flash),Color(2.7,2.3,1.4),alpha*(.3+.7*hit_flash)*fade)
			particle(3,0,Vector3.UP*.036,Vector3.ONE*(1.0+rise*1.05+.52*hit_flash+.42*dissolve),tint,alpha*(.60+.27*hit_flash)*fade)
			particle(3,1,Vector3.UP*.045,Vector3.ONE*(.52+rise*.65+.42*hit_flash),Color(1.9,1.7,1.0),alpha*.28*fade)
			for i in range(1,particle_count):
				var a:=TAU*sample(i,1)+elapsed*.82
				var r:float=.17+sample(i,3)*(.30+hit_flash*.48+dissolve*.65)
				var h:float=.13+sample(i,2)*(.53+rise*1.25)+.45*dissolve
				var sz:=.060+.08*sample(i,5)
				particle(0,i,radial(a,r,h),Vector3(sz,sz*(1.6+.6*hit_flash),sz),tint,alpha*(.53+.34*hit_flash)*fade)
			for i in dust_count:
				var a:=TAU*sample(i,7)
				var size:=.35+.30*sample(i,8)
				particle(1,i,radial(a,.32*sample(i,9)+dissolve*.38,.15+rise*1.40*sample(i,10)),Vector3(size,size*1.5,size),Color(.8,.54,.22),alpha*.13*fade)
		_:
			# Raise pressure ridge and turbulently rolling dust above ground.
			# q drives through fade instead of saturating in hit; elapsed shifts
			# bounded local eddies even on a constant physical simulation step.
			var travel:=clampf((q-.60)/3.40,0.0,1.0)
			var front:=.34+2.10*travel
			var power:=smoothstep(.45,1.9,q)
			var loosen:=smoothstep(2.3,3.9,q)
			var ring_alpha:=alpha*(.38+.23*power)*(1.0-.70*loosen)*fade
			particle(3,0,Vector3.UP*.035,Vector3.ONE*(front*2.08),tint,ring_alpha)
			particle(3,1,Vector3.UP*.05,Vector3.ONE*(front*1.64),Color(.12,.65,1.2),ring_alpha*.17)
			for i in particle_count:
				var a:=TAU*sample(i,0)+(.15+.20*sample(i,4))*sin(elapsed*4.0+i)
				var r:float=front*(.76+.13*sample(i,1))-.15*loosen
				var h:float=.13+power*(.12+.45*sample(i,2))+.06*sin(elapsed*8.0+i*1.7)
				var sz:=.08+.11*sample(i,3)
				particle(0,i,radial(a,r,maxf(.07,h)),Vector3(sz,sz*(1.15+.5*power),sz),tint,alpha*(.45+.32*power)*fade)
			for i in dust_count:
				var a:=TAU*i/dust_count+.14*sample(i,4)+elapsed*.17
				var r:float=front*(.74+.19*sample(i,5))+.11*sin(elapsed*5.4+i)
				var size:=.46+.42*sample(i,6)+loosen*.22
				var h:=.11+power*(.22+.52*sample(i,7))+.09*sin(elapsed*7.0+i*2.2)
				particle(1,i,radial(a,r,maxf(.10,h)),Vector3(size,size*(.76+.37*power),size),Color(.49,.39,.29),alpha*(.20+.42*power)*(1.0-.48*loosen)*fade)
