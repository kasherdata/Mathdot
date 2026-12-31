shader_type spatial;
render_mode cull_disabled,diffuse_lambert,specular_schlick_ggx,specular_occlusion_disabled,ambient_light_disabled,fog_disabled;
uniform sampler2D mask_tex : filter_linear_mipmap,repeat_enable;
uniform vec3 c0;
uniform vec3 c1;
uniform float m0;
uniform float m1;
uniform float r0;
uniform float r1;
uniform float phase;
uniform float lod;
uniform int mode;
void fragment(){
	vec2 xy=FRAGCOORD.xy/128.0;
	float p=textureLod(mask_tex,xy*2.0+vec2(phase,phase*0.5),lod).r;
	if(mode==1){p=0.0;}
	else if(mode==2){p=1.0;}
	ALBEDO=mix(c0,c1,p);
	METALLIC=mix(m0,m1,p);
	ROUGHNESS=mix(r0,r1,p);
	SPECULAR=0.5;
}
