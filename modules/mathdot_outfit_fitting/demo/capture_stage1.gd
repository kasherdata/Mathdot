extends SceneTree
const F=preload("res://fixtures.gd")
const DEST_TO_BONE=[1,2,0]
var world:Node3D
var camera:Camera3D
var figures:Array[Dictionary]=[]
var fitter:Object
var shifts=[Vector3(-.015,0,0),Vector3(0,.025,0),Vector3(.014,0,.01)]

func _initialize()->void:
	call_deferred("run")

func at(parent:Node3D,mesh:Mesh,p:Vector3,mat:Material=null)->MeshInstance3D:
	var mi:=MeshInstance3D.new()
	mi.mesh=mesh
	mi.position=p
	if mat!=null:
		mi.material_override=mat
	parent.add_child(mi)
	return mi

func cylinder(parent:Node3D,a:Vector3,b:Vector3,r:float,mat:Material)->void:
	var m:=CylinderMesh.new()
	m.height=a.distance_to(b)
	m.top_radius=r
	m.bottom_radius=r*.85
	m.radial_segments=20
	var mi:=at(parent,m,(a+b)*.5,mat)
	var y:=(b-a).normalized()
	var z:=y.cross(Vector3.RIGHT).normalized()
	if z.length_squared()<.001:
		z=y.cross(Vector3.FORWARD).normalized()
	mi.basis=Basis(y.cross(z).normalized(),y,z)

func make_skin(order:Array)->Skin:
	var s:=Skin.new()
	for bone:int in order:
		s.add_bind(bone,Transform3D.IDENTITY)
	return s

func figure(src:ArrayMesh,garment:ArrayMesh,recipe:Dictionary,w:float,h:float,x:float)->bool:
	var target:=F.body(w,h)
	var result:Dictionary=fitter.fit(src,target,garment,recipe)
	if not result.get("ok",false):
		printerr("FIT REFUSED ",result.get("reason","unknown"))
		return false
	var node:=Node3D.new()
	world.add_child(node)
	node.position.x=x
	var sk:=Skeleton3D.new()
	sk.name="Rig"
	for name:String in ["Waist","Chest","Shoulder"]:
		var i:=sk.add_bone(name)
		sk.set_bone_rest(i,Transform3D.IDENTITY)
		sk.set_bone_pose_position(i,Vector3.ZERO)
	node.add_child(sk)
	var body:=at(node,target,Vector3.ZERO)
	body.skeleton=NodePath("../Rig")
	body.skin=make_skin([0,1,2])
	var fitted:=at(node,result.mesh,Vector3.ZERO)
	fitted.skeleton=NodePath("../Rig")
	fitted.skin=make_skin(DEST_TO_BONE)
	# Opaque constructed comparison mannequins; limbs/head are visual context, not rigged garment geometry.
	var top:=F.Y0+(F.Y1-F.Y0)*h
	var shoulder:=top-.055
	var cloth:=F.material(Color("363d4b"))
	var boots:=F.material(Color("282b32"))
	for side:float in [-1.0,1.0]:
		cylinder(node,Vector3(side*.115*w,.21,0),Vector3(side*.11*w,F.Y0+.05,0),.087*w,cloth)
		cylinder(node,Vector3(side*.21*w,shoulder,0),Vector3(side*.41*w,shoulder-.42,.02),.072*w,cloth)
		var boot:=BoxMesh.new()
		boot.size=Vector3(.14*w,.12,.25)
		at(node,boot,Vector3(side*.115*w,.14,.035),boots)
	cylinder(node,Vector3(0,top-.04,0),Vector3(0,top+.06,0),.095*w,cloth)
	var head:=SphereMesh.new()
	head.radius=.116
	head.height=.27
	at(node,head,Vector3(0,top+.18,0),F.material(Color("afaa9d")))
	var label:=Label3D.new()
	label.text="%.1fx width / %.1fx height" % [w,h]
	label.font_size=36
	label.outline_size=7
	label.pixel_size=.002
	label.position=Vector3(0,.045,.3)
	label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	node.add_child(label)
	figures.push_back({"skeleton":sk,"fitted":fitted})
	return true

func aim(p:Vector3,target:Vector3)->void:
	camera.position=p
	camera.look_at(target,Vector3.UP)

func frames(n:int)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw

func picture(folder:String,name:String)->bool:
	await frames(4)
	var image:=root.get_texture().get_image()
	if image==null or image.is_empty() or image.get_width()!=960 or image.get_height()!=540:
		return false
	if image.save_png(folder.path_join(name+".png"))!=OK:
		return false
	print("ACTUAL_CAPTURE ",name," ",image.get_size())
	return true

