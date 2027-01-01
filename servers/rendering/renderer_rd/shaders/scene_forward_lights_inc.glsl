// Functions related to lighting

#extension GL_EXT_control_flow_attributes : require

#include "../../storage/metal_f82_inc.glsl"
#include "area_lights_inc.glsl"

// A second reflection on top of the surface's own.
#if defined(LIGHT_CLEARCOAT_USED) || (defined(SURFACE_LAYERS_USED) && defined(FILM_USED))
#define COAT_REFLECTION_USED
#endif

// This annotation macro must be placed before any loops that rely on specialization constants as their upper bound.
// Drivers may choose to unroll these loops based on the possible range of the value that can be deduced from the
// spec constant, which can lead to their code generation taking a much longer time than desired.
#ifdef UBERSHADER
// Prefer to not unroll loops on the ubershader to reduce code size as much as possible.
#define SPEC_CONSTANT_LOOP_ANNOTATION [[dont_unroll]]
#else
// Don't make an explicit hint on specialized shaders.
#define SPEC_CONSTANT_LOOP_ANNOTATION
#endif

half D_GGX(half NoH, half roughness, hvec3 n, hvec3 h) {
	half a = NoH * roughness;
#ifdef EXPLICIT_FP16
	hvec3 NxH = cross(n, h);
	half k = roughness / (dot(NxH, NxH) + a * a);
#else
	float k = roughness / (1.0 - NoH * NoH + a * a);
#endif
	half d = k * k * half(1.0 / M_PI);
	return saturateHalf(d);
}

#ifdef LIGHT_TRANSMITTANCE_USED
#ifdef SSS_MODE_SKIN
hvec3 SSS_skin(half NdotL, half transmittance_depth, half transmittance_z, half transmittance_boost, hvec4 transmittance_color, hvec3 light_color) {
	if (bool(implementation_data.ss_effects_flags & SCREEN_SPACE_EFFECTS_FLAGS_REAL_SKIN)) {
		// How far red, green and blue light goes in skin, in meters.
		hvec3 through = hvec3(exp(-abs(float(transmittance_z)) / vec3(0.0042, 0.0015, 0.0009)));
		return through * transmittance_color.a * light_color * clamp(half(0.3) + transmittance_boost - NdotL, half(0.0), half(1.0)) * half(0.8 / M_PI);
	}
	half scale = half(8.25) / transmittance_depth;
	half d = scale * abs(transmittance_z);
	float dd = float(-d * d);
	hvec3 profile = hvec3(vec3(0.233, 0.455, 0.649) * exp(dd / 0.0064) +
			vec3(0.1, 0.336, 0.344) * exp(dd / 0.0484) +
			vec3(0.118, 0.198, 0.0) * exp(dd / 0.187) +
			vec3(0.113, 0.007, 0.007) * exp(dd / 0.567) +
			vec3(0.358, 0.004, 0.0) * exp(dd / 1.99) +
			vec3(0.078, 0.0, 0.0) * exp(dd / 7.41));

	return profile * transmittance_color.a * light_color * clamp(transmittance_boost - NdotL, half(0.0), half(1.0)) * half(1.0 / M_PI);
}
#else
hvec3 SSS(half NdotL, half transmittance_depth, half transmittance_z, half transmittance_boost, hvec4 transmittance_color, hvec3 light_color) {
	half scale = half(8.25) / transmittance_depth;
	half d = scale * abs(transmittance_z);
	half dd = -d * d;
	return exp(dd) * transmittance_color.rgb * transmittance_color.a * light_color * clamp(transmittance_boost - NdotL, half(0.0), half(1.0)) * half(1.0 / M_PI);
}
#endif
#endif

// From Earl Hammon, Jr. "PBR Diffuse Lighting for GGX+Smith Microsurfaces" https://www.gdcvault.com/play/1024478/PBR-Diffuse-Lighting-for-GGX
half V_GGX(half NdotL, half NdotV, half alpha) {
	half v = half(0.5) / mix(half(2.0) * NdotL * NdotV, NdotL + NdotV, alpha);
	return saturateHalf(v);
}

half D_GGX_anisotropic(half cos_theta_m, half alpha_x, half alpha_y, half cos_phi, half sin_phi) {
	half alpha2 = alpha_x * alpha_y;
	vec3 v = vec3(alpha_y * cos_phi, alpha_x * sin_phi, alpha2 * cos_theta_m);
	float v2 = dot(v, v);
	half w2 = half(float(alpha2) / v2);
	return alpha2 * w2 * w2 * half(1.0 / M_PI);
}

half V_GGX_anisotropic(half alpha_x, half alpha_y, half TdotV, half TdotL, half BdotV, half BdotL, half NdotV, half NdotL) {
	half Lambda_V = NdotL * length(hvec3(alpha_x * TdotV, alpha_y * BdotV, NdotV));
	half Lambda_L = NdotV * length(hvec3(alpha_x * TdotL, alpha_y * BdotL, NdotL));
	half v = half(0.5) / (Lambda_V + Lambda_L);
	return saturateHalf(v);
}

half SchlickFresnel(half u) {
	half m = half(1.0) - u;
	half m2 = m * m;
	return m2 * m2 * m; // pow(m,5)
}

hvec3 F0(half metallic, half specular, hvec3 albedo) {
	half dielectric = half(0.16) * specular * specular;
	// use albedo * metallic as colored specular reflectance at 0 angle for metallic materials;
	// see https://google.github.io/filament/Filament.md.html
	return mix(hvec3(dielectric), albedo, hvec3(metallic));
}

half V_Kelemen(half LdotH) {
	// Kelemen 2001, "A Microfacet Based Coupled Specular-Matte BRDF Model with Importance Sampling"
	return saturateHalf(half(0.25) / (LdotH * LdotH + half(1e-4)));
}

hvec3 f0_Clear_Coat_To_Surface(hvec3 f0) {
	// Approximation of iorTof0(f0ToIor(f0), 1.5)
	// This assumes that the clear coat layer has an IOR of 1.5
	// see https://github.com/google/filament/blob/837b2715a05f4656d4f524bce50d1b23ff8f84c9/shaders/src/surface_material.fs#L54-L62
	return clamp(f0 * (f0 * (half(0.941892) - half(0.263008) * f0) + half(0.346479)) - half(0.0285998), half(0.0), half(1.0));
}

#if defined(BACKLIGHT_DEPTH_USED) || defined(SPECULAR_HAIR)
// Light on leaves. The sun sets these from its shadow map before light_compute().
// Below zero they aren't set, and the light's own attenuation is used.
half leaf_light_direct = half(-1.0); // The part that nothing but the leaf itself is in the way of.
half leaf_light_filtered = half(0.0); // The part that has come through other leaves.
#endif

// Materials that can still be lit by a light behind the surface, or that run their own code, keep every light.
#if defined(MATHDOT_SKIP_LAMPS_FACING_AWAY) && !defined(LIGHT_CODE_USED) && !defined(SPECULAR_HAIR) && !defined(LIGHT_BACKLIGHT_USED) && !defined(LIGHT_TRANSMITTANCE_USED) && !defined(LIGHT_RIM_USED) && !defined(LIGHT_CLEARCOAT_USED) && !defined(DIFFUSE_LAMBERT_WRAP) && !defined(DIFFUSE_TOON) && !defined(SPECULAR_TOON) && !defined(USE_SHADOW_TO_OPACITY)
#define MATHDOT_LAMP_SKIP_FACING_AWAY
#endif

#ifdef SPECULAR_HAIR
vec3 hair_way = vec3(0.0, 1.0, 0.0); // Along the strand, from root to tip.
float hair_depth = 0.003; // How far light gets into hair before it meets a strand.

// The light that one strand sends to the eye: off its surface, through it, and
// back out after one bounce inside. The numbers come from
// mathdot/checks/hair/lobes.py.
vec3 hair_strand(vec3 L, vec3 V, vec3 color, float roughness, out vec3 forward) {
	float sin_l = dot(hair_way, L);
	float sin_v = dot(hair_way, V);
	float cos_l = sqrt(max(1.0 - sin_l * sin_l, 0.0));
	float cos_v = sqrt(max(1.0 - sin_v * sin_v, 0.0));
	float around = clamp((dot(L, V) - sin_l * sin_v) / max(cos_l * cos_v, 0.0001), -1.0, 1.0);
	float cos_d = sqrt(0.5 + 0.5 * clamp(cos_l * cos_v + sin_l * sin_v, 0.0, 1.0));

	// How much color the light takes on its way through one strand.
	vec3 absorbed = log(max(color, vec3(0.001))) / 5.888;
	vec3 through = exp(-2.0 * absorbed * absorbed / max(cos_d, 0.2));
	forward = 0.86 * through;

	// Scales on the strand tilt each kind of light by a few degrees.
	float width = max(0.726 * roughness + 0.812 * roughness * roughness, 0.03);
	vec3 along = (vec3(sin_l + sin_v) + vec3(-0.07, 0.035, 0.14) * HAIR_TILT) / (width * vec3(1.0, 0.5, 2.0));
	vec3 spread = exp(-0.5 * along * along) / (width * vec3(1.0, 0.5, 2.0) * 2.5066);

	float half_way = sqrt(0.5 + 0.5 * around);
	float edge = 1.0 - cos_d * half_way;
	float edge2 = edge * edge;
	float mirror = 0.0465 + 0.9535 * edge2 * edge2 * edge;
	return vec3(0.25 * half_way * mirror * spread.x) + 0.593 * through * exp(-3.2 * (1.0 + around)) * spread.y + 0.0633 * pow(through, vec3(1.8)) * exp(8.55 * (around - 1.0)) * spread.z;
}
#endif

#ifdef MATHDOT_LAMP_SIZE_REFLECTIONS
// How much of a round lamp a glossy surface mirrors, as a value to use in place of D.
// Seen from the mirror direction, GGX is the picture of an evenly covered sphere (stereographic projection),
// and a round lamp is a circle on that sphere, so its share is the area of a spherical cap: exact, without a loop.
// p_size is 1 - cos(half angle of the lamp), p_alpha is roughness squared.
float mathdot_lamp_ggx(vec3 N, vec3 L, vec3 V, vec3 H, float p_alpha, float p_size) {
	float cos_h = max(dot(N, H), 1e-3);
	vec3 cross_h = cross(N, H);
	float tilt2 = dot(cross_h, cross_h) / (cos_h * cos_h); // Squared slope from the normal to the half vector.
	float v_dot_h = clamp(dot(V, H), 1e-3, 1.0);
	float alpha2 = max(p_alpha * p_alpha, 1e-8);
	float cos_size = max(1.0 - p_size, 1e-2);
	float size2 = 1.0 / (cos_size * cos_size) - 1.0;

	// The mirrored direction moves two times as far as the half vector in one direction, and less across it.
	vec3 R = reflect(-V, N);
	float cos_r = max(dot(R, L), 1e-2);
	vec3 cross_r = cross(R, L);
	float stretch2 = dot(cross_r, cross_r) / (cos_r * cos_r * max(tilt2, 1e-9));
	stretch2 = mix(4.0 * v_dot_h, clamp(stretch2, 4.0 * v_dot_h * v_dot_h, 4.0), tilt2 / (tilt2 + alpha2));

	float lobe2 = stretch2 * alpha2;
	float q = lobe2 + stretch2 * tilt2 - size2;
	float r = sqrt(q * q + 4.0 * lobe2 * size2);
	// The share divided by size2, written so that it stays precise for tiny lamps.
	float share = q > 0.0 ? 2.0 * lobe2 / (r * (r + q)) : 0.5 * (1.0 - q / r) / size2;
	float cos_h2 = cos_h * cos_h;
	return share * mix(4.0 * v_dot_h, stretch2, lobe2 / (lobe2 + size2)) / (float(M_PI) * cos_h2 * cos_h2);
}
#endif

