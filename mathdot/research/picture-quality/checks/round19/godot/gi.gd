extends SceneTree
# A white ball that receives live bounced light but does not block any. args: out, surroundings, gi (1 or 0), rays 0..6
var a=OS.get_cmdline_user_args()
func sky(d):
	if a[1]=="white": return Color(1,1,1)
	if a[1]=="above": return Color(1,1,1) if d.y>0 else Color(.1,.1,.1)
	if a[1]=="side": var s=exp(3*(d.x-1))+.05; return Color(s,s,s)
	if a[1]=="glow": var s=exp(6*(d.y-1))+.05; return Color(s,s,s)
	if a[1]=="patch": var s=1.1 if d.dot(Vector3(.3,.52,.8).normalized())>cos(.698) else .1; return Color(s,s,s)
	return Color(0,0,0)
func _initialize():
	var H=12. if a[1]=="floor" else 0.
	var v=SubViewport.new(); v.size=Vector2i(256,256); v.use_hdr_2d=true; v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	var cam=Camera3D.new(); cam.projection=Camera3D.PROJECTION_ORTHOGONAL; cam.size=2.2; cam.far=50; v.add_child(cam); cam.look_at_from_position(Vector3(3,2+H,5),Vector3(0,.4+H,0))
	var R=Node3D.new(); v.add_child(R)
	var m=StandardMaterial3D.new(); m.albedo_color=Color.WHITE; m.metallic_specular=0.; m.roughness=1.
	var b=MeshInstance3D.new(); b.mesh=SphereMesh.new(); b.mesh.radius=1.; b.mesh.height=2.; b.mesh.radial_segments=96; b.mesh.rings=48; b.material_override=m; b.gi_mode=GeometryInstance3D.GI_MODE_DISABLED; b.position=Vector3(0,.4+H,0); b.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; R.add_child(b)
	var W=WorldEnvironment.new(); var e=Environment.new(); W.environment=e; e.background_mode=Environment.BG_SKY; e.sky=Sky.new(); e.sky.radiance_size=Sky.RADIANCE_SIZE_256
	var im=Image.create(256,128,false,Image.FORMAT_RGBF)
	for y in 128:
		for x in 256:
			var t=(y+.5)/128*PI; var p=((x+.5)/256-.5)*TAU; im.set_pixel(x,y,sky(Vector3(sin(t)*sin(p),cos(t),-sin(t)*cos(p))))
	var pm=PanoramaSkyMaterial.new(); pm.panorama=ImageTexture.create_from_image(im); e.sky.sky_material=pm; e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	RenderingServer.environment_set_sdfgi_ray_count(int(a[3])); e.sdfgi_enabled=a[2]=="1"; e.sdfgi_use_occlusion=false; e.sdfgi_energy=1.; e.sdfgi_min_cell_size=.2; R.add_child(W)
	if a[1]=="floor":
		var f=MeshInstance3D.new(); f.mesh=BoxMesh.new(); f.mesh.size=Vector3(200,1,200); f.position=Vector3(0,-1.5,0); var fm=StandardMaterial3D.new(); fm.albedo_color=Color(.735,.735,.735); fm.metallic_specular=0.; fm.roughness=1.; f.material_override=fm; f.gi_mode=GeometryInstance3D.GI_MODE_STATIC; R.add_child(f)
		var l=DirectionalLight3D.new(); l.rotation_degrees=Vector3(-60,30,0); l.light_energy=2.3094; l.light_cull_mask=0xFFFFFFFF; R.add_child(l); b.layers=2; l.light_cull_mask=1; e.sdfgi_bounce_feedback=0.
	for k in 75 if a[2]=="1" else 12: await RenderingServer.frame_post_draw
	im=v.get_texture().get_image(); im.convert(Image.FORMAT_RF); var fo=FileAccess.open(a[0],FileAccess.WRITE); fo.store_buffer(im.get_data()); fo.close(); quit()
