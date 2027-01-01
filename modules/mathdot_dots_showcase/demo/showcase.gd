extends Node3D
## Ordinary Forward+ shared environment. Feature toggles added in their own
## later repair stages; no renderer changes or performance claims here.
const ASSET_ROOT := "res://assets/"
var materials:Dictionary={}
var meshes:Dictionary={}
var instances:Dictionary={}
var missing:Array=[]
var world:WorldEnvironment
var sun:DirectionalLight3D
var sky_material:ProceduralSkyMaterial
var camera:Camera3D
var stage_lamps:Array[OmniLight3D]=[]
var cellar_lamps:Array[OmniLight3D]=[]
var avatar:Node3D
var geometry_count:=0

func tex(path:String,normal:=false)->Texture2D:
	var image:=Image.load_from_file(ASSET_ROOT+path)
	if image==null or image.is_empty():missing.append(path);return null
	image.generate_mipmaps(normal)
	return ImageTexture.create_from_image(image)

func material(asset:String,metres:float,roughness:float=0.9)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=Color.WHITE;m.roughness=roughness
	m.albedo_texture=tex("textures/"+asset+"/diff.jpg")
	m.normal_enabled=true;m.normal_texture=tex("textures/"+asset+"/nor_gl.jpg",true);m.normal_scale=1.0
	m.roughness_texture=tex("textures/"+asset+"/rough.jpg")
	m.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.ao_enabled=true;m.ao_texture=tex("textures/"+asset+"/ao.jpg");m.ao_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.uv1_triplanar=true;m.uv1_world_triplanar=true;m.uv1_scale=Vector3.ONE/metres
	m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func color_material(color:Color,roughness:float=0.8,metallic:float=0.0,emission:float=0.0)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=color;m.roughness=roughness;m.metallic=metallic
	if emission>0:m.emission_enabled=true;m.emission=color;m.emission_energy_multiplier=emission
	return m

func box(name_s:String,pos:Vector3,size:Vector3,mat:Material,rotation_d:=Vector3.ZERO,parent:Node3D=null)->MeshInstance3D:
	var n:=MeshInstance3D.new();n.name=name_s;var mesh:=BoxMesh.new();mesh.size=size;mesh.material=mat;n.mesh=mesh
	(parent if parent!=null else self).add_child(n,true);n.position=pos;n.rotation_degrees=rotation_d;geometry_count+=1;return n

func model(asset:String)->PackedScene:
	if meshes.has(asset):return meshes[asset]
	var path:=ASSET_ROOT+"models/"+asset+"/"+asset+"_1k.gltf" if asset!="avatar" else ASSET_ROOT+"avatar/rocketbox_f018.glb"
	var doc:=GLTFDocument.new();var state:=GLTFState.new()
	if doc.append_from_file(path,state)!=OK:missing.append(path);return null
	var n:=doc.generate_scene(state)
	if n==null:missing.append(path);return null
	var ps:=PackedScene.new()
	if ps.pack(n)!=OK:n.free();missing.append(path+": pack");return null
	n.free();meshes[asset]=ps;return ps

func prop(asset:String,x:Vector3,height:float,angle:float=0.0,parent:Node3D=null)->Node3D:
	var resource:=model(asset)
	if resource==null:return null
	var n:=resource.instantiate() as Node3D
	if n==null:missing.append(asset+": no spatial root");return null
	(parent if parent!=null else self).add_child(n,true)
	if parent!=null:n.position=Vector3.ZERO
	var candidates:Array=n.find_children("*","MeshInstance3D",true,false)
	if n is MeshInstance3D:candidates.push_front(n)
	var a:=AABB();var started:=false
	for m in candidates:
		var local_transform:Transform3D=n.global_transform.affine_inverse()*m.global_transform
		var v:AABB=local_transform*m.get_aabb();a=v if not started else a.merge(v);started=true
	if not started or a.size.y<=.00001:missing.append(asset+": no mesh height");n.queue_free();return null
	var scale_factor:float=height/a.size.y if height>0 else 1.0
	n.scale=Vector3.ONE*scale_factor;n.rotation_degrees.y=angle
	n.position=x-Vector3(0,a.position.y*scale_factor,0)
	instances[asset]=int(instances.get(asset,0))+1
	return n

