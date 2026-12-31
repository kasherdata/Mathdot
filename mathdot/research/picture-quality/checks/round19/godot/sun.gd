extends SceneTree
# sun shadow width. args: out, angle in degrees, truth count, quality, off
var a=OS.get_cmdline_user_args()
func box(w,p,s,m):
	var b=MeshInstance3D.new(); b.mesh=BoxMesh.new(); b.mesh.size=s; b.material_override=m; b.position=p; w.add_child(b)
func _initialize():
	var v=SubViewport.new(); v.size=Vector2i(480,270); v.use_hdr_2d=true; v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	var cam=Camera3D.new(); cam.fov=50; v.add_child(cam); cam.look_at_from_position(Vector3(0,3.2,5),Vector3(0,.2,-.3))
	var R=Node3D.new(); v.add_child(R); var g=StandardMaterial3D.new(); g.albedo_color=Color(.7,.7,.7); g.metallic_specular=0.; g.roughness=1.
	box(R,Vector3(0,-.5,0),Vector3(30,1,30),g); box(R,Vector3(-1.4,.75,0),Vector3(.12,1.5,.12),g); box(R,Vector3(-.3,1.5,0),Vector3(1.3,.1,.1),g); box(R,Vector3(.9,.35,.2),Vector3(.7,.1,.5),g); box(R,Vector3(1.7,.05,.6),Vector3(.3,.1,.3),g)
	RenderingServer.directional_soft_shadow_filter_set_quality(int(a[3])); RenderingServer.directional_shadow_atlas_set_size(4096,false)
	var N=int(a[2]); var S=float(a[1]); var l=DirectionalLight3D.new(); l.light_energy=1.; l.shadow_enabled=a.size()<5; l.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL; l.directional_shadow_max_distance=14.; l.light_angular_distance=S if N==0 else 0.; l.shadow_blur=1. if N==0 else .2; R.add_child(l); l.look_at_from_position(Vector3(-.8,3.6,-1.6),Vector3.ZERO)
	var B=l.basis
	for k in 6: await RenderingServer.frame_post_draw
	var im=v.get_texture().get_image()
	if N>0:
		var acc=PackedFloat32Array(); acc.resize(480*270)
		for i in N:
			var r=tan(deg_to_rad(S))*float(a[4] if a.size()>5 else "1")*sqrt((i+.5)/N); var t=i*2.399963
			l.look_at_from_position(Vector3.ZERO,B*Vector3(r*cos(t),r*sin(t),-1)); await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
			im=v.get_texture().get_image(); im.convert(Image.FORMAT_RF); var d=im.get_data().to_float32_array()
			for q in acc.size(): acc[q]+=d[q]/N
		im=Image.create_from_data(480,270,false,Image.FORMAT_RF,acc.to_byte_array())
	im.convert(Image.FORMAT_RF); var f=FileAccess.open(a[0],FileAccess.WRITE); f.store_buffer(im.get_data()); f.close(); quit()
