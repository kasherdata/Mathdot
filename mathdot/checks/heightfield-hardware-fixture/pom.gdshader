shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
uniform sampler2D height_tex : filter_linear, repeat_disable;
uniform float h_min;
uniform float h_max;
varying vec3 world_pos;
void vertex(){world_pos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
float height_at(vec2 uv){return texture(height_tex,(uv*32.0+vec2(0.5))/33.0).r;}
vec3 field(vec2 uv) {
	vec2 p=clamp(uv,vec2(0.0),vec2(1.0))*32.0;
	ivec2 i=min(ivec2(floor(p)),ivec2(31)); vec2 f=p-vec2(i);
	float a=texelFetch(height_tex,i,0).r;
	float b=texelFetch(height_tex,i+ivec2(1,0),0).r-a;
	float c=texelFetch(height_tex,i+ivec2(0,1),0).r-a;
	float d=texelFetch(height_tex,i+ivec2(1,1),0).r-a-b-c;
	return vec3(a+b*f.x+c*f.y+d*f.x*f.y,32.0*(b+d*f.y),32.0*(c+d*f.x));
}
void fragment(){
	vec3 v=normalize(CAMERA_POSITION_WORLD-world_pos);
	if(v.y<=0.0001){discard;}
	vec2 slope=vec2(-v.x,v.z)/v.y;
	float range_h=h_max-h_min;
	vec2 last_uv=UV;float last_t=0.0;float last_f=h_max-height_at(UV);
	vec2 hit=UV;bool found=last_f<=0.0;
	for(int j=1;j<=64;j++){
		if(found){break;}
		float t=range_h*float(j)/64.0;
		vec2 uv=UV+slope*t;
		if(any(lessThan(uv,vec2(0.0)))||any(greaterThan(uv,vec2(1.0)))){break;}
		float f=h_max-t-height_at(uv);
		if(f<=0.0){
			float lo=last_t;float hi=t;
			for(int j2=0;j2<6;j2++){
				float mid=0.5*(lo+hi);vec2 mu=UV+slope*mid;
				if(h_max-mid-height_at(mu)>0.0){lo=mid;}else{hi=mid;}
			}
			hit=UV+slope*(0.5*(lo+hi));found=true;break;
		}
		last_uv=uv;last_t=t;last_f=f;
	}
	if(!found){discard;}
	vec3 q=field(hit);
	NORMAL=normalize(mat3(VIEW_MATRIX)*vec3(-q.y,1.0,q.z));
	ALBEDO=mix(vec3(0.23,0.12,0.065),vec3(0.65,0.39,0.19),clamp(q.x*16.0,0.0,1.0));
	ROUGHNESS=0.62;
}