func lamp(pos:Vector3,energy:float,indoor:bool=false)->OmniLight3D:
	var l:=OmniLight3D.new();add_child(l);l.position=pos;l.light_color=Color(1,.55,.24);l.light_energy=energy;l.omni_range=5.5;l.omni_attenuation=1.4;l.shadow_enabled=true
	if indoor:cellar_lamps.append(l)
	else:stage_lamps.append(l)
	return l

func wall_with_opening(center:Vector3,width:float,height:float,door:float,mat:Material)->void:
	var side:float=(width-door)*.5
	box("DoorWallLeft",center+Vector3(-(door+side)*.5,height*.5,0),Vector3(side,height,.45),mat)
	box("DoorWallRight",center+Vector3((door+side)*.5,height*.5,0),Vector3(side,height,.45),mat)
	box("DoorWallTop",center+Vector3(0,2.3+(height-2.3)*.5,0),Vector3(door,height-2.3,.45),mat)
	for sign_x in [-1.0,1.0]:
		box("DoorPost",center+Vector3(sign_x*(door*.5+.06),1.18,.25),Vector3(.19,2.36,.25),materials.wood)
	box("DoorLintel",center+Vector3(0,2.38,.25),Vector3(door+.36,.23,.25),materials.wood)

func window(pos:Vector3,w:float,h:float)->void:
	box("DarkRecess",pos,Vector3(w,h,.10),materials.window)
	for x in [-w*.5,w*.5,0.0]:box("WindowWood",pos+Vector3(x,0,.09),Vector3(.085,h+.16,.14),materials.wood)
	for y in [-h*.5,h*.5,0.0]:box("WindowCross",pos+Vector3(0,y,.09),Vector3(w+.16,.085,.14),materials.wood)
	box("Sill",pos+Vector3(0,-h*.5-.09,.20),Vector3(w+.28,.15,.45),materials.stone)

func house(cx:float,cz:float,w:float,d:float,hero:bool)->void:
	var front:=cz+d*.5
	wall_with_opening(Vector3(cx,0,front),w,2.8,1.6 if hero else 1.2,materials.stone)
	box("HouseBack",Vector3(cx,1.4,cz-d*.5),Vector3(w,2.8,.45),materials.stone)
	for sx in [-1.0,1.0]:box("HouseSide",Vector3(cx+sx*w*.5,1.4,cz),Vector3(.45,2.8,d),materials.stone)
	box("Floor",Vector3(cx,.08,cz),Vector3(w-.3,.16,d-.3),materials.wood)
	box("UpperFloor",Vector3(cx,2.85,cz),Vector3(w+.20,.25,d+.20),materials.wood)
	box("UpperFront",Vector3(cx,4.0,front),Vector3(w,2.3,.4),materials.half_timber)
	box("UpperBack",Vector3(cx,4.0,cz-d*.5),Vector3(w,2.3,.4),materials.half_timber)
	for sx in [-1.0,1.0]:box("UpperSide",Vector3(cx+sx*w*.5,4.0,cz),Vector3(.4,2.3,d),materials.plaster)
	for sx in [-1.0,1.0]:
		window(Vector3(cx+sx*w*.25,3.96,front+.25),1.0,1.18)
		box("CornerBeam",Vector3(cx+sx*(w*.5-.15),4.0,front+.25),Vector3(.16,2.3,.18),materials.wood)
		box("RoofPlane",Vector3(cx,5.5,cz+sx*d*.25),Vector3(w+.7,.26,d*.61+.65),materials.roof,Vector3(sx*32.0,0,0))
	box("RoofRidge",Vector3(cx,6.27,cz),Vector3(w+.65,.23,.38),materials.roof)
	box("Eave",Vector3(cx,5.10,front+.1),Vector3(w+.45,.20,.22),materials.wood)
	if hero:
		box("TavernSign",Vector3(cx+1.9,2.55,front+.8),Vector3(.8,.55,.10),materials.wood,Vector3(0,0,-8))
		box("SignArm",Vector3(cx+1.9,2.92,front+.4),Vector3(.15,.15,1.0),materials.wood)
		prop("wooden_lantern_01",Vector3(cx-1.25,1.95,front+.55),.48,0);lamp(Vector3(cx-1.25,2.2,front+.65),2.0)
		prop("wooden_lantern_01",Vector3(cx+1.25,1.95,front+.55),.48,0);lamp(Vector3(cx+1.25,2.2,front+.65),2.0)

