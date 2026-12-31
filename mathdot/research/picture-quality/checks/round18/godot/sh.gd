extends SceneTree
# args: out prefix, motion, mips (box or fit), scale (1 = 640x360 with TAA, 8 = truth), taa, shadows
var a=OS.get_cmdline_user_args(); var cam
func tex(nm,n):
	return ImageTexture.create_from_image(Image.create_from_data(n,n,true,Image.FORMAT_RGBA8,FileAccess.get_file_as_bytes("res://%s.bin"%nm)))
func mat(nm,s):
	var m=StandardMaterial3D.new(); m.albedo_texture=tex(nm+"_"+a[2],512); m.roughness=1.; m.metallic_specular=0.; m.uv1_scale=Vector3(s,s,s); m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; return m
func box(w,p,s,m):
	var b=MeshInstance3D.new(); b.mesh=BoxMesh.new(); b.mesh.size=s; b.material_override=m; b.position=p; w.add_child(b); return b
func xf(k):
	if a[1]=="slide": return Transform3D(Basis.from_euler(Vector3(-.42,0,0)),Vector3(-.3+.011*k,1.9,4))
	if a[1]=="walk": return Transform3D(Basis.from_euler(Vector3(-.18,.1,0)),Vector3(0,1.5,5-.03*k))
	if a[1]=="turn": return Transform3D(Basis.from_euler(Vector3(-.18,-.15+.004*k,0)),Vector3(0,1.5,4))
	return Transform3D(Basis.from_euler(Vector3(-.42,0,0)),Vector3(0,1.9,4))
func _initialize():
	var s=int(a[3]); var v=SubViewport.new(); v.size=Vector2i(640*s,360*s); v.own_world_3d=true; v.use_taa=a[4]=="1"; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	if s>1: v.msaa_3d=Viewport.MSAA_4X; v.texture_mipmap_bias=-1.
	cam=Camera3D.new(); cam.fov=60; v.add_child(cam); var R=Node3D.new(); v.add_child(R)
	var g=StandardMaterial3D.new(); g.albedo_color=Color(.75,.73,.7); g.metallic_specular=0.; var d=StandardMaterial3D.new(); d.albedo_color=Color(.6,.3,.2); d.metallic_specular=0.
	box(R,Vector3(0,-.5,0),Vector3(60,1,60),g); box(R,Vector3(-1.2,.9,1.2),Vector3(.5,1.8,.5),d); box(R,Vector3(.6,1.5,.6),Vector3(2.2,.08,.08),d); box(R,Vector3(.6,1.1,.6),Vector3(2.2,.08,.08),d); box(R,Vector3(1.6,.75,.6),Vector3(.1,1.5,.1),d); box(R,Vector3(-.4,.75,.6),Vector3(.1,1.5,.1),d)
	var sp=MeshInstance3D.new(); sp.mesh=SphereMesh.new(); sp.mesh.radius=.3; sp.mesh.height=.6; sp.material_override=d; sp.position=Vector3(-.1,.3,2.2); R.add_child(sp)
	RenderingServer.directional_soft_shadow_filter_set_quality(int(a[7]))
	var l=DirectionalLight3D.new(); l.rotation_degrees=Vector3(-42,-35,0); l.light_energy=1.4; l.light_angular_distance=float(a[6]); l.shadow_blur=float(a[8]); l.shadow_enabled=a[5]=="1"; l.directional_shadow_max_distance=20.; R.add_child(l)
	var e=WorldEnvironment.new(); e.environment=Environment.new(); e.environment.background_mode=Environment.BG_COLOR; e.environment.background_color=Color(.45,.55,.7); e.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color=Color.WHITE; e.environment.ambient_light_energy=.35; R.add_child(e)
	var N=44; var k=0 if s==1 else N-3; cam.transform=xf(k); await process_frame
	while k<=N:
		cam.transform=xf(k); await RenderingServer.frame_post_draw
		if k>=N-2:
			var im=v.get_texture().get_image(); im.convert(Image.FORMAT_RGB8); var f=FileAccess.open("%s_%d.rgb"%[a[0],k],FileAccess.WRITE); f.store_buffer(im.get_data()); f.close()
		k+=1
	quit()
