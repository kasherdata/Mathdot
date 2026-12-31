shader_type spatial;
render_mode cull_disabled HAIRMODE;
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D flow : filter_linear_mipmap_anisotropic;
uniform float rough=.4; uniform float cut=0.; uniform vec4 tune=vec4(1.);
varying vec3 way;
void vertex(){ way=(MODELVIEW_MATRIX*vec4(COLOR.rgb*2.-1.,0.)).xyz; }
void fragment(){
	vec4 t=texture(albedo,UV); vec3 f=texture(flow,UV).rgb; ALBEDO=t.rgb*tune.x; ROUGHNESS=rough;
	vec3 s=normalize(way); s=normalize(s-NORMAL*dot(s,NORMAL)); // along the strands
	#ifdef CARD
	#ifdef HASH
	ALPHA=t.a; ALPHA_HASH_SCALE=1.;
	#else
	ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=.4;
	#endif
	#endif
	#ifdef NEW
	BINORMAL=normalize(s+NORMAL*.1*(f.z-.5)*2.);
	#else
	TANGENT=normalize(cross(s,NORMAL)); BINORMAL=s; ANISOTROPY=.8;
	#endif
}
