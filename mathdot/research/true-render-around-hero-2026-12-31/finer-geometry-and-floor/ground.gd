extends SceneTree
# args: mode cam sunres frames out [w h]
func _initialize(): go()
func v(a): return Vector3(a[0],a[2],-a[1])
func go():
	var a=OS.get_cmdline_user_args(); var P=JSON.parse_string(FileAccess.get_file_as_string("/tmp/w/params.json")); var L=P[a[0]]
	var vp=root; vp.use_hdr_2d=true; vp.use_taa=true; vp.msaa_3d=Viewport.MSAA_4X if a.has("msaa") else Viewport.MSAA_DISABLED
	vp.positional_shadow_atlas_size=8192; vp.positional_shadow_atlas_16_bits=false
	vp.set_positional_shadow_atlas_quadrant_subdiv(0,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1);vp.set_positional_shadow_atlas_quadrant_subdiv(1,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4);vp.set_positional_shadow_atlas_quadrant_subdiv(2,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4);vp.set_positional_shadow_atlas_quadrant_subdiv(3,Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4)
	RenderingServer.directional_shadow_atlas_set_size(int(a[2]),false)
	var d=GLTFDocument.new(); var st=GLTFState.new(); print(d.append_from_file("/tmp/w/"+a[1]+".glb",st)); var n=d.generate_scene(st); root.add_child(n)
	for m in n.find_children("*","MeshInstance3D",true,false):
		var ch=m.name.begins_with("Soldier") or m.name.begins_with("Michelle") or m.name.begins_with("Xbot")
		m.gi_mode=GeometryInstance3D.GI_MODE_DYNAMIC if ch else GeometryInstance3D.GI_MODE_STATIC
		print(m.name," ",m.gi_mode)
		for i in m.mesh.get_surface_count():
			var t=m.mesh.surface_get_material(i)
			if t is BaseMaterial3D and L.has('floor') and t.resource_name==P.floormat: t.roughness=L.floor; t.roughness_texture=null; t.metallic=0; t.metallic_texture=null; print('floor ok')
			if t is BaseMaterial3D: t.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; t.cull_mode=BaseMaterial3D.CULL_DISABLED
	var e=Environment.new(); var we=WorldEnvironment.new(); we.environment=e; root.add_child(we)
	var im=Image.new(); im.load("/tmp/w/sky.exr"); im.generate_mipmaps(); var sk=Sky.new(); var pm=PanoramaSkyMaterial.new(); pm.panorama=ImageTexture.create_from_image(im); sk.sky_material=pm; e.sky=sk; e.background_mode=Environment.BG_SKY; e.background_energy_multiplier=L.sky
	e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.tonemap_mode=Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure=.1
	if not a.has("direct"):
		e.sdfgi_enabled=true; e.sdfgi_use_occlusion=a.has('occ'); e.sdfgi_bounce_feedback=.5; e.sdfgi_read_sky_light=true; e.sdfgi_cascades=4; e.sdfgi_min_cell_size=.1; e.sdfgi_y_scale=Environment.SDFGI_Y_SCALE_100_PERCENT
		e.ssao_enabled=true; e.ssil_enabled=true; e.ssr_enabled=true
	else: e.background_energy_multiplier=0
	if L.sun>0:
		var s=DirectionalLight3D.new(); root.add_child(s); s.light_energy=L.sun; s.light_color=Color(L.suncol[0],L.suncol[1],L.suncol[2]).linear_to_srgb(); s.look_at_from_position(Vector3.ZERO,-v(L.get("sundir",P.sundir))); s.shadow_enabled=true; s.light_angular_distance=.53
		s.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL; s.directional_shadow_max_distance=40; s.shadow_normal_bias=1.0; s.shadow_bias=.03
	for q in L.lamps:
		var o=OmniLight3D.new(); root.add_child(o); o.position=v(q.p); o.light_energy=q.e; o.light_color=Color(q.c[0],q.c[1],q.c[2]).linear_to_srgb(); o.omni_range=60; o.omni_attenuation=2; o.light_size=q.r; o.shadow_enabled=true; o.shadow_normal_bias=1; o.shadow_bias=.03
		o.add_to_group("om")
		if q.has("mesh"):
			o.light_specular=0
			var mi=MeshInstance3D.new(); var sm=SphereMesh.new(); sm.radius=q.r; sm.height=2*q.r; mi.mesh=sm; var mt=StandardMaterial3D.new(); mt.albedo_color=Color.BLACK; mt.metallic_specular=0; mt.emission_enabled=true; mt.emission=o.light_color; mt.emission_energy_multiplier=q.e/(q.r*q.r); mi.material_override=mt; mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.gi_mode=GeometryInstance3D.GI_MODE_DISABLED; root.add_child(mi); mi.position=v(q.p)
	var c=Camera3D.new(); root.add_child(c); c.fov=40; c.near=.05; c.far=200
	var D=P.cams.play; var p=deg_to_rad(D[1]); var az=deg_to_rad(P.az); var T=v([P.tx,P.ty,P.tz]); c.look_at_from_position(T+v([cos(p)*cos(az),cos(p)*sin(az),sin(p)])*D[0],T); c.current=true
	c.fov=rad_to_deg(2*atan(tan(deg_to_rad(20))*648.0/1080.0))
	var ground=null; var flatm=null; var rel=null
	for m in n.find_children("Cobble*","MeshInstance3D",true,false): ground=m
	if ground:
		flatm=ground.mesh.surface_get_material(0); rel=ShaderMaterial.new(); rel.shader=load("/tmp/w/g/relief.gdshader") if false else make_relief()
		rel.set_shader_parameter("tcol",flatm.albedo_texture); rel.set_shader_parameter("tnor",flatm.normal_texture); var hi=Image.new(); hi.load("/tmp/w/tx/cob_h.exr"); hi.flip_y(); hi.convert(Image.FORMAT_RF); hi.flip_y(); hi.generate_mipmaps(); rel.set_shader_parameter("thei",ImageTexture.create_from_image(hi))
	vp.scaling_3d_scale=.3
	for f in int(a[3]): await process_frame
	print("warm ",Time.get_ticks_msec())
	vp.scaling_3d_scale=1.0
	for job in a.slice(4): # name:frames:k=v,k=v
		var j=job.split(":"); var o={}
		if j.size()>2:
			for kv in j[2].split(","): var z=kv.split("="); o[z[0]]=float(z[1])
		if ground: ground.material_override=rel if o.get("relief",0)>0 else null; ground.cast_shadow=0 if o.get("relief",0)>0 else 1
		RenderingServer.screen_space_roughness_limiter_set_active(o.get("lim",1)>0,.25,.18)
		e.ssr_enabled=o.get("ssr",1)>0; e.ssr_max_steps=int(o.get("steps",64)); e.ssr_depth_tolerance=o.get("tol",.5); e.ssr_fade_in=o.get("fin",.15); e.ssr_fade_out=o.get("fout",2.0)
		vp.use_taa=o.get("taa",1)>0
		for f in int(j[1]): await process_frame
		await RenderingServer.frame_post_draw
		var g=vp.get_texture().get_image(); g.convert(Image.FORMAT_RGBH); print(job," ",g.save_exr("/tmp/w/out/"+j[0]+".exr")," ",g.get_size()," ",Time.get_ticks_msec())
	quit()
