// SPDX-License-Identifier: MIT
#pragma once
static constexpr const char *MATHDOT_WINDOW_SHADER = R"WINDOW(
shader_type spatial;
render_mode unshaded,cull_disabled,shadows_disabled;
instance uniform vec4 window_layout = vec4(1.1,1.45,2.5,1.0);
instance uniform vec4 room_style = vec4(0.4,0.5,0.6,0.7);
instance uniform vec4 room_control = vec4(1.0,1.0,0.22,0.0);
varying vec3 local_point;
varying vec3 local_ray;
void vertex() {
    local_point=VERTEX;
    mat4 world_to_local=inverse(MODEL_MATRIX);
    vec3 eye=(world_to_local*vec4(INV_VIEW_MATRIX[3].xyz,1.0)).xyz;
    vec3 ortho_ray=(world_to_local*vec4(-INV_VIEW_MATRIX[2].xyz,0.0)).xyz;
    local_ray=abs(PROJECTION_MATRIX[3][3])>0.5?ortho_ray:VERTEX-eye;
}
float band(float q,float a,float b,float w) {
    return smoothstep(a-w,a+w,q)*(1.0-smoothstep(b-w,b+w,q));
}
float rect(vec2 q,vec2 lo,vec2 hi,float w) {
    return band(q.x,lo.x,hi.x,w)*band(q.y,lo.y,hi.y,w);
}
float ell(vec2 q,vec2 c,vec2 r,float w) {
    return 1.0-smoothstep(1.0-w,1.0+w,length((q-c)/r));
}
void fragment() {
    vec2 p=local_point.xy/window_layout.xy+vec2(0.5);
    float inward=-local_ray.z*window_layout.w;
    if (inward<=0.000001 || any(lessThan(p,vec2(-0.001))) || any(greaterThan(p,vec2(1.001)))) { discard; }
    vec2 d=local_ray.xy/window_layout.xy/(inward/window_layout.y);
    float aa=clamp(max(fwidth(p.x),fwidth(p.y))*0.65,0.0015,0.06);
    float lod=room_control.y*(1.0-smoothstep(0.012,0.05,aa));
    // Bounded, pane-fixed slope variation: slight old-glass waviness, not a reflection.
    d+=0.028*room_control.z*lod*vec2(sin(p.x*18.0+sin(p.y*9.0)),sin(p.y*15.0+sin(p.x*7.0)));
    float dep=window_layout.z/window_layout.y;
    float tx=(d.x>0.0?1.30-p.x:p.x+0.30)/max(abs(d.x),0.000001);
    float ty=(d.y>0.0?1.12-p.y:p.y+0.48)/max(abs(d.y),0.000001);
    float t=min(dep,min(tx,ty));
    vec2 hit=p+d*t;
    vec4 s=room_style;
    float on=smoothstep(0.10+0.65*s.x,0.22+0.65*s.x,room_control.x);
    float flicker=1.0+0.045*sin(TIME*6.7+s.y*29.0)+0.026*sin(TIME*11.3+s.z*19.0);
    vec3 lamp=mix(vec3(1.0,0.67,0.35),vec3(1.0,0.86,0.65),s.w);
    vec3 plaster=mix(vec3(0.51,0.31,0.18),vec3(0.78,0.68,0.48),s.y);
    vec3 timber=mix(vec3(0.18,0.071,0.028),vec3(0.33,0.19,0.085),s.z);
    vec3 curtain=mix(vec3(0.34,0.052,0.032),vec3(0.68,0.47,0.25),s.w);
    vec3 surface=plaster;
    float vertical=clamp(hit.y+0.5,0.0,1.5);
    float illumination=0.53+0.38*vertical;
    vec3 from_lamp=vec3(hit-vec2(mix(0.30,0.75,s.w),0.35),(t-dep*0.44)*0.65);
    illumination*=0.70+0.30/(1.0+dot(from_lamp,from_lamp));
    if(t==dep) {
        // Back wall: fixed lower wainscot, irregular wall panels and framed painting.
        surface=mix(surface,timber,0.87*(1.0-smoothstep(-0.07,0.01,hit.y)));
        float cx=mix(0.20,0.85,s.z);
        float frame=rect(hit,vec2(cx-0.23,0.25),vec2(cx+0.23,0.78),aa);
        float canvas=rect(hit,vec2(cx-0.19,0.29),vec2(cx+0.19,0.74),aa);
        surface=mix(surface,timber,frame*lod);
        surface=mix(surface,mix(vec3(0.16,0.22,0.15),vec3(0.48,0.34,0.17),s.y),canvas*lod);
    } else if(tx<ty) {
        // Side wall direction darkening, baseboard, one down-the-room timber stripe.
        illumination*=0.64;
        surface=mix(surface,timber,0.87*(1.0-smoothstep(-0.07,0.01,hit.y)));
        surface=mix(surface,timber,band(t/dep,0.23,0.28,aa)*0.75*lod);
    } else {
        surface=timber*(d.y>0.0?0.64:0.78);
        float board=0.86+0.14*cos(hit.x*44.0);
        surface*=mix(1.0,board,lod);
        illumination*=d.y>0.0?0.48:0.72;
    }
    vec3 colors=surface*illumination;
    // Furnishings are room-fixed depth layers, not screen-locked textures.
    float zf=dep*0.66;
    if(zf<t) {
        vec2 q=p+d*zf;
        float cx=mix(0.16,0.80,s.z);
        float cab_half=s.x<0.34?0.41:(s.x>0.67?0.23:0.32);
        float cab_top=s.x<0.34?0.46:(s.x>0.67?0.98:0.86);
        float cabinet=rect(q,vec2(cx-cab_half,-0.45),vec2(cx+cab_half,cab_top),aa);
        float inset=rect(q,vec2(cx-cab_half+0.045,0.2),vec2(cx+cab_half-0.045,cab_top-0.07),aa);
        float shelves=max(band(q.y,0.37,0.41,aa),band(q.y,0.60,0.64,aa));
        float bottle=max(rect(q,vec2(cx-0.18,0.42),vec2(cx-0.10,0.57),aa),rect(q,vec2(cx+0.10,0.65),vec2(cx+0.18,0.77),aa));
        vec3 cab_color=mix(timber*1.15,timber*0.38,inset);
        cab_color=mix(cab_color,timber*1.34,shelves*inset);
        cab_color=mix(cab_color,vec3(0.16,0.24,0.085),bottle*inset);
        colors=mix(colors,cab_color,cabinet*lod);
    }
    float zt=dep*0.44;
    if(zt<t) {
        vec2 q=p+d*zt;
        float cx=mix(0.30,0.75,s.w);
        float table_half=s.y<0.30?0.27:0.42;
        float table_height=(s.z-0.5)*0.12;
        q.y-=table_height;
        float table_top=rect(q,vec2(cx-table_half,0.08),vec2(cx+table_half,0.17),aa);
        float legs=max(rect(q,vec2(cx-table_half+0.08,-0.47-table_height),vec2(cx-table_half+0.14,0.10),aa),rect(q,vec2(cx+table_half-0.14,-0.47-table_height),vec2(cx+table_half-0.08,0.10),aa));
        colors=mix(colors,timber*0.91,max(table_top,legs)*lod);
        float wax=rect(q,vec2(cx-0.04,0.17),vec2(cx+0.04,0.30),aa);
        float flame=ell(q,vec2(cx+0.015*sin(TIME*7.0+s.z*20.0),0.35),vec2(0.027,0.071),min(0.7,aa*10.0));
        colors=mix(colors,vec3(0.72,0.56,0.32),wax*lod);
        colors=mix(colors,vec3(2.5,1.28,0.35)*flicker,flame*lod);
        float halo=exp(-dot((q-vec2(cx,0.35))*vec2(5.0,4.0),(q-vec2(cx,0.35))*vec2(5.0,4.0)));
        colors+=lamp*halo*0.12*lod;
    }
    float zp=dep*0.31;
    float cyc=mod(TIME+s.y*39.0,27.0+s.z*23.0);
    if(zp<t && cyc<3.3 && s.z>0.36) {
        vec2 q=p+d*zp;
        float cx=mix(-0.55,1.58,cyc/3.3);
        float head=ell(q,vec2(cx,0.79),vec2(0.09,0.105),min(0.55,aa*9.0));
        float body=rect(vec2((q.x-cx)/(1.0+0.35*clamp(0.65-q.y,0.0,1.0)),q.y),vec2(-0.14,-0.14),vec2(0.14,0.68),aa);
        colors=mix(colors,vec3(0.037,0.026,0.021),max(head,body)*lod*on);
    }
    // Curtains are fixed just behind the glass; gathered shape and soft fold shading.
    float zc=min(0.075,dep*0.13);
    if(zc<t) {
        vec2 q=p+d*zc;
        float u=abs(q.x-0.5)*2.0;
        float gather_y=(q.y-0.22)*3.6;
        float gathered=mix(0.43,0.78,s.y)+0.17*exp(-gather_y*gather_y);
        float coverage=smoothstep(gathered-aa*3.0,gathered+aa*3.0,u);
        float top=smoothstep(0.88-aa*2.0,0.92+aa*2.0,q.y);
        coverage=max(coverage,top*0.90);
        float folds=0.73+0.27*cos(q.x*66.0+q.y*1.9+s.w*4.0);
        colors=mix(colors,curtain*(0.57+0.47*mix(1.0,folds,lod)),coverage*mix(0.70,1.0,s.x));
    }
    // The same dusk brightness and fixed glass for the ordinary flat comparator.
    if(room_control.w>0.5) { colors=vec3(0.43,0.34,0.23); }
    vec3 lamp_color=colors*lamp*(1.15*flicker*on);
    vec3 night_color=colors*vec3(0.018,0.026,0.047);
    vec3 result=lamp_color+night_color;
    float edge=1.0-smoothstep(0.015,0.16,min(min(p.x,1.0-p.x),min(p.y,1.0-p.y)));
    float corners=pow(abs(p.x-0.5)*2.0,4.0)*pow(abs(p.y-0.5)*2.0,4.0);
    float waves=0.5+0.5*sin(p.x*24.0+sin(p.y*14.0)+s.z*4.0);
    float grime=room_control.z*(0.45*edge+0.55*corners)*(0.55+0.45*waves);
    result=mix(result,vec3(0.021,0.026,0.041),clamp(grime,0.0,1.0));
    result+=vec3(0.010,0.015,0.024)*(0.35+0.65*waves)*room_control.z;
    ALBEDO=result;
}
)WINDOW";