func pose_check(f:Dictionary)->bool:
	var sk:Skeleton3D=f.skeleton
	var instance:MeshInstance3D=f.fitted
	for i in range(3):
		sk.set_bone_pose_position(i,shifts[i])
	sk.force_update_all_bone_transforms()
	await frames(5)
	var baked:=instance.bake_mesh_from_current_skeleton_pose()
	if baked==null:
		return false
	var checks:=0
	var error:=0.0
	for si in range(instance.mesh.get_surface_count()):
		var a:=instance.mesh.surface_get_arrays(si)
		var b:=baked.surface_get_arrays(si)
		var original:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
		var posed:PackedVector3Array=b[Mesh.ARRAY_VERTEX]
		var bones:PackedInt32Array=a[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
		var width:=int(bones.size()/original.size())
		if original.size()!=posed.size():
			return false
		for j in range(original.size()):
			var expected:=Vector3.ZERO
			var total:=0.0
			for k in range(width):
				var bind:=bones[j*width+k]
				if bind<0 or bind>=DEST_TO_BONE.size():
					return false
				var weight:=weights[j*width+k]
				expected+=(original[j]+shifts[DEST_TO_BONE[bind]])*weight
				total+=weight
			expected+=original[j]*(1.0-total)
			error=maxf(error,posed[j].distance_to(expected))
			checks+=1
	print("ACTUAL_RENDERER_SKIN_TRANSLATION checks=",checks," max_error_m=",error)
	return checks==26 and error<.00015

func run()->void:
	if not ClassDB.class_exists("MathdotOutfitFitting") or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		printerr("Requires linked Mathdot native and actual Forward+; no substitute pictures")
		quit(2)
		return
	var folder:=OS.get_environment("DOTS_ARTIFACT_DIR")
	if folder.is_empty() or not folder.is_absolute_path() or DirAccess.make_dir_recursive_absolute(folder)!=OK:
		quit(2)
		return
	fitter=ClassDB.instantiate("MathdotOutfitFitting")
	world=Node3D.new()
	root.add_child(world)
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("313940")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("c4d4df")
	env.ambient_light_energy=.65
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	var we:=WorldEnvironment.new()
	we.environment=env
	world.add_child(we)
	var floor:=BoxMesh.new()
	floor.size=Vector3(20,.1,20)
	at(world,floor,Vector3(0,-.05,0),F.material(Color("546069")))
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-50,-35,0)
	sun.light_color=Color("ffe9c8")
	sun.light_energy=2.0
	sun.shadow_enabled=true
	world.add_child(sun)
	var fill:=OmniLight3D.new()
	fill.position=Vector3(-3,3,2)
	fill.light_color=Color("c8dbff")
	fill.light_energy=.8
	fill.omni_range=8
	world.add_child(fill)
	var source:=F.body()
	var g:=F.garment_and_recipe(source,8)
	if not figure(source,g.mesh,g.recipe,.8,.8,-1.05) or not figure(source,g.mesh,g.recipe,1,1,0) or not figure(source,g.mesh,g.recipe,1.2,1.2,1.05):
		quit(1)
		return
	camera=Camera3D.new()
	camera.fov=40
	world.add_child(camera)
	camera.current=true
	aim(Vector3(0,1.9,14),Vector3(0,.92,0))
	if not await picture(folder,"stage1_14m_front"):
		quit(1)
		return
	aim(Vector3(4.5,2,13.25),Vector3(0,.92,0))
	if not await picture(folder,"stage1_14m_oblique"):
		quit(1)
		return
	aim(Vector3(2.35,1.32,1.52),Vector3(1.05,1.22,0))
	# Same source garment unmodified on wide body, same camera and lights.
	var fitted:MeshInstance3D=figures[2].fitted
	var fitted_mesh:=fitted.mesh
	var fitted_skin:=fitted.skin
	var fitted_skeleton:=fitted.skeleton
	fitted.skeleton=NodePath("")
	fitted.skin=null
	fitted.mesh=g.mesh
	if not await picture(folder,"stage1_2m_unfitted_control"):
		quit(1)
		return
	fitted.mesh=fitted_mesh
	fitted.skeleton=fitted_skeleton
	fitted.skin=fitted_skin
	if not await picture(folder,"stage1_2m_rigid_details"):
		quit(1)
		return
	if not await pose_check(figures[2]):
		quit(1)
		return
	if not await picture(folder,"stage1_2m_small_skin_translation"):
		quit(1)
		return
	print("OUTFIT_STAGE1_CAPTURE files=5 actual Forward+ only")
	quit(0)
