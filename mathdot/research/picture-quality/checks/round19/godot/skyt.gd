extends SceneTree
# args: out, sun elevation in degrees, kind (table or physical)
var a=OS.get_cmdline_user_args()
func _initialize():
	var v=SubViewport.new(); v.size=Vector2i(480,270); v.use_hdr_2d=true; v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	var cam=Camera3D.new(); cam.fov=70; v.add_child(cam); cam.look_at_from_position(Vector3.ZERO,Vector3(.55,.62,-1))
	var W=WorldEnvironment.new(); var e=Environment.new(); W.environment=e; e.background_mode=Environment.BG_SKY; e.sky=Sky.new()
	var s=deg_to_rad(float(a[1])); var d=Vector3(0,sin(s),-cos(s))
	if a[2]=="table":
		var m=ShaderMaterial.new(); m.shader=load("res://clear_sky.gdshader"); load("res://sky.gd").apply(m,d); m.set_shader_parameter("exposure",1.); e.sky.sky_material=m
	else: e.sky.sky_material=PhysicalSkyMaterial.new(); e.sky.sky_material.use_debanding=false
	var l=DirectionalLight3D.new(); l.light_angular_distance=0.; v.add_child(l); l.look_at_from_position(Vector3.ZERO,-d,Vector3.UP if absf(d.y)<.99 else Vector3.RIGHT); v.add_child(W)
	for k in 4: await RenderingServer.frame_post_draw
	var im=v.get_texture().get_image(); im.convert(Image.FORMAT_RGBF); var fo=FileAccess.open(a[0],FileAccess.WRITE); fo.store_buffer(im.get_data()); fo.close(); quit()
