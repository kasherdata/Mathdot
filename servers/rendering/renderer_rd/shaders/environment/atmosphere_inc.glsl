// The air, the haze near the ground and the clouds. All of it is original code written from these papers:
// - S. Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique", EGSR 2020:
//   the split into small tables, and the closed form for light scattered many times.
// - E. Bruneton, F. Neyret, "Precomputed Atmospheric Scattering", EGSR 2008: how the transmittance table is laid out.
// - A. Schneider, "The Real-time Volumetric Cloudscapes of Horizon Zero Dawn", SIGGRAPH 2015: clouds from
//   a weather map and two noises.
// - M. Wrenninge, C. Kulla, V. Lundqvist, "Oz: The Great and Volumetric", SIGGRAPH 2013: scattering octaves.
// The height that keeps its precision near the ground is from Mathdot's research on spherical optical columns.

#include "atmosphere_params_inc.glsl"

#ifndef ATMOSPHERE_SET
#define ATMOSPHERE_SET 0
#endif

layout(set = ATMOSPHERE_SET, binding = 0, std140) uniform AtmosphereBlock {
	AtmosphereParams atmosphere;
};
layout(set = ATMOSPHERE_SET, binding = 1) uniform sampler atmosphere_sampler_clamp;
layout(set = ATMOSPHERE_SET, binding = 2) uniform sampler atmosphere_sampler_repeat;
layout(set = ATMOSPHERE_SET, binding = 3) uniform texture2D atmosphere_transmittance_table;
layout(set = ATMOSPHERE_SET, binding = 4) uniform texture2D atmosphere_multiscatter_table;
layout(set = ATMOSPHERE_SET, binding = 5) uniform texture2D atmosphere_sky_table;
layout(set = ATMOSPHERE_SET, binding = 6) uniform texture2D atmosphere_ambient_table;
layout(set = ATMOSPHERE_SET, binding = 7) uniform texture3D atmosphere_aerial_table;
layout(set = ATMOSPHERE_SET, binding = 8) uniform texture3D atmosphere_shape_noise;
layout(set = ATMOSPHERE_SET, binding = 9) uniform texture3D atmosphere_detail_noise;
layout(set = ATMOSPHERE_SET, binding = 10) uniform texture2D atmosphere_weather_map;
layout(set = ATMOSPHERE_SET, binding = 11) uniform texture2D atmosphere_cloud_shadow_map;
layout(set = ATMOSPHERE_SET, binding = 12) uniform texture2D atmosphere_cloud_buffer;
layout(set = ATMOSPHERE_SET, binding = 13) uniform texture2D atmosphere_cloud_share_table;

#define ATM_PI 3.14159265359
#define ATM_THICKNESS 100.0
#define ATM_AERIAL_SLICES 64.0
#define ATM_SKY_TABLE_SIZE vec2(256.0, 192.0)
#define ATM_SMALL_TABLE_SIZE 32.0

float atm_remap(float v, float a, float b, float c, float d) {
	return c + (v - a) / (b - a) * (d - c);
}

float atm_saturate(float v) {
	return clamp(v, 0.0, 1.0);
}

///////////////////////////////// Geometry ////////////////////////////////////

// Height over the ground after going a distance t from height h with vertical cosine mu.
// Avoids the difference of two radii, which loses about half a meter in single precision.
float atm_height_at(float h, float mu, float t) {
	float R = atmosphere.ground.w;
	float r = R + h;
	float w = h * (2.0 * R + h) + t * (2.0 * r * mu + t);
	return w / (sqrt(max(R * R + w, 0.0)) + R);
}

float atm_distance_to_top(float h, float mu) {
	float R = atmosphere.ground.w;
	float r = R + h;
	float q = r * mu;
	float c = (ATM_THICKNESS - h) * (2.0 * R + ATM_THICKNESS + h);
	float s = sqrt(max(q * q + c, 0.0));
	return q >= 0.0 ? c / max(s + q, 1e-6) : s - q;
}

// Negative when the ray doesn't meet the ground.
float atm_distance_to_ground(float h, float mu) {
	if (mu >= 0.0) {
		return -1.0;
	}
	float R = atmosphere.ground.w;
	float r = R + h;
	float q = r * mu;
	float c = h * (2.0 * R + h);
	float disc = q * q - c;
	if (disc < 0.0) {
		return -1.0;
	}
	return c / (sqrt(disc) - q);
}

