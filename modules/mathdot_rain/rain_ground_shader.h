// SPDX-License-Identifier: MIT
#pragma once

// Standalone opt-in material functions. No global uniforms, shader injection or
// changes to the existing MathdotShaders library.
static const char *const MATHDOT_RAIN_GROUND_SHADER = R"SHADER(
uniform sampler2D mathdot_rain_depth : filter_nearest, repeat_disable;
uniform vec2 mathdot_rain_origin;
uniform float mathdot_rain_span = 30.0;
uniform float mathdot_rain_y_tolerance = 0.12;
uniform float mathdot_rain_level = 0.0;
uniform float mathdot_rain_amount = 0.0;
uniform float mathdot_rain_time = 0.0;

// Depth texel: R = topmost collider world Y, G = collider hit.
// B = scanned. Unscanned, outside, or uncertain surfaces are dry.
float mathdot_rain_exposure(vec3 world_position) {
    vec2 uv = (world_position.xz - mathdot_rain_origin) / max(mathdot_rain_span, 0.001);
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) {
        return 0.0;
    }
    vec4 depth = texture(mathdot_rain_depth, uv);
    return depth.g * depth.b * step(depth.r - mathdot_rain_y_tolerance, world_position.y);
}

float mathdot_rain_wetness(vec3 world_position) {
    return mathdot_rain_exposure(world_position) * clamp(mathdot_rain_level, 0.0, 1.0);
}

// A restrained procedural ripple slope, not a water simulation.
// World-stable hashed cells with independent phases suppress visible grid beats.
// Returned slope lives in world XZ: transform to the material's tangent frame.
vec2 mathdot_rain_ripple(vec3 world_position) {
    float exposure = mathdot_rain_exposure(world_position);
    float amplitude = exposure * clamp(mathdot_rain_level * mathdot_rain_amount, 0.0, 1.0);
    if (amplitude <= 0.0001) {
        return vec2(0.0);
    }
    vec2 p = world_position.xz * 2.5;
    vec2 cell = floor(p);
    vec2 local = fract(p);
    vec2 slope = vec2(0.0);
    // 4 neighboring centers around this point; each is a compact-support ring.
    vec2 edge = step(vec2(0.5), local) * 2.0 - 1.0;
    for (int j = 0; j < 2; j++) {
        for (int i = 0; i < 2; i++) {
            vec2 offset = vec2(float(i), float(j)) * edge;
            vec2 key = cell + offset;
            float h = fract(sin(dot(key, vec2(127.1, 311.7))) * 43758.5453);
            vec2 center = offset + vec2(0.25 + 0.5 * h, 0.25 + 0.5 * fract(h * 17.47));
            vec2 d = local - center;
            float radius = length(d);
            float age = fract(mathdot_rain_time * 1.35 + h);
            float wave = (radius - age * 0.42) / 0.065;
            float envelope = max(1.0 - abs(wave), 0.0) * (1.0 - age) * smoothstep(0.0, 0.04, radius);
            slope += d / max(radius, 0.001) * envelope * sin(wave * 3.14159265);
        }
    }
    return slope * amplitude * 0.12;
}
)SHADER";

