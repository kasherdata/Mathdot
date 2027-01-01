extends SceneTree
# args as key=value: light=day|lamp skin=none|godot|new hair=godot|new|none eyes=paint|new frames out
var a={}
func _initialize(): go()
func v(q): return Vector3(q[0],q[2],-q[1])
func col(c): return Color(c[0],c[1],c[2]).linear_to_srgb()
func tex(p,srgb=true):
	var i=Image.load_from_file("/tmp/w/"+p); i.generate_mipmaps(not srgb and p.ends_with("_n.png")); return ImageTexture.create_from_image(i)
func sh(code,par={}):
	var s=Shader.new(); s.code=code; var m=ShaderMaterial.new(); m.shader=s
	for k in par: m.set_shader_parameter(k,par[k])
	return m
func f(p): return FileAccess.get_file_as_string("/tmp/w/g/"+p)
func has_opt(k): return a.get(k,"0")!="0"
func go():
	for s in OS.get_cmdline_user_args(): var kv=s.split("=",true,1); a[kv[0]]=kv[1]
	var P=JSON.parse_string(FileAccess.get_file_as_string("/tmp/w/params.json")); var L=P[a.light]; var vp=root
	if a.get("only","")=="sun": L.sky=0.0
	if a.get("only","")=="sky": L.sun=0; L.lamps=[]
	vp.use_hdr_2d=true; vp.use_taa=true; vp.positional_shadow_atlas_size=int(a.get("atlas","8192")); vp.positional_shadow_atlas_16_bits=false; vp.mesh_lod_threshold=float(a.get("lod","1"))
	vp.set_positional_shadow_atlas_quadrant_subdiv(0,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1);vp.set_positional_shadow_atlas_quadrant_subdiv(1,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1)
	if has_opt("sub4"): vp.set_positional_shadow_atlas_quadrant_subdiv(0,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4);vp.set_positional_shadow_atlas_quadrant_subdiv(1,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4)
	RenderingServer.directional_shadow_atlas_set_size(int(a.get("sunmap","8192")),false)
	var d=GLTFDocument.new(); var st=GLTFState.new(); d.append_from_file("/tmp/w/char.glb",st); var n=d.generate_scene(st); root.add_child(n)
	var skin=a.get("skin","godot"); var hair=a.get("hair","godot"); var eyes=a.get("eyes","paint")
	for m in n.find_children("*","MeshInstance3D",true,false):
		if has_opt("dbl"): m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		var k=String(m.name); var t=m.mesh.surface_get_material(0); t.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; t.roughness={"cloth":.75,"pearl":.2,"inner":.4,"skin":1.0}.get(k,.45); if t.roughness_texture and k!="skin": t.roughness_texture=null
		match k:
			"skin":
				if a.has("skinshader"):
					m.material_override=sh(f(a.skinshader),{"albedo":tex("head_c.png"),"nrm":tex("head_n.png",false),"orm":tex("head_orm.png",false)})
				else:
					t.subsurf_scatter_enabled=skin!="none"; t.subsurf_scatter_skin_mode=true; t.subsurf_scatter_strength=float(a.get("strength","1")); t.subsurf_scatter_transmittance_enabled=skin!="none" and not has_opt("notrans"); t.subsurf_scatter_transmittance_depth=float(a.get("depth","0.1"))
				if a.has("albtex") and "albedo_texture" in t: t.albedo_texture=tex(a.albtex)
				if has_opt("nonormal") and "normal_enabled" in t: t.normal_enabled=false
				if has_opt("white") and "albedo_texture" in t: t.albedo_texture=null; t.albedo_color=Color(.6,.45,.35)
				if a.has("spec") and "metallic_specular" in t: t.metallic_specular=float(a.spec)
			"hair","cards":
				if hair=="none" and has_opt("hairshadow"): m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
				elif hair=="none" or hair=="strands": m.visible=false
				t.cull_mode=BaseMaterial3D.CULL_DISABLED
				if k=="cards":
					t.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; t.alpha_scissor_threshold=.4
				var df=("#define CARD\n" if k=="cards" else "")+("#define NEW\n#define HASH\n" if hair=="new" else "")
				var code=f(a.get("hairshader","hairshade.gdshader")).replace("HAIRMODE",", specular_hair" if hair=="new" else "").replace("uniform sampler2D albedo",df+"uniform sampler2D albedo")
				m.material_override=sh(code,{"albedo":tex(("card" if k=="cards" else "head")+"_c.png"),"flow":tex(("card" if k=="cards" else "head")+"_flow.png",false),"rough":.3 if hair=="new" else .4})
			"lash": t.cull_mode=BaseMaterial3D.CULL_DISABLED; t.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_HASH if hair!="godot" else BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; t.alpha_scissor_threshold=.35
			"eyepaint": 
				t.roughness=.08; m.visible=eyes=="paint"
	if eyes=="new":
		var e=ClassDB.instantiate("MathdotEyeMaterial"); e.set("eye_radius",.0151); e.set("iris_texture",tex("iris.png")); e.set("iris_color",Color.WHITE); e.set("pupil_size",.3333); e.set("iris_size",.36); e.set("cornea_bulge",.55); e.set("sclera_color",Color(.74,.70,.67))
		if has_opt("lids"):
			await process_frame
			var E=Node3D.new(); root.add_child(E); E.position=Vector3(-.0302,1.6127,.0297)
			var t0=Time.get_ticks_msec(); var L2=load("/tmp/w/fit_lids.gd").fit(n.find_child("skin",true,false),E,.0151); print("LIDS ",L2," ms ",Time.get_ticks_msec()-t0)
			E.position.x=.0302; print("LIDS other ",load("/tmp/w/fit_lids.gd").fit(n.find_child("skin",true,false),E,.0151))
			var R2=load("/tmp/w/fit_lids.gd").fit(n.find_child("skin",true,false),E,.0151); e=[e,e.duplicate()]
			for z in L2.settings: e[0].set(z,L2.settings[z]); e[1].set(z,R2.settings[z])
			for z in e: z.set("lid_shadow",float(a.lids)); z.set("lid_turn",Quaternion.from_euler(Vector3(0,deg_to_rad(float(a.get("turn","0"))),0)) if not has_opt("noturn") else Quaternion.IDENTITY)
		var b=SphereMesh.new(); b.radius=.0151; b.height=.0302; b.radial_segments=128; b.rings=64
		for x in [-.0302,.0302]: var q=MeshInstance3D.new(); q.mesh=b; q.material_override=e if not e is Array else e[int(x>0)]; q.position=Vector3(x,1.6127,.0297); q.rotation.y=deg_to_rad(float(a.get('turn','0'))); root.add_child(q)
	if hair=="strands": strands()
	var e=Environment.new(); var we=WorldEnvironment.new(); we.environment=e; root.add_child(we)
	var im=Image.new(); im.load("/tmp/w/sky.exr"); im.generate_mipmaps(); var sk=Sky.new(); var pm=PanoramaSkyMaterial.new(); pm.panorama=ImageTexture.create_from_image(im); sk.sky_material=pm; e.sky=sk; e.background_mode=Environment.BG_SKY; e.background_energy_multiplier=L.sky; e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.tonemap_mode=Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure=.1
	if not has_opt("noao"): e.ssao_enabled=true; e.ssao_radius=float(a.get("aor","0.12")); e.ssao_intensity=2.0; e.ssil_enabled=true; e.ssil_radius=.3
	if L.sun>0:
		var s=DirectionalLight3D.new(); root.add_child(s); s.light_energy=L.sun; s.light_color=col(L.suncol); s.look_at_from_position(Vector3.ZERO,-v(L.sundir)); s.shadow_enabled=true; s.light_angular_distance=.53; s.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL; s.directional_shadow_max_distance=3.0; s.shadow_normal_bias=.3; s.shadow_bias=.01
	if a.has("lampi"): L.lamps=[L.lamps[int(a.lampi)]]
	if has_opt("box"): var bm=BoxMesh.new(); bm.size=Vector3(.5,.5,.02); var bi=MeshInstance3D.new(); bi.mesh=bm; bi.position=v([0,.4,1.66]); root.add_child(bi)
	for q in L.lamps:
		var o=SpotLight3D.new() if has_opt("spot") else OmniLight3D.new(); root.add_child(o); o.position=v(q.p); o.light_energy=q.e; o.light_color=col(q.c)
		if has_opt("spot"): o.spot_range=40; o.spot_attenuation=2; o.spot_angle=30; o.look_at_from_position(v(q.p),v([0,.03,1.6]))
		else: o.omni_range=float(a.get("range","40")); o.omni_shadow_mode=int(a.get("cube","1")); o.omni_attenuation=2
		o.light_size=0.0 if has_opt("hard") else q.r; o.shadow_enabled=not has_opt("noshadow"); o.shadow_normal_bias=float(a.get("nb",".3")); o.shadow_bias=float(a.get("bias",".01"))
	if a.has("cam"): var q=JSON.parse_string(a.cam); for z in q: P.cam[z]=q[z]
	var K=P.cam; var y=deg_to_rad(K.yaw); var p=deg_to_rad(K.pitch); var c=Camera3D.new(); root.add_child(c); c.fov=K.fov; c.near=.05; c.far=50; var T=v(K.t); c.look_at_from_position(T+v([sin(y)*cos(p),-cos(y)*cos(p),sin(p)])*K.dist,T); c.current=true
	if has_opt("msaa"): vp.use_taa=false; vp.msaa_3d=Viewport.MSAA_4X
	if has_opt("fsr"): vp.use_taa=false; vp.scaling_3d_mode=Viewport.SCALING_3D_MODE_FSR2
	if has_opt("noaa"): vp.use_taa=false
	vp.scaling_3d_scale=float(a.get("scale","1"))
	for i in int(a.get("frames","20")): await process_frame
	await RenderingServer.frame_post_draw
	var g=vp.get_texture().get_image(); g.convert(Image.FORMAT_RGBH); print(a.out," ",g.save_exr("/tmp/w/out/"+a.out+".exr")," ",g.get_size()," ",Time.get_ticks_msec())
	quit()