///////////////////////////////// Media ///////////////////////////////////////

struct AtmosphereMedium {
	vec3 rayleigh;
	vec3 aerosol;
	vec3 haze;
	vec3 extinction;
};

AtmosphereMedium atm_medium(float h) {
	h = max(h, 0.0);
	float dr = exp(-h / atmosphere.rayleigh.w);
	float da = exp(-h / atmosphere.aerosol_scatter.w);
	float dh = exp(-h / atmosphere.haze_scatter.w);
	float doz = max(0.0, 1.0 - abs(h - 25.0) / 15.0);

	AtmosphereMedium m;
	m.rayleigh = atmosphere.rayleigh.rgb * dr;
	m.aerosol = atmosphere.aerosol_scatter.rgb * da;
	m.haze = atmosphere.haze_scatter.rgb * dh;
	m.extinction = m.rayleigh + atmosphere.aerosol_extinction.rgb * da + atmosphere.haze_extinction.rgb * dh + atmosphere.ozone.rgb * doz;
	return m;
}

float atm_phase_rayleigh(float c) {
	return 3.0 / (16.0 * ATM_PI) * (1.0 + c * c);
}

float atm_phase_hg(float c, float g) {
	// The chord form stays accurate where the lobe is narrow.
	float d = 1.0 - g;
	float k = d * d + 2.0 * g * (1.0 - c);
	return (d * (1.0 + g)) / (4.0 * ATM_PI * k * sqrt(max(k, 1e-8)));
}

///////////////////////////////// Tables //////////////////////////////////////

vec2 atm_unit_to_table(vec2 u, vec2 size) {
	return (u * (size - 1.0) + 0.5) / size;
}

vec2 atm_table_to_unit(vec2 uv, vec2 size) {
	return clamp((uv * size - 0.5) / (size - 1.0), 0.0, 1.0);
}

vec3 atm_transmittance_to_top(float h, float mu) {
	float R = atmosphere.ground.w;
	float H = sqrt(ATM_THICKNESS * (2.0 * R + ATM_THICKNESS));
	float rho = sqrt(max(h * (2.0 * R + h), 0.0));
	float d = atm_distance_to_top(h, mu);
	float d_min = ATM_THICKNESS - h;
	float d_max = rho + H;
	vec2 u = vec2((d - d_min) / (d_max - d_min), rho / H);
	return textureLod(sampler2D(atmosphere_transmittance_table, atmosphere_sampler_clamp), atm_unit_to_table(clamp(u, 0.0, 1.0), vec2(256.0, 64.0)), 0.0).rgb;
}

// Light of the sun that reaches a height, with the planet's shadow.
vec3 atm_sun_transmittance(float h, float mu) {
	float R = atmosphere.ground.w;
	float sin_horizon = R / (R + h);
	float cos_horizon = -sqrt(max(1.0 - sin_horizon * sin_horizon, 0.0));
	// The sun's disk is half a degree wide.
	float visible = smoothstep(-0.0047, 0.0047, mu - cos_horizon);
	return visible * atm_transmittance_to_top(h, max(mu, cos_horizon));
}

vec3 atm_multiscatter(float h, float sun_mu) {
	vec2 u = vec2(sun_mu * 0.5 + 0.5, h / ATM_THICKNESS);
	return textureLod(sampler2D(atmosphere_multiscatter_table, atmosphere_sampler_clamp), atm_unit_to_table(clamp(u, 0.0, 1.0), vec2(ATM_SMALL_TABLE_SIZE)), 0.0).rgb;
}

