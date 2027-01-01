shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D mask_tex : filter_linear_mipmap,repeat_enable;
uniform sampler2D wrong_mask : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D env_tex : filter_linear_mipmap,repeat_enable;
uniform vec3 c0;
uniform vec3 c1;
uniform float m0;
uniform float m1;
uniform float r0;
uniform float r1;
uniform float phase;
uniform float lod;
uniform int mode;
const float J_PI=3.14159265358979323846;
vec3 shade_class(vec3 c,float m,float r,vec2 screen_uv) {
	vec3 v=normalize(vec3(0.9*(2.0*screen_uv.x-1.0),0.45*(2.0*screen_uv.y-1.0),1.0));
	vec3 l=normalize(vec3(0.3,0.1,1.0));
	vec3 h=normalize(v+l);
	float nv=v.z,nl=l.z,nh=h.z,vh=max(dot(v,h),0.0);
	float al=r*r, a2=al*al;
	float z=nh*nh*(a2-1.0)+1.0;
	float d=a2/(J_PI*z*z);
	float gv=nl*sqrt(nv*nv*(1.0-a2)+a2);
	float gl=nv*sqrt(nl*nl*(1.0-a2)+a2);
	float vis=0.5/max(gv+gl,0.000001);
	vec3 f0=mix(vec3(0.04),c,m);
	vec3 f=mix(f0,vec3(1.0),pow(1.0-vh,5.0));
	vec3 diffuse=c*(1.0-m);
	// Explicit synthetic roughness-indexed environment map, not native sky/probe.
	vec3 re=textureLod(env_tex,screen_uv,r*3.0).rgb;
	return (diffuse/J_PI+f*d*vis)*nl*0.025+0.12*diffuse+f0*re;
}
void fragment(){
	vec2 xy=FRAGCOORD.xy/128.0;
	vec2 uv=xy*2.0+vec2(phase,phase*0.5);
	float p=textureLod(mask_tex,uv,lod).r;
	if(mode==0){ALBEDO=vec3(p);}
	else if(mode==1){ALBEDO=shade_class(c0,m0,r0,xy);}
	else if(mode==2){ALBEDO=shade_class(c1,m1,r1,xy);}
	else if(mode==3){ALBEDO=shade_class(mix(c0,c1,p),mix(m0,m1,p),mix(r0,r1,p),xy);}
	else if(mode==4){ALBEDO=mix(shade_class(c0,m0,r0,xy),shade_class(c1,m1,r1,xy),p);}
	else if(mode==5){float rr=mix(r0,r1,p);ALBEDO=mix(shade_class(c0,m0,rr,xy),shade_class(c1,m1,rr,xy),p);}
	else if(mode==6){float q=textureLod(wrong_mask,uv,lod).r;ALBEDO=mix(shade_class(c0,m0,r0,xy),shade_class(c1,m1,r1,xy),q);}
	else{ALBEDO=vec3(0.125,0.5,0.875);}
}
