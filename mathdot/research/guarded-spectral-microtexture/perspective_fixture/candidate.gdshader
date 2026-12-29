shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform sampler2D tri_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D aniso_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 coefficients[8];
uniform int term_count = 0;
uniform bool asset_eligible = false;
uniform float offline_bound = 0.0;
uniform vec2 slope = vec2(0.0);
uniform vec2 uv_scale = vec2(0.65);
uniform vec2 uv_offset = vec2(0.17,0.29);
uniform float depth = 3.0;
uniform float tan_half_fov = 0.57735026919;
uniform float size_px = 384.0;
uniform int mode = 0;

vec3 material_tint(float v) {
	return vec3(0.10,0.12,0.14) + v*vec3(0.65,0.42,0.31);
}
float safe_sinc(float x) {
	if (abs(x) < 0.001) {
		return 1.0-x*x/6.0;
	}
	return sin(x)/x;
}
void fragment() {
	vec2 ray_xy = tan_half_fov*vec2(2.0*SCREEN_UV.x-1.0,1.0-2.0*SCREEN_UV.y);
	float D = 1.0+dot(slope,ray_xy);
	float step_px = 2.0*tan_half_fov/size_px;
	vec2 dd = vec2(slope.x*step_px,-slope.y*step_px);
	// D>0 for all fixed fixture projected planes. Nonpositive is refused.
	float safe_D = max(D,0.000001);
	vec2 rel = uv_scale*depth*ray_xy/safe_D;
	vec2 center = uv_offset+rel;
	vec2 g = dd/safe_D;
	vec2 jx = vec2(uv_scale.x*depth*step_px/safe_D,0.0)-rel*g.x;
	vec2 jy = vec2(0.0,-uv_scale.y*depth*step_px/safe_D)-rel*g.y;
	vec2 observed_x = dFdx(UV);
	vec2 observed_y = dFdy(UV);
	// Default derivatives may be fine or coarse across the neighboring 2x2 quad.
	// Bound the possible Jacobian variation in the surrounding +/-1 texel box.
	float R = abs(g.x)+abs(g.y);
	float one_minus_R = max(1.0-R,0.000001);
	float jtotal = length(jx)+length(jy);
	float derivative_bound_x = length(jx)*R/one_minus_R + jtotal*abs(g.x)/(one_minus_R*one_minus_R);
	float derivative_bound_y = length(jy)*R/one_minus_R + jtotal*abs(g.y)/(one_minus_R*one_minus_R);
	bool derivative_ok = D>0.0 && R<0.5 &&
		length(observed_x-jx)<=derivative_bound_x+0.00005 &&
		length(observed_y-jy)<=derivative_bound_y+0.00005;
	float rho = 0.5*R;
	float bound = offline_bound;
	// Exact real-arithmetic phase-error bound for a pixel's projective footprint.
	for (int i=0; i<8; i++) {
		if (i>=term_count) { break; }
		vec4 t=coefficients[i];
		float A=0.5*(abs(dot(t.xy,jx))+abs(dot(t.xy,jy)));
		float phase_deviation=TAU*(A*rho/max(1.0-rho,0.000001)+abs(dot(t.xy,UV-center)));
		bound += abs(t.z)*min(2.0,phase_deviation);
	}
	bool accepted=asset_eligible && derivative_ok && rho<0.25 && bound<=0.005 &&
		all(lessThanEqual(abs(UV),vec2(32.0)));
	if (mode==3) {
		// Marker pass, no material tint. B validates the derivative condition.
		ALBEDO=vec3(accepted ? 1.0 : 0.0,clamp(bound,0.0,1.0),derivative_ok ? 1.0 : 0.0);
	} else if (mode==4) {
		ALBEDO=vec3(0.25);
	} else if (mode==1) {
		ALBEDO=material_tint(textureGrad(tri_tex,UV,observed_x,observed_y).r);
	} else if (mode==2 || !accepted) {
		ALBEDO=material_tint(textureGrad(aniso_tex,UV,observed_x,observed_y).r);
	} else {
		float v=0.5;
		vec2 p=fract(UV);
		for(int i=0;i<8;i++) {
			if(i>=term_count) { break; }
			vec4 t=coefficients[i];
			v+=t.z*cos(TAU*dot(t.xy,p)+t.w)*safe_sinc(PI*dot(t.xy,jx))*safe_sinc(PI*dot(t.xy,jy));
		}
		ALBEDO=material_tint(v);
	}
}
