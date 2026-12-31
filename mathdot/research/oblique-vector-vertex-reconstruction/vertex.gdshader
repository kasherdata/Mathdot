shader_type spatial;
render_mode cull_disabled;
uniform sampler2D packed_tex : filter_nearest, repeat_disable;
uniform sampler2D normal_tex : filter_nearest, repeat_disable;
uniform sampler2D direct_tex : filter_nearest, repeat_disable;
uniform int bits_per_vertex=12;
uniform int mode=0; // 0 packed + reconstructed smooth normals, 1 packed + oct16 normal, 2 direct float vector, 3 predecoded
uniform vec2 coeff[9];
uniform float height_scale=1.0;
uniform vec2 residual_scale;
uint word(int idx){
	ivec2 p=ivec2(idx%256,idx/256);
	uvec4 b=uvec4(round(texelFetch(packed_tex,p,0)*255.0));
	return b.x|(b.y<<8u)|(b.z<<16u)|(b.w<<24u);
}
uint get_code(ivec2 q){
	if(mode==4||mode==5){
		uvec4 b=uvec4(round(texelFetch(packed_tex,ivec2(q.y,q.x),0)*255.0));
		return (b.x|(b.y<<8u)|(b.z<<16u)|(b.w<<24u))&((1u<<uint(bits_per_vertex))-1u);
	}
	int i=(q.x*129+q.y)*bits_per_vertex;
	int k=i/32;uint off=uint(i%32);
	uint a=word(k)>>off;
	if(off+uint(bits_per_vertex)>32u){
		a|=word(k+1)<<(32u-off);
	}
	return a&((1u<<uint(bits_per_vertex))-1u);
}
float signed_code(uint x,int bits){
	int i=int(x); int b=1<<(bits-1);
	if(i>=b){i-=1<<bits;}
	return float(i)/float(b-1);
}
vec3 point_at(ivec2 q){
	vec2 uv=vec2(q)/128.0;
	vec3 base=vec3(vec2(.44,.38)*(uv-vec2(.5)),0.0);
	if(mode==2){
		return base+texelFetch(direct_tex,ivec2(q.y,q.x),0).rgb;
	}
	uint a=get_code(q);
	float h=signed_code(a&4095u,12)*height_scale;
	float u=uv.x,v=uv.y;
	vec2 xy=coeff[0]+coeff[1]*u+coeff[2]*v+coeff[3]*h+coeff[4]*(h*u)+coeff[5]*(h*v)+coeff[6]*((h*u)*v)+coeff[7]*((h*u)*u)+coeff[8]*((h*v)*v);
	if(bits_per_vertex==20){
		xy+=vec2(signed_code((a>>12u)&15u,4),signed_code((a>>16u)&15u,4))*residual_scale;
	}
	return base+vec3(xy,h);
}
vec3 normal_at(ivec2 q,vec3 p){
	// Six cyclic neighbors for identical diagonal orientation on every authored grid cell.
	// Skip boundary wedges rather than duplicate clamped vertices.
	ivec2 ring[6]=ivec2[6](ivec2(1,0),ivec2(1,1),ivec2(0,1),ivec2(-1,0),ivec2(-1,-1),ivec2(0,-1));
	vec3 e[6];bool valid[6];
	for(int j=0;j<6;j++){
		ivec2 s=q+ring[j];
		valid[j]=all(greaterThanEqual(s,ivec2(0)))&&all(lessThanEqual(s,ivec2(128)));
		e[j]=vec3(0.0);
		if(valid[j]){e[j]=point_at(s)-p;}
	}
	vec3 n=vec3(0.0);
	for(int j=0;j<6;j++){int k=(j+1)%6;if(valid[j]&&valid[k]){n+=cross(e[j],e[k]);}}
	return normalize(n);
}
vec3 oct_normal(ivec2 q){
	vec2 o=texelFetch(normal_tex,ivec2(q.y,q.x),0).rg*2.0-1.0;
	vec3 a=vec3(o,1.0-abs(o.x)-abs(o.y));
	if(a.z<0.0){a.xy=(1.0-abs(a.yx))*mix(vec2(-1.0),vec2(1.0),greaterThanEqual(a.xy,vec2(0.0)));}
	return normalize(a);
}
void vertex(){
	if(mode!=3){
		// Position grid already present on the shared mesh; no dependency on VERTEX_ID or driver vertex reordering.
		ivec2 q=ivec2(round((VERTEX.xy/vec2(.44,.38)+vec2(.5))*128.0));
		vec3 p=point_at(q);VERTEX=p;
		NORMAL=(mode==1||mode==5)?oct_normal(q):normal_at(q,p);
	}
}
void fragment(){
	ALBEDO=vec3(.7,.62,.47);ROUGHNESS=.28;METALLIC=.2;
}
