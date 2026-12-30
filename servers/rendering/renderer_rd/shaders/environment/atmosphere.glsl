#[compute]

#version 450

#VERSION_DEFINES

#if defined(MODE_SHAPE_NOISE) || defined(MODE_DETAIL_NOISE)
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(rgba8, set = 1, binding = 0) uniform restrict writeonly image3D dest;
#elif defined(MODE_AERIAL)
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(rgba16f, set = 1, binding = 0) uniform restrict writeonly image3D dest;
#elif defined(MODE_AMBIENT)
layout(local_size_x = 1, local_size_y = 1, local_size_z = 1) in;
layout(rgba16f, set = 1, binding = 0) uniform restrict writeonly image2D dest;
#elif defined(MODE_CLOUD_SHARE)
layout(local_size_x = 1, local_size_y = 1, local_size_z = 1) in;
layout(r16f, set = 1, binding = 0) uniform restrict writeonly image2D dest;
#elif defined(MODE_CLOUD_SHADOW)
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(r16f, set = 1, binding = 0) uniform restrict writeonly image2D dest;
#elif defined(MODE_WEATHER)
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(rgba8, set = 1, binding = 0) uniform restrict writeonly image2D dest;
#else
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(rgba16f, set = 1, binding = 0) uniform restrict writeonly image2D dest;
#endif

///////////////////////////////// Noise ///////////////////////////////////////

#if defined(MODE_SHAPE_NOISE) || defined(MODE_DETAIL_NOISE) || defined(MODE_WEATHER)

uvec3 hash3(uvec3 v) {
	// PCG3D, from M. Jarzynski and M. Olano, "Hash Functions for GPU Rendering", JCGT 2020.
	v = v * 1664525u + 1013904223u;
	v.x += v.y * v.z;
	v.y += v.z * v.x;
	v.z += v.x * v.y;
	v ^= v >> 16u;
	v.x += v.y * v.z;
	v.y += v.z * v.x;
	v.z += v.x * v.y;
	return v;
}

vec3 cell_random(ivec3 cell, int period, uint seed) {
	uvec3 c = uvec3(((cell % period) + period) % period);
	return vec3(hash3(c + uvec3(seed, seed * 7u, seed * 13u))) / 4294967295.0;
}

// 1 at the points, 0 far from them. Repeats after "period" cells.
float worley(vec3 p, int period, uint seed) {
	p *= float(period);
	ivec3 c = ivec3(floor(p));
	vec3 f = fract(p);
	float best = 1.0;
	for (int z = -1; z <= 1; z++) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				ivec3 o = ivec3(x, y, z);
				vec3 d = vec3(o) + cell_random(c + o, period, seed) - f;
				best = min(best, dot(d, d));
			}
		}
	}
	return 1.0 - sqrt(best);
}

float gradient_noise(vec3 p, int period, uint seed) {
	p *= float(period);
	ivec3 c = ivec3(floor(p));
	vec3 f = fract(p);
	vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	float v[8];
	for (int i = 0; i < 8; i++) {
		ivec3 o = ivec3(i & 1, (i >> 1) & 1, (i >> 2) & 1);
		v[i] = dot(cell_random(c + o, period, seed) * 2.0 - 1.0, f - vec3(o));
	}
	return mix(mix(mix(v[0], v[1], u.x), mix(v[2], v[3], u.x), u.y), mix(mix(v[4], v[5], u.x), mix(v[6], v[7], u.x), u.y), u.z);
}

float gradient_fbm(vec3 p, int period, int octaves, uint seed) {
	float sum = 0.0;
	float a = 0.5;
	for (int i = 0; i < octaves; i++) {
		sum += gradient_noise(p, period, seed + uint(i)) * a;
		period *= 2;
		a *= 0.5;
	}
	return sum;
}

float worley_fbm(vec3 p, int period, uint seed) {
	return worley(p, period, seed) * 0.625 + worley(p, period * 2, seed + 1u) * 0.25 + worley(p, period * 4, seed + 2u) * 0.125;
}

#else

#include "atmosphere_inc.glsl"

#endif

