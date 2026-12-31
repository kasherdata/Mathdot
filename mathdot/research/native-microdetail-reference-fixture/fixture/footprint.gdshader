shader_type canvas_item;
render_mode unshaded;
// Original authored quadratic phase experiment, not arbitrary texture reconstruction.
uniform float cycles : hint_range(1.0, 1400.0) = 420.0;
uniform float curvature : hint_range(0.0, 1600.0) = 280.0;
uniform float angle : hint_range(-3.14, 3.14) = 0.35;
uniform bool animate = true;
uniform bool compare_point = true;
const float TAU_C = 6.283185307179586;
float sinc_safe(float x) {
    if (abs(x) < 0.001) {
        float x2=x*x;
        return 1.0-x2/6.0+x2*x2/120.0;
    }
    return sin(x)/x;
}
float phase(vec2 p, vec2 dir, float freq, float bend, float motion) {
    return TAU_C*(freq*dot(dir,p)+bend*p.x*p.y+motion);
}
vec2 gradient(vec2 p, vec2 dir, float freq, float bend) {
    return TAU_C*(freq*dir+bend*p.yx);
}
void fragment() {
    // Derivatives from continuous UV, before mirrored halves create discontinuity.
    vec2 d_x = dFdx(UV)*vec2(2.0,1.0);
    vec2 d_y = dFdy(UV)*vec2(2.0,1.0);
    vec2 p=vec2(fract(UV.x*2.0),UV.y)-vec2(0.5);
    float f=clamp(cycles,1.0,1400.0);
    float b=clamp(curvature,0.0,1600.0);
    float a=clamp(angle,-3.14,3.14);
    vec2 dir=vec2(cos(a),sin(a));
    // bounded coherent phase translation; TIME modulo doesn't affect integer cycle count.
    float m=animate ? 3.0*mod(TIME,100.0) : 0.0;
    float result=0.0;
    if (UV.x<0.5) {
        if (compare_point) {
            result=cos(phase(p,dir,f,b,m));
        } else {
            // ordinary sixteen midpoint phase samples
            for (int i=0;i<4;i++) {
                for (int j=0;j<4;j++) {
                    vec2 q=p+d_x*((float(i)+0.5)/4.0-0.5)+d_y*((float(j)+0.5)/4.0-0.5);
                    result+=cos(phase(q,dir,f,b,m))/16.0;
                }
            }
        }
    } else {
        // four local affine averages for a bent authored phase.
        for (int i=0;i<2;i++) {
            for (int j=0;j<2;j++) {
                vec2 q=p+d_x*((float(i)+0.5)/2.0-0.5)+d_y*((float(j)+0.5)/2.0-0.5);
                vec2 g=gradient(q,dir,f,b);
                result+=cos(phase(q,dir,f,b,m))*sinc_safe(dot(g,d_x)/4.0)*sinc_safe(dot(g,d_y)/4.0)/4.0;
            }
        }
    }
    // Deliberately identical material palette on both halves. Not a PBR shading comparison.
    vec3 dark=vec3(0.23,0.28,0.32);
    vec3 light=vec3(0.79,0.83,0.86);
    float v=clamp(0.5+0.5*result,0.0,1.0);
    COLOR=vec4(mix(dark,light,v),1.0);
    if (abs(UV.x-0.5)<0.0012) {COLOR=vec4(0.95,0.65,0.12,1.0);}
}