#ifdef SURFACE_LAYERS_USED
// One lamp's light on all layers. `diffuse` and `shiny` come in as what the bare surface sends back (without its color), and go
// out as what is seen from above. L and V are outside of the film.
void surface_layers_light(vec3 N, vec3 L, vec3 V, float lamp_size, vec3 light, float specular_amount, inout hvec3 diffuse, inout hvec3 shiny) {
	vec3 below_diffuse = vec3(diffuse);
	vec3 below_shiny = vec3(shiny);
	vec3 seen = vec3(0.0); // Scattered light that has its color already.
	vec3 inner_l = L;
	vec3 inner_v = V;
	float inner_size = lamp_size;
	float lights = 1.0; // How much more or less light falls on a flat surface below the film.
#ifdef FILM_USED
	float cos_light = dot(film_normal, L);
	inner_l = film_bend(L);
	inner_v = film_view;
	inner_size /= film_bend_by * film_bend_by;
	lights = mix(1.0, max(cos_light, 0.0) / film_cos_inside(max(cos_light, 0.0)), film_cover);
#endif

#ifdef LEAF_USED
	{
		float n_l = clamp(inner_size + dot(N, inner_l), 0.0, 1.0);
		float n_v = max(dot(N, inner_v), 0.0001);
		vec3 h = normalize(inner_l + inner_v);
		float n_h = clamp(inner_size + dot(N, h), 0.0, 1.0);
		float l_h = clamp(dot(inner_l, h), 0.0, 1.0);
		float alpha = leaf_roughness * leaf_roughness;
#ifdef MATHDOT_LAMP_SIZE_REFLECTIONS
		float d = inner_size > 0.0 ? mathdot_lamp_ggx(N, inner_l, inner_v, h, alpha, inner_size) : float(D_GGX(half(n_h), half(alpha), hvec3(N), hvec3(h)));
#else
		float d = float(D_GGX(half(n_h), half(alpha), hvec3(N), hvec3(h)));
#endif
		vec3 f = leaf_f0 + (1.0 - leaf_f0) * float(SchlickFresnel(half(l_h)));
		vec3 leaf = leaf_energy * f * (n_l * d * float(V_GGX(half(n_l), half(n_v), half(alpha)))) * light * specular_amount;
		below_diffuse *= 1.0 - leaf_cover;
		below_shiny = mix(below_shiny, leaf, leaf_cover);
	}
#endif

#ifdef DUST_USED
	{
		float d_l = dot(dust_normal, inner_l);
		float d_v = max(dot(dust_normal, inner_v), 0.02);
		float lit = max(d_l, 0.02);
		below_diffuse *= dust_through(lit) * dust_through(d_v);
		below_shiny *= exp(-dust_density * (1.0 / lit + 1.0 / d_v));
		seen = dust_shine(lit, d_v) * max(d_l, 0.0) * light;
	}
#endif

#ifdef FILM_USED
	{
		vec3 passes = film_through(max(cos_light, 0.0001)) * film_out * lights;
		below_diffuse *= passes * film_gain;
		below_shiny *= passes;
		seen *= passes * film_gain;

		vec3 h = normalize(L + V);
		float n_l = clamp(lamp_size + cos_light, 0.0, 1.0);
		float n_v = max(dot(film_normal, V), 0.0001);
		float n_h = clamp(lamp_size + dot(film_normal, h), 0.0, 1.0);
		float alpha = film_roughness * film_roughness;
#ifdef MATHDOT_LAMP_SIZE_REFLECTIONS
		float d = lamp_size > 0.0 ? mathdot_lamp_ggx(film_normal, L, V, h, alpha, lamp_size) : float(D_GGX(half(n_h), half(alpha), hvec3(film_normal), hvec3(h)));
#else
		float d = float(D_GGX(half(n_h), half(alpha), hvec3(film_normal), hvec3(h)));
#endif
		seen += film_cover * film_fresnel(clamp(dot(L, h), 0.0, 1.0)) * n_l * d * float(V_GGX(half(n_l), half(n_v), half(alpha))) * light * specular_amount;
	}
#endif
	diffuse = hvec3(below_diffuse);
	shiny = hvec3(below_shiny + seen);
}

// An area light is too wide for one direction. Its light on the surface is known already, so the layers only take their part of it.
// `seen_light` is how much of it a flat white surface would send back.
void surface_layers_area_light(vec3 L, vec3 V, vec3 seen_light, inout hvec3 diffuse, inout hvec3 shiny) {
	vec3 inner_v = V;
	vec3 add = vec3(0.0);
#ifdef FILM_USED
	inner_v = film_view;
	vec3 inner_l = film_bend(L);
#else
	vec3 inner_l = L;
#endif
#ifdef DUST_USED
	float d_v = max(dot(dust_normal, inner_v), 0.02);
	float lit = max(dot(dust_normal, inner_l), 0.1);
	diffuse *= hvec3(dust_through(lit) * dust_through(d_v));
	shiny *= half(exp(-dust_density * (1.0 / lit + 1.0 / d_v)));
	add = dust_shine(lit, d_v) * M_PI * seen_light;
#endif
#ifdef FILM_USED
	vec3 passes = film_through(max(dot(film_normal, L), 0.05)) * film_out;
	diffuse *= hvec3(passes * film_gain);
	shiny *= hvec3(passes * film_bend_by * film_bend_by);
	add *= passes * film_gain;
#endif
	shiny += hvec3(add);
}
#endif // SURFACE_LAYERS_USED

void light_compute(hvec3 N, hvec3 L, hvec3 V, half A, hvec3 light_color, bool is_directional, half attenuation, hvec3 f0, half roughness, half metallic, half specular_amount, hvec3 albedo MATHDOT_F82_PARAM, inout half alpha, vec2 screen_uv, hvec3 energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
		hvec3 backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
		hvec4 transmittance_color,
		half transmittance_depth,
		half transmittance_boost,
		half transmittance_z,
#endif
#ifdef LIGHT_RIM_USED
		half rim, half rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
		half clearcoat, half clearcoat_roughness, hvec3 vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
		hvec3 B, hvec3 T, half anisotropy,
#endif
		inout hvec3 diffuse_light, inout hvec3 specular_light) {
#ifdef SURFACE_LAYERS_USED
	hvec3 diffuse_before = diffuse_light;
	hvec3 specular_before = specular_light;
	diffuse_light = hvec3(0.0);
	specular_light = hvec3(0.0);
	vec3 outer_l = vec3(L);
	vec3 outer_v = vec3(V);
	float outer_size = float(A);
#if defined(FILM_USED) && !defined(LIGHT_CODE_USED)
	// Under the film, light comes from steeper directions.
	L = hvec3(film_bend(vec3(L)));
	V = hvec3(film_view);
	A /= half(film_bend_by * film_bend_by);
#endif
#endif
#if defined(LIGHT_CODE_USED)
	// Light is written by the user shader.
	mat4 inv_view_matrix = transpose(mat4(scene_data_block.data.inv_view_matrix[0],
			scene_data_block.data.inv_view_matrix[1],
			scene_data_block.data.inv_view_matrix[2],
			vec4(0.0, 0.0, 0.0, 1.0)));
	mat4 read_view_matrix = transpose(mat4(scene_data_block.data.view_matrix[0],
			scene_data_block.data.view_matrix[1],
			scene_data_block.data.view_matrix[2],
			vec4(0.0, 0.0, 0.0, 1.0)));

#ifdef USING_MOBILE_RENDERER
	uint instance_index = draw_call.instance_index;
#else
	uint instance_index = instance_index_interp;
#endif

	mat4 read_model_matrix = transpose(mat4(instances.data[instance_index].transform[0],
			instances.data[instance_index].transform[1],
			instances.data[instance_index].transform[2],
			vec4(0.0, 0.0, 0.0, 1.0)));

#undef projection_matrix
#define projection_matrix scene_data_block.data.projection_matrix
#undef inv_projection_matrix
#define inv_projection_matrix scene_data_block.data.inv_projection_matrix

	vec2 read_viewport_size = scene_data_block.data.viewport_size;

#ifdef LIGHT_BACKLIGHT_USED
	vec3 backlight_highp = vec3(backlight);
#endif
	float roughness_highp = float(roughness);
	float metallic_highp = float(metallic);
	vec3 albedo_highp = vec3(albedo);
	float alpha_highp = float(alpha);
	vec3 normal_highp = vec3(N);
	vec3 light_highp = vec3(L);
	vec3 view_highp = vec3(V);
	float specular_amount_highp = float(specular_amount);
	vec3 light_color_highp = vec3(light_color);
	float attenuation_highp = float(attenuation);
	vec3 diffuse_light_highp = vec3(diffuse_light);
	vec3 specular_light_highp = vec3(specular_light);
	bool is_area = false;
	float light_disc_highp = float(A);
	vec3 area_diffuse = vec3(1.0);
	vec3 area_specular = vec3(1.0);
	vec3 area_diffuse_tex_color = vec3(1.0);
	vec3 area_specular_tex_color = vec3(1.0);

#CODE : LIGHT

	alpha = half(alpha_highp);
	diffuse_light = hvec3(diffuse_light_highp);
	specular_light = hvec3(specular_light_highp);
#else // !LIGHT_CODE_USED
	half NdotL = min(A + dot(N, L), half(1.0));
	half cNdotV = max(dot(N, V), half(1e-4));

#ifdef LIGHT_TRANSMITTANCE_USED
	{
#ifdef SSS_MODE_SKIN
		diffuse_light += SSS_skin(NdotL, transmittance_depth, transmittance_z, transmittance_boost, transmittance_color, light_color);
#else
		diffuse_light += SSS(NdotL, transmittance_depth, transmittance_z, transmittance_boost, transmittance_color, light_color);
#endif
	}
#endif //LIGHT_TRANSMITTANCE_USED

#if defined(LIGHT_RIM_USED)
	// Epsilon min to prevent pow(0, 0) singularity which results in undefined behavior.
	half rim_light = pow(max(half(1e-4), half(1.0) - cNdotV), max(half(0.0), (half(1.0) - roughness) * half(16.0)));
	diffuse_light += rim_light * rim * mix(hvec3(1.0), albedo, rim_tint) * light_color;
#endif

	half cc_attenuation = half(1.0);

#if defined(SPECULAR_HAIR)
	vec3 forward;
	vec3 strand = hair_strand(vec3(L), vec3(V), vec3(albedo), float(roughness), forward);
	vec3 arriving;
	vec3 deep = vec3(0.0);
	if (leaf_light_direct < half(0.0)) {
		// Nothing says how much hair is in the way, so take the side that faces away to be darker.
		arriving = vec3(attenuation * clamp(NdotL * half(0.6) + half(0.4), half(0.0), half(1.0)));
	} else {
		// Through all the strands on the way, each of which takes some of the color.
		// The eye sees the near side of a lock, so light from behind also comes through the lock itself.
		// Half of what reaches the next strand went past the first, and so has no color yet.
		vec3 taken = mix(vec3(log(dot(forward, vec3(1.0 / 3.0)))), log(forward), 0.5);
		arriving = exp(taken * (HAIR_LOCK * float(clamp(-NdotL, half(0.0), half(1.0))) - 4.0 * log(max(float(leaf_light_filtered), 0.0001))));
		deep = pow(max(float(leaf_light_filtered), 0.0001), HAIR_DEEP) * vec3(HAIR_DEEP_LIGHT);
	}
	if (!is_directional && leaf_light_direct >= half(0.0)) {
		light_color *= attenuation; // Lamps get weaker with distance.
	}
	specular_light += hvec3(vec3(light_color) * strand * arriving) * specular_amount * half(2.0);
	// Light that went from strand to strand, and is seen from everywhere.
	diffuse_light += hvec3(vec3(light_color) * (arriving * HAIR_MULTI + deep) / M_PI);
	leaf_light_direct = half(-1.0);
	leaf_light_filtered = half(0.0);
	return;
#endif

	// We skip checking on attenuation on directional lights to avoid a branch that is not as beneficial for directional lights as the other ones.
	if (is_directional || attenuation > HALF_FLT_MIN) {
		half cNdotL = max(NdotL, half(0.0));
#if defined(DIFFUSE_BURLEY) || defined(SPECULAR_SCHLICK_GGX) || defined(LIGHT_CLEARCOAT_USED)
		hvec3 H = normalize(V + L);
		half cLdotH = clamp(A + dot(L, H), half(0.0), half(1.0));
#endif

#if defined(LIGHT_CLEARCOAT_USED)
		// Clearcoat ignores normal_map, use vertex normal instead
		half ccNdotL = clamp(A + dot(vertex_normal, L), half(0.0), half(1.0));
		half ccNdotH = clamp(A + dot(vertex_normal, H), half(0.0), half(1.0));
		half cLdotH5 = SchlickFresnel(cLdotH);

		half Dr = D_GGX(ccNdotH, half(mix(half(0.001), half(0.1), clearcoat_roughness)), vertex_normal, H);
		half Gr = V_Kelemen(cLdotH);
		half Fr = mix(half(0.04), half(1.0), cLdotH5) * clearcoat;
		cc_attenuation = half(1.0) - Fr;
		half clearcoat_specular_brdf_NL = Dr * Gr * Fr * ccNdotL;
		specular_light += clearcoat_specular_brdf_NL * light_color * attenuation * specular_amount;
#endif // LIGHT_CLEARCOAT_USED

		if (metallic < half(1.0)) {
			half diffuse_brdf_NL; // BRDF times N.L for calculating diffuse radiance

#if defined(DIFFUSE_LAMBERT_WRAP)
			// Energy conserving lambert wrap shader.
			// https://web.archive.org/web/20210228210901/http://blog.stevemcauley.com/2011/12/03/energy-conserving-wrapped-diffuse/
			half op_roughness = half(1.0) + roughness;
			diffuse_brdf_NL = max(half(0.0), (NdotL + roughness) / (op_roughness * op_roughness)) * half(1.0 / M_PI);
#elif defined(DIFFUSE_TOON)

			diffuse_brdf_NL = smoothstep(-roughness, max(roughness, half(0.01)), NdotL) * half(1.0 / M_PI);

#elif defined(DIFFUSE_BURLEY)
			{
				half FD90_minus_1 = half(2.0) * cLdotH * cLdotH * roughness - half(0.5);
				half FdV = half(1.0) + FD90_minus_1 * SchlickFresnel(cNdotV);
				half FdL = half(1.0) + FD90_minus_1 * SchlickFresnel(cNdotL);
				diffuse_brdf_NL = half(1.0 / M_PI) * FdV * FdL * cNdotL;
			}
#else
			// lambert
			diffuse_brdf_NL = cNdotL * half(1.0 / M_PI);
#endif

			diffuse_light += light_color * diffuse_brdf_NL * attenuation * cc_attenuation;

#if defined(LIGHT_BACKLIGHT_USED)
#if defined(BACKLIGHT_DEPTH_USED)
			// A leaf shows light from its other side only. Light that has come through
			// other leaves has their color, and can shine on either side.
			half direct = leaf_light_direct < half(0.0) ? attenuation : leaf_light_direct;
			hvec3 filtered = backlight * albedo * leaf_light_filtered;
			diffuse_light += light_color * (backlight * max(-NdotL, half(0.0)) * (direct + filtered) + filtered * cNdotL * (half(1.0) - attenuation)) * half(1.0 / M_PI);
			leaf_light_direct = half(-1.0);
			leaf_light_filtered = half(0.0);
#else
			diffuse_light += light_color * (hvec3(1.0 / M_PI) - diffuse_brdf_NL) * backlight * attenuation;
#endif
#endif
		}

		if (roughness > half(0.0)) {
#if defined(SPECULAR_SCHLICK_GGX)
			half cNdotH = clamp(A + dot(N, H), half(0.0), half(1.0));
#endif
			// Apply specular light.
			// FIXME: roughness == 0 should not disable specular light entirely
#if defined(SPECULAR_TOON)
			hvec3 R = normalize(-reflect(L, N));
			half RdotV = dot(R, V);
			half mid = half(1.0) - roughness;
			mid *= mid;
			half intensity = smoothstep(mid - roughness * half(0.5), mid + roughness * half(0.5), RdotV) * mid;
			diffuse_light += light_color * intensity * attenuation * specular_amount; // write to diffuse_light, as in toon shading you generally want no reflection

#elif defined(SPECULAR_DISABLED)
			// Do nothing.

#elif defined(SPECULAR_SCHLICK_GGX)
			// shlick+ggx as default
			half alpha_ggx = roughness * roughness;
#if defined(LIGHT_ANISOTROPY_USED)
			half aspect = sqrt(half(1.0) - anisotropy * half(0.9));
			half ax = alpha_ggx / aspect;
			half ay = alpha_ggx * aspect;
			half XdotH = dot(T, H);
			half YdotH = dot(B, H);
			half D = D_GGX_anisotropic(cNdotH, ax, ay, XdotH, YdotH);
			half G = V_GGX_anisotropic(ax, ay, dot(T, V), dot(T, L), dot(B, V), dot(B, L), cNdotV, cNdotL);
#else // LIGHT_ANISOTROPY_USED
#ifdef MATHDOT_LAMP_SIZE_REFLECTIONS
			half D = A > half(0.0) ? half(mathdot_lamp_ggx(vec3(N), vec3(L), vec3(V), vec3(H), float(alpha_ggx), float(A))) : D_GGX(cNdotH, alpha_ggx, N, H);
#else
			half D = D_GGX(cNdotH, alpha_ggx, N, H);
#endif
			half G = V_GGX(cNdotL, cNdotV, alpha_ggx);
#endif // LIGHT_ANISOTROPY_USED
	   // F
#if !defined(LIGHT_CLEARCOAT_USED)
			half cLdotH5 = SchlickFresnel(cLdotH);
#endif
			// Calculate Fresnel using specular occlusion term from Filament:
			// https://google.github.io/filament/Filament.html#lighting/occlusion/specularocclusion
			half f90 = clamp(dot(f0, hvec3(50.0 * 0.33)), metallic, half(1.0));
			hvec3 F = f0 + (f90 - f0) * cLdotH5;
#ifdef MATHDOT_F82_ACTIVE
			F = hvec3(mathdot_f82_direct(vec3(F), float(f90), float(cLdotH), float(cLdotH5), metal_f82_parameters));
#endif
			hvec3 specular_brdf_NL = energy_compensation * cNdotL * D * F * G;
			specular_light += specular_brdf_NL * light_color * attenuation * cc_attenuation * specular_amount;
#endif
		}

#ifdef USE_SHADOW_TO_OPACITY
		alpha = min(alpha, clamp(half(1.0 - attenuation), half(0.0), half(1.0)));
#endif
	}
#endif // LIGHT_CODE_USED
#ifdef SURFACE_LAYERS_USED
	surface_layers_light(vec3(N), outer_l, outer_v, outer_size, vec3(light_color) * float(attenuation), float(specular_amount), diffuse_light, specular_light);
	diffuse_light += diffuse_before;
	specular_light += specular_before;
#endif
}

