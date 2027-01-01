// The metal Fresnel near-grazing correction after Lazanyi and Szirmay-Kalos
// (2005), with Hoffman's F82 parameterization (2019).
// All reflectances and integrated basis weights are in linear RGB space.

#if defined(METAL_F82_USED) && defined(SPECULAR_SCHLICK_GGX) && !defined(DIFFUSE_TOON) && !defined(LIGHT_CLEARCOAT_USED) && !defined(USE_VERTEX_LIGHTING) && !defined(LIGHT_CODE_USED) && !defined(MODE_UNSHADED) && !defined(MODE_RENDER_DEPTH)
#define MATHDOT_F82_ACTIVE
#define MATHDOT_F82_PARAM , vec4 metal_f82_parameters
#define MATHDOT_F82_ARG , metal_f82_parameters
#else
#define MATHDOT_F82_PARAM
#define MATHDOT_F82_ARG
#endif

// Transform the legacy 64x64 LTC2 sampling coordinates to its preserved
// top-left region. Clamp through the original texel centers before scaling
// to prevent filtering into the new environment moments.
vec2 mathdot_ltc2_uv(vec2 uv) {
	return clamp(uv, vec2(0.5 / 64.0), vec2(63.5 / 64.0)) * vec2(0.5, 0.25);
}

#ifdef MATHDOT_F82_ACTIVE

vec4 mathdot_f82_parameters(vec3 base_color, vec3 edge_color, float metallic) {
	// A negative channel is the neutral sentinel for ShaderMaterial code
	// which only writes the output conditionally.
	if (any(lessThan(edge_color, vec3(0.0))) || metallic <= 0.0) {
		return vec4(0.0);
	}
	vec3 f0 = clamp(base_color, 0.0, 1.0);
	vec3 edge = clamp(edge_color, 0.0, 1.0);
	vec3 a = 17.651384602194792 * (f0 + (1.0 - f0) * 0.46266436603796024 - edge);
	// Conservative analytic bounds guarantee 0 <= F(c) <= 1 for every
	// angle, so the same polynomial is valid for direct and integrated light.
	// min S(c)/basis(c) >= 17.6513846*f0 + 4*(1-f0).
	// min (1-S(c))/basis(c) >= 5*(1-f0).
	a = clamp(a, -5.0 * (1.0 - f0), 17.651384602194792 * f0 + 4.0 * (1.0 - f0));
	float metal_weight = clamp(metallic, 0.0, 1.0);
	return vec4(a * metal_weight, metal_weight);
}

// Basis c(1-c)^6. The Schlick fifth power is already evaluated by lighting.
vec3 mathdot_f82_direct(vec3 legacy, float f90, float c, float m5, vec4 parameters) {
	if (parameters.w <= 0.0) {
		return legacy;
	}
	float basis = c * (1.0 - c) * m5;
	return clamp(legacy + (1.0 - f90) * parameters.w * m5 - parameters.xyz * basis, 0.0, 1.0);
}

// 128x128 ABC moments use endpoints in sqrt(NdotV), sqrt(roughness).
// Texel centers live in rows 128..255 of the shared LTC2 atlas.
vec2 mathdot_f82_env_uv(float ndotv, float roughness) {
	float x = sqrt(clamp((ndotv - 0.0001) / 0.9999, 0.0, 1.0));
	float y = sqrt(clamp(roughness, 0.0, 1.0));
	return (vec2(x, y) * 127.0 + vec2(0.5, 128.5)) / vec2(128.0, 256.0);
}

// The enabled metal lobe uses the three integrated basis weights
// A = integral((1-c)^5), B = integral(1), C = integral(c*(1-c)^6).
// Interpolate the legacy A/B weight into the integrated variant by
// metalness; no discontinuity at zero metalness or a disabled output.
vec3 mathdot_f82_environment(vec3 legacy, vec3 f0, float f90, vec3 abc, vec4 parameters) {
	vec3 corrected_ab = f0 * abc.y + (f90 - f0) * abc.x;
	vec3 result = mix(legacy, corrected_ab, parameters.w);
	result += (1.0 - f90) * parameters.w * abc.x - parameters.xyz * abc.z;
	return max(result, vec3(0.0));
}

vec3 mathdot_f82_area(vec3 legacy, float f90, vec3 coefficients, vec4 parameters) {
	if (parameters.w <= 0.0) {
		return legacy;
	}
	// The LTC approximation integrates the Fresnel-dependent amplitude
	// over the same fitted lobe as its existing B and A moments.
	return max(legacy + (1.0 - f90) * parameters.w * coefficients.y - parameters.xyz * coefficients.z, vec3(0.0));
}
#endif