#if defined(MODE_AERIAL) || defined(MODE_CLOUDS)
vec3 view_direction(vec2 uv, vec4 proj, vec4 b0, vec4 b1, vec4 b2) {
	vec2 n = uv * 2.0 - 1.0;
	vec3 v = vec3((n.x + proj.x) / proj.y, (n.y + proj.z) / proj.w, -1.0);
	return normalize(b0.xyz * v.x + b1.xyz * v.y + b2.xyz * v.z);
}
#endif

#ifdef MODE_AERIAL
// Share of the sun that passes the clouds above a point.
float cloud_shadow_at(vec3 p, float h) {
	vec3 sun = atmosphere.sun_direction.xyz;
	float everywhere = atm_cloud_share();
	float in_clouds = smoothstep(atmosphere.cloud_layer.x, atmosphere.cloud_layer.y, h);
	if (sun.y < 0.02) {
		return mix(everywhere, 1.0, in_clouds);
	}
	vec2 q = (p.xz - sun.xz / max(sun.y, 0.08) * h - atmosphere.cloud_shadow.xz) / atmosphere.cloud_shadow.y;
	float edge = max(abs(q.x), abs(q.y));
	float here = textureLod(sampler2D(atmosphere_cloud_shadow_map, atmosphere_sampler_clamp), q * 0.5 + 0.5, 0.0).r;
	return mix(mix(here, everywhere, smoothstep(0.8, 1.0, edge)), 1.0, in_clouds);
}
#endif

#ifdef MODE_CLOUDS
layout(set = 1, binding = 1) uniform texture2D history;
layout(r16f, set = 1, binding = 2) uniform restrict writeonly image2D dest_distance;
#endif