func hill()->void:
	# Ordinary smooth height grid with a plateau under the ruin. No patented/
	# specialist representation; later natural-ground module can compare it.
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var points:Array[Vector3]=[];var steps:=32
	for j in range(steps+1):
		for i in range(steps+1):
			var x:=6.0+16.0*i/steps;var z:=-25.5+14.0*j/steps
			var distance_to_plateau:=maxf(maxf(absf(x-14)-4.6,absf(z+18.5)-3.6),0.0)
			var y:=1.7*(1.0-smoothstep(0,3.0,distance_to_plateau))
			points.append(Vector3(x,y,z))
	for j in steps:
		for i in steps:
			var a:=j*(steps+1)+i;var b:=a+1;var c:=a+steps+1;var d:=c+1
			# Godot clockwise winding from above.
			for index in [a,b,c,b,d,c]:st.add_vertex(points[index])
	st.generate_normals();st.index();var mesh:=st.commit();mesh.surface_set_material(0,materials.rock)
	var n:=MeshInstance3D.new();n.name="OrdinaryHill";n.mesh=mesh;add_child(n);geometry_count+=1

func build_terrain()->void:
	box("HarborStreet",Vector3(0,-.18,0),Vector3(44,.36,25),materials.cobble)
	box("HarborQuay",Vector3(0,-.33,11.5),Vector3(44,.62,2.8),materials.stone)
	box("Water",Vector3(0,-.50,25),Vector3(75,.05,28),materials.water)
	for x in [-15.0,-8.0,6.0,15.0]:
		box("DockBeam",Vector3(x,-.05,15),Vector3(2.0,.19,7.0),materials.wood)
		for z in [12.0,18.0]:
			box("Bollard",Vector3(x-.7,.35,z),Vector3(.22,.9,.22),materials.wood)
			box("Bollard",Vector3(x+.7,.35,z),Vector3(.22,.9,.22),materials.wood)
	# Backdrop hillside and ruin, not a terrain renderer replacement.
	hill()
	for i in 8:box("HillStair",Vector3(13.5,.19+i*.21,-9.2-i*.55),Vector3(2.4,.38+i*.42,.65),materials.stone)
	prop("coast_land_rocks_02",Vector3(20,-.4,12.7),4.0,18.0)
	prop("boulder_01",Vector3(8.0,.1,-13.0),2.1,25)
	prop("boulder_01",Vector3(20,.1,-11.7),1.5,-30)

func build_ruin()->void:
	var centre:=Vector3(14,1.7,-18.5)
	box("RuinPaving",centre+Vector3(0,-.06,0),Vector3(9,.12,7),materials.stone)
	for x in [-4.0,4.0]:box("RuinedSide",centre+Vector3(x,1.3,0),Vector3(.65,2.6,6.0),materials.stone)
	for sx in [-1.0,1.0]:
		box("ArchPier",centre+Vector3(sx*1.6,1.05,2.7),Vector3(.65,2.1,.72),materials.stone)
		for j in 4:
			if j==3 and sx==1.0:continue
			box("BrokenCrenellation",centre+Vector3(sx*(2.5+j*.45),2.6,2.7),Vector3(.38,.7+float(j%2)*.4,.7),materials.stone)
	for i in 11:
		var a:=PI*float(i)/10.0;var p:=centre+Vector3(cos(a)*1.62,2.05+sin(a)*1.62,2.7)
		box("ArchVoussoir",p,Vector3(.47,.62,.77),materials.stone,Vector3(0,0,rad_to_deg(a)-90))
	for i in 6:prop("boulder_01",centre+Vector3(-3.2+float(i)*1.2,0,-1.9+float(i%2)*.55),.35+float(i%3)*.18,float(i)*27)

func build_cellar()->void:
	# An isolated below-grade room so fixed cellar cameras don't leak exterior light.
	var root:=Node3D.new();root.name="Cellar";add_child(root);root.position=Vector3(-15,-5,-18)
	box("CellarFloor",Vector3(0,-.08,0),Vector3(8,.16,7),materials.cobble,Vector3.ZERO,root)
	box("CellarCeiling",Vector3(0,3.08,0),Vector3(8,.30,7),materials.stone,Vector3.ZERO,root)
	for sx in [-1.0,1.0]:box("CellarSide",Vector3(sx*4.0,1.5,0),Vector3(.45,3,7),materials.stone,Vector3.ZERO,root)
	for sz in [-1.0,1.0]:box("CellarWall",Vector3(0,1.5,sz*3.5),Vector3(8,3,.45),materials.stone,Vector3.ZERO,root)
	for x in [-2.4,0.0,2.4]:box("CeilingBeam",Vector3(x,2.82,0),Vector3(.27,.34,6.9),materials.wood,Vector3.ZERO,root)
	prop("wooden_barrels_01",Vector3(-2.2,0,-1.6),1.15,15,root)
	prop("wooden_crate_01",Vector3(2.1,0,-1.7),.85,-25,root)
	prop("wooden_table_02",Vector3(1.5,0,1.0),.82,10,root)
	prop("wooden_stool_02",Vector3(2.5,0,1.9),.45,15,root)
	prop("wooden_lantern_01",Vector3(1.5,.85,1.0),.38,0,root)
	lamp(root.position+Vector3(1.5,1.15,1.0),2.4,true)
	prop("wooden_lantern_01",Vector3(-2.8,1.8,-2.7),.43,0,root);lamp(root.position+Vector3(-2.8,2.1,-2.7),2.1,true)