#ifndef SHADOWS_DISABLED

// Interleaved Gradient Noise
// https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare
float quick_hash(vec2 pos) {
	const vec3 magic = vec3(0.06711056f, 0.00583715f, 52.9829189f);
	return fract(magic.z * fract(dot(pos, magic.xy)));
}

#if defined(BACKLIGHT_DEPTH_USED) || defined(SPECULAR_HAIR)
// How far the light has gone through leaves before it gets here, from the
// distance to the first thing that the shadow map saw.
void leaf_light_from_shadow_map(texture2D shadow, vec2 shadow_pixel_size, vec3 coord, float z_range, float depth, float taa_frame_count) {
	const int count = 6;
	float turn = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
	float direct = 0.0;
	float filtered = 0.0;
	for (int i = 0; i < count; i++) {
		float angle = turn + float(i) * 2.399963;
		vec2 offset = vec2(cos(angle), sin(angle)) * sqrt((float(i) + 0.5) / float(count)) * 2.5;
		float first = textureLod(sampler2D(shadow, SAMPLER_LINEAR_CLAMP), coord.xy + offset * shadow_pixel_size, 0.0).r;
		float way = max((first - coord.z) * z_range, 0.0);
#ifdef SPECULAR_HAIR
		// Each strand on the way takes its part, so there is no sharp shadow. A
		// quarter of the exponent, because half floats end too early for all of it.
		float open = 0.0;
		way *= 0.25;
#else
		// A leaf is thinner than this, also one that is modeled with two sides.
		float open = 1.0 - smoothstep(0.02, 0.06, way);
#endif
		direct += open;
		filtered += (1.0 - open) * exp(-way / depth);
	}
	leaf_light_direct = half(direct / float(count));
	leaf_light_filtered = half(filtered / float(count));
}
#endif

half sample_directional_pcf_shadow(texture2D shadow, vec2 shadow_pixel_size, vec4 coord, float taa_frame_count) {
	vec2 pos = coord.xy;
	float depth = coord.z;

	//if only one sample is taken, take it from the center
	if (sc_directional_soft_shadow_samples() == 0) {
		return half(textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(pos, depth, 1.0)));
	}

	mat2 disk_rotation;
	{
		float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
		float sr = sin(r);
		float cr = cos(r);
		disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
	}

	float avg = 0.0;

	SPEC_CONSTANT_LOOP_ANNOTATION
	for (uint i = 0; i < sc_directional_soft_shadow_samples(); i++) {
		avg += textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(pos + shadow_pixel_size * (disk_rotation * scene_data_block.data.directional_soft_shadow_kernel[i].xy), depth, 1.0));
	}

	return half(avg * (1.0 / float(sc_directional_soft_shadow_samples())));
}

half sample_pcf_shadow(texture2D shadow, vec2 shadow_pixel_size, vec3 coord, float taa_frame_count) {
	vec2 pos = coord.xy;
	float depth = coord.z;

	//if only one sample is taken, take it from the center
	if (sc_soft_shadow_samples() == 0) {
		return half(textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(pos, depth, 1.0)));
	}

	mat2 disk_rotation;
	{
		float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
		float sr = sin(r);
		float cr = cos(r);
		disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
	}

	float avg = 0.0;

	SPEC_CONSTANT_LOOP_ANNOTATION
	for (uint i = 0; i < sc_soft_shadow_samples(); i++) {
		avg += textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(pos + shadow_pixel_size * (disk_rotation * scene_data_block.data.soft_shadow_kernel[i].xy), depth, 1.0));
	}

	return half(avg * (1.0 / float(sc_soft_shadow_samples())));
}

half sample_omni_pcf_shadow(texture2D shadow, float blur_scale, vec2 coord, vec4 uv_rect, vec2 flip_offset, float depth, float taa_frame_count) {
	//if only one sample is taken, take it from the center
	if (sc_soft_shadow_samples() == 0) {
		vec2 pos = coord * 0.5 + 0.5;
		pos = uv_rect.xy + pos * uv_rect.zw;
		return half(textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(pos, depth, 1.0)));
	}

	mat2 disk_rotation;
	{
		float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
		float sr = sin(r);
		float cr = cos(r);
		disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
	}

	float avg = 0.0;
	vec2 offset_scale = blur_scale * 2.0 * scene_data_block.data.shadow_atlas_pixel_size / uv_rect.zw;

	SPEC_CONSTANT_LOOP_ANNOTATION
	for (uint i = 0; i < sc_soft_shadow_samples(); i++) {
		vec2 offset = offset_scale * (disk_rotation * scene_data_block.data.soft_shadow_kernel[i].xy);
		vec2 sample_coord = coord + offset;

		float sample_coord_length_squared = dot(sample_coord, sample_coord);
		bool do_flip = sample_coord_length_squared > 1.0;

		if (do_flip) {
			float len = sqrt(sample_coord_length_squared);
			sample_coord = sample_coord * (2.0 / len - 1.0);
		}

		sample_coord = sample_coord * 0.5 + 0.5;
		sample_coord = uv_rect.xy + sample_coord * uv_rect.zw;

		if (do_flip) {
			sample_coord += flip_offset;
		}
		avg += textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(sample_coord, depth, 1.0));
	}

	return half(avg * (1.0 / float(sc_soft_shadow_samples())));
}

half sample_directional_soft_shadow(texture2D shadow, vec3 pssm_coord, vec2 tex_scale, float taa_frame_count) {
	//find blocker
	float blocker_count = 0.0;
	float blocker_average = 0.0;

	mat2 disk_rotation;
	{
		float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
		float sr = sin(r);
		float cr = cos(r);
		disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
	}

	SPEC_CONSTANT_LOOP_ANNOTATION
	for (uint i = 0; i < sc_directional_penumbra_shadow_samples(); i++) {
		vec2 suv = pssm_coord.xy + (disk_rotation * scene_data_block.data.directional_penumbra_shadow_kernel[i].xy) * tex_scale;
		float d = textureLod(sampler2D(shadow, SAMPLER_LINEAR_CLAMP), suv, 0.0).r;
		if (d > pssm_coord.z) {
			blocker_average += d;
			blocker_count += 1.0;
		}
	}

	if (blocker_count > 0.0) {
		//blockers found, do soft shadow
		blocker_average /= blocker_count;
		float penumbra = (-pssm_coord.z + blocker_average) / (1.0 - blocker_average);
		tex_scale *= penumbra;

		float s = 0.0;

		SPEC_CONSTANT_LOOP_ANNOTATION
		for (uint i = 0; i < sc_directional_penumbra_shadow_samples(); i++) {
			vec2 suv = pssm_coord.xy + (disk_rotation * scene_data_block.data.directional_penumbra_shadow_kernel[i].xy) * tex_scale;
			s += textureProj(sampler2DShadow(shadow, shadow_sampler), vec4(suv, pssm_coord.z, 1.0));
		}

		return half(s / float(sc_directional_penumbra_shadow_samples()));

	} else {
		//no blockers found, so no shadow
		return half(1.0);
	}
}

#endif // SHADOWS_DISABLED

#ifdef LIGHT_TRANSMITTANCE_USED
bool lamp_through_skin() {
#ifdef SSS_MODE_SKIN
	return bool(implementation_data.ss_effects_flags & SCREEN_SPACE_EFFECTS_FLAGS_REAL_SKIN);
#else
	return false;
#endif
}

// The bias is meant in hundredths of a meter. Only the sun has always read it that way,
// lamps take it for meters and so look for the skin's far side several centimeters off.
float lamp_transmittance_bias(float bias) {
	return lamp_through_skin() ? bias * 0.01 : bias;
}

// As for the sun: the way through is taken to be longer by what a coarse shadow map may be
// wrong, or the edge of the light would glow in patches.
half lamp_way_through(half way, float texel) {
	return lamp_through_skin() ? half(abs(float(way)) + 2.0 * max(texel - 0.0005, 0.0)) : way;
}

// Texels at the outline that the lamp sees mix the skin with what is far behind it, and
// somewhere in between the way through comes out as nothing. Look two texels further inside,
// and never less than two millimeters, so that fine and coarse maps give the same edge of light.
vec3 lamp_skin_inside(vec3 normal, float texel) {
	return lamp_through_skin() ? normal * (2.0 * max(texel, 0.001)) : vec3(0.0);
}
#endif

half get_omni_attenuation(float distance, float inv_range, float decay) {
	float nd = distance * inv_range;
	nd *= nd;
	nd *= nd; // nd^4
	nd = max(1.0 - nd, 0.0);
	nd *= nd; // nd^2
	return half(nd * pow(max(distance, 0.0001), -decay));
}

#if defined(SPECULAR_HAIR) && !defined(SHADOWS_DISABLED)
// The way a lamp's light takes through hair, from the lamp's shadow map. It works
// like leaf_light_from_shadow_map() for the sun, and takes the place of the shadow.
void hair_light_add(float way, inout float filtered) {
	filtered += exp(-0.25 * max(way, 0.0) / hair_depth) / 6.0;
}

mat2 hair_light_turn(float taa_frame_count, int i, out float reach) {
	float angle = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI + float(i) * 2.399963;
	reach = sqrt((float(i) + 0.5) / 6.0) * 2.5;
	return mat2(vec2(cos(angle), sin(angle)), vec2(0.0));
}

