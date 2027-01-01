extends SceneTree
# key=value args. scene= mode= out= frames= occ= fb= ssao= ssil= ssr= taa= sdfgi= linearcol=
func _initialize(): go()
func v(a): return Vector3(a[0],a[2],-a[1])
func go():
	var a={}
	for s in OS.get_cmdline_user_args():
		var kv=s.split("=",true,1); a[kv[0]]=kv[1]
	var P=JSON.parse_string(FileAccess.get_file_as_string("/tmp/w/params.json")); var L=P[a.mode]
	var vp=root; vp.use_hdr_2d=true; vp.use_taa=a.get("taa","1")=="1"
	vp.positional_shadow_atlas_size=4096; vp.positional_shadow_atlas_16_bits=false
	RenderingServer.directional_shadow_atlas_set_size(int(a.get("shadow","8192")),false)
	var d=GLTFDocument.new(); var st=GLTFState.new(); d.append_from_file("/tmp/w/"+a.get("scene","scene")+".glb",st); var n=d.generate_scene(st); root.add_child(n)
	for m in n.find_children("*","MeshInstance3D",true,false):
		var ch=m.name.begins_with("Soldier") or m.name.begins_with("Michelle") or m.name.begins_with("Xbot")
		m.gi_mode=GeometryInstance3D.GI_MODE_DYNAMIC if ch else GeometryInstance3D.GI_MODE_STATIC
		for i in m.mesh.get_surface_count():
			var t=m.mesh.surface_get_material(i)
			if t is BaseMaterial3D:
				t.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; t.cull_mode=BaseMaterial3D.CULL_DISABLED
				if a.has("clay"):
					t.albedo_texture=null; t.albedo_color=Color(.5,.5,.5).linear_to_srgb(); t.metallic=0; t.metallic_texture=null; t.metallic_specular=0; t.roughness=1; t.roughness_texture=null; t.normal_enabled=false; t.ao_enabled=false; t.emission_enabled=false; t.transparency=0
	var e=Environment.new(); var we=WorldEnvironment.new(); we.environment=e; root.add_child(we)
	var im=Image.new(); im.load("/tmp/w/sky.exr"); im.generate_mipmaps(); var sk=Sky.new(); var pm=PanoramaSkyMaterial.new(); pm.panorama=ImageTexture.create_from_image(im); sk.sky_material=pm; e.sky=sk; e.background_mode=Environment.BG_SKY; e.background_energy_multiplier=L.sky
	e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.tonemap_mode=Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure=.1
	if a.get("sdfgi","1")=="1":
		e.sdfgi_enabled=true; e.sdfgi_use_occlusion=a.get("occ","0")=="1"; e.sdfgi_bounce_feedback=float(a.get("fb",".5")); e.sdfgi_read_sky_light=true; e.sdfgi_cascades=4; e.sdfgi_min_cell_size=.1; e.sdfgi_y_scale=Environment.SDFGI_Y_SCALE_100_PERCENT
	e.ssao_enabled=a.get("ssao","1")=="1"; e.ssil_enabled=a.get("ssil","1")=="1"; e.ssr_enabled=a.get("ssr","1")=="1"
	if L.sun>0:
		var s=DirectionalLight3D.new(); root.add_child(s); s.light_energy=L.sun; s.light_color=Color(L.suncol[0],L.suncol[1],L.suncol[2]).linear_to_srgb(); s.look_at_from_position(Vector3.ZERO,-v(L.get("sundir",P.sundir))); s.shadow_enabled=true; s.light_angular_distance=.53
		s.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL; s.directional_shadow_max_distance=40; s.shadow_normal_bias=1.0; s.shadow_bias=.03
	var c=Camera3D.new(); root.add_child(c); c.near=.05; c.far=200
	var D=P.cams[a.get("cam","play")]; var p=deg_to_rad(D[1]); var az=deg_to_rad(P.az); var T=v([P.tx,P.ty,P.tz]); c.look_at_from_position(T+v([cos(p)*cos(az),cos(p)*sin(az),sin(p)])*D[0],T); c.current=true
	c.fov=rad_to_deg(2*atan(tan(deg_to_rad(20))*648.0/1080.0))
	if a.has("debug"): vp.debug_draw=int(a.debug)
	var w=int(a.get("warm","40"))
	if w: vp.scaling_3d_scale=.3
	for f in w: await process_frame
	vp.scaling_3d_scale=1.0
	for f in int(a.get("frames","16")): await process_frame
	await RenderingServer.frame_post_draw
	var g=vp.get_texture().get_image(); g.convert(Image.FORMAT_RGBH); print(a.out," ",g.save_exr("/tmp/w/out/"+a.out+".exr")," ",g.get_size()," ",Time.get_ticks_msec())
	quit()
