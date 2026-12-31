shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
uniform sampler2D energy_rows : filter_linear, repeat_disable;
uniform vec3 f0_color = vec3(0.94,0.66,0.27);
uniform float rough_setting = 0.72;
uniform float aniso_setting = 0.8;
uniform float row_v = 0.5;
uniform bool candidate = false;
varying vec3 tangent_from_fragment;
varying vec3 binormal_from_fragment;

void fragment() {
    ALBEDO = f0_color;
    METALLIC = 1.0;
    ROUGHNESS = rough_setting;
    tangent_from_fragment = normalize(TANGENT);
    binormal_from_fragment = normalize(BINORMAL);
}
void light() {
    // Scope: point-direction directional lights, angular size zero, opaque
    // full metal, no normal map, no area-light, no clearcoat or indirect GI.
    float nl = max(dot(NORMAL,LIGHT),0.0);
    float nv = max(dot(NORMAL,VIEW),0.0001);
    if (nl > 0.0 && LIGHT_IS_DIRECTIONAL) {
        vec3 h = normalize(VIEW + LIGHT);
        float nh = clamp(dot(NORMAL,h),0.0,1.0);
        float lh = clamp(dot(LIGHT,h),0.0,1.0);
        float a = rough_setting*rough_setting;
        float ar = sqrt(1.0-0.9*aniso_setting);
        float ax = a/ar;
        float ay = a*ar;
        float tv = dot(tangent_from_fragment,VIEW);
        float bv = dot(binormal_from_fragment,VIEW);
        float tl = dot(tangent_from_fragment,LIGHT);
        float bl = dot(binormal_from_fragment,LIGHT);
        float th = dot(tangent_from_fragment,h);
        float bh = dot(binormal_from_fragment,h);
        float D;
        float G;
        if (aniso_setting > 0.01) {
            float q = (th/ax)*(th/ax)+(bh/ay)*(bh/ay)+nh*nh;
            D = 1.0/(PI*ax*ay*q*q);
            G = 0.5/(nl*length(vec3(ax*tv,ay*bv,nv)) + nv*length(vec3(ax*tl,ay*bl,nl)));
        } else {
            float q = 1.0-nh*nh+(a*nh)*(a*nh);
            D = a*a/(PI*q*q);
            G = 0.5/mix(2.0*nl*nv,nl+nv,a);
        }
        // R=stock CPU reconstructed DFG.y, G=ideal isotropic E,
        // B/A=independently integrated two tangent-axis E.
        vec4 e = textureLod(energy_rows,vec2(nv,row_v),0.0);
        float stock = e.r;
        float use_e = stock;
        if (candidate && aniso_setting > 0.01) {
            float t = tv*tv;
            float b = bv*bv;
            float w = t+b>0.000001?t/(t+b):0.5;
            float exact_approx = mix(e.a,e.b,w);
            // Retain native stock baseline at isotropy and blend away the
            // unqualified grazing interval. Approximation only, not exact DFG.
            float ratio = exact_approx/max(e.g,0.0001);
            use_e = stock*mix(1.0,ratio,smoothstep(0.2,0.3,nv));
        }
        vec3 gain = 1.0+f0_color*(1.0/max(use_e,0.0001)-1.0);
        vec3 F = f0_color+(1.0-f0_color)*pow(1.0-lh,5.0);
        SPECULAR_LIGHT += gain*nl*D*G*F*LIGHT_COLOR*ATTENUATION*SPECULAR_AMOUNT;
    }
}