void hair_light_from_omni(uint idx, vec3 vertex, float taa_frame_count) {
	vec4 base_uv_rect = omni_lights.data[idx].atlas_rect;
	base_uv_rect.xy += scene_data_block.data.shadow_atlas_pixel_size;
	base_uv_rect.zw -= scene_data_block.data.shadow_atlas_pixel_size * 2.0;
	vec3 local_vert = (omni_lights.data[idx].shadow_matrix * vec4(vertex, 1.0)).xyz;
	float len = length(local_vert);
	vec3 dir = local_vert / len;
	vec3 side = normalize(cross(abs(dir.z) < 0.999 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0), dir));
	vec3 up = cross(dir, side);
	float texel = 2.0 * (1.0 + abs(dir.z)) * scene_data_block.data.shadow_atlas_pixel_size.x / base_uv_rect.z; // The size of a texel, one meter away.
	float filtered = 0.0;
	for (int i = 0; i < 6; i++) {
		float reach;
		vec2 offset = hair_light_turn(taa_frame_count, i, reach)[0] * reach * texel;
		vec3 pos = normalize(dir + side * offset.x + up * offset.y);
		vec4 uv_rect = base_uv_rect;
		if (pos.z >= 0.0) {
			uv_rect.xy += omni_lights.data[idx].direction.xy; // The other half of the ball.
		}
		vec2 uv = uv_rect.xy + (pos.xy / (1.0 + abs(pos.z)) * 0.5 + 0.5) * uv_rect.zw;
		float first = (1.0 - textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), uv, 0.0).r) / omni_lights.data[idx].inv_radius;
		hair_light_add(len - first, filtered);
	}
	leaf_light_direct = half(0.0);
	leaf_light_filtered = half(mix(1.0, filtered, omni_lights.data[idx].shadow_opacity));
}

void hair_light_from_spot(uint idx, vec3 vertex, float z_near, float taa_frame_count) {
	vec4 splane = spot_lights.data[idx].shadow_matrix * vec4(vertex, 1.0);
	splane /= splane.w;
	vec4 rect = spot_lights.data[idx].atlas_rect;
	float z_far = 1.0 / spot_lights.data[idx].inv_radius;
	float here = z_near * z_far / (splane.z * (z_far - z_near) + z_near);
	float slant = length(vertex - spot_lights.data[idx].position) / max(here, 0.0001);
	float filtered = 0.0;
	for (int i = 0; i < 6; i++) {
		float reach;
		vec2 offset = hair_light_turn(taa_frame_count, i, reach)[0] * reach;
		vec2 uv = clamp(splane.xy * rect.zw + rect.xy + offset * scene_data_block.data.shadow_atlas_pixel_size, rect.xy, rect.xy + rect.zw);
		float first = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), uv, 0.0).r;
		hair_light_add((here - z_near * z_far / (first * (z_far - z_near) + z_near)) * slant, filtered);
	}
	leaf_light_direct = half(0.0);
	leaf_light_filtered = half(mix(1.0, filtered, spot_lights.data[idx].shadow_opacity));
}
#endif

#if defined(LIGHT_SPOTS_USED) || defined(LAMP_SHADOWS_USED)
// Omni lights with the default shadow mode are drawn into a cube first. This is how many texels of the final map one of the cube's covers.
float omni_dot_size(uint idx, vec3 way) {
	if (abs(omni_lights.data[idx].lamp_shadow - 0.5) > 2.0) {
		return 1.0; // Drawn as two paraboloids.
	}
	float side = max(max(abs(way.x), abs(way.y)), abs(way.z));
	return max(2.0 * side * sqrt(side) / (1.0 + abs(way.z)), 1.0);
}

#ifndef SHADOWS_DISABLED
// Shadows of smoke are dots in Bayer's order, which repeats after four. Four by four reads, one dot apart,
// see each dot of the pattern once wherever they start, so it can't be seen.
half smoke_shadow(vec2 uv, float depth, vec4 uv_rect, float dot_size) {
	vec2 texel = scene_data_block.data.shadow_atlas_pixel_size;
	vec2 from = uv_rect.xy + texel;
	vec2 to = uv_rect.xy + uv_rect.zw - texel;
	float sum = 0.0;
	for (int i = 0; i < 16; i++) {
		vec2 place = uv + (vec2(i & 3, i >> 2) - 1.5) * dot_size * texel;
		sum += textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(clamp(place, from, to), depth, 1.0));
	}
	return half(sum / 16.0);
}
#endif

// Whether the light of a lamp gets to a place in the air, read once from its shadow map, also from the small ones
// of the lamp shadows. turn moves the spot by some texels: shadows of smoke are dots, and several reads see more of them.
float omni_reaches(uint idx, vec3 place, vec2 turn) {
	vec4 uv_rect = omni_lights.data[idx].atlas_rect;
	vec3 local_vert = (omni_lights.data[idx].shadow_matrix * vec4(place, 1.0)).xyz;
	float shadow_len = length(local_vert);
	vec3 way = local_vert / max(shadow_len, 1e-5);
	if (way.z >= 0.0) {
		uv_rect.xy += omni_lights.data[idx].direction.xy;
	}
	vec2 uv = uv_rect.xy + (way.xy / (1.0 + abs(way.z)) * 0.5 + 0.5) * uv_rect.zw;
	vec2 texel = scene_data_block.data.shadow_atlas_pixel_size;
	uv = clamp(uv + turn * omni_dot_size(idx, way) * texel, uv_rect.xy + texel, uv_rect.xy + uv_rect.zw - texel);
	float depth = 1.0 - (shadow_len - omni_lights.data[idx].shadow_bias) * omni_lights.data[idx].inv_radius;
	return textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(uv, depth, 1.0));
}

float spot_reaches(uint idx, vec3 place, vec2 turn) {
	vec4 splane = spot_lights.data[idx].shadow_matrix * vec4(place, 1.0);
	splane.z += spot_lights.data[idx].shadow_bias;
	splane /= splane.w;
	vec4 uv_rect = spot_lights.data[idx].atlas_rect;
	vec2 texel = scene_data_block.data.shadow_atlas_pixel_size;
	vec2 uv = clamp(splane.xy * uv_rect.zw + uv_rect.xy + turn * texel, uv_rect.xy + texel, uv_rect.xy + uv_rect.zw - texel);
	return textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(uv, splane.z, 1.0));
}
#endif

#ifdef LIGHT_SPOTS_USED
// How much light of a lamp the smoke gets on average, where it is seen. This is what makes beams in smoke:
// one place for each pixel would be lit or dark as a whole.
#define SPOT_TURN(i) (vec2(i & 3, i >> 2) - vec2(1.5, 0.5))

float omni_on_spots(uint idx, vec3 middle) {
	float opacity = max(omni_lights.data[idx].shadow_opacity, min(omni_lights.data[idx].small_shadow, 1.0));
	float sum = 0.0;
	float all = 0.0;
	for (int i = 0; i < 8; i++) {
		float share = light_spots[2 + (i >> 2)][i & 3];
		if (share <= 0.0) {
			continue;
		}
		all += share;
		vec3 place = middle + light_spots_way * light_spots[i >> 2][i & 3];
		float light = get_omni_attenuation(distance(omni_lights.data[idx].position, place), omni_lights.data[idx].inv_radius, omni_lights.data[idx].attenuation);
#ifndef SHADOWS_DISABLED
		if (light > 0.0 && opacity > 0.001) {
			light *= mix(1.0, omni_reaches(idx, place, SPOT_TURN(i)), opacity);
		}
#endif
		sum += light * share;
	}
	return sum / max(all, 1e-6);
}

float spot_on_spots(uint idx, vec3 middle) {
	float opacity = max(spot_lights.data[idx].shadow_opacity, min(spot_lights.data[idx].small_shadow, 1.0));
	float cone_angle = spot_lights.data[idx].cone_angle;
	float sum = 0.0;
	float all = 0.0;
	for (int i = 0; i < 8; i++) {
		float share = light_spots[2 + (i >> 2)][i & 3];
		if (share <= 0.0) {
			continue;
		}
		all += share;
		vec3 place = middle + light_spots_way * light_spots[i >> 2][i & 3];
		vec3 to_light = spot_lights.data[idx].position - place;
		float far = length(to_light);
		float light = get_omni_attenuation(far, spot_lights.data[idx].inv_radius, spot_lights.data[idx].attenuation);
		float scos = max(dot(-to_light / max(far, 1e-5), spot_lights.data[idx].direction), cone_angle);
		light *= 1.0 - pow(max(1e-4, (1.0 - scos) / (1.0 - cone_angle)), spot_lights.data[idx].cone_attenuation);
#ifndef SHADOWS_DISABLED
		if (light > 0.0 && opacity > 0.001) {
			light *= mix(1.0, spot_reaches(idx, place, SPOT_TURN(i)), opacity);
		}
#endif
		sum += light * share;
	}
	return sum / max(all, 1e-6);
}

#ifdef LAMP_SHADOWS_USED // Forward+ only.
float sun_on_spots(uint idx, vec3 middle) {
	float sum = 0.0;
	float all = 0.0;
	for (int i = 0; i < 8; i++) {
		float share = light_spots[2 + (i >> 2)][i & 3];
		if (share <= 0.0) {
			continue;
		}
		all += share;
		vec3 place = middle + light_spots_way * light_spots[i >> 2][i & 3];
		bvec4 closer = lessThan(vec4(-place.z), directional_lights.data[idx].shadow_split_offsets);
		float light = 1.0;
		if (any(closer)) { // A sun with fewer splits leaves the others at zero.
			mat4 to_map = closer.x ? directional_lights.data[idx].shadow_matrix1 : (closer.y ? directional_lights.data[idx].shadow_matrix2 : (closer.z ? directional_lights.data[idx].shadow_matrix3 : directional_lights.data[idx].shadow_matrix4));
			vec4 at = to_map * vec4(place, 1.0);
			at.xy = at.xy / at.w + SPOT_TURN(i) * scene_data_block.data.directional_shadow_pixel_size;
			light = textureProj(sampler2DShadow(directional_shadow_atlas, shadow_sampler), vec4(at.xy, at.z / at.w, 1.0));
			light = mix(light, 1.0, smoothstep(directional_lights.data[idx].fade_from, directional_lights.data[idx].fade_to, place.z));
		}
		sum += light * share;
	}
	return all > 0.0 ? mix(1.0, sum / all, directional_lights.data[idx].shadow_opacity) : 1.0;
}
#endif
#endif // LIGHT_SPOTS_USED