func build_avatar()->void:
	var r:=model("avatar")
	if r==null:return
	avatar=r.instantiate() as Node3D;add_child(avatar);avatar.position=Vector3(-.4,.06,1.0);avatar.rotation_degrees.y=18.0
	var bones:=0;var morphs:=0
	for sk in avatar.find_children("*","Skeleton3D",true,false):bones+=sk.get_bone_count()
	for m in avatar.find_children("*","MeshInstance3D",true,false):
		morphs+=m.mesh.get_blend_shape_count()
		# Original rig's inverse binds yield adult-sized skin rest; static local
		# bounds are not at the skinned world rest. Conservative 0.65m padding.
		var rest_bounds:=AABB(Vector3(-.65,-.01,-.3),Vector3(1.3,1.80,.55)).grow(.65)
		m.custom_aabb=(m.global_transform.affine_inverse()*avatar.global_transform)*rest_bounds
	if bones!=80 or morphs!=175:missing.append("public avatar rig count")
	instances.avatar=1
	print("SHOWCASE_AVATAR bones=",bones," morphs=",morphs)

func build_lighting()->void:
	world=WorldEnvironment.new();world.environment=Environment.new();world.environment.tonemap_mode=Environment.TONE_MAPPER_ACES;add_child(world)
	var sky:=Sky.new();sky.process_mode=Sky.PROCESS_MODE_QUALITY;sky_material=ProceduralSkyMaterial.new();sky.sky_material=sky_material;world.environment.sky=sky;world.environment.background_mode=Environment.BG_SKY
	world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	sun=DirectionalLight3D.new();add_child(sun);sun.shadow_enabled=true;sun.directional_shadow_max_distance=55.0
	camera=Camera3D.new();add_child(camera);camera.current=true;camera.fov=50;camera.near=.08;camera.far=160

func set_light(mode:String,cellar:bool=false)->void:
	var env:=world.environment
	for l in stage_lamps:l.visible=mode=="night" and not cellar
	for l in cellar_lamps:l.visible=cellar
	sun.visible=not cellar # At night this is an explicitly authored low-energy moon light.
	var window_mat:StandardMaterial3D=materials.window
	window_mat.emission_enabled=mode=="night" and not cellar
	window_mat.emission=Color(1.0,.46,.11);window_mat.emission_energy_multiplier=.45
	if cellar:
		env.ambient_light_color=Color(.45,.43,.42);env.ambient_light_energy=.16;return
	if mode=="noon":
		sun.rotation_degrees=Vector3(-61,-32,0);sun.light_color=Color(1,.96,.88);sun.light_energy=1.1
		env.ambient_light_color=Color(.63,.77,.96);env.ambient_light_energy=.44
		sky_material.sky_top_color=Color(.18,.40,.70);sky_material.sky_horizon_color=Color(.62,.72,.83)
	elif mode=="low_sun":
		sun.rotation_degrees=Vector3(-16,58,0);sun.light_color=Color(1,.62,.32);sun.light_energy=1.25
		env.ambient_light_color=Color(.49,.58,.80);env.ambient_light_energy=.31
		sky_material.sky_top_color=Color(.22,.31,.53);sky_material.sky_horizon_color=Color(.84,.55,.35)
	else:
		sun.rotation_degrees=Vector3(-24,35,0);sun.light_color=Color(.56,.70,1.0);sun.light_energy=.13
		env.ambient_light_color=Color(.36,.45,.63);env.ambient_light_energy=.30
		sky_material.sky_top_color=Color(.015,.023,.06);sky_material.sky_horizon_color=Color(.05,.065,.12)

