@tool
extends RefCounted
const Terrain=preload("res://addons/mathdot_natural_ground/terrain_baker.gd")
## Procedural scenery only: artistic stones, decorative ruin pieces, not structural analysis.
static func contact_rects()->Array[Rect2]:
	return [Rect2(Vector2(-3.1,-.4),Vector2(6.2,.8)),Rect2(Vector2(-6.6,-2.7),Vector2(2.6,5.4))]
static func set_material(mesh:ArrayMesh)->ArrayMesh:
	var mat:=StandardMaterial3D.new();mat.vertex_color_use_as_albedo=true;mat.roughness=.96
	mesh.surface_set_material(0,mat)
	return mesh
static func tri(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,color:Color)->void:
	st.set_smooth_group(-1)
	for p in [a,b,c]:
		st.set_color(color);st.add_vertex(p)
static func rng_moss(seed_value:int)->float:
	return .5+.5*sin(float(seed_value)*.137)

static func rock(seed_value:int,dimensions:Vector3,position:Vector3,layered:bool,blend:bool)->ArrayMesh:
	var rand:=RandomNumberGenerator.new();rand.seed=seed_value
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring:Array[PackedVector3Array]=[]
	var base_color:=Color(.38,.35,.31)
	var phase:=rand.randf_range(0,TAU)
	var layer_count:=5 if layered else 3
	var sides:=9
	var angles:=PackedFloat32Array();var radii:=PackedFloat32Array()
	for k in sides:
		angles.append(TAU*float(k)/sides+phase+rand.randf_range(-.13,.13))
		radii.append(rand.randf_range(.78,1.03))
	for row in layer_count:
		var t:=float(row)/(layer_count-1)
		var taper:=lerpf(.9,.6,t) if layered else lerpf(.92,.6,t)
		if row==1:taper=1.0
		var r:=PackedVector3Array()
		for k in sides:
			var jitter:=rand.randf_range(.87,1.12)
			var y:=dimensions.y*t
			if row>0:y+=dimensions.y*rand.randf_range(-.065,.065)
			r.append(position+Vector3(cos(angles[k])*radii[k]*dimensions.x*.5*taper*jitter,y,sin(angles[k])*radii[k]*dimensions.z*.5*taper*jitter))
		ring.append(r)
	for row in range(layer_count-1):
		var color:=base_color.lightened(.04*float(row%2)-.025)
		if layered:color=Color(.40,.35,.29).lerp(Color(.31,.33,.34),float(row%2)*.65)
		if blend and row==0:color=color.lerp(Color(.29,.24,.135),.57).lerp(Color(.21,.32,.13),rng_moss(seed_value)*.24)
		for k in sides:
			var j:=(k+1)%sides
			var a:=ring[row][k];var b:=ring[row][j];var c:=ring[row+1][k];var d:=ring[row+1][j]
			tri(st,a,b,c,color);tri(st,b,d,c,color.darkened(rand.randf_range(0,.08)))
	var center:=position+Vector3.UP*dimensions.y*.98
	for k in sides:tri(st,center,ring[-1][k],ring[-1][(k+1)%sides],base_color)
	st.generate_normals()
	return set_material(st.commit())

static func wall_block(seed_value:int,dimensions:Vector3,position:Vector3,blend:bool)->ArrayMesh:
	var rng:=RandomNumberGenerator.new();rng.seed=seed_value
	var corners:=[Vector2(-.42,-.5),Vector2(.42,-.5),Vector2(.5,-.38),Vector2(.5,.38),Vector2(.42,.5),Vector2(-.42,.5),Vector2(-.5,.38),Vector2(-.5,-.38)]
	var rings:Array[PackedVector3Array]=[]
	for ring_idx in 4:
		var ring:=PackedVector3Array()
		var phase:float=[.0,.10,.9,1.0][ring_idx]
		var inset:float=.87 if ring_idx in [0,3] else 1.0
		for corner:Vector2 in corners:
			var dx:=rng.randf_range(-.018,.018)
			var dy:=rng.randf_range(-.012,.012)
			ring.append(position+Vector3((corner.x*inset+dx)*dimensions.x,phase*dimensions.y+dy*dimensions.y,(corner.y*inset+dx)*dimensions.z))
		rings.append(ring)
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var color:=Color(.40,.37,.33).lightened(rng.randf_range(-.035,.10))
	if blend:color=color.lerp(Color(.37,.32,.24),.18)
	for j in 3:
		for k in 8:
			var e:=(k+1)%8
			tri(st,rings[j][k],rings[j][e],rings[j+1][k],color)
			tri(st,rings[j][e],rings[j+1][e],rings[j+1][k],color)
	var center:=position+Vector3.UP*dimensions.y
	for k in 8:tri(st,center,rings[-1][k],rings[-1][(k+1)%8],color)
	st.generate_normals()
	return set_material(st.commit())

