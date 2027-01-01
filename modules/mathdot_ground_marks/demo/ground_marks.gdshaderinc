uniform sampler2D mathdot_marks_scalar : filter_linear, repeat_disable;
uniform sampler2D mathdot_marks_push : filter_linear, repeat_disable;
uniform vec2 mathdot_marks_origin;
uniform float mathdot_marks_span = 0.0;
uniform float mathdot_marks_resolution = 512.0;

vec2 mathdot_marks_uv(vec2 world_xz) {
    return (world_xz - mathdot_marks_origin) / max(mathdot_marks_span, 0.0001);
}

bool mathdot_marks_inside(vec2 uv) {
    return mathdot_marks_span > 0.0 && all(greaterThanEqual(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0)));
}

float mathdot_marks_edge_weight(vec2 uv) {
    float border = min(min(uv.x, uv.y), min(1.0 - uv.x, 1.0 - uv.y));
    return smoothstep(0.0, 2.0 / max(mathdot_marks_resolution, 1.0), border);
}

// RGBA: pressed footprint depth fraction, grass compression, scorch, wetness.
vec4 mathdot_marks_values(vec2 world_xz) {
    vec2 uv = mathdot_marks_uv(world_xz);
    if (!mathdot_marks_inside(uv)) {
        return vec4(0.0);
    }
    return texture(mathdot_marks_scalar, uv) * mathdot_marks_edge_weight(uv);
}

vec2 mathdot_marks_grass_push(vec2 world_xz) {
    vec2 uv = mathdot_marks_uv(world_xz);
    if (!mathdot_marks_inside(uv)) {
        return vec2(0.0);
    }
    return ((texture(mathdot_marks_push, uv).rg * 255.0 - 128.0) / 127.0) * mathdot_marks_edge_weight(uv);
}

// Height is NEGATIVE pressed depth in meters. Returns world-space normal
// of the dent on a horizontal surface; combine with the material normal
// using tangent-space conversion appropriate to the surface.
vec3 mathdot_marks_dent_normal(vec2 world_xz, float depth_meters) {
    float step_meters = mathdot_marks_span / max(mathdot_marks_resolution, 1.0);
    if (step_meters <= 0.0) {
        return vec3(0.0, 1.0, 0.0);
    }
    vec2 dx = vec2(step_meters, 0.0);
    vec2 dz = vec2(0.0, step_meters);
    float dhdx = -depth_meters * (mathdot_marks_values(world_xz + dx).r - mathdot_marks_values(world_xz - dx).r) / (2.0 * step_meters);
    float dhdz = -depth_meters * (mathdot_marks_values(world_xz + dz).r - mathdot_marks_values(world_xz - dz).r) / (2.0 * step_meters);
    return normalize(vec3(-dhdx, 1.0, -dhdz));
}

// Sample once at blade root. Convert world XZ push to blade-local axes before
// adding the existing bending_grass wind, and limit the final bend angle.
vec2 mathdot_marks_bend_wind(vec2 world_xz, mat4 world_to_local, vec2 wind, float strength) {
    vec2 push = mathdot_marks_grass_push(world_xz);
    vec3 local_push = (world_to_local * vec4(push.x, 0.0, push.y, 0.0)).xyz;
    vec2 combined = wind + local_push.xz * strength;
    return combined * min(1.0, 1.2 / max(length(combined), 0.0001));
}
