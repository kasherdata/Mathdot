shader_type canvas_item;
render_mode unshaded;
// Fixed local pixel-polynomial laboratory, not arbitrary textured image reconstruction.
uniform float curvature : hint_range(0.0,180.0) = 48.0;
uniform float frequency : hint_range(0.0,110.0) = 35.0;
uniform float angle : hint_range(-3.14,3.14) = 0.35;
uniform bool animate = true;
uniform bool show_refusal = true;
const float TOL = 0.02;
vec3 sd(float x) {
    float z=x*x;
    if (abs(x)<0.1) {
        return vec3(1.0+z*(-1.0/6.0+z*(1.0/120.0+z*(-1.0/5040.0+z/362880.0))),
            x*(-1.0/3.0+z*(1.0/30.0+z*(-1.0/840.0+z/45360.0))),
            -1.0/3.0+z*(1.0/10.0+z*(-1.0/168.0+z/6480.0)));
    }
    float s=sin(x)/x;
    float d=(cos(x)-s)/x;
    return vec3(s,d,-s-2.0*d/x);
}
float sinc_safe(float x) {
    float z=x*x;
    return abs(x)<0.001 ? 1.0+z*(-1.0/6.0+z/120.0) : sin(x)/x;
}
float bound_for(vec3 h,int n,bool corrected) {
    float a=h.x,b=h.y,d=h.z;
    float nn=float(n*n);
    if (!corrected) return ((abs(a)+abs(d))/24.0+abs(b)/16.0)/nn;
    return ((a*a+d*d)/5.0+(4.0*b*b+2.0*a*d)/9.0)/(128.0*nn*nn);
}
float estimate(float theta,vec2 g,vec3 h,int n,bool corrected) {
    float total=0.0;
    for(int j=0;j<4;j++) {
        if(j>=n) break;
        for(int i=0;i<4;i++) {
            if(i>=n) break;
            vec2 p=(vec2(float(i),float(j))+vec2(0.5))/float(n)-vec2(0.5);
            float th=theta+dot(g,p)+0.5*(h.x*p.x*p.x+2.0*h.y*p.x*p.y+h.z*p.y*p.y);
            vec2 gg=(g+vec2(h.x*p.x+h.y*p.y,h.y*p.x+h.z*p.y))/(2.0*float(n));
            if (corrected) {
                vec3 s=sd(gg.x),t=sd(gg.y);
                float r=-(h.x*s.z*t.x+2.0*h.y*s.y*t.y+h.z*s.x*t.z)/(8.0*float(n*n));
                total+=cos(th)*s.x*t.x-sin(th)*r;
            } else {
                total+=cos(th)*sinc_safe(gg.x)*sinc_safe(gg.y);
            }
        }
    }
    return total/float(n*n);
}
void fragment() {
    // Derivatives on continuous coordinates before discontinuous half mapping or branch.
    float pixel_width=max(abs(dFdx(UV.x)),abs(dFdy(UV.x)));
    vec2 p=vec2(fract(UV.x*2.0),UV.y);
    // A grid of synthetic normalized-pixel polynomials. Coefficients vary by row/column,
    // not the Hessian of a continuous image; intentionally compare like-for-like queries.
    vec2 q=(floor(p*vec2(80.0,45.0))+0.5)/vec2(80.0,45.0);
    float m=animate ? mod(TIME,100.0)*6.28318530718 : 0.0;
    float theta=6.28318530718*(3.0*q.x+2.0*q.y)+m;
    float f=clamp(frequency,0.0,110.0);
    float a=clamp(angle,-3.14,3.14)+2.0*q.x;
    vec2 g=f*vec2(cos(a),sin(a));
    float c=clamp(curvature,0.0,180.0)*q.y;
    vec3 h=c*vec3(2.0*q.x-1.0,cos(6.28318530718*q.x),0.8);
    float value=0.0;
    bool refused=false;
    if(UV.x<0.5) {
        value=estimate(theta,g,h,4,false);
    } else {
        int best_n=0;
        bool best_corr=false;
        int cost=100;
        for(int n=1;n<=4;n*=2) {
            for(int k=0;k<2;k++) {
                bool corr=k==1;
                int trial=n*n*(corr ? 2 : 1);
                // Slight guard margin is not a floating-point certificate.
                if(trial<cost && bound_for(h,n,corr)<=TOL*0.9999) {
                    cost=trial; best_n=n; best_corr=corr;
                }
            }
        }
        refused=best_n==0;
        value=refused ? estimate(theta,g,h,4,false) : estimate(theta,g,h,best_n,best_corr);
    }
    vec3 rgb=mix(vec3(0.23,0.28,0.32),vec3(0.79,0.83,0.86),clamp(0.5+0.5*value,0.0,1.0));
    if (refused && show_refusal) rgb=mix(rgb,vec3(0.95,0.15,0.12),0.5);
    if (abs(UV.x-0.5)<max(0.0012,pixel_width)) rgb=vec3(0.95,0.65,0.12);
    COLOR=vec4(rgb,1.0);
}
