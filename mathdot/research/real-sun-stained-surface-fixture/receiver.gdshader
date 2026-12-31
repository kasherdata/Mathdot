shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
uniform bool enabled = true;
uniform int sample_count = 1;
uniform float disk_radius = 0.0;
uniform float pane_y = 2.0;
uniform vec2 pane_center = vec2(0.0);
uniform vec2 pane_half_extent = vec2(1.5);
varying vec3 world_position;

void vertex() {
    world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
    ALBEDO = vec3(0.6);
    ROUGHNESS = 1.0;
    METALLIC = 0.0;
}
// Explicit authored 4x4 filter; no spectral claim, no refraction.
// Outside the finite pane is clear air (not an invisible opaque wall).
vec3 pane_transmission(vec3 p, vec3 d) {
    if (d.y <= 0.001) return vec3(1.0);
    float t = (pane_y - p.y) / d.y;
    if (t <= 0.0) return vec3(1.0);
    vec2 uv = ((p + t*d).xz - pane_center) / (2.0*pane_half_extent) + 0.5;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) return vec3(1.0);
    ivec2 cell = ivec2(floor(4.0*uv));
    vec2 q = fract(4.0*uv);
    if (any(lessThan(q, vec2(0.045))) || any(greaterThan(q, vec2(0.955)))) return vec3(0.0);
    int k = (cell.x + 3*cell.y) % 4;
    if (k == 0) return vec3(0.78, 0.09, 0.04);
    if (k == 1) return vec3(0.04, 0.16, 0.72);
    if (k == 2) return vec3(0.11, 0.60, 0.12);
    return vec3(0.67, 0.47, 0.06);
}
vec3 disk_transport(vec3 p, vec3 s) {
    if (sample_count <= 1 || disk_radius <= 0.0) return pane_transmission(p,s);
    // Equal area gnomonic disk quadrature; correct for solid angle and cosine.
    vec3 a = abs(s.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
    vec3 u = normalize(cross(s,a));
    vec3 v = cross(s,u);
    vec3 sum = vec3(0.0);
    float wsum = 0.0;
    for (int i=0; i<64; i++) {
        if (i >= sample_count) break;
        float j = float(i);
        float r = sqrt((j + 0.5)/float(sample_count));
        float phi = j*2.399963229728653;
        vec3 q = s + disk_radius*r*(cos(phi)*u + sin(phi)*v);
        float invlen = inversesqrt(dot(q,q));
        vec3 d = q*invlen;
        float w = invlen*invlen*invlen*max(d.y,0.0);
        sum += w*pane_transmission(p,d);
        wsum += w;
    }
    return wsum > 0.0 ? sum/wsum : vec3(1.0);
}
void light() {
    float c = max(dot(NORMAL,LIGHT),0.0);
    vec3 tr = vec3(1.0);
    if (enabled && LIGHT_IS_DIRECTIONAL) {
        // Actual light vector from current native per-light call, not a copied uniform.
        vec3 s = normalize((INV_VIEW_MATRIX * vec4(LIGHT,0.0)).xyz);
        tr = disk_transport(world_position,s);
    }
    // Forward+ engine multiplies accumulated direct diffuse by ALBEDO afterwards.
    DIFFUSE_LIGHT += LIGHT_COLOR*(c*ATTENUATION/PI)*tr;
}
