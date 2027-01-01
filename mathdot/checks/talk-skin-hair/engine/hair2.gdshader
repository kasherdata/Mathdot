shader_type spatial;
render_mode cull_disabled HAIRMODE;
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform float rough=.3; uniform float gaps=1.; uniform float breakup=.35;
varying vec3 way;
void vertex(){ way=(MODELVIEW_MATRIX*vec4(COLOR.rgb*2.-1.,0.)).xyz; }
void fragment(){
	vec4 t=texture(albedo,UV); vec3 s=normalize(way); s=normalize(s-NORMAL*dot(s,NORMAL));
	const vec3 w=vec3(.3,.6,.1); float k=dot(t.rgb,w)/max(dot(textureLod(albedo,UV,5.).rgb,w),.002); // strand against the hair around it
	ALBEDO=t.rgb; ROUGHNESS=rough; float cave=clamp(pow(k,1.3),.08,1.6);
	AO=mix(1.,min(cave,1.),gaps); AO_LIGHT_AFFECT=1.; SPECULAR=.5*mix(1.,max(cave,1.),gaps);
	BINORMAL=normalize(s+NORMAL*breakup*clamp(k-1.,-1.,1.)); 
	#ifdef CARD
	ALPHA=t.a; ALPHA_HASH_SCALE=1.;
	#endif
}