void light_process_omni(uint idx, vec3 vertex, hvec3 eye_vec, hvec3 normal, vec3 vertex_ddx, vec3 vertex_ddy, hvec3 f0, half roughness, half metallic, float taa_frame_count, hvec3 albedo MATHDOT_F82_PARAM, inout half alpha, vec2 screen_uv, hvec3 energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
		hvec3 backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
		hvec4 transmittance_color,
		half transmittance_depth,
		half transmittance_boost,
#endif
#ifdef LIGHT_RIM_USED
		half rim, half rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
		half clearcoat, half clearcoat_roughness, hvec3 vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
		hvec3 binormal, hvec3 tangent, half anisotropy,
#endif
		inout hvec3 diffuse_light, inout hvec3 specular_light) {

	// Omni light attenuation.
	vec3 light_rel_vec = omni_lights.data[idx].position - vertex;
	float light_length = length(light_rel_vec);
	half omni_attenuation = get_omni_attenuation(light_length, omni_lights.data[idx].inv_radius, omni_lights.data[idx].attenuation);

#ifdef LIGHT_SPOTS_USED
	omni_attenuation = half(omni_on_spots(idx, vertex));
	if (omni_attenuation <= HALF_FLT_MIN) {
		return;
	}
#endif

	// Compute size.
	half size = half(0.0);
	if (sc_use_light_soft_shadows() && omni_lights.data[idx].size > 0.0) {
		half t = half(omni_lights.data[idx].size / max(0.001, light_length));
		size = half(1.0) / sqrt(half(1.0) + t * t);
		size = max(half(1.0) - size, half(0.0));
	}

#ifdef MATHDOT_LAMP_SKIP_FACING_AWAY
	// The standard material gets nothing from a light behind the surface, with or without a shadow.
	if (size + dot(normal, hvec3(light_rel_vec / light_length)) <= half(0.0)) {
		return;
	}
#endif

	half shadow = half(1.0);
#if defined(SPECULAR_HAIR) && !defined(SHADOWS_DISABLED)
	if (omni_attenuation > HALF_FLT_MIN && omni_lights.data[idx].shadow_opacity > 0.001) {
		hair_light_from_omni(idx, vertex, taa_frame_count);
	}
#elif !defined(SHADOWS_DISABLED) && !defined(LIGHT_SPOTS_USED)
	// Omni light shadow.
	if (omni_attenuation > HALF_FLT_MIN && omni_lights.data[idx].shadow_opacity > 0.001) {
		// there is a shadowmap
		vec2 texel_size = scene_data_block.data.shadow_atlas_pixel_size;
		vec4 base_uv_rect = omni_lights.data[idx].atlas_rect;
		base_uv_rect.xy += texel_size;
		base_uv_rect.zw -= texel_size * 2.0;

		// Omni lights use direction.xy to store to store the offset between the two paraboloid regions
		vec2 flip_offset = omni_lights.data[idx].direction.xy;

		vec3 local_vert = (omni_lights.data[idx].shadow_matrix * vec4(vertex, 1.0)).xyz;

		float shadow_len = length(local_vert); //need to remember shadow len from here
		vec3 shadow_dir = normalize(local_vert);

		vec3 local_normal = normalize(mat3(omni_lights.data[idx].shadow_matrix) * vec3(normal));
		vec3 normal_bias = local_normal * omni_lights.data[idx].shadow_normal_bias * (1.0 - abs(dot(local_normal, shadow_dir)));

		if (sc_use_light_soft_shadows() && omni_lights.data[idx].soft_shadow_size > 0.0) {
			//soft shadow

			//find blocker

			float blocker_count = 0.0;
			float blocker_average = 0.0;

			mat2 disk_rotation;
			{
				float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
				float sr = sin(r);
				float cr = cos(r);
				disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
			}

			vec3 basis_normal = shadow_dir;
			vec3 v0 = abs(basis_normal.z) < 0.999 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
			vec3 tangent = normalize(cross(v0, basis_normal));
			vec3 bitangent = normalize(cross(tangent, basis_normal));
			float z_norm = 1.0 - shadow_len * omni_lights.data[idx].inv_radius;

			tangent *= omni_lights.data[idx].soft_shadow_size * omni_lights.data[idx].soft_shadow_scale;
			bitangent *= omni_lights.data[idx].soft_shadow_size * omni_lights.data[idx].soft_shadow_scale;

			SPEC_CONSTANT_LOOP_ANNOTATION
			for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
				vec2 disk = disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy;

				vec3 pos = local_vert + tangent * disk.x + bitangent * disk.y;

				pos = normalize(pos);

				vec4 uv_rect = base_uv_rect;

				if (pos.z >= 0.0) {
					uv_rect.xy += flip_offset;
				}

				pos.z = 1.0 + abs(pos.z);
				pos.xy /= pos.z;

				pos.xy = pos.xy * 0.5 + 0.5;
				pos.xy = uv_rect.xy + pos.xy * uv_rect.zw;

				float d = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), pos.xy, 0.0).r;
				if (d > z_norm) {
					blocker_average += d;
					blocker_count += 1.0;
				}
			}

			if (blocker_count > 0.0) {
				//blockers found, do soft shadow
				blocker_average /= blocker_count;
				float penumbra = (-z_norm + blocker_average) / (1.0 - blocker_average);
				tangent *= penumbra;
				bitangent *= penumbra;

				z_norm += omni_lights.data[idx].inv_radius * omni_lights.data[idx].shadow_bias;

				shadow = half(0.0);

				SPEC_CONSTANT_LOOP_ANNOTATION
				for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
					vec2 disk = disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy;
					vec3 pos = local_vert + tangent * disk.x + bitangent * disk.y;

					pos = normalize(pos);
					pos = normalize(pos + normal_bias);

					vec4 uv_rect = base_uv_rect;

					if (pos.z >= 0.0) {
						uv_rect.xy += flip_offset;
					}

					pos.z = 1.0 + abs(pos.z);
					pos.xy /= pos.z;

					pos.xy = pos.xy * 0.5 + 0.5;
					pos.xy = uv_rect.xy + pos.xy * uv_rect.zw;
					shadow += half(textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(pos.xy, z_norm, 1.0)));
				}

				shadow /= half(sc_penumbra_shadow_samples());
				shadow = mix(half(1.0), shadow, half(omni_lights.data[idx].shadow_opacity));

			} else {
				//no blockers found, so no shadow
				shadow = half(1.0);
			}
		} else {
			vec4 uv_rect = base_uv_rect;

			vec3 shadow_sample = normalize(shadow_dir + normal_bias);
			if (shadow_sample.z >= 0.0) {
				uv_rect.xy += flip_offset;
				flip_offset *= -1.0;
			}

			shadow_sample.z = 1.0 + abs(shadow_sample.z);
			vec2 pos = shadow_sample.xy / shadow_sample.z;
			float depth = shadow_len - omni_lights.data[idx].shadow_bias;
			depth *= omni_lights.data[idx].inv_radius;
			depth = 1.0 - depth;
#ifdef LAMP_SHADOWS_USED
			if (abs(omni_lights.data[idx].lamp_shadow - 0.5) > 1.0) {
				shadow = mix(half(1.0), smoke_shadow(uv_rect.xy + (pos * 0.5 + 0.5) * uv_rect.zw, depth, uv_rect, omni_dot_size(idx, vec3(shadow_sample.xy, shadow_sample.z - 1.0))), half(omni_lights.data[idx].shadow_opacity));
			} else
#endif
			shadow = mix(half(1.0), sample_omni_pcf_shadow(shadow_atlas, omni_lights.data[idx].soft_shadow_scale / shadow_sample.z, pos, uv_rect, flip_offset, depth, taa_frame_count), half(omni_lights.data[idx].shadow_opacity));
		}
	}
#endif

	vec3 color = omni_lights.data[idx].color;
#ifdef LAMP_SHADOWS_USED
	if (omni_lights.data[idx].lamp_shadow > 0.5) {
		color *= lamp_shadows;
#if !defined(SHADOWS_DISABLED) && !defined(LIGHT_SPOTS_USED)
		// See-through things aren't in the picture that the lamp shadows are made from. They take the lamp's small map.
		if (omni_lights.data[idx].small_shadow > 0.5 && (implementation_data.ss_effects_flags & (SCREEN_SPACE_EFFECTS_FLAGS_SMOKE_LIGHT | SCREEN_SPACE_EFFECTS_FLAGS_USE_LAMP_SHADOWS)) == SCREEN_SPACE_EFFECTS_FLAGS_SMOKE_LIGHT) {
			color *= 0.25 * (omni_reaches(idx, vertex, vec2(-0.5, -1.5)) + omni_reaches(idx, vertex, vec2(1.5, -0.5)) + omni_reaches(idx, vertex, vec2(0.5, 1.5)) + omni_reaches(idx, vertex, vec2(-1.5, 0.5)));
		}
#endif
	}
#endif

#ifdef LIGHT_TRANSMITTANCE_USED
	half transmittance_z = transmittance_depth; //no transmittance by default
	transmittance_color.a *= omni_attenuation;
#ifndef SHADOWS_DISABLED
	if (omni_lights.data[idx].shadow_opacity > 0.001) {
		// Redo shadowmapping, but shrink the model a bit to avoid artifacts.
		vec2 texel_size = scene_data_block.data.shadow_atlas_pixel_size;
		vec4 uv_rect = omni_lights.data[idx].atlas_rect;
		uv_rect.xy += texel_size;
		uv_rect.zw -= texel_size * 2.0;

		// Omni lights use direction.xy to store to store the offset between the two paraboloid regions
		vec2 flip_offset = omni_lights.data[idx].direction.xy;

		vec3 local_vert = (omni_lights.data[idx].shadow_matrix * vec4(vertex - normal * lamp_transmittance_bias(omni_lights.data[idx].transmittance_bias), 1.0)).xyz;

		float shadow_len = length(local_vert); //need to remember shadow len from here
		float texel = 2.0 * (shadow_len + abs(local_vert.z)) * texel_size.x / uv_rect.z;
		vec3 shadow_sample = normalize(local_vert - lamp_skin_inside(mat3(omni_lights.data[idx].shadow_matrix) * vec3(normal), texel));

		if (shadow_sample.z >= 0.0) {
			uv_rect.xy += flip_offset;
			flip_offset *= -1.0;
		}

		shadow_sample.z = 1.0 + abs(shadow_sample.z);
		vec2 pos = shadow_sample.xy / shadow_sample.z;
		float depth = shadow_len * omni_lights.data[idx].inv_radius;
		depth = 1.0 - depth;

		pos = pos * 0.5 + 0.5;
		pos = uv_rect.xy + pos * uv_rect.zw;
		float shadow_z = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), pos, 0.0).r;
		transmittance_z = half((depth - shadow_z) / omni_lights.data[idx].inv_radius);
		transmittance_z = lamp_way_through(transmittance_z, texel);
	}
#endif // !SHADOWS_DISABLED
#endif // LIGHT_TRANSMITTANCE_USED

	if (sc_use_light_projector() && omni_lights.data[idx].projector_rect != vec4(0.0)) {
		vec3 local_v = (omni_lights.data[idx].shadow_matrix * vec4(vertex, 1.0)).xyz;
		local_v = normalize(local_v);

		vec4 atlas_rect = omni_lights.data[idx].projector_rect;

		if (local_v.z >= 0.0) {
			atlas_rect.y += atlas_rect.w;
		}

		local_v.z = 1.0 + abs(local_v.z);

		local_v.xy /= local_v.z;
		local_v.xy = local_v.xy * 0.5 + 0.5;
		vec2 proj_uv = local_v.xy * atlas_rect.zw;

		// Clamp the uv coordinates to prevent bleeding from neighboring decals.
		vec2 texel_size = 1.0 / vec2(textureSize(sampler2D(decal_atlas_srgb, light_projector_sampler), 0));
		proj_uv = clamp(proj_uv, texel_size * 0.5, atlas_rect.zw - texel_size * 0.5);

		if (sc_projector_use_mipmaps()) {
			vec2 proj_uv_ddx;
			vec2 proj_uv_ddy;
			{
				vec3 local_v_ddx = (omni_lights.data[idx].shadow_matrix * vec4(vertex + vertex_ddx, 1.0)).xyz;
				local_v_ddx = normalize(local_v_ddx);

				if (local_v_ddx.z >= 0.0) {
					local_v_ddx.z += 1.0;
				} else {
					local_v_ddx.z = 1.0 - local_v_ddx.z;
				}

				local_v_ddx.xy /= local_v_ddx.z;
				local_v_ddx.xy = local_v_ddx.xy * 0.5 + 0.5;

				proj_uv_ddx = local_v_ddx.xy * atlas_rect.zw - proj_uv;

				vec3 local_v_ddy = (omni_lights.data[idx].shadow_matrix * vec4(vertex + vertex_ddy, 1.0)).xyz;
				local_v_ddy = normalize(local_v_ddy);

				if (local_v_ddy.z >= 0.0) {
					local_v_ddy.z += 1.0;
				} else {
					local_v_ddy.z = 1.0 - local_v_ddy.z;
				}

				local_v_ddy.xy /= local_v_ddy.z;
				local_v_ddy.xy = local_v_ddy.xy * 0.5 + 0.5;

				proj_uv_ddy = local_v_ddy.xy * atlas_rect.zw - proj_uv;
			}

			vec4 proj = textureGrad(sampler2D(decal_atlas_srgb, light_projector_sampler), proj_uv + atlas_rect.xy, proj_uv_ddx, proj_uv_ddy);
			color *= proj.rgb * proj.a;
		} else {
			vec4 proj = textureLod(sampler2D(decal_atlas_srgb, light_projector_sampler), proj_uv + atlas_rect.xy, 0.0);
			color *= proj.rgb * proj.a;
		}
	}

	vec3 light_rel_vec_norm = light_rel_vec / light_length;
	light_compute(normal, hvec3(light_rel_vec_norm), eye_vec, size, hvec3(color), false, omni_attenuation * shadow, f0, roughness, metallic, half(omni_lights.data[idx].specular_amount), albedo MATHDOT_F82_ARG, alpha, screen_uv, energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
			backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
			transmittance_color,
			transmittance_depth,
			transmittance_boost,
			transmittance_z,
#endif
#ifdef LIGHT_RIM_USED
			rim * omni_attenuation, rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
			clearcoat, clearcoat_roughness, vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
			binormal, tangent, anisotropy,
#endif
			diffuse_light,
			specular_light);
}

vec2 normal_to_panorama(vec3 n) {
	n = normalize(n);
	vec2 panorama_coords = vec2(atan(n.x, n.z), acos(-n.y));

	if (panorama_coords.x < 0.0) {
		panorama_coords.x += M_PI * 2.0;
	}

	panorama_coords /= vec2(M_PI * 2.0, M_PI);
	return panorama_coords;
}

