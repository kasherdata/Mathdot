extends SceneTree
# args: kit=dots|ours|none anim=run|talk view=play|body|face|legs marks=... out=
var a={}
var R0
var sk; var ch; var mesh; var cam
func _initialize(): go()
func tx(p,n=false):
	var i=Image.load_from_file("res://tex/"+p); i.generate_mipmaps(n); return ImageTexture.create_from_image(i)
func bone(n): return (sk.global_transform*sk.get_bone_global_pose(sk.find_bone(n))).origin
func go():
	for s in OS.get_cmdline_user_args():
		var kv=s.split("=",true,1); a[kv[0]]=kv[1]
	var kit=a.get("kit","dots"); var an=a.get("anim","run"); var view=a.get("view","body"); var light=a.get("light","day")
	root.use_taa=false; root.msaa_3d=Viewport.MSAA_4X
	RenderingServer.directional_shadow_atlas_set_size(4096,true)
	ch=load("res://%s.fbx"%a.get("fbx","plain")).instantiate(); root.add_child(ch); sk=ch.find_child("Skeleton3D",true,false)
	for p in ch.find_children("*","AnimationPlayer",true,false): p.free()
	mesh=sk.find_children("*","MeshInstance3D",true,false)[0]
	if a.has("shape"): mesh.set_blend_shape_value(int(a.shape),1.0)
	var w=load("res://%s.fbx"%an).instantiate(); var src=w.find_children("*","AnimationPlayer",true,false)[0].get_animation("Take 001")
	var A=src.duplicate(true)
	for t in range(A.get_track_count()-1,-1,-1):
		if sk.find_bone(A.track_get_path(t).get_concatenated_subnames())<0 or A.track_get_type(t)==Animation.TYPE_BLEND_SHAPE: A.remove_track(t)
	A.loop_mode=Animation.LOOP_LINEAR
	# keep the runner on the spot
	for t in A.get_track_count():
		if String(A.track_get_path(t)).ends_with(":Bip01") and A.track_get_type(t)==Animation.TYPE_POSITION_3D:
			var k0=A.track_get_key_value(t,0); for k in A.track_get_key_count(t): var v=A.track_get_key_value(t,k); A.track_set_key_value(t,k,Vector3(k0.x,v.y,k0.z))
	var L=AnimationLibrary.new(); L.add_animation("a",A); var ap=AnimationPlayer.new(); ch.add_child(ap); ap.add_animation_library("",L); ap.play("a"); w.free()
	var M=[]
	for s in 3:
		var n=["body","head","opacity"][s]
		var m
		if kit=="dots":
			m=ShaderMaterial.new(); m.shader=load("res://base.gdshader"); m.set_shader_parameter("alb",tx("f018_%s_color.tga"%n)); m.set_shader_parameter("nrm",tx("f018_%s_normal.tga"%(n if s<2 else "body"),true)); m.set_shader_parameter("rough",.75 if s==0 else .5); m.set_shader_parameter("cut",.4 if s==2 else 0.0)
		else:
			m=StandardMaterial3D.new(); m.albedo_texture=tx("f018_%s_color.tga"%n); m.roughness=.75 if s==0 else .5
			if s<2: m.normal_enabled=true; m.normal_texture=tx("f018_%s_normal.tga"%n,true)
			else: m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold=.4; m.cull_mode=BaseMaterial3D.CULL_DISABLED
			if s==1 and a.get("skin","0")=="1": m.subsurf_scatter_enabled=true; m.subsurf_scatter_skin_mode=true; m.subsurf_scatter_strength=1; m.subsurf_scatter_transmittance_enabled=true; m.subsurf_scatter_transmittance_depth=.1
		M.append(m); mesh.mesh.surface_set_material(s,m)
	# world
	var e=Environment.new(); var we=WorldEnvironment.new(); we.environment=e; root.add_child(we)
	var S=Sky.new(); var pm=ProceduralSkyMaterial.new(); S.sky_material=pm; e.sky=S; e.background_mode=Environment.BG_SKY; e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy=.8 if light=="day" else .25; e.tonemap_mode=Environment.TONE_MAPPER_AGX; e.background_energy_multiplier=1.0 if light=="day" else .15; e.ssao_enabled=true
	pm.ground_bottom_color=Color(.3,.27,.22); pm.ground_horizon_color=Color(.5,.5,.48)
	if light=="day":
		var d=DirectionalLight3D.new(); root.add_child(d); d.light_energy=1.6; d.light_color=Color(1,.95,.86); d.rotation=Vector3(deg_to_rad(-48),deg_to_rad(-38),0); d.shadow_enabled=true; d.directional_shadow_max_distance=25
	else:
		for q in [[Vector3(-.9,1.9,1.1),2.0],[Vector3(.9,1.8,-.6),1.2]]:
			var o=OmniLight3D.new(); root.add_child(o); o.position=q[0]; o.light_energy=q[1]; o.light_color=Color(1,.72,.45); o.omni_range=8; o.light_size=.05; o.shadow_enabled=true
	var g=MeshInstance3D.new(); var pl=PlaneMesh.new(); pl.size=Vector2(60,60); g.mesh=pl; var gm=StandardMaterial3D.new(); var nt=NoiseTexture2D.new(); nt.noise=FastNoiseLite.new(); nt.seamless=true; var gr=Gradient.new(); gr.colors=PackedColorArray([Color(.25,.23,.18),Color(.42,.39,.32)]); nt.color_ramp=gr; gm.albedo_texture=nt; gm.uv1_scale=Vector3(14,14,1); gm.roughness=.95; g.material_override=gm; root.add_child(g)
	await process_frame
	cam=Camera3D.new(); root.add_child(cam); cam.near=.05; var yaw=deg_to_rad(float(a.get("yaw","-20")))
	var V={"play":[Vector3(0,.9,0),14.0,52.0,30.0],"body":[Vector3(0,.95,0),4.2,8.0,30.0],"chest":[Vector3(0,1.25,0),1.7,5.0,30.0],"face":[Vector3(0,1.58,0.05),1.0,3.0,25.0],"legs":[Vector3(0,.35,0),2.0,12.0,30.0]}[view]
	var p=deg_to_rad(V[2]); cam.fov=V[3]; cam.look_at_from_position(V[0]+Vector3(sin(yaw)*cos(p),sin(p),cos(yaw)*cos(p))*V[1],V[0]); cam.current=true
	if kit!="none":
		var D=load("res://%s/character_mark_data.gd"%kit).new()
		if not D.prepare(mesh.mesh): print("REFUSED prepare: ",D.last_error); quit(); return
		mesh.mesh=D.mesh
		var R=load("res://%s/character_marks.gd"%kit).new(); ch.add_child(R); R0=R; R.mark_result.connect(func(i,ok,why): if not ok: print("mark ",i," ",why))
		R.dry_half_life=float(a.get("dry","1000"))
		if kit=="ours":
			R.surface_absorbency=PackedFloat32Array([1,0,1]); R.fresh_half_life=float(a.get("fresh","1000"))
		if not R.attach(mesh,D): print("REFUSED attach: ",R.last_error); quit(); return
		await process_frame; await process_frame
		for q in a.get("marks","").split(";",false):
			var z=q.split(","); # kind,bone,ox,oy,oz,radius,dx,dy,dz
			if z[0]=="soak":
				if R.soak_below(float(z[1]))<0: print("soak ",R.last_error)
			else:
				var K={"mud":0,"dust":1,"water":2,"soot":3,"blood":4}[z[0]]
				if R.add_splash(bone(z[1])+Vector3(float(z[2]),float(z[3]),float(z[4])),float(z[5]),Vector3(float(z[6]),float(z[7]),float(z[8])),K)<0: print("splash ",R.last_error)
			await process_frame; await process_frame
	if a.has("dried"):
		for r in range(4): await process_frame
		for q in R0._marks: q.fresh=1.0-float(a.dried)
		R0._publish()
	for i in int(a.get("wait","4")): await process_frame
	for b in ["Bip01 Head","Bip01 Spine2","Bip01 L Thigh","Bip01 L Calf","Bip01 L Hand"]: print(b," ",bone(b))
	for k in int(a.get("shots","1")):
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("/tmp/rc/out/%s_%d.png"%[a.get("out","x"),k])
		for i in int(a.get("step","5")): await process_frame
	quit()
