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

// How wet places outside the map are, and cells that are not scanned yet.
uniform float mathdot_rain_outside = 1.0;

// Depth texel: R = topmost collider world Y, G = collider hit.
// B = scanned.
float mathdot_rain_cell_exposure(ivec2 cell, ivec2 size, float world_y, float tolerance) {
    if (any(lessThan(cell, ivec2(0))) || any(greaterThanEqual(cell, size))) {
        return mathdot_rain_outside;
    }
    vec4 depth = texelFetch(mathdot_rain_depth, cell, 0);
    return mix(mathdot_rain_outside, depth.g * step(depth.r - tolerance, world_y), depth.b);
}

// Fragment only. Blends the answers of the four nearest cells, so that the edge of a
// dry place is soft instead of stepped.
float mathdot_rain_exposure(vec3 world_position) {
    ivec2 size = textureSize(mathdot_rain_depth, 0);
    float cell_size = mathdot_rain_span / float(size.x);
    // Within a cell, a slope rises above or sinks below the height that was sampled there.
    // Steep walls keep the plain tolerance, or they would get wet under a roof.
    vec3 face = cross(dFdx(world_position), dFdy(world_position));
    float up = abs(face.y) / max(length(face), 1e-20);
    float rise = up > 0.6 ? sqrt(max(1.0 - up * up, 0.0)) / up : 0.0;
    float tolerance = mathdot_rain_y_tolerance + rise * cell_size * 1.5;

    vec2 at = (world_position.xz - mathdot_rain_origin) / max(cell_size, 0.0001) - 0.5;
    ivec2 cell = ivec2(floor(at));
    vec2 part = fract(at);
    vec2 low = vec2(
            mathdot_rain_cell_exposure(cell, size, world_position.y, tolerance),
            mathdot_rain_cell_exposure(cell + ivec2(0, 1), size, world_position.y, tolerance));
    vec2 high = vec2(
            mathdot_rain_cell_exposure(cell + ivec2(1, 0), size, world_position.y, tolerance),
            mathdot_rain_cell_exposure(cell + ivec2(1, 1), size, world_position.y, tolerance));
    vec2 row = mix(low, high, part.x);
    return mix(row.x, row.y, part.y);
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

