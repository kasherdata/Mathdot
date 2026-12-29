shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform vec4 full_terms[12];
uniform int full_count = 0;
uniform vec2 quadrature[32]; // node relative to pixel center in [-.5,.5], weight sum=1
uniform int quadrature_count = 8;
uniform vec2 slope = vec2(0.0);
uniform vec2 uv_scale = vec2(0.65);
uniform vec2 uv_offset = vec2(0.17,0.29);
uniform float depth = 3.0;
uniform float tan_half_fov=0.57735026919;
uniform float size_px=384.0;
float point_sample(vec2 uv) {
	vec2 p=fract(uv);
	float v=0.5;
	for(int i=0;i<12;i++) {
		if(i>=full_count) {break;}
		vec4 t=full_terms[i];
		v+=t.z*cos(TAU*dot(t.xy,p)+t.w);
	}
	return v;
}
void fragment() {
	// Independent, direct numerical integration over the exact rational map.
	// No dFdx, candidate UV, sinc, coefficient selection or affine approximation.
	float total=0.0;
	for(int y=0;y<32;y++) {
		if(y>=quadrature_count){break;}
		vec2 qy=quadrature[y];
		for(int x=0;x<32;x++) {
			if(x>=quadrature_count){break;}
			vec2 qx=quadrature[x];
			vec2 screen=SCREEN_UV+vec2(qx.x,qy.x)/size_px;
			vec2 ray_xy=tan_half_fov*vec2(2.0*screen.x-1.0,1.0-2.0*screen.y);
			float D=1.0+dot(slope,ray_xy);
			vec2 uv=uv_offset+uv_scale*depth*ray_xy/D;
			total+=qx.y*qy.y*point_sample(uv);
		}
	}
	ALBEDO=vec3(0.10,0.12,0.14)+total*vec3(0.65,0.42,0.31);
}
