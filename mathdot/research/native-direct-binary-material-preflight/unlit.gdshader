shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D mask_tex : filter_linear_mipmap,repeat_enable;
uniform float phase;
uniform float lod;
uniform int mode;
void fragment(){
	vec2 xy=FRAGCOORD.xy/128.0;
	float p=textureLod(mask_tex,xy*2.0+vec2(phase,phase*0.5),lod).r;
	ALBEDO=mode==0?vec3(p):vec3(.125,.5,.875);
}
