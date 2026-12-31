shader_type spatial;
render_mode cull_disabled;
uniform sampler2D fused_tex : filter_nearest, repeat_disable;
uniform vec2 coeff[9];
uniform float height_scale;
uniform vec2 residual_scale;
uniform vec3 axis_x;
uniform vec3 axis_y;
uniform vec3 axis_z;
uniform vec4 chart_bounds[81];
const int pos_bits=20;
const int normal_u_bits=6;
const int normal_v_bits=6;
const int chart_size=16;
const int chart_count=9;
const int chart_type=2;
float signed_code(uint x,int bits){
	int i=int(x);int b=1<<(bits-1);
	if(i>=b){i-=1<<bits;}
	return float(i)/float(b-1);
}
vec3 decode_pos(uint a,vec2 uv){
	float h=signed_code(a&4095u,12)*height_scale;
	float u=uv.x,v=uv.y;
	vec2 xy=coeff[0]+coeff[1]*u+coeff[2]*v+coeff[3]*h+coeff[4]*(h*u)+coeff[5]*(h*v)+coeff[6]*((h*u)*v)+coeff[7]*((h*u)*u)+coeff[8]*((h*v)*v);
	if(pos_bits==20){xy+=vec2(signed_code((a>>12u)&15u,4),signed_code((a>>16u)&15u,4))*residual_scale;}
	return vec3(vec2(.44,.38)*(uv-vec2(.5))+xy,h);
}
vec3 decode_normal(uint code,ivec2 q){
	uint um=(1u<<uint(normal_u_bits))-1u;uint vm=(1u<<uint(normal_v_bits))-1u;
	vec2 d=vec2(float((code>>uint(pos_bits))&um)/float(um),float((code>>uint(pos_bits+normal_u_bits))&vm)/float(vm));
	int i=0;
	if(chart_count>1){i=(q.x/chart_size)*chart_count+q.y/chart_size;}
	vec4 b=chart_bounds[i];
	vec2 z=d*(b.zw-b.xy)+b.xy;
	float rr=dot(z,z);
	vec3 a;
	if(chart_type==2){a=vec3(z*sqrt(max(2.0-rr,0.0)),1.0-rr);}
	else if(chart_type==3){a=vec3(2.0*z,1.0-rr)/(1.0+rr);}
	else{
		a=vec3(z,1.0-abs(z.x)-abs(z.y));
		if(chart_type==0 && a.z<0.0){a.xy=(1.0-abs(a.yx))*mix(vec2(-1.0),vec2(1.0),greaterThanEqual(a.xy,vec2(0.0)));}
	}
	return normalize(axis_x*a.x+axis_y*a.y+axis_z*a.z);
}
void vertex(){
	ivec2 q=ivec2(round((VERTEX.xy/vec2(.44,.38)+vec2(.5))*128.0));
	uvec4 b=uvec4(round(texelFetch(fused_tex,ivec2(q.y,q.x),0)*255.0));
	uint a=b.x|(b.y<<8u)|(b.z<<16u)|(b.w<<24u);
	VERTEX=decode_pos(a,vec2(q)/128.0);
	NORMAL=decode_normal(a,q);
}
void fragment(){ALBEDO=vec3(.7,.62,.47);ROUGHNESS=.28;METALLIC=.2;}
