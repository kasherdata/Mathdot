shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform bool billboard = true;
uniform int shape = 0; // 0 soft radiant spot, 1 smoke, 2 flame, 3 thin annular wave
varying vec4 particle;
void vertex() {
    particle = INSTANCE_CUSTOM;
    if (billboard) {
        vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
        MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(INV_VIEW_MATRIX[0].xyz*s.x,0.0),vec4(INV_VIEW_MATRIX[1].xyz*s.y,0.0),vec4(INV_VIEW_MATRIX[2].xyz*s.z,0.0),MODEL_MATRIX[3]);
    }
}
void fragment() {
    if (particle.a <= 0.0) { discard; }
    vec2 p = UV * 2.0 - 1.0;
    float r = length(p);
    float alpha = 0.0;
    vec3 c = particle.rgb;
    if (shape == 3) {
        float ripple = abs(r - 0.78);
        alpha = exp(-ripple*ripple*120.0) * (1.0-smoothstep(0.93,1.0,r));
        c *= 0.8 + 1.5*exp(-ripple*ripple*550.0);
    } else if (shape == 1) {
        float cloud = r + 0.11*sin(12.0*p.x+5.0*p.y)*sin(9.0*p.y-3.0*p.x);
        alpha = pow(max(0.0,1.0-cloud),1.7) * (1.0-smoothstep(.88,1.0,r));
    } else if (shape == 2) {
        float taper = max(0.24,1.0-0.45*(p.y+1.0));
        float flame = length(vec2((p.x+0.10*sin(p.y*7.0))/taper,p.y));
        alpha = pow(max(0.0,1.0-flame),0.7) * (1.0-smoothstep(.85,1.0,r));
        c = mix(c,vec3(4.0,2.7,0.9),pow(max(0.0,1.0-flame*1.6),2.0));
    } else {
        alpha = pow(max(0.0,1.0-r),1.2);
        c += vec3(2.5,2.3,1.8)*pow(max(0.0,1.0-r*1.6),3.0);
    }
    ALBEDO = clamp(c,vec3(0.0),vec3(1.0));
    EMISSION = c;
    ALPHA = clamp(alpha*particle.a,0.0,1.0);
}