// The sky table spends most of its rows next to the horizon.
vec2 atm_sky_table_uv(float h, vec3 dir) {
	float R = atmosphere.ground.w;
	float horizon = acos(clamp(-sqrt(max(h * (2.0 * R + h), 0.0)) / (R + h), -1.0, 1.0)); // Angle from straight up.
	float angle = acos(clamp(dir.y, -1.0, 1.0));
	float rows = ATM_SKY_TABLE_SIZE.y;
	float v;
	if (angle < horizon) {
		float x = sqrt(1.0 - angle / horizon);
		v = (0.5 + x * (rows * 0.5 - 1.0)) / rows;
	} else {
		float x = sqrt((angle - horizon) / max(ATM_PI - horizon, 1e-4));
		v = (rows * 0.5 + 0.5 + x * (rows * 0.5 - 1.0)) / rows;
	}
	vec2 a = dir.xz;
	vec2 b = atmosphere.sun_direction.xz;
	float la = length(a);
	float lb = length(b);
	float c = (la > 1e-5 && lb > 1e-5) ? clamp(dot(a, b) / (la * lb), -1.0, 1.0) : 1.0;
	float u = sqrt(0.5 - 0.5 * c);
	return vec2((u * (ATM_SKY_TABLE_SIZE.x - 1.0) + 0.5) / ATM_SKY_TABLE_SIZE.x, v);
}

void atm_sky_table_ray(float h, vec2 pixel, out float mu, out float cos_azimuth) {
	float R = atmosphere.ground.w;
	float horizon = acos(clamp(-sqrt(max(h * (2.0 * R + h), 0.0)) / (R + h), -1.0, 1.0));
	float half_rows = ATM_SKY_TABLE_SIZE.y * 0.5;
	float angle;
	if (pixel.y < half_rows) {
		float x = pixel.y / (half_rows - 1.0);
		angle = horizon * (1.0 - x * x);
		angle = min(angle, horizon - 1e-4);
	} else {
		float x = (pixel.y - half_rows) / (half_rows - 1.0);
		angle = horizon + (ATM_PI - horizon) * x * x;
		angle = max(angle, horizon + 1e-4);
	}
	mu = cos(angle);
	float u = pixel.x / (ATM_SKY_TABLE_SIZE.x - 1.0);
	cos_azimuth = 1.0 - 2.0 * u * u;
}

// a: share of the light from outside the air that arrives.
vec4 atm_sky_full(vec3 dir) {
	return textureLod(sampler2D(atmosphere_sky_table, atmosphere_sampler_clamp), atm_sky_table_uv(max(atmosphere.camera.y, 0.0005), dir), 0.0);
}

vec3 atm_sky(vec3 dir) {
	return atm_sky_full(dir).rgb;
}

// rgb: light added by the air, a: share of the light behind that passes. d is in kilometers.
vec4 atm_aerial(vec2 uv, float d) {
	float w = sqrt(d / atmosphere.aerial.x);
	vec4 v = textureLod(sampler3D(atmosphere_aerial_table, atmosphere_sampler_clamp), vec3(uv, min(w, 1.0)), 0.0);
	float near = atm_saturate(w * ATM_AERIAL_SLICES * 2.0);
	near *= near;
	return vec4(v.rgb * near, mix(1.0, v.a, near));
}

// Average light. 0: from the sky above, 1: from the ground.
vec3 atm_ambient(int i) {
	return texelFetch(sampler2D(atmosphere_ambient_table, atmosphere_sampler_clamp), ivec2(i, 0), 0).rgb;
}

// Share of the sun that passes the clouds, averaged over the land around the camera.
float atm_cloud_share() {
	return texelFetch(sampler2D(atmosphere_cloud_share_table, atmosphere_sampler_clamp), ivec2(0, 0), 0).r;
}

////////////////////////////// Light in the air ///////////////////////////////

struct AtmosphereSegment {
	vec3 light;
	vec3 transmittance;
};

// One step through the air. "sun_share" is what clouds leave of the sun here.
AtmosphereSegment atm_step(float h, float sun_mu, float cos_sun, float len, float sun_share) {
	AtmosphereMedium m = atm_medium(h);
	vec3 sun = atm_sun_transmittance(h, sun_mu) * sun_share;
	vec3 many = atm_multiscatter(h, sun_mu) * mix(0.35, 1.0, sun_share);
	vec3 scatter = m.rayleigh * (sun * atm_phase_rayleigh(cos_sun) + many) + m.aerosol * (sun * atm_phase_hg(cos_sun, atmosphere.aerosol_extinction.w) + many) + m.haze * (sun * atm_phase_hg(cos_sun, atmosphere.haze_extinction.w) + many);

	AtmosphereSegment s;
	s.transmittance = exp(-m.extinction * len);
	// Exact for a segment with constant density, so thick haze can't overshoot.
	s.light = scatter * (vec3(1.0) - s.transmittance) / max(m.extinction, vec3(1e-7));
	return s;
}