void light_process_spot(uint idx, vec3 vertex, hvec3 eye_vec, hvec3 normal, vec3 vertex_ddx, vec3 vertex_ddy, hvec3 f0, half roughness, half metallic, float taa_frame_count, hvec3 albedo MATHDOT_F82_PARAM, inout half alpha, vec2 screen_uv, hvec3 energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
		hvec3 backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
		hvec4 transmittance_color,
		half transmittance_depth,
		half transmittance_boost,
#endif
#ifdef LIGHT_RIM_USED
		half rim, half rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
		half clearcoat, half clearcoat_roughness, hvec3 vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
		hvec3 binormal, hvec3 tangent, half anisotropy,
#endif
		inout hvec3 diffuse_light,
		inout hvec3 specular_light) {

	// Spot light attenuation.
	vec3 light_rel_vec = spot_lights.data[idx].position - vertex;
	float light_length = length(light_rel_vec);
	hvec3 light_rel_vec_norm = hvec3(light_rel_vec / light_length);
	half spot_attenuation = get_omni_attenuation(light_length, spot_lights.data[idx].inv_radius, spot_lights.data[idx].attenuation);
	vec3 spot_dir = spot_lights.data[idx].direction;
	float cone_angle = spot_lights.data[idx].cone_angle;
	float scos = max(dot(-vec3(light_rel_vec_norm), spot_dir), cone_angle);

	// This conversion to a highp float is crucial to prevent light leaking due to precision errors.
	float spot_rim = max(1e-4, (1.0 - scos) / (1.0 - cone_angle));
	spot_attenuation *= half(1.0 - pow(spot_rim, spot_lights.data[idx].cone_attenuation));

#ifdef LIGHT_SPOTS_USED
	spot_attenuation = half(spot_on_spots(idx, vertex));
	if (spot_attenuation <= HALF_FLT_MIN) {
		return;
	}
#endif

	// Compute size.
	half size = half(0.0);
	if (sc_use_light_soft_shadows() && spot_lights.data[idx].size > 0.0) {
		half t = half(spot_lights.data[idx].size / max(0.001, light_length));
		size = half(1.0) / sqrt(half(1.0) + t * t);
		size = max(half(1.0) - size, half(0.0));
	}

#ifdef MATHDOT_LAMP_SKIP_FACING_AWAY
	// The standard material gets nothing from a light behind the surface, with or without a shadow.
	if (size + dot(normal, light_rel_vec_norm) <= half(0.0)) {
		return;
	}
#endif

	half shadow = half(1.0);
#if defined(SPECULAR_HAIR) && !defined(SHADOWS_DISABLED)
	if (spot_attenuation > HALF_FLT_MIN && spot_lights.data[idx].shadow_opacity > 0.001) {
		hair_light_from_spot(idx, vertex, min(0.025, 1.0 / spot_lights.data[idx].inv_radius), taa_frame_count);
	}
#elif !defined(SHADOWS_DISABLED) && !defined(LIGHT_SPOTS_USED)
	// Spot light shadow.
	if (spot_attenuation > HALF_FLT_MIN && spot_lights.data[idx].shadow_opacity > 0.001) {
		vec3 normal_bias = vec3(normal) * light_length * spot_lights.data[idx].shadow_normal_bias * (1.0 - abs(dot(normal, light_rel_vec_norm)));

		//there is a shadowmap
		vec4 v = vec4(vertex + normal_bias, 1.0);

		vec4 splane = (spot_lights.data[idx].shadow_matrix * v);
		splane.z += spot_lights.data[idx].shadow_bias;
		splane /= splane.w;

		if (sc_use_light_soft_shadows() && spot_lights.data[idx].soft_shadow_size > 0.0) {
			//soft shadow

			//find blocker
			float z_norm = dot(spot_dir, -light_rel_vec) * spot_lights.data[idx].inv_radius;

			vec2 shadow_uv = splane.xy * spot_lights.data[idx].atlas_rect.zw + spot_lights.data[idx].atlas_rect.xy;

			float blocker_count = 0.0;
			float blocker_average = 0.0;

			mat2 disk_rotation;
			{
				float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
				float sr = sin(r);
				float cr = cos(r);
				disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
			}

			float uv_size = spot_lights.data[idx].soft_shadow_size * z_norm * spot_lights.data[idx].soft_shadow_scale;
			vec2 clamp_max = spot_lights.data[idx].atlas_rect.xy + spot_lights.data[idx].atlas_rect.zw;

			SPEC_CONSTANT_LOOP_ANNOTATION
			for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
				vec2 suv = shadow_uv + (disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy) * uv_size;
				suv = clamp(suv, spot_lights.data[idx].atlas_rect.xy, clamp_max);
				float d = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), suv, 0.0).r;
				if (d > splane.z) {
					blocker_average += d;
					blocker_count += 1.0;
				}
			}

			if (blocker_count > 0.0) {
				//blockers found, do soft shadow
				blocker_average /= blocker_count;
				float penumbra = (-z_norm + blocker_average) / (1.0 - blocker_average);
				uv_size *= penumbra;

				shadow = half(0.0);

				SPEC_CONSTANT_LOOP_ANNOTATION
				for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
					vec2 suv = shadow_uv + (disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy) * uv_size;
					suv = clamp(suv, spot_lights.data[idx].atlas_rect.xy, clamp_max);
					shadow += half(textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(suv, splane.z, 1.0)));
				}

				shadow /= half(sc_penumbra_shadow_samples());
				shadow = mix(half(1.0), shadow, half(spot_lights.data[idx].shadow_opacity));

			} else {
				//no blockers found, so no shadow
				shadow = half(1.0);
			}
		} else {
			//hard shadow
			vec3 shadow_uv = vec3(splane.xy * spot_lights.data[idx].atlas_rect.zw + spot_lights.data[idx].atlas_rect.xy, splane.z);
#ifdef LAMP_SHADOWS_USED
			if (abs(spot_lights.data[idx].lamp_shadow - 0.5) > 1.0) {
				shadow = mix(half(1.0), smoke_shadow(shadow_uv.xy, shadow_uv.z, spot_lights.data[idx].atlas_rect, 1.0), half(spot_lights.data[idx].shadow_opacity));
			} else
#endif
			shadow = mix(half(1.0), sample_pcf_shadow(shadow_atlas, spot_lights.data[idx].soft_shadow_scale * scene_data_block.data.shadow_atlas_pixel_size, shadow_uv, taa_frame_count), half(spot_lights.data[idx].shadow_opacity));
		}
	}
#endif // SHADOWS_DISABLED

	vec3 color = spot_lights.data[idx].color;
#ifdef LAMP_SHADOWS_USED
	if (spot_lights.data[idx].lamp_shadow > 0.5) {
		color *= lamp_shadows;
#if !defined(SHADOWS_DISABLED) && !defined(LIGHT_SPOTS_USED)
		// See-through things aren't in the picture that the lamp shadows are made from. They take the lamp's small map.
		if (spot_lights.data[idx].small_shadow > 0.5 && (implementation_data.ss_effects_flags & (SCREEN_SPACE_EFFECTS_FLAGS_SMOKE_LIGHT | SCREEN_SPACE_EFFECTS_FLAGS_USE_LAMP_SHADOWS)) == SCREEN_SPACE_EFFECTS_FLAGS_SMOKE_LIGHT) {
			color *= 0.25 * (spot_reaches(idx, vertex, vec2(-0.5, -1.5)) + spot_reaches(idx, vertex, vec2(1.5, -0.5)) + spot_reaches(idx, vertex, vec2(0.5, 1.5)) + spot_reaches(idx, vertex, vec2(-1.5, 0.5)));
		}
#endif
	}
#endif

#ifdef LIGHT_TRANSMITTANCE_USED
	half transmittance_z = transmittance_depth;
	transmittance_color.a *= spot_attenuation;
#ifndef SHADOWS_DISABLED
	if (spot_lights.data[idx].shadow_opacity > 0.001) {
		float cone_cos = max(spot_lights.data[idx].cone_angle, 0.02);
		float texel = 2.0 * sqrt(max(1.0 - cone_cos * cone_cos, 0.0)) / cone_cos * dot(spot_dir, -light_rel_vec) * scene_data_block.data.shadow_atlas_pixel_size.x / spot_lights.data[idx].atlas_rect.z;
		vec4 splane = (spot_lights.data[idx].shadow_matrix * vec4(vertex - vec3(normal) * lamp_transmittance_bias(spot_lights.data[idx].transmittance_bias) - lamp_skin_inside(vec3(normal), texel), 1.0));
		splane /= splane.w;

		vec3 shadow_uv = vec3(splane.xy * spot_lights.data[idx].atlas_rect.zw + spot_lights.data[idx].atlas_rect.xy, splane.z);
		float shadow_z = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), shadow_uv.xy, 0.0).r;

		shadow_z = shadow_z * 2.0 - 1.0;
		float z_far = 1.0 / spot_lights.data[idx].inv_radius;
		float z_near = 0.01;
		shadow_z = 2.0 * z_near * z_far / (z_far + z_near - shadow_z * (z_far - z_near));

		//distance to light plane
		float z = dot(spot_dir, -light_rel_vec);
		if (lamp_through_skin()) {
			// The shadow map holds 1 near the lamp and 0 far away. Read it that way, with the near plane it is drawn with.
			z_near = min(0.025, z_far);
			shadow_z = z_near * z_far / (textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), shadow_uv.xy, 0.0).r * (z_far - z_near) + z_near);
		}
		transmittance_z = half(z - shadow_z);
		transmittance_z = lamp_way_through(transmittance_z, texel);
	}
#endif // !SHADOWS_DISABLED
#endif // LIGHT_TRANSMITTANCE_USED

	if (sc_use_light_projector() && spot_lights.data[idx].projector_rect != vec4(0.0)) {
		vec4 splane = (spot_lights.data[idx].shadow_matrix * vec4(vertex, 1.0));
		splane /= splane.w;

		vec2 proj_uv = splane.xy * spot_lights.data[idx].projector_rect.zw;

		if (sc_projector_use_mipmaps()) {
			//ensure we have proper mipmaps
			vec4 splane_ddx = (spot_lights.data[idx].shadow_matrix * vec4(vertex + vertex_ddx, 1.0));
			splane_ddx /= splane_ddx.w;
			vec2 proj_uv_ddx = splane_ddx.xy * spot_lights.data[idx].projector_rect.zw - proj_uv;

			vec4 splane_ddy = (spot_lights.data[idx].shadow_matrix * vec4(vertex + vertex_ddy, 1.0));
			splane_ddy /= splane_ddy.w;
			vec2 proj_uv_ddy = splane_ddy.xy * spot_lights.data[idx].projector_rect.zw - proj_uv;

			vec4 proj = textureGrad(sampler2D(decal_atlas_srgb, light_projector_sampler), proj_uv + spot_lights.data[idx].projector_rect.xy, proj_uv_ddx, proj_uv_ddy);
			color *= proj.rgb * proj.a;
		} else {
			vec4 proj = textureLod(sampler2D(decal_atlas_srgb, light_projector_sampler), proj_uv + spot_lights.data[idx].projector_rect.xy, 0.0);
			color *= proj.rgb * proj.a;
		}
	}

	light_compute(normal, hvec3(light_rel_vec_norm), eye_vec, size, hvec3(color), false, spot_attenuation * shadow, f0, roughness, metallic, half(spot_lights.data[idx].specular_amount), albedo MATHDOT_F82_ARG, alpha, screen_uv, energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
			backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
			transmittance_color,
			transmittance_depth,
			transmittance_boost,
			transmittance_z,
#endif
#ifdef LIGHT_RIM_USED
			rim * spot_attenuation, rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
			clearcoat, clearcoat_roughness, vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
			binormal, tangent, anisotropy,
#endif

			diffuse_light, specular_light);
}