func _ready()->void:
	materials={"cobble":material("cobblestone_floor_01",2.4),"stone":material("rough_plaster_brick_04",2.0),"half_timber":material("wood_inlaid_stone_wall",3.0),"wood":material("wood_plank_wall",1.5),"roof":material("clay_roof_tiles_02",1.5),"rock":material("rock_3",2.5),"plaster":material("rough_plaster_brick_04",3.0),"window":color_material(Color(.06,.10,.12),.32),"water":color_material(Color(.06,.18,.21),.22,.1)}
	build_terrain();house(0,-6,8,7,true);house(-9,-6.5,6.8,6.2,false);house(9,-6.7,6.2,5.6,false)
	build_ruin();build_cellar()
	prop("wooden_barrels_01",Vector3(-3.4,0,-1.7),1.35,18);prop("wooden_crate_01",Vector3(3.0,0,-1.6),.78,-20)
	prop("wooden_crate_01",Vector3(3.5,.78,-1.6),.54,19);prop("wooden_table_02",Vector3(-4.0,0,2.3),.83,18)
	for x in [-5.0,-3.0]:prop("wooden_stool_02",Vector3(x,0,2.9),.47,float(x)*10)
	prop("wooden_lantern_01",Vector3(-4.0,.84,2.3),.38,0);lamp(Vector3(-4.0,1.1,2.3),1.6)
	prop("wooden_barrels_01",Vector3(7.0,0,11.2),1.1,-30);prop("wooden_crate_01",Vector3(8.5,0,11.4),.8,8)
	for x in [-15.0,-6.0,6.0,15.0]:
		box("QuayLampPost",Vector3(x,1.1,10.0),Vector3(.20,2.2,.20),materials.wood)
		prop("wooden_lantern_01",Vector3(x,2.05,10.0),.43,0);lamp(Vector3(x,2.3,10.0),1.8)
	build_avatar();build_lighting();set_light("noon");var target:=Vector3(0,.8,-1);camera.position=target+Vector3(.55,.65,.8).normalized()*14;camera.look_at(target)
	print("SHOWCASE_MAP geometry=",geometry_count," assets=",instances," missing=",missing)
	if not missing.is_empty():push_error("Missing public showcase assets");get_tree().quit(2);return
	if "--check" in OS.get_cmdline_user_args():
		if geometry_count<100 or instances.size()!=8:push_error("Showcase asset coverage");get_tree().quit(2);return
		get_tree().quit(0);return
	if "--capture" in OS.get_cmdline_user_args():await capture()

func capture()->void:
	if RenderingServer.get_current_rendering_method()!="forward_plus":push_error("Require actual Forward+");get_tree().quit(2);return
	var out:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if out.is_empty():push_error("Missing artifact dir");get_tree().quit(2);return
	DirAccess.make_dir_recursive_absolute(out)
	var views:=[
		["street",Vector3(0,.8,-1),Vector3(.55,.65,.8),14.0],
		["tavern_close",Vector3(-.5,1.1,-1.0),Vector3(.45,.32,.9),3.2],
		["ruin",Vector3(14,2.9,-16.2),Vector3(.54,.65,.95),14.0],
		["ruin_close",Vector3(14,3.35,-15.8),Vector3(.15,.12,1),3.6],
		["cellar",Vector3(-15,-3.8,-18),Vector3(.4,.15,.8),3.2],
		["face",Vector3(-.4,1.55,1.0),Vector3(.3,.08,.95),1.8],
		["quay",Vector3(7,.2,11),Vector3(-.45,.65,.7),14.0]]
	# Three fixed times of day for outside, one lamp-lit cellar, face and quay; 15 stills.
	for view in views:
		var label:String=view[0];var at:Vector3=view[1]
		var modes:Array=["night"] if label=="cellar" else ["low_sun"] if label=="face" or label=="quay" else ["noon","low_sun","night"]
		for mode in modes:
			set_light(mode,label=="cellar");camera.position=at+(view[2] as Vector3).normalized()*float(view[3]);camera.look_at(at)
			for j in 5:
				await get_tree().process_frame;await RenderingServer.frame_post_draw
			var pic:=get_viewport().get_texture().get_image()
			if pic==null or pic.is_empty() or pic.get_size()!=Vector2i(960,540) or pic.save_png(out.path_join(label+"_"+mode+".png"))!=OK:push_error("Showcase capture failed");get_tree().quit(2);return
			print("SHOWCASE_CAPTURE ",label," ",mode)
	get_tree().quit(0)
