shader_type spatial;
render_mode cull_disabled, specular_hair, skip_vertex_transform;
uniform float rough=.3; uniform float radius=.00005; uniform float px=1.; uniform float deep=.003; uniform float lift=1.; uniform float sink=.003; // px: smallest width in pixels
varying vec3 way; varying float cover;
void vertex(){
	vec3 p=(MODELVIEW_MATRIX*vec4(VERTEX,1.)).xyz; way=(MODELVIEW_MATRIX*vec4(CUSTOM0.xyz,0.)).xyz; float half_w=radius*abs(CUSTOM0.w);
	bool persp=PROJECTION_MATRIX[2][3]!=0.; float one=2./(abs(PROJECTION_MATRIX[1][1])*VIEWPORT_SIZE.y)*(persp?-p.z:1.)*.5*px;
	float w=IN_SHADOW_PASS?half_w*2.:max(half_w,one); cover=IN_SHADOW_PASS?1.:half_w/w;
	if(IN_SHADOW_PASS) p-=normalize((MODELVIEW_MATRIX*vec4(NORMAL,0.)).xyz)*sink;
	vec3 side=normalize(cross(way,persp?-p:vec3(0,0,1))+vec3(1e-6)); p+=side*w*sign(CUSTOM0.w); VERTEX=p; NORMAL=normalize((MODELVIEW_MATRIX*vec4(NORMAL,0.)).xyz); POSITION=PROJECTION_MATRIX*vec4(p,1.); 
}
void fragment(){ ALBEDO=COLOR.rgb*COLOR.rgb*(COLOR.rgb*.305306+.682171)+COLOR.rgb*.012523; ALBEDO*=lift; BACKLIGHT_DEPTH=deep; ROUGHNESS=rough; BINORMAL=normalize(way); ALPHA=cover; ALPHA_HASH_SCALE=1.; }