static func base_at(h:PackedFloat64Array,n:int,extent:float,p:Vector2,dimensions:Vector2)->float:
	var ground:=Terrain.sample(h,n,extent,p)
	for off in [Vector2(-.5,-.5),Vector2(.5,-.5),Vector2(-.5,.5),Vector2(.5,.5),Vector2(-.5,0),Vector2(.5,0),Vector2(0,-.5),Vector2(0,.5)]:
		ground=minf(ground,Terrain.sample(h,n,extent,p+off*dimensions))
	return ground-.025

static func build(h:PackedFloat64Array,n:int,extent:float,seed_value:int,ruined:bool,blended:bool)->Dictionary:
	var meshes:Array=[]
	var metadata:Array=[]
	var rand:=RandomNumberGenerator.new();rand.seed=seed_value
	# Simple authored wall panel of stone courses; the artist chooses intact or decorative ruined silhouette.
	var removed:=0
	var kept:=0
	var cols:=12;var rows:=6
	var wall_width:=.5
	var wall_height:=.31
	for col in cols:
		var x:=float(col)*wall_width-2.75
		var base:=Terrain.sample(h,n,extent,Vector2(x,0))
		var edge_height:=rows
		if ruined:
			edge_height=clampi(4+roundi(1.3*sin(float(col)*1.25)+rand.randf_range(-1,1)),2,rows)
			if col in [5,6]:edge_height=1
		for row in rows:
			if row>=edge_height:
				removed+=1
				continue
			var m:=wall_block(seed_value+col*101+row*17 if blended else 1,Vector3(.53,.34,.40),Vector3(x,base+row*wall_height-.04,0),blended)
			meshes.append(m)
			metadata.append({"kind":"wall","p":Vector2(x,0),"row":row,"col":col,"seed":seed_value+col*101+row*17,"y":base+row*wall_height-.04})
			kept+=1
	# Decorative cliff bank; varied stratified vertical stones, partly buried at their terrain contacts.
	for i in 9:
		var pos:=Vector2(-5.7+rand.randf_range(-.35,.35),-2.4+i*.65)
		var dim:=Vector3(rand.randf_range(1.2,1.7),rand.randf_range(1.3,2.25),rand.randf_range(.85,1.3))
		if not blended:dim=Vector3(1.45,1.8,1.1)
		var y:=base_at(h,n,extent,pos,Vector2(dim.x,dim.z))
		var key:=seed_value+501+i*97 if blended else 13
		meshes.append(rock(key,dim,Vector3(pos.x,y,pos.y),true,blended))
		metadata.append({"kind":"cliff","p":pos,"seed":key,"y":y,"size":Vector2(dim.x,dim.z)})
	# Rubble is art placement conditional on missing stones, not physical collapse or load-bearing analysis.
	var placed:Array=[]
	if ruined:
		for i in mini(removed,36):
			var dim:=Vector3(rand.randf_range(.22,.40),rand.randf_range(.12,.27),rand.randf_range(.23,.38))
			var radius:=maxf(Vector2(dim.x,dim.z).length()*.5,Vector2(.31,.30).length()*.5)
			var pos:=Vector2.ZERO
			var found:=false
			for attempt in 160:
				pos=Vector2(rand.randf_range(-2.95,2.95),rand.randf_range(.42,2.1))
				var clear:=true
				for item in placed:
					if pos.distance_to(item.p)<radius+item.r+.035:
						clear=false;break
				if clear:found=true;break
			if not found:continue
			placed.append({"p":pos,"r":radius})
			if not blended:dim=Vector3(.31,.19,.30)
			var key:=seed_value+701+i*53 if blended else 3
			var y:=base_at(h,n,extent,pos,Vector2(dim.x,dim.z))
			meshes.append(rock(key,dim,Vector3(pos.x,y,pos.y),false,blended))
			metadata.append({"kind":"rubble","p":pos,"seed":key,"y":y,"size":Vector2(dim.x,dim.z),"reserve_radius":radius})
	return {"meshes":meshes,"metadata":metadata,"kept":kept,"removed":removed}
