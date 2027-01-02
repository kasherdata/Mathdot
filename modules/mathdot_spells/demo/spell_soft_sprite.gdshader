shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform bool billboard = true;
uniform int shape = 0; // 0 spot, 1 smoke, 2 flame, 3 ring, 4 orb, 5 shard, 6 raised dust, 7 shaft
uniform float elapsed = 0.0;
varying vec4 particle;
varying float phase_id;
void vertex() {
    particle = INSTANCE_CUSTOM;
    phase_id = float(INSTANCE_ID) * 1.6180339;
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
    } else if (shape == 4) {
        // Projected rounded core. Analytic z is a lighting cue, not ray-traced
        // combustion. Two differently scaled layers produce a warm rim/core.
        float z = sqrt(max(0.0,1.0-r*r));
        float surface = .5+.25*sin(13.0*p.x+9.0*p.y+elapsed*8.0)+.25*sin(21.0*p.y-6.0*p.x-elapsed*5.0+phase_id);
        float hot = smoothstep(.15,.95,z*.8+surface*.22);
        c = mix(vec3(2.2,.22,.025),vec3(4.2,2.3,.62),hot);
        alpha = (1.0-smoothstep(.72,1.0,r))*(.52+.48*z);
    } else if (shape == 5) {
        // Angular, thin ice chip silhouette rather than luminous drops.
        float angle = phase_id+elapsed*(1.1+fract(phase_id)*2.0);
        mat2 rot=mat2(vec2(cos(angle),sin(angle)),vec2(-sin(angle),cos(angle)));
        vec2 q=rot*p;
        float contour=abs(q.x)*1.8+abs(q.y)*.92;
        float edge=1.0-smoothstep(.75,.90,contour);
        float facet=smoothstep(-.06,.06,q.x+.22*q.y);
        alpha=edge*(1.0-smoothstep(.91,1.0,r));
        c=mix(c*.38,vec3(.8,2.1,2.6),facet)*(.85+.15*cos(elapsed*5.0+phase_id));
    } else if (shape == 6) {
        // Soft rolling dust; displace opacity pattern continuously in local UV.
        float t=elapsed*4.2+phase_id;
        float noise=.10*sin(13.0*p.x+sin(t)+t)*sin(10.0*p.y-t*.74);
        float cloud=length(vec2(p.x,p.y*.94))+noise;
        alpha=pow(max(0.0,1.0-cloud),1.25)*(1.0-smoothstep(.86,1.0,r));
        c*=.78+.32*sin(5.0*p.y+phase_id+t*.25);
    } else if (shape == 7) {
        // Soft, tapered shaft without an opaque rectangular cutout.
        float width=.63-.12*p.y;
        float core=exp(-10.0*p.x*p.x);
        float ends=1.0-smoothstep(.65,1.0,abs(p.y));
        alpha=(1.0-smoothstep(width*.2,width,abs(p.x)))*ends;
        c*=.65+.28*core+.07*sin(elapsed*4.0+p.y*9.0);
        c+=vec3(1.9,1.6,.8)*core;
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
