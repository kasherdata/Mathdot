// A film of water or varnish, dust, and gold leaf on top of a surface, each with its own reflection.
// From the surface up: leaf, dust, film. A shader only pays for those that it writes.
// How it works, and where the formulas come from: mathdot/research/layered-surfaces/README.md

#if (defined(FILM_USED) || defined(DUST_USED) || defined(LEAF_USED)) && !defined(USE_VERTEX_LIGHTING) && !defined(SPECULAR_HAIR)
#define SURFACE_LAYERS_USED
#endif

#ifdef FILM_USED
// What the material writes.
float film_cover = 0.0;
float film_ior = 1.333;
float film_roughness = 0.03;
vec3 film_color = vec3(1.0);
vec3 film_normal = vec3(0.0);
#endif

#ifdef DUST_USED
float dust_density = 0.0;
vec3 dust_color = vec3(0.5, 0.45, 0.38);
#endif

#ifdef LEAF_USED
float leaf_cover = 0.0;
vec3 leaf_color = vec3(1.0, 0.78, 0.34);
float leaf_roughness = 0.3;
#endif

#ifdef SURFACE_LAYERS_USED

#if defined(FILM_USED) || defined(LEAF_USED)
#define LAYERS_REFLECT

// How blurred the reflection of what lies below the film is, seen from outside. Light leaves the film at wider angles than it
// has inside, and a dull film blurs what is below it. Where a pixel has some leaf and some bare surface, the brighter counts.
float surface_layers_roughness_seen(float roughness, vec3 f0) {
#ifdef LEAF_USED
	float part = clamp(leaf_cover, 0.0, 1.0) * dot(leaf_color, vec3(0.3333));
	part /= part + (1.0 - clamp(leaf_cover, 0.0, 1.0)) * max(dot(f0, vec3(0.3333)), 0.001) + 0.0001;
	roughness = mix(roughness, clamp(leaf_roughness, 0.02, 1.0), part);
#endif
#ifdef FILM_USED
	float bend = mix(1.0, max(film_ior, 1.001), clamp(film_cover, 0.0, 1.0));
	float dull = (1.0 - 1.0 / bend) * film_roughness * film_roughness;
	roughness = sqrt(bend * sqrt(pow(roughness, 4.0) + 0.5 * dull * dull));
#endif
	return min(roughness, 1.0);
}

// A pixel has only one sharp reflection that is traced or taken from the screen. It follows the film, or, if the film lies on
// metal, the metal, because that is many times brighter. Returns true if it follows the film.
bool surface_layers_mirror(inout vec3 normal, inout float roughness_seen, vec3 geo_normal, vec3 f0) {
#ifdef FILM_USED
#ifdef LEAF_USED
	f0 = mix(f0, leaf_color, clamp(leaf_cover, 0.0, 1.0));
#endif
	if (film_cover > 0.02 && dot(f0, vec3(0.3333)) < 0.3) {
		normal = dot(film_normal, film_normal) > 0.0001 ? normalize(film_normal) : geo_normal;
		roughness_seen = clamp(film_roughness, 0.02, 1.0);
		return true;
	}
#endif
	return false;
}
#endif

#ifdef FILM_USED
float film_bend_by = 1.0; // The index, or less where the film covers only a part.
vec3 film_absorbs = vec3(0.0);
float film_back = 0.0; // How much scattered light the film throws back at the surface.
vec3 film_view = vec3(0.0); // To the eye, but inside of the film.
vec3 film_out = vec3(1.0);
vec3 film_gain = vec3(1.0);

// What clear glass or water reflects, both polarizations (Fresnel).
float film_fresnel(float cos_out) {
	float g = sqrt(film_ior * film_ior - 1.0 + cos_out * cos_out);
	float a = (g - cos_out) / (g + cos_out);
	float b = (cos_out * (g + cos_out) - 1.0) / (cos_out * (g - cos_out) + 1.0);
	return 0.5 * a * a * (1.0 + b * b);
}

// The direction of light inside of the film. Both point away from the surface.
vec3 film_bend(vec3 dir) {
	vec3 along = (dir - film_normal * dot(dir, film_normal)) / film_bend_by;
	return along + film_normal * sqrt(max(1.0 - dot(along, along), 0.0));
}

// And back out. Light that can't get out is turned to graze the film.
vec3 film_unbend(vec3 dir) {
	vec3 along = (dir - film_normal * dot(dir, film_normal)) * film_bend_by;
	float rest = 1.0 - dot(along, along);
	return rest > 0.0 ? along + film_normal * sqrt(rest) : normalize(along);
}

float film_cos_inside(float cos_out) {
	return sqrt(1.0 - (1.0 - cos_out * cos_out) / (film_bend_by * film_bend_by));
}

vec3 film_through(float cos_out) {
	return (1.0 - film_cover * film_fresnel(cos_out)) * exp(-film_absorbs / film_cos_inside(cos_out));
}

// What a surface reflects head-on when it lies in the film and not in air.
vec3 film_f0(vec3 f0, float metal) {
	vec3 f = clamp(f0, vec3(0.0), vec3(0.98));
	vec3 root = sqrt(f);
	vec3 index = (1.0 + root) / (1.0 - root);
	vec3 clear = (index - film_bend_by) / (index + film_bend_by);
	// Metals reflect by absorbing, which hardly depends on what is above them.
	vec3 k2 = 4.0 * f / (1.0 - f);
	float less = 1.0 - film_bend_by;
	float more = 1.0 + film_bend_by;
	return mix(clear * clear, (less * less + k2) / (more * more + k2), metal);
}
#endif // FILM_USED