void main() {
#ifdef MODE_SHAPE_NOISE
	ivec3 pos = ivec3(gl_GlobalInvocationID);
	vec3 p = (vec3(pos) + 0.5) / vec3(imageSize(dest));
	float billow = worley_fbm(p, 4, 11u);
	float soft = clamp(gradient_fbm(p, 4, 5, 23u) * 1.4 + 0.5, 0.0, 1.0);
	// Soft noise whose bumps are round like the cells.
	float r = clamp(mix(billow, 1.0, soft * 0.95) * 1.25 - 0.32, 0.0, 1.0);
	imageStore(dest, pos, vec4(r, worley_fbm(p, 4, 31u), worley_fbm(p, 8, 41u), worley_fbm(p, 16, 51u)));
#endif

#ifdef MODE_DETAIL_NOISE
	ivec3 pos = ivec3(gl_GlobalInvocationID);
	vec3 p = (vec3(pos) + 0.5) / vec3(imageSize(dest));
	imageStore(dest, pos, vec4(worley_fbm(p, 2, 61u), worley_fbm(p, 4, 71u), worley_fbm(p, 6, 81u), 1.0));
#endif

#ifdef MODE_WEATHER
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec3 p = vec3((vec2(pos) + 0.5) / vec2(imageSize(dest)), 0.37);
	float fronts = gradient_fbm(p, 3, 5, 91u) * 1.1;
	float cells = worley_fbm(p, 10, 101u) - 0.55;
	float v = fronts + cells * 0.55;
	// A logistic curve makes the values spread about evenly, so coverage means what it says.
	v = 1.0 / (1.0 + exp(-v * 9.0));
	float tall = clamp(gradient_fbm(p, 5, 3, 111u) * 1.6 + 0.5, 0.0, 1.0);
	imageStore(dest, pos, vec4(v, tall, 0.0, 1.0));
#endif

#ifdef MODE_TRANSMITTANCE
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec2 u = vec2(pos) / (vec2(imageSize(dest)) - 1.0);
	float R = atmosphere.ground.w;
	float H = sqrt(ATM_THICKNESS * (2.0 * R + ATM_THICKNESS));
	float rho = u.y * H;
	float h = rho * rho / (sqrt(R * R + rho * rho) + R);
	float d = mix(ATM_THICKNESS - h, rho + H, u.x);
	float mu = d < 1e-4 ? 1.0 : clamp((H * H - rho * rho - d * d) / (2.0 * (R + h) * d), -1.0, 1.0);
	vec3 depth = vec3(0.0);
	const int STEPS = 64;
	vec3 e0 = atm_medium(h).extinction;
	float t0 = 0.0;
	for (int i = 1; i <= STEPS; i++) {
		float x = float(i) / float(STEPS);
		float t = d * x * x;
		vec3 e1 = atm_medium(atm_height_at(h, mu, t)).extinction;
		depth += (e0 + e1) * 0.5 * (t - t0);
		e0 = e1;
		t0 = t;
	}
	imageStore(dest, pos, vec4(exp(-depth), 1.0));
#endif

#ifdef MODE_MULTISCATTER
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec2 u = vec2(pos) / (ATM_SMALL_TABLE_SIZE - 1.0);
	float sun_mu = u.x * 2.0 - 1.0;
	float h = max(u.y * ATM_THICKNESS, 0.001);
	vec3 sun = vec3(sqrt(max(1.0 - sun_mu * sun_mu, 0.0)), sun_mu, 0.0);
	vec3 second = vec3(0.0);
	vec3 again = vec3(0.0);
	const int RAYS = 64;
	const int STEPS = 24;
	for (int i = 0; i < RAYS; i++) {
		// Points spread evenly over the sphere.
		float y = 1.0 - (2.0 * float(i) + 1.0) / float(RAYS);
		float a = float(i) * 2.39996323;
		float s = sqrt(1.0 - y * y);
		vec3 dir = vec3(cos(a) * s, y, sin(a) * s);
		float ground = atm_distance_to_ground(h, dir.y);
		float len = ground > 0.0 ? ground : atm_distance_to_top(h, dir.y);
		vec3 through = vec3(1.0);
		float t0 = 0.0;
		for (int j = 1; j <= STEPS; j++) {
			float x = float(j) / float(STEPS);
			float t = len * x * x;
			float m = 0.5 * (t0 + t);
			float hm = atm_height_at(h, dir.y, m);
			float mu = (sun_mu * (atmosphere.ground.w + h) + dot(dir, sun) * m) / (atmosphere.ground.w + hm);
			AtmosphereMedium med = atm_medium(hm);
			vec3 scatter = med.rayleigh + med.aerosol + med.haze;
			vec3 pass = exp(-med.extinction * (t - t0));
			vec3 part = scatter * (vec3(1.0) - pass) / max(med.extinction, vec3(1e-7));
			second += through * part * atm_sun_transmittance(hm, mu) / (4.0 * ATM_PI);
			again += through * part;
			through *= pass;
			t0 = t;
		}
		if (ground > 0.0) {
			float mu = (sun_mu * (atmosphere.ground.w + h) + dot(dir, sun) * ground) / atmosphere.ground.w;
			second += through * atm_sun_transmittance(0.0, mu) * max(mu, 0.0) * atmosphere.ground.rgb / ATM_PI;
		}
	}
	second /= float(RAYS);
	again /= float(RAYS);
	// "second" is what arrives after one bounce, and each further bounce keeps the share "again".
	imageStore(dest, pos, vec4(second / (vec3(1.0) - min(again, vec3(0.98))), 1.0));
#endif

#ifdef MODE_SKY_TABLE
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	float h = max(atmosphere.camera.y, 0.0005);
	float mu;
	float cos_azimuth;
	atm_sky_table_ray(h, vec2(pos), mu, cos_azimuth);
	float sun_mu = atmosphere.sun_direction.y;
	float view_sin = sqrt(max(1.0 - mu * mu, 0.0));
	float sun_sin = sqrt(max(1.0 - sun_mu * sun_mu, 0.0));
	float cos_sun = clamp(mu * sun_mu + view_sin * sun_sin * cos_azimuth, -1.0, 1.0);
	float ground = atm_distance_to_ground(h, mu);
	float len = ground > 0.0 ? ground : atm_distance_to_top(h, mu);
	float cloudy = atm_cloud_share();
	vec3 light = vec3(0.0);
	vec3 through = vec3(1.0);
	const int STEPS = 56;
	float t0 = 0.0;
	for (int i = 1; i <= STEPS; i++) {
		float x = float(i) / float(STEPS);
		float t = len * x * x * x;
		float m = 0.5 * (t0 + t);
		float hm = atm_height_at(h, mu, m);
		float smu = (sun_mu * (atmosphere.ground.w + h) + cos_sun * m) / (atmosphere.ground.w + hm);
		float share = mix(cloudy, 1.0, smoothstep(atmosphere.cloud_layer.x, atmosphere.cloud_layer.y, hm));
		AtmosphereSegment s = atm_step(hm, smu, cos_sun, t - t0, share);
		light += through * s.light;
		through *= s.transmittance;
		t0 = t;
	}
	light *= atmosphere.sun_illuminance.rgb;
	if (ground > 0.0) {
		float smu = (sun_mu * (atmosphere.ground.w + h) + cos_sun * ground) / atmosphere.ground.w;
		vec3 lit = atmosphere.sun_illuminance.rgb * atm_sun_transmittance(0.0, smu) * max(smu, 0.0) * cloudy / ATM_PI + atm_ambient(0);
		light += through * lit * atmosphere.ground.rgb;
	}
	imageStore(dest, pos, vec4(light, dot(through, vec3(1.0 / 3.0))));
#endif

#ifdef MODE_AMBIENT
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec3 result = vec3(0.0);
	{
		// Average of the clear sky, as the ground sees it.
		vec3 sum = vec3(0.0);
		const int RAYS = 96;
		for (int i = 0; i < RAYS; i++) {
			float y = sqrt((float(i) + 0.5) / float(RAYS));
			float a = float(i) * 2.39996323;
			float s = sqrt(1.0 - y * y);
			sum += min(atm_sky(vec3(cos(a) * s, y, sin(a) * s)), vec3(1000.0));
		}
		result = sum / float(RAYS);
		if (pos.x == 1) {
			float mu = atmosphere.sun_direction.y;
			result = (result + atmosphere.sun_illuminance.rgb * atm_sun_transmittance(0.0, mu) * max(mu, 0.0) * atm_cloud_share() / ATM_PI) * atmosphere.ground.rgb;
		}
	}
	imageStore(dest, pos, vec4(result, 1.0));
#endif

#ifdef MODE_CLOUD_SHARE
	float sum = 0.0;
	const int SIDE = 32;
	for (int y = 0; y < SIDE; y++) {
		for (int x = 0; x < SIDE; x++) {
			sum += textureLod(sampler2D(atmosphere_cloud_shadow_map, atmosphere_sampler_clamp), (vec2(x, y) + 0.5) / float(SIDE), 0.0).r;
		}
	}
	imageStore(dest, ivec2(0), vec4(sum / float(SIDE * SIDE)));
#endif

#ifdef MODE_CLOUD_SHADOW
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec2 q = (vec2(pos) + 0.5) / vec2(imageSize(dest)) * 2.0 - 1.0;
	vec3 sun = atmosphere.sun_direction.xyz;
	// Low suns would stretch the shadows without end.
	sun.y = max(sun.y, 0.08);
	sun = normalize(sun);
	vec3 p = vec3(atmosphere.cloud_shadow.x + q.x * atmosphere.cloud_shadow.y, 0.0, atmosphere.cloud_shadow.z + q.y * atmosphere.cloud_shadow.y);
	const int STEPS = 24;
	float thick = atmosphere.cloud_layer.y - atmosphere.cloud_layer.x;
	float depth = 0.0;
	for (int i = 0; i < STEPS; i++) {
		float h = atmosphere.cloud_layer.x + (float(i) + 0.5) / float(STEPS) * thick;
		depth += atm_cloud_density(p + sun * (h / sun.y), h, false);
	}
	depth *= thick / float(STEPS) / sun.y * atmosphere.cloud_layer.w;
	// Part of the light that clouds scatter forward still arrives as a soft glow around the sun.
	float pass = exp(-depth) * 0.75 + exp(-depth * 0.18) * 0.25;
	imageStore(dest, pos, vec4(mix(1.0, pass, atmosphere.cloud_shadow.w)));
#endif

#ifdef MODE_AERIAL
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	ivec3 size = imageSize(dest);
	vec2 uv = (vec2(pos) + 0.5) / vec2(size.xy);
	vec3 dir = view_direction(uv, atmosphere.projection, atmosphere.cam_basis[0], atmosphere.cam_basis[1], atmosphere.cam_basis[2]);
	float h0 = max(atmosphere.camera.y, 0.0005);
	vec3 sun = atmosphere.sun_direction.xyz;
	float cos_sun = dot(dir, sun);
	vec3 camera = vec3(atmosphere.camera.x, 0.0, atmosphere.camera.z);
	vec3 light = vec3(0.0);
	vec3 through = vec3(1.0);
	float t0 = 0.0;
	for (int i = 0; i < size.z; i++) {
		float w = (float(i) + 0.5) / float(size.z);
		float t = atmosphere.aerial.x * w * w;
		// Shadows of clouds change faster than the air does.
		const int SUB = 2;
		for (int k = 0; k < SUB; k++) {
			float m = mix(t0, t, (float(k) + 0.5) / float(SUB));
			float h = max(atm_height_at(h0, dir.y, m), 0.0);
			float smu = (sun.y * (atmosphere.ground.w + h0) + cos_sun * m) / (atmosphere.ground.w + h);
			AtmosphereSegment s = atm_step(h, smu, cos_sun, (t - t0) / float(SUB), cloud_shadow_at(camera + dir * m, h));
			light += through * s.light;
			through *= s.transmittance;
		}
		t0 = t;
		float pass = dot(through, vec3(1.0 / 3.0));
		imageStore(dest, ivec3(pos, i), vec4(light * atmosphere.sun_illuminance.rgb + atmosphere.night.rgb * (1.0 - pass), pass));
	}
#endif

#ifdef MODE_CLOUDS
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	ivec2 size = imageSize(dest);
	if (any(greaterThanEqual(pos, size))) {
		return;
	}
	vec2 uv = (vec2(pos) + 0.5) / vec2(size);
	vec3 dir = view_direction(uv, atmosphere.projection, atmosphere.cam_basis[0], atmosphere.cam_basis[1], atmosphere.cam_basis[2]);

	// Interleaved gradient noise, moved along each frame.
	float jitter = fract(52.9829189 * fract(dot(vec2(pos), vec2(0.06711056, 0.00583715))) + atmosphere.frame.x * 0.61803399);
	AtmosphereClouds c = atm_march_clouds(dir, int(atmosphere.frame.z), int(atmosphere.frame.w), jitter);
	vec4 now = vec4(c.light, c.transmittance);
	if (c.transmittance < 1.0) {
		vec4 air = atm_aerial(uv, c.dist);
		now.rgb = now.rgb * air.a + air.rgb * (1.0 - c.transmittance);
	}

	float share = atmosphere.frame.y;
	if (share < 1.0) {
		// Where this piece of sky was in the last frame.
		float t = c.dist > 0.0 ? c.dist : 30.0;
		vec3 moved = dir * t + (atmosphere.camera.xyz - atmosphere.prev_camera.xyz);
		vec3 v = vec3(dot(moved, atmosphere.prev_cam_basis[0].xyz), dot(moved, atmosphere.prev_cam_basis[1].xyz), dot(moved, atmosphere.prev_cam_basis[2].xyz));
		vec2 n = vec2(-v.x / v.z * atmosphere.prev_projection.y - atmosphere.prev_projection.x, -v.y / v.z * atmosphere.prev_projection.w - atmosphere.prev_projection.z);
		vec2 before = n * 0.5 + 0.5;
		if (v.z < 0.0 && all(greaterThanEqual(before, vec2(0.0))) && all(lessThanEqual(before, vec2(1.0)))) {
			vec4 old = textureLod(sampler2D(history, atmosphere_sampler_clamp), before, 0.0);
			now = mix(old, now, share);
		}
	}
	imageStore(dest, pos, now);
	imageStore(dest_distance, pos, vec4(c.dist));
#endif
}
