extends SceneTree
# args: out, gi, kind (yard, box: closed box with wall thickness a[3]), wall, occlusion
var a=OS.get_cmdline_user_args()
func box(w,p,s,c):
	var b=MeshInstance3D.new(); b.mesh=BoxMesh.new(); b.mesh.size=s; b.position=p; b.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	var m=StandardMaterial3D.new(); m.albedo_color=Color(c.x,c.y,c.z).linear_to_srgb(); m.metallic_specular=0.; m.roughness=1.; b.material_override=m; w.add_child(b)
func _initialize():
	var v=SubViewport.new(); v.size=Vector2i(320,240); v.use_hdr_2d=true; v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	var cam=Camera3D.new(); cam.fov=60; v.add_child(cam)
	var R=Node3D.new(); v.add_child(R); var W=WorldEnvironment.new(); var e=Environment.new(); W.environment=e
	e.background_mode=Environment.BG_COLOR; e.background_color=Color(.3,.45,.7).linear_to_srgb(); e.ambient_light_source=Environment.AMBIENT_SOURCE_BG; e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	e.sdfgi_enabled=a[1]=="1"; e.sdfgi_min_cell_size=.1; e.sdfgi_bounce_feedback=1.; e.sdfgi_use_occlusion=a[4]=="1"; R.add_child(W)
	RenderingServer.environment_set_sdfgi_ray_count(4)
	if a[2]=="yard":
		cam.look_at_from_position(Vector3(.6,2.6,5.4),Vector3(-.2,1.,0),Vector3.UP)
		box(R,Vector3(0,-.5,0),Vector3(12,1,12),Vector3(.6,.6,.6)); box(R,Vector3(0,1.5,-2.5),Vector3(6,3,1),Vector3(.7,.7,.7)); box(R,Vector3(-3,1.5,.5),Vector3(1,3,7),Vector3(.7,.12,.08)); box(R,Vector3(1.2,.8,-.6),Vector3(1.2,1.6,1.2),Vector3(.7,.7,.7)); box(R,Vector3(1.2,2.9,-1.),Vector3(3.6,.4,2.),Vector3(.5,.5,.5))
		var l=DirectionalLight3D.new(); l.light_energy=3.; l.shadow_enabled=true; l.shadow_blur=.3; l.directional_shadow_max_distance=20.; l.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL; R.add_child(l); l.look_at_from_position(Vector3(.8,1.4,1.),Vector3.ZERO,Vector3.UP)
	else:
		var t=float(a[3]); cam.look_at_from_position(Vector3(0,1.5,1.7),Vector3(0,1.4,0),Vector3.UP); var c=Vector3(.7,.7,.7); var s=4.
		box(R,Vector3(0,-t/2,0),Vector3(s+2*t,t,s+2*t),c); box(R,Vector3(0,3+t/2,0),Vector3(s+2*t,t,s+2*t),c)
		for k in 2: box(R,Vector3((k*2-1)*(s+t)/2,1.5,0),Vector3(t,3,s+2*t),c); box(R,Vector3(0,1.5,(k*2-1)*(s+t)/2),Vector3(s+2*t,3,t),c)
	for k in 90: await RenderingServer.frame_post_draw
	var im=v.get_texture().get_image(); im.convert(Image.FORMAT_RGBF); var fo=FileAccess.open(a[0],FileAccess.WRITE); fo.store_buffer(im.get_data()); fo.close(); quit()