// Light from all sides is about as light from this angle.
#define DUST_AROUND 0.58

// The numbers in these two are fitted to a calculation that follows single rays of light
// (mathdot/checks/layered-surfaces/dust.py). They are off by about 7 %.
#ifdef DUST_USED
vec3 dust_normal = vec3(0.0);
vec3 dust_keeps = vec3(0.0); // The part of the light that a grain scatters and doesn't absorb.
vec3 dust_loss = vec3(0.0);
vec3 dust_back = vec3(0.0); // What the dust reflects to all sides, for light from all sides.

// How much of the light gets through to the surface, straight and scattered.
vec3 dust_through(float cos_dir) {
	float straight = exp(-dust_density / cos_dir);
	return straight + (1.0 - straight) * dust_keeps * (0.72 * (0.5 + cos_dir)) / (1.0 + 0.44 * dust_density) * exp(-1.06 * dust_loss * dust_density);
}

// The dust's own brightness under a light.
vec3 dust_shine(float cos_light, float cos_view) {
	float seen = 1.0 - exp(-dust_density * (1.0 / cos_light + 1.0 / cos_view));
	vec3 often = 1.0 - exp(-(0.31 + 3.05 * dust_loss) * dust_density);
	vec3 around = (1.0 + 2.0 * cos_light) * (1.0 + 2.0 * cos_view) / ((1.0 + 2.0 * cos_light * dust_loss) * (1.0 + 2.0 * cos_view * dust_loss));
	return dust_keeps * (seen / (4.0 * M_PI * (cos_light + cos_view))) * (1.0 + (around - 1.0) * often);
}
#endif // DUST_USED

#ifdef LEAF_USED
vec3 leaf_f0 = vec3(0.0);
vec3 leaf_energy = vec3(1.0);
#endif

// Everything that doesn't depend on the light. `view` points to the eye.
void surface_layers_prepare(vec3 normal, vec3 geo_normal, vec3 view, vec3 albedo, float metallic) {
	vec3 under = albedo * (1.0 - metallic); // What lies under the film scatters this much.
#ifdef LEAF_USED
	leaf_cover = clamp(leaf_cover, 0.0, 1.0);
	leaf_roughness = clamp(leaf_roughness, 0.02, 1.0);
	leaf_f0 = leaf_color;
	under *= 1.0 - leaf_cover;
#endif
#ifdef DUST_USED
	dust_normal = geo_normal;
	dust_density = max(dust_density, 0.0);
	// From the color of a thick pile to what one grain does (van de Hulst's formula, turned around).
	vec3 b = 1.139 + 1.17 * dust_color;
	dust_loss = (b - sqrt(b * b - 0.556 * (1.0 - dust_color))) / 0.278;
	dust_keeps = 1.0 - dust_loss * dust_loss;
	dust_back = dust_color * (1.0 - exp(-1.5 * dust_density));
	vec3 through = dust_through(DUST_AROUND);
	under = dust_back + through * through * under;
#endif
#ifdef FILM_USED
	film_cover = clamp(film_cover, 0.0, 1.0);
	film_ior = max(film_ior, 1.001);
	film_roughness = clamp(film_roughness, 0.02, 1.0);
	film_normal = dot(film_normal, film_normal) > 0.0001 ? normalize(film_normal) : geo_normal;
	film_bend_by = mix(1.0, film_ior, film_cover);
	film_absorbs = -log(clamp(film_color, vec3(0.001), vec3(1.0))) * film_cover;
	// How much of scattered light gets back out (Egan and Hilgeman's fit).
	film_back = film_cover * clamp(-1.440 / (film_ior * film_ior) + 0.710 / film_ior + 0.668 + 0.0636 * film_ior, 0.0, 1.0);
	film_gain = 1.0 / (1.0 - under * film_back * exp(-4.0 * film_absorbs));
	float cos_view = max(dot(film_normal, view), 0.0001);
	film_out = film_through(cos_view) / (film_bend_by * film_bend_by);
	film_view = film_bend(view);
#ifdef LEAF_USED
	leaf_f0 = film_f0(leaf_f0, 1.0);
#endif
#endif
}

// The color that all of it together has for bounced light.
vec3 surface_layers_albedo(vec3 albedo) {
#ifdef LEAF_USED
	albedo = mix(albedo, leaf_color, leaf_cover);
#endif
#ifdef DUST_USED
	albedo = mix(dust_color, albedo, exp(-2.0 * max(dust_density, 0.0)));
#endif
#ifdef FILM_USED
	// Water in front of stone. See film_back above.
	float n = max(film_ior, 1.001);
	float back = clamp(-1.440 / (n * n) + 0.710 / n + 0.668 + 0.0636 * n, 0.0, 1.0);
	float enters = 1.0 - clamp(1.0 - n * n * (1.0 - back), 0.0, 1.0);
	vec3 color = film_color * film_color;
	albedo = mix(albedo, albedo * color * enters * (1.0 - back) / (1.0 - back * albedo * color), clamp(film_cover, 0.0, 1.0));
#endif
	return albedo;
}

#endif // SURFACE_LAYERS_USED