///////////////////////////////// Clouds //////////////////////////////////////

float atm_cloud_density(vec3 p, float h, bool detailed) {
	float x = (h - atmosphere.cloud_layer.x) / (atmosphere.cloud_layer.y - atmosphere.cloud_layer.x);
	if (x <= 0.0 || x >= 1.0) {
		return 0.0;
	}
	vec2 q = p.xz + atmosphere.cloud_motion.xz;
	vec4 weather = textureLod(sampler2D(atmosphere_weather_map, atmosphere_sampler_repeat), q / atmosphere.cloud_shape.y, 0.0);
	float coverage = atmosphere.cloud_layer.z;
	// The map is spread evenly between 0 and 1, so this share of it has clouds.
	float cover = atm_saturate((weather.r - (1.0 - coverage)) / mix(0.45, 0.9, coverage));
	if (cover <= 0.0) {
		return 0.0;
	}
	// How tall this cloud grows.
	float tall = mix(0.25, 1.0, atm_saturate(atmosphere.cloud_motion.w * (0.45 + 0.9 * weather.g) * (0.35 + 0.65 * sqrt(cover))));
	float profile = 1.0 - smoothstep(tall * 0.45, tall, x);
	if (profile <= 0.0) {
		return 0.0;
	}

	vec3 s = vec3(q.x, h, q.y) / atmosphere.cloud_shape.x;
	// Tops lean with the wind.
	s.x += x * 0.12;
	vec4 n = textureLod(sampler3D(atmosphere_shape_noise, atmosphere_sampler_repeat), s, 0.0);
	float billow = n.g * 0.625 + n.b * 0.25 + n.a * 0.125;
	float shape = atm_saturate(atm_remap(n.r, billow - 1.0, 1.0, 0.0, 1.0));
	// Bottoms are nearly flat, with bulges that hang down here and there.
	float bottom = 0.14 * (1.0 - billow);
	profile *= smoothstep(bottom, bottom + 0.1, x);
	float amount = cover * profile;
	float d = atm_saturate(atm_remap(shape, 1.0 - amount, 1.0, 0.0, 1.0));
	if (detailed && d > 0.0) {
		vec3 e = textureLod(sampler3D(atmosphere_detail_noise, atmosphere_sampler_repeat), s * (atmosphere.cloud_shape.x / atmosphere.cloud_shape.w), 0.0).rgb;
		float wisps = e.r * 0.625 + e.g * 0.25 + e.b * 0.125;
		// Wispy below, round above.
		float bite = mix(wisps, 1.0 - wisps, atm_saturate(x * 5.0)) * atmosphere.cloud_shape.z;
		d = atm_saturate(atm_remap(d, bite, 1.0, 0.0, 1.0));
	}
	// Clear edges, and thinner at the base than in the middle.
	d = atm_saturate(d * 4.0);
	return d * mix(0.45, 1.0, atm_saturate(x * 3.0));
}

// Optical depth from a point towards the sun, with steps that grow.
float atm_cloud_depth_to_sun(vec3 p, float h, int steps, float jitter) {
	vec3 sun = atmosphere.sun_direction.xyz;
	float reach = min((atmosphere.cloud_layer.y - atmosphere.cloud_layer.x) * 1.2, 3.0);
	float depth = 0.0;
	float last = 0.0;
	for (int i = 0; i < steps; i++) {
		float x = float(i + 1) / float(steps);
		float t = reach * x * x;
		float m = mix(last, t, jitter);
		float sh = atm_height_at(h, sun.y, m);
		if (sh > atmosphere.cloud_layer.y) {
			break;
		}
		depth += atm_cloud_density(p + sun * m, sh, i < 2) * (t - last);
		last = t;
	}
	return depth * atmosphere.cloud_layer.w;
}

struct AtmosphereClouds {
	vec3 light;
	float transmittance;
	float dist;
};