func make_relief():
	var s=Shader.new(); s.code="""shader_type spatial;
render_mode cull_back;
uniform sampler2D tcol:source_color,filter_linear_mipmap_anisotropic,repeat_enable; uniform sampler2D tnor:hint_normal,filter_linear_mipmap_anisotropic,repeat_enable; uniform sampler2D thei:filter_linear_mipmap,repeat_enable;
"""+MathdotShaders.get_include("deep_relief").code+"""
varying vec3 T;varying vec3 B;varying vec3 N2;varying vec3 HIT;varying float LL;
float rl(vec3 hit,vec3 l){ if(l.z<=0.0) return 0.0; float up=1.0-hit.z; vec3 along=vec3(l.xy/max(l.z,.05)*0.015*up,up); vec3 from=hit+along*.02; from.z+=.02; vec3 q=mathdot_relief_ray(thei,from,along,LL); return q.z>=from.z+along.z-.0001?1.0:0.0; }
void fragment(){ vec3 e=normalize(vec3(dot(VIEW,TANGENT),-dot(VIEW,BINORMAL),dot(VIEW,NORMAL))); vec3 hit=vec3(UV,1.0);
 if(!IN_SHADOW_PASS){ hit=mathdot_relief(thei,UV,e,0.015); LIGHT_VERTEX=mathdot_relief_place(VERTEX,UV,VIEW,e,hit,0.015);} vec2 gx=dFdx(UV),gy=dFdy(UV); LL=.5*log2(max(max(dot(gx,gx),dot(gy,gy))*4194304.0,1.0));
 T=TANGENT;B=BINORMAL;N2=NORMAL;HIT=hit; ALBEDO=textureGrad(tcol,hit.xy,gx,gy).rgb; ROUGHNESS=.75; NORMAL_MAP=textureGrad(tnor,hit.xy,gx,gy).rgb; }
void light(){ vec3 l=normalize(vec3(dot(LIGHT,T),-dot(LIGHT,B),dot(LIGHT,N2))); float s=rl(HIT,l); float nl=max(dot(NORMAL,LIGHT),0.0); vec3 h=normalize(LIGHT+VIEW); float nh=max(dot(NORMAL,h),0.0),nv=max(dot(NORMAL,VIEW),1e-3); float a=ROUGHNESS*ROUGHNESS,a2=a*a; float d=nh*nh*(a2-1.0)+1.0; float D=a2/(PI*d*d); float k=a*.5; float G=.25/((nl*(1.0-k)+k)*(nv*(1.0-k)+k)); float F=.04+.96*pow(1.0-max(dot(LIGHT,h),0.0),5.0);
 DIFFUSE_LIGHT+=LIGHT_COLOR*ATTENUATION*s*nl/PI; SPECULAR_LIGHT+=LIGHT_COLOR*ATTENUATION*s*nl*D*G*F; }
"""
	return s
