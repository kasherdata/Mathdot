shader_type spatial;
render_mode cull_disabled;
uniform sampler2D direct_tex : filter_nearest, repeat_disable;
uniform vec3 vector_scale;
float signed16(uint x){int a=int(x);if(a>=32768){a-=65536;}return float(a)/32767.0;}
void vertex(){
	ivec2 q=ivec2(round((VERTEX.xy/vec2(.44,.38)+vec2(.5))*128.0));
	uvec4 a=uvec4(round(texelFetch(direct_tex,ivec2(q.y,q.x),0)*65535.0));
	VERTEX=vec3(vec2(.44,.38)*(vec2(q)/128.0-vec2(.5)),0.0)+vec3(signed16(a.x),signed16(a.y),signed16(a.z))*vector_scale;
	vec2 o=vec2(float(a.w&255u),float(a.w>>8u))/255.0*2.0-1.0;
	vec3 n=vec3(o,1.0-abs(o.x)-abs(o.y));
	if(n.z<0.0){n.xy=(1.0-abs(n.yx))*mix(vec2(-1.0),vec2(1.0),greaterThanEqual(n.xy,vec2(0.0)));}
	NORMAL=normalize(n);
}
void fragment(){ALBEDO=vec3(.7,.62,.47);ROUGHNESS=.28;METALLIC=.2;}