func hairmode():
	return ClassDB.class_get_integer_constant("BaseMaterial3D","SPECULAR_HAIR")
func strands():
	var b=func(n): return FileAccess.get_file_as_bytes("/tmp/w/rib_"+n+".bin")
	var A=[]; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX]=b.call("v").to_vector3_array(); A[Mesh.ARRAY_NORMAL]=b.call("n").to_vector3_array(); A[Mesh.ARRAY_CUSTOM0]=b.call("t").to_float32_array(); A[Mesh.ARRAY_COLOR]=b.call("c").to_color_array(); A[Mesh.ARRAY_INDEX]=b.call("i").to_int32_array()
	var m=ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A,[],{},Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT); var q=MeshInstance3D.new(); q.mesh=m; q.material_override=sh(f(a.get("strandshader","strand.gdshader")),{"rough":float(a.get("rough",".3")),"radius":float(a.get("rad",".00005")),"px":float(a.get("px","1")),"deep":float(a.get("deep",".003")),"lift":float(a.get("lift","1")),"sink":float(a.get("sink",".003"))}); root.add_child(q)
	if a.has("nocast"): q.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var c=root.find_child("hair",true,false); c.visible=true; c.material_override=sh("shader_type spatial; void vertex(){VERTEX-=NORMAL*.011;} void fragment(){ALBEDO=vec3(.05,.028,.015);ROUGHNESS=.9;SPECULAR=.1;}")