// implementation of area lights with Linearly Transformed Cosines (LTC): https://eheitzresearch.wordpress.com/415-2/
void light_process_area(uint idx, vec3 vertex, hvec3 eye_vec, hvec3 normal, vec3 vertex_ddx, vec3 vertex_ddy, hvec3 f0, half roughness, half metallic, float taa_frame_count, hvec3 albedo MATHDOT_F82_PARAM, inout half alpha, vec2 screen_uv, hvec3 energy_compensation,
#ifdef LIGHT_BACKLIGHT_USED
		hvec3 backlight,
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
		hvec4 transmittance_color,
		half transmittance_depth,
		half transmittance_boost,
#endif
#ifdef LIGHT_RIM_USED
		half rim, half rim_tint,
#endif
#ifdef LIGHT_CLEARCOAT_USED
		half clearcoat, half clearcoat_roughness, hvec3 vertex_normal,
#endif
#ifdef LIGHT_ANISOTROPY_USED
		hvec3 binormal, hvec3 tangent, half anisotropy,
#endif
		inout hvec3 diffuse_light, inout hvec3 specular_light) {
	half EPSILON = half(1e-7);
	hvec3 area_width = hvec3(area_lights.data[idx].area_width);
	hvec3 area_height = hvec3(area_lights.data[idx].area_height);

	if (dot(area_width, area_width) < EPSILON || dot(area_height, area_height) < EPSILON) { // area is 0
		return;
	}

	if (dot(area_lights.data[idx].direction, vertex - area_lights.data[idx].position) <= 0) {
		return; // vertex is behind light
	}

	half a_len = length(area_width);
	half b_len = length(area_height);
	half a_half_len = a_len / half(2.0);
	half b_half_len = b_len / half(2.0);
	hvec3 light_center = hvec3(area_lights.data[idx].position);
	hvec3 light_to_vert = hvec3(vertex) - light_center;
	hvec3 area_a_dir = normalize(area_width);
	hvec3 area_b_dir = normalize(area_height);
	hvec3 area_direction = hvec3(area_lights.data[idx].direction);
	hvec3 pos_local_to_light = hvec3(dot(light_to_vert, area_a_dir), dot(light_to_vert, area_b_dir), dot(light_to_vert, -area_direction));

	hvec3 closest_point_local_to_light = hvec3(clamp(pos_local_to_light.x, -a_half_len, a_half_len), clamp(pos_local_to_light.y, -b_half_len, b_half_len), 0);
	half dist = saturateHalf(length(closest_point_local_to_light - pos_local_to_light));

	half light_length = max(half(0.0), dist);
	half light_attenuation_raw = saturateHalf(get_omni_attenuation(light_length, area_lights.data[idx].inv_radius, area_lights.data[idx].attenuation));
	half light_attenuation_ltc = saturateHalf(light_attenuation_raw * light_length * light_length); // solid angle already decreases by inverse square, so attenuation power is 2.0 by default -> subtract 2.0
	half shadow = half(1.0);

#ifndef SHADOWS_DISABLED
	// Area light shadow.
	if (light_attenuation_raw > HALF_FLT_MIN && area_lights.data[idx].shadow_opacity > 0.001) {
		// there is a shadowmap
		vec2 texel_size = scene_data_block.data.shadow_atlas_pixel_size;
		vec4 base_uv_rect = area_lights.data[idx].atlas_rect;
		base_uv_rect.xy += texel_size;
		base_uv_rect.zw -= texel_size * 2.0;

		vec3 local_vert = (area_lights.data[idx].shadow_matrix * vec4(vertex, 1.0)).xyz;

		float shadow_len = length(local_vert); //need to remember shadow len from here
		vec3 shadow_dir = normalize(local_vert);

		vec3 local_normal = normalize(mat3(area_lights.data[idx].shadow_matrix) * vec3(normal));
		vec3 normal_bias = local_normal * area_lights.data[idx].shadow_normal_bias * (1.0 - abs(dot(local_normal, shadow_dir)));

		float inv_center_range = area_lights.data[idx].cone_attenuation;

		if (sc_use_light_soft_shadows() && area_lights.data[idx].soft_shadow_size > 0.0) {
			//soft shadow

			//find blocker

			float blocker_count = 0.0;
			float blocker_average = 0.0;

			mat2 disk_rotation;
			{
				float r = quick_hash(gl_FragCoord.xy + vec2(taa_frame_count * 5.588238)) * 2.0 * M_PI;
				float sr = sin(r);
				float cr = cos(r);
				disk_rotation = mat2(vec2(cr, -sr), vec2(sr, cr));
			}

			vec3 basis_normal = shadow_dir;
			vec3 v0 = abs(basis_normal.z) < 0.999 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
			vec3 tangent = normalize(cross(v0, basis_normal));
			vec3 bitangent = normalize(cross(tangent, basis_normal));
			float z_norm = 1.0 - shadow_len * inv_center_range;

			tangent *= area_lights.data[idx].soft_shadow_size * area_lights.data[idx].soft_shadow_scale;
			bitangent *= area_lights.data[idx].soft_shadow_size * area_lights.data[idx].soft_shadow_scale;

			SPEC_CONSTANT_LOOP_ANNOTATION
			for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
				vec2 disk = disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy;

				vec3 pos = local_vert + tangent * disk.x + bitangent * disk.y;

				pos = normalize(pos);

				vec4 uv_rect = base_uv_rect;

				pos.z = 1.0 + abs(pos.z);
				pos.xy /= pos.z;

				pos.xy = pos.xy * 0.5 + 0.5;
				pos.xy = uv_rect.xy + pos.xy * uv_rect.zw;

				float d = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), pos.xy, 0.0).r;
				if (d > z_norm) {
					blocker_average += d;
					blocker_count += 1.0;
				}
			}

			if (blocker_count > 0.0) {
				//blockers found, do soft shadow
				blocker_average /= blocker_count;
				float penumbra = (-z_norm + blocker_average) / (1.0 - blocker_average);
				tangent *= penumbra;
				bitangent *= penumbra;

				z_norm += inv_center_range * area_lights.data[idx].shadow_bias;

				shadow = half(0.0);

				SPEC_CONSTANT_LOOP_ANNOTATION
				for (uint i = 0; i < sc_penumbra_shadow_samples(); i++) {
					vec2 disk = disk_rotation * scene_data_block.data.penumbra_shadow_kernel[i].xy;
					vec3 pos = local_vert + tangent * disk.x + bitangent * disk.y;

					pos = normalize(pos);
					pos = normalize(pos + normal_bias);

					vec4 uv_rect = base_uv_rect;

					pos.z = 1.0 + abs(pos.z);
					pos.xy /= pos.z;

					pos.xy = pos.xy * 0.5 + 0.5;
					pos.xy = uv_rect.xy + pos.xy * uv_rect.zw;
					shadow += half(textureProj(sampler2DShadow(shadow_atlas, shadow_sampler), vec4(pos.xy, z_norm, 1.0)));
				}

				shadow /= half(sc_penumbra_shadow_samples());
				shadow = mix(half(1.0), shadow, half(area_lights.data[idx].shadow_opacity));

			} else {
				//no blockers found, so no shadow
				shadow = half(1.0);
			}
		} else {
			vec4 uv_rect = base_uv_rect;

			vec3 shadow_sample = normalize(shadow_dir + normal_bias);

			shadow_sample.z = 1.0 + abs(shadow_sample.z);
			vec2 pos = shadow_sample.xy / shadow_sample.z;
			float depth = shadow_len - area_lights.data[idx].shadow_bias;
			depth *= inv_center_range;
			depth = 1.0 - depth;
			shadow = mix(half(1.0), sample_omni_pcf_shadow(shadow_atlas, area_lights.data[idx].soft_shadow_scale / shadow_sample.z, pos, uv_rect, vec2(0), depth, taa_frame_count), half(area_lights.data[idx].shadow_opacity));
		}
	}
#endif
	light_attenuation_ltc = light_attenuation_ltc * shadow;
	half light_attenuation = light_attenuation_raw * shadow;
	hvec3 color = hvec3(area_lights.data[idx].color);
	float max_mipmap = area_lights.data[idx].cone_angle;

	vec3 points[4];
	hvec3 h_area_width = area_width / half(2.0);
	hvec3 h_area_height = area_height / half(2.0);
	points[0] = area_lights.data[idx].position - h_area_width - h_area_height - vertex;
	points[1] = area_lights.data[idx].position + h_area_width - h_area_height - vertex;
	points[2] = area_lights.data[idx].position + h_area_width + h_area_height - vertex;
	points[3] = area_lights.data[idx].position - h_area_width + h_area_height - vertex;

	float ltc_diffuse = 0.0;
	vec3 ltc_diffuse_tex_color = vec3(1.0);
	float ltc_specular = 0.0;
	vec3 ltc_specular_tex_color = vec3(1.0);
	vec3 ltc_fresnel = vec3(0.0);
	hvec3 fresnel_color = hvec3(0.0);
	ltc_evaluate(vec3(normal), vec3(eye_vec), mat3(1), points, area_lights.data[idx].projector_rect, max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, ltc_diffuse, ltc_diffuse_tex_color);

#if !defined(SPECULAR_DISABLED) || (defined(LIGHT_CODE_USED) && defined(AREA_LIGHT_CODE_USED))
	ltc_evaluate_specular(vec3(normal), vec3(eye_vec), roughness, points, area_lights.data[idx].projector_rect, max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, SAMPLER_LINEAR_CLAMP, ltc_lut1, ltc_lut2, ltc_specular, ltc_fresnel, ltc_specular_tex_color);
	half f90 = clamp(dot(f0, hvec3(50.0 * 0.33)), metallic, half(1.0));
	fresnel_color = f0 * max(half(ltc_fresnel.x), half(0.0)) + (f90 - f0) * max(half(ltc_fresnel.y), half(0.0));
#ifdef MATHDOT_F82_ACTIVE
	fresnel_color = hvec3(mathdot_f82_area(vec3(fresnel_color), float(f90), max(ltc_fresnel, vec3(0.0)), metal_f82_parameters));
#endif
#endif

#if defined(LIGHT_CODE_USED) && defined(AREA_LIGHT_CODE_USED)
	// Light is written by the user shader.
	mat4 inv_view_matrix = transpose(mat4(scene_data_block.data.inv_view_matrix[0],
			scene_data_block.data.inv_view_matrix[1],
			scene_data_block.data.inv_view_matrix[2],
			vec4(0.0, 0.0, 0.0, 1.0)));
	mat4 read_view_matrix = transpose(mat4(scene_data_block.data.view_matrix[0],
			scene_data_block.data.view_matrix[1],
			scene_data_block.data.view_matrix[2],
			vec4(0.0, 0.0, 0.0, 1.0)));

#ifdef USING_MOBILE_RENDERER
	uint instance_index = draw_call.instance_index;
#else
	uint instance_index = instance_index_interp;
#endif

	mat4 read_model_matrix = transpose(mat4(instances.data[instance_index].transform[0],
			instances.data[instance_index].transform[1],
			instances.data[instance_index].transform[2],
			vec4(0.0, 0.0, 0.0, 1.0)));

#undef projection_matrix
#define projection_matrix scene_data_block.data.projection_matrix
#undef inv_projection_matrix
#define inv_projection_matrix scene_data_block.data.inv_projection_matrix

	vec2 read_viewport_size = scene_data_block.data.viewport_size;

#ifdef LIGHT_BACKLIGHT_USED
	vec3 backlight_highp = vec3(backlight);
#endif
	float roughness_highp = float(roughness);
	float metallic_highp = float(metallic);
	vec3 albedo_highp = vec3(albedo);
	float alpha_highp = float(alpha);
	vec3 normal_highp = vec3(normal);
	vec3 light_highp = (light_center - vertex) / light_length;
	vec3 view_highp = vec3(eye_vec);
	float specular_amount_highp = float(area_lights.data[idx].specular_amount);
	vec3 light_color_highp = vec3(color);
	float attenuation_highp = float(light_attenuation_ltc);
	vec3 diffuse_light_highp = vec3(diffuse_light);
	vec3 specular_light_highp = vec3(specular_light);
	bool is_directional = false;
	bool is_area = true;
	float light_disc_highp = 0.0;
	vec3 area_diffuse = ltc_diffuse * ltc_diffuse_tex_color;
	vec3 area_specular = ltc_specular * vec3(fresnel_color) * ltc_specular_tex_color;

#CODE : LIGHT

	alpha = half(alpha_highp);
	diffuse_light = hvec3(diffuse_light_highp);
	specular_light = hvec3(specular_light_highp);

#else
	half specular_amount = half(area_lights.data[idx].specular_amount);
	half area = a_len * b_len;
	half cc_attenuation = half(1.0);
#ifdef SURFACE_LAYERS_USED
	hvec3 diffuse_before = diffuse_light;
	hvec3 specular_before = specular_light;
	diffuse_light = hvec3(0.0);
	specular_light = hvec3(0.0);
#endif

#if defined(LIGHT_TRANSMITTANCE_USED) || defined(LIGHT_BACKLIGHT_USED) || defined(LIGHT_RIM_USED) || defined(DIFFUSE_TOON)
	hvec3 isotropic_light_color = hvec3(1.0); // independent of normal
	if (area_lights.data[idx].projector_rect != vec4(0.0)) {
		half lod = dist / sqrt(area);
		lod = log(half(2048.0) * lod) / log(half(3.0));

		hvec2 uv = (closest_point_local_to_light.xy + hvec2(a_half_len, b_half_len)) / hvec2(a_len, b_len);
		isotropic_light_color = hvec3(fetch_ltc_lod(vec2(hvec2(1.0) - uv), area_lights.data[idx].projector_rect, float(lod), max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP));
	}
#endif
#ifdef LIGHT_TRANSMITTANCE_USED
	{
		half transmittance_z = transmittance_depth;
		transmittance_color.a *= light_attenuation_raw; // not including shadows or ltc falloff
#ifndef SHADOWS_DISABLED
		if (area_lights.data[idx].shadow_opacity > 0.001) {
			// Redo shadowmapping, but shrink the model a bit to avoid artifacts.
			vec2 texel_size = scene_data_block.data.shadow_atlas_pixel_size;
			vec4 uv_rect = area_lights.data[idx].atlas_rect;
			uv_rect.xy += texel_size;
			uv_rect.zw -= texel_size * 2.0;
			vec3 local_vert = (area_lights.data[idx].shadow_matrix * vec4(vertex - vec3(normal) * lamp_transmittance_bias(area_lights.data[idx].transmittance_bias), 1.0)).xyz;

			float shadow_len = length(local_vert); //need to remember shadow len from here
			float texel = 2.0 * (shadow_len + abs(local_vert.z)) * texel_size.x / uv_rect.z;
			vec3 shadow_sample = normalize(local_vert - lamp_skin_inside(mat3(area_lights.data[idx].shadow_matrix) * vec3(normal), texel));

			shadow_sample.z = 1.0 + abs(shadow_sample.z);
			vec2 pos = shadow_sample.xy / shadow_sample.z;
			float inv_center_range = area_lights.data[idx].cone_attenuation;
			float depth = shadow_len * inv_center_range;
			depth = 1.0 - depth;

			pos = pos * 0.5 + 0.5;
			pos = uv_rect.xy + pos * uv_rect.zw;
			float shadow_z = textureLod(sampler2D(shadow_atlas, SAMPLER_LINEAR_CLAMP), pos, 0.0).r;
			transmittance_z = half((depth - shadow_z) / inv_center_range);
			transmittance_z = lamp_way_through(transmittance_z, texel);
		}
#endif
		// transmission can't use ltc_diffuse_tex_color, because for backface pixels texture would have to be sampled for opposite normal direction.
#ifdef SSS_MODE_SKIN
		diffuse_light += SSS_skin(half(ltc_diffuse), transmittance_depth, transmittance_z, transmittance_boost, transmittance_color, color * isotropic_light_color * area);
#else
		diffuse_light += SSS(half(ltc_diffuse), transmittance_depth, transmittance_z, transmittance_boost, transmittance_color, color * isotropic_light_color * area);
#endif
	}