// Goes through the cloud layer along a view ray from the camera.
AtmosphereClouds atm_march_clouds(vec3 dir, int steps, int sun_steps, float jitter) {
	AtmosphereClouds r;
	r.light = vec3(0.0);
	r.transmittance = 1.0;
	r.dist = 0.0;

	float h0 = max(atmosphere.camera.y, 0.0005);
	float R = atmosphere.ground.w;
	float base = atmosphere.cloud_layer.x;
	float top = atmosphere.cloud_layer.y;
	float t0;
	float t1;
	// Where the ray crosses a shell above it, or below it.
	float q = (R + h0) * dir.y;
	float cb = (base - h0) * (2.0 * R + base + h0);
	float ct = (top - h0) * (2.0 * R + top + h0);
	if (h0 < base) {
		if (atm_distance_to_ground(h0, dir.y) > 0.0) {
			return r;
		}
		t0 = sqrt(q * q + cb) - q;
		t1 = sqrt(q * q + ct) - q;
	} else {
		float db = q * q + cb;
		float dt = q * q + ct;
		if (dt < 0.0 || (h0 > top && q > 0.0)) {
			return r;
		}
		t0 = h0 > top ? -q - sqrt(dt) : 0.0;
		t1 = (db > 0.0 && q < 0.0) ? -q - sqrt(db) : sqrt(dt) - q;
	}
	float farthest = atmosphere.cloud_motion.y;
	if (t0 >= farthest) {
		return r;
	}
	t1 = min(t1, min(t0 + 14.0, farthest));

	vec3 sun = atmosphere.sun_direction.xyz;
	float cos_sun = dot(dir, sun);
	float g = 0.8;
	// A bright rim around the sun and a softer lobe back at the viewer.
	float phases[6];
	float ext[6];
	float amount[6];
	float k = 1.0;
	float e = 1.0;
	float a = 1.0;
	for (int i = 0; i < 6; i++) {
		phases[i] = mix(atm_phase_hg(cos_sun, g * k), atm_phase_hg(cos_sun, -0.3 * k), 0.35);
		ext[i] = e;
		amount[i] = a;
		k *= 0.5;
		e *= 0.38;
		a *= 0.68;
	}

	vec3 camera = vec3(atmosphere.camera.x, 0.0, atmosphere.camera.z);
	float middle = 0.5 * (base + top);
	vec3 sun_light = atmosphere.sun_illuminance.rgb;
	vec3 above = atm_ambient(0) + atmosphere.night.rgb;
	vec3 below = atm_ambient(1) + atmosphere.night.rgb * atmosphere.ground.rgb;

	float len = (t1 - t0) / float(steps);
	float seen = 0.0;
	float seen_dist = 0.0;
	for (int i = 0; i < steps; i++) {
		float t = t0 + (float(i) + jitter) * len;
		float h = atm_height_at(h0, dir.y, t);
		vec3 p = camera + dir * t;
		float d = atm_cloud_density(p, h, true);
		if (d <= 0.001) {
			continue;
		}
		float sigma = d * atmosphere.cloud_layer.w;
		float x = atm_saturate((h - base) / (top - base));
		float depth = atm_cloud_depth_to_sun(p, h, sun_steps, 0.5);
		float direct = 0.0;
		for (int o = 0; o < 6; o++) {
			direct += amount[o] * phases[o] * exp(-depth * ext[o]);
		}
		// The planet curves away, so the sun stands at another height far off.
		float sun_mu = sun.y + dot(dir, sun) * t / R;
		vec3 light = sun_light * atm_sun_transmittance(h, sun_mu) * direct;
		// Light from the sky comes in at the top and is used up on the way down.
		light += above * mix(0.3, 1.0, x) * mix(1.0, 0.4, d) + below * (1.0 - x) * mix(0.6, 0.25, d);

		float pass = exp(-sigma * len);
		float share = r.transmittance * (1.0 - pass);
		r.light += light * share;
		seen += share;
		seen_dist += share * t;
		r.transmittance *= pass;
		if (r.transmittance < 0.01) {
			r.transmittance = 0.0;
			break;
		}
	}
	r.dist = seen > 0.0 ? seen_dist / seen : 0.0;
	// Thin out at the farthest distance instead of ending in a line.
	float fade = seen > 0.0 ? 1.0 - smoothstep(farthest * 0.55, farthest, r.dist) : 1.0;
	r.light *= fade;
	r.transmittance = mix(1.0, r.transmittance, fade);
	return r;
}
