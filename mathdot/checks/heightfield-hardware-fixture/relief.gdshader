shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
uniform sampler2D height_tex : filter_linear, repeat_disable;
vec3 field(vec2 uv) {
	vec2 p=clamp(uv,vec2(0.0),vec2(1.0))*32.0;
	ivec2 i=min(ivec2(floor(p)),ivec2(31)); vec2 f=p-vec2(i);
	float a=texelFetch(height_tex,i,0).r;
	float b=texelFetch(height_tex,i+ivec2(1,0),0).r-a;
	float c=texelFetch(height_tex,i+ivec2(0,1),0).r-a;
	float d=texelFetch(height_tex,i+ivec2(1,1),0).r-a-b-c;
	return vec3(a+b*f.x+c*f.y+d*f.x*f.y,32.0*(b+d*f.y),32.0*(c+d*f.x));
}
void fragment() {
	vec3 q=field(UV);
	NORMAL=normalize(mat3(VIEW_MATRIX)*vec3(-q.y,1.0,q.z));
	ALBEDO=mix(vec3(0.23,0.12,0.065),vec3(0.65,0.39,0.19),clamp(q.x*16.0,0.0,1.0));
	ROUGHNESS=0.62;
}