#endif //LIGHT_TRANSMITTANCE_USED

#if defined(LIGHT_BACKLIGHT_USED) || defined(LIGHT_RIM_USED) || defined(DIFFUSE_TOON) || defined(SPECULAR_TOON)
	float solid_angle = quad_solid_angle(points);
#endif

#if defined(LIGHT_CLEARCOAT_USED)
	vec3 cc_specular_tex_color = vec3(1.0);
	float cc_specular_ltc = 0.0;
	vec3 cc_fresnel;
	ltc_evaluate_specular(vec3(vertex_normal), vec3(eye_vec), sqrt(mix(0.001, 0.1, float(clearcoat_roughness))), points, area_lights.data[idx].projector_rect, max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, SAMPLER_LINEAR_CLAMP, ltc_lut1, ltc_lut2, cc_specular_ltc, cc_fresnel, cc_specular_tex_color);
	half Fr = (half(0.04) * max(half(cc_fresnel.x), half(0.0)) + half(1.0 - 0.04) * max(half(cc_fresnel.y), half(0.0))) * clearcoat;
	cc_attenuation = half(1.0) - Fr;
	specular_light += half(cc_specular_ltc) * hvec3(cc_specular_tex_color) * Fr * color * light_attenuation_ltc * specular_amount;
#endif // LIGHT_CLEARCOAT_USED

	if (metallic < half(1.0)) {
#if defined(DIFFUSE_TOON)
		float backface_ltc_diffuse = 0.0;
		vec3 backface_ltc_tex_color_discard = vec3(1.0);
		ltc_evaluate(vec3(-normal), vec3(eye_vec), mat3(1), points, vec4(0.0), max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, backface_ltc_diffuse, backface_ltc_tex_color_discard);
		half NdotL = half((ltc_diffuse - backface_ltc_diffuse) / (max(solid_angle, 0.001) / M_PI));
		half diffuse_brdf_NL = smoothstep(-roughness, max(roughness, half(0.01)), NdotL) * half(1.0 / M_PI);
		diffuse_light += diffuse_brdf_NL * isotropic_light_color * color * area * light_attenuation * cc_attenuation;
#else
		diffuse_light += half(ltc_diffuse) * hvec3(ltc_diffuse_tex_color) * color * light_attenuation_ltc * cc_attenuation;
#endif // DIFFUSE_TOON

#if defined(LIGHT_BACKLIGHT_USED)
		// backlight can't use ltc_diffuse_tex_color, because for backface pixels texture would have to sampled for opposite normal direction.
		diffuse_light += color * max(half(solid_angle / M_PI) - half(ltc_diffuse), half(0.0)) * backlight * isotropic_light_color * light_attenuation_ltc;
#endif
	}

#if defined(LIGHT_RIM_USED) // same as for point lights
	half cNdotV = max(dot(normal, eye_vec), half(1e-4));
	half rim_light = pow(max(half(1e-4), half(1.0) - cNdotV), max(half(0.0), (half(1.0) - roughness) * half(16.0)));
	diffuse_light += rim_light * rim * mix(hvec3(1.0), albedo, rim_tint) * isotropic_light_color * color * half(solid_angle) * light_attenuation_ltc;
#endif

#if defined(SPECULAR_TOON)
	// If ltc_specular turns out to be not similar enough to RdotV, since its based on GGX, toon shading would need its own lookup-table.
	half mid = half(1.0) - roughness;
	mid *= mid;

	half RdotV = half(ltc_specular / (max(solid_angle, 0.001) / (M_PI)));
	half intensity = smoothstep(mid - roughness * half(0.5), mid + roughness * half(0.5), RdotV) * mid; // should we use specular tex color here?? or diffuse? or white?
	diffuse_light += intensity * hvec3(ltc_specular_tex_color) * color * area * light_attenuation * specular_amount; // write to diffuse_light, as in toon shading you generally want no reflection
#elif defined(SPECULAR_DISABLED)
	// do nothing
#else
	hvec3 spec = half(ltc_specular) * hvec3(ltc_specular_tex_color) * color * fresnel_color;
	specular_light += spec * specular_amount * light_attenuation_ltc * cc_attenuation;
#endif // SPECULAR_TOON

#ifdef SURFACE_LAYERS_USED
	{
		vec3 to_center = normalize(vec3(light_center) - vertex);
		vec3 arrives = vec3(color) * float(light_attenuation_ltc);
		float layer_ltc = 0.0;
		vec3 layer_fresnel;
		vec3 layer_tex_color = vec3(1.0);
#ifdef LEAF_USED
		ltc_evaluate_specular(vec3(normal), vec3(eye_vec), leaf_roughness, points, area_lights.data[idx].projector_rect, max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, SAMPLER_LINEAR_CLAMP, ltc_lut1, ltc_lut2, layer_ltc, layer_fresnel, layer_tex_color);
		vec3 leaf = (leaf_f0 * max(layer_fresnel.x, 0.0) + (1.0 - leaf_f0) * max(layer_fresnel.y, 0.0)) * layer_ltc * layer_tex_color * arrives * float(specular_amount);
		diffuse_light *= half(1.0 - leaf_cover);
		specular_light = mix(specular_light, hvec3(leaf), half(leaf_cover));
#endif
		surface_layers_area_light(to_center, vec3(eye_vec), vec3(ltc_diffuse * ltc_diffuse_tex_color) * arrives, diffuse_light, specular_light);
#ifdef FILM_USED
		ltc_evaluate_specular(film_normal, vec3(eye_vec), film_roughness, points, area_lights.data[idx].projector_rect, max_mipmap, area_light_atlas, SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP, SAMPLER_LINEAR_CLAMP, ltc_lut1, ltc_lut2, layer_ltc, layer_fresnel, layer_tex_color);
		float head_on = (film_ior - 1.0) / (film_ior + 1.0);
		head_on *= head_on;
		specular_light += hvec3(film_cover * (head_on * max(layer_fresnel.x, 0.0) + (1.0 - head_on) * max(layer_fresnel.y, 0.0)) * layer_ltc * layer_tex_color * arrives * float(specular_amount));
#endif
		diffuse_light += diffuse_before;
		specular_light += specular_before;
	}
#endif

#endif // LIGHT_CODE_USED
}

void reflection_process(uint ref_index, vec3 vertex, hvec3 ref_vec, hvec3 normal, half roughness, hvec3 ambient_light,
#ifdef COAT_REFLECTION_USED
		hvec3 cc_ref_vec, half cc_roughness, inout hvec4 cc_reflection_accum,
#endif
		inout hvec4 ambient_accum, inout hvec4 reflection_accum) {
	vec3 box_extents = reflections.data[ref_index].box_extents;
	vec3 local_pos = (reflections.data[ref_index].local_matrix * vec4(vertex, 1.0)).xyz;

	if (any(greaterThan(abs(local_pos), box_extents))) { //out of the reflection box
		return;
	}

	half blend = half(1.0);
	if (reflections.data[ref_index].blend_distance != 0.0) {
		vec3 axis_blend_distance = min(vec3(reflections.data[ref_index].blend_distance), box_extents);
		vec3 blend_axes_highp = abs(local_pos) - box_extents + axis_blend_distance;
		hvec3 blend_axes = hvec3(blend_axes_highp / axis_blend_distance);
		blend_axes = clamp(half(1.0) - blend_axes, hvec3(0.0), hvec3(1.0));
		blend = pow(blend_axes.x * blend_axes.y * blend_axes.z, half(2.0));
	}

	vec2 border_size = scene_data_block.data.reflection_atlas_border_size;
	if (reflections.data[ref_index].intensity > 0.0 && reflection_accum.a < half(1.0)) { // compute reflection

		vec3 local_ref_vec = (reflections.data[ref_index].local_matrix * vec4(ref_vec, 0.0)).xyz;

		if (reflections.data[ref_index].box_project) { //box project

			vec3 nrdir = normalize(local_ref_vec);
			vec3 rbmax = (box_extents - local_pos) / nrdir;
			vec3 rbmin = (-box_extents - local_pos) / nrdir;

			vec3 rbminmax = mix(rbmin, rbmax, greaterThan(nrdir, vec3(0.0, 0.0, 0.0)));

			float fa = min(min(rbminmax.x, rbminmax.y), rbminmax.z);
			vec3 posonbox = local_pos + nrdir * fa;
			local_ref_vec = posonbox - reflections.data[ref_index].box_offset;
		}

		hvec4 reflection;
		half reflection_blend = max(half(0.0), blend - reflection_accum.a);

		float roughness_lod = sqrt(roughness) * MAX_ROUGHNESS_LOD;
		vec2 reflection_uv = vec3_to_oct_with_border(local_ref_vec, border_size);
		reflection.rgb = hvec3(textureLod(sampler2DArray(reflection_atlas, DEFAULT_SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP), vec3(reflection_uv, reflections.data[ref_index].index), roughness_lod).rgb) * REFLECTION_MULTIPLIER;
		reflection.rgb *= half(reflections.data[ref_index].exposure_normalization);
		reflection.a = reflection_blend * half(reflections.data[ref_index].intensity);

		reflection.rgb *= reflection.a;

		reflection_accum += reflection;
	}

#ifdef COAT_REFLECTION_USED
	if (reflections.data[ref_index].intensity > 0.0 && cc_reflection_accum.a < half(1.0)) { // compute clearcoat reflection
		vec3 local_cc_ref_vec = (reflections.data[ref_index].local_matrix * vec4(cc_ref_vec, 0.0)).xyz;

		if (reflections.data[ref_index].box_project) { // Box project.

			vec3 nrdir = normalize(local_cc_ref_vec);
			vec3 rbmax = (box_extents - local_pos) / nrdir;
			vec3 rbmin = (-box_extents - local_pos) / nrdir;

			vec3 rbminmax = mix(rbmin, rbmax, greaterThan(nrdir, vec3(0.0, 0.0, 0.0)));

			float fa = min(min(rbminmax.x, rbminmax.y), rbminmax.z);
			vec3 posonbox = local_pos + nrdir * fa;
			local_cc_ref_vec = posonbox - reflections.data[ref_index].box_offset;
		}

		hvec4 cc_reflection;
		half cc_reflection_blend = max(half(0.0), blend - cc_reflection_accum.a);

		float cc_roughness_lod = sqrt(cc_roughness) * MAX_ROUGHNESS_LOD;
		vec2 cc_reflection_uv = vec3_to_oct_with_border(local_cc_ref_vec, border_size);
		cc_reflection.rgb = hvec3(textureLod(sampler2DArray(reflection_atlas, DEFAULT_SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP), vec3(cc_reflection_uv, reflections.data[ref_index].index), cc_roughness_lod).rgb) * REFLECTION_MULTIPLIER;
		cc_reflection.rgb *= half(reflections.data[ref_index].exposure_normalization);
		cc_reflection.a = cc_reflection_blend * half(reflections.data[ref_index].intensity);

		cc_reflection.rgb *= cc_reflection.a;

		cc_reflection_accum += cc_reflection;
	}
#endif // COAT_REFLECTION_USED

	if (ambient_accum.a >= half(1.0)) {
		return;
	}

	switch (reflections.data[ref_index].ambient_mode) {
		case REFLECTION_AMBIENT_DISABLED: {
			//do nothing
		} break;
		case REFLECTION_AMBIENT_ENVIRONMENT: {
			vec3 local_amb_vec = (reflections.data[ref_index].local_matrix * vec4(normal, 0.0)).xyz;
			hvec4 ambient_out;
			half ambient_blend = max(half(0.0), blend - ambient_accum.a);

			float roughness_lod = MAX_ROUGHNESS_LOD;
			vec2 ambient_uv = vec3_to_oct_with_border(local_amb_vec, border_size);
			ambient_out.rgb = hvec3(textureLod(sampler2DArray(reflection_atlas, DEFAULT_SAMPLER_LINEAR_WITH_MIPMAPS_CLAMP), vec3(ambient_uv, reflections.data[ref_index].index), roughness_lod).rgb);
			ambient_out.rgb *= half(reflections.data[ref_index].exposure_normalization);
			ambient_out.a = ambient_blend * half(reflections.data[ref_index].intensity);
			ambient_out.rgb *= ambient_out.a;
			ambient_accum += ambient_out;
		} break;
		case REFLECTION_AMBIENT_COLOR: {
			hvec4 ambient_out;
			half ambient_blend = max(half(0.0), blend - ambient_accum.a);

			ambient_out.rgb = hvec3(reflections.data[ref_index].ambient);
			ambient_out.a = ambient_blend * half(reflections.data[ref_index].intensity);
			ambient_out.rgb *= ambient_out.a;
			ambient_accum += ambient_out;
		} break;
	}
}

half blur_shadow(half shadow) {
	return shadow;
#if 0
	//disabling for now, will investigate later
	float interp_shadow = shadow;
	if (gl_HelperInvocation) {
		interp_shadow = -4.0; // technically anything below -4 will do but just to make sure
	}

	uvec2 fc2 = uvec2(gl_FragCoord.xy);
	interp_shadow -= dFdx(interp_shadow) * (float(fc2.x & 1) - 0.5);
	interp_shadow -= dFdy(interp_shadow) * (float(fc2.y & 1) - 0.5);

	if (interp_shadow >= 0.0) {
		shadow = interp_shadow;
	}
	return shadow;
#endif
}
