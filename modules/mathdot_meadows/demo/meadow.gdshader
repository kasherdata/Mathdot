shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
uniform vec3 green_color : source_color = vec3(.28,.42,.095);
uniform vec3 dry_color : source_color = vec3(.62,.49,.25);
uniform vec3 ground_color : source_color = vec3(.26,.34,.12);
uniform float wind_strength = .14;
uniform vec2 wind_direction = vec2(.8,.6);
uniform float wind_speed = 1.7;
uniform bool low_detail = false;
uniform float high_end = 38.0;
uniform float high_begin = 24.0;
uniform float low_end = 72.0;
uniform float low_begin = 56.0;
uniform int stamp_count = 0;
uniform vec4 stamps[8]; // x,z,radius,current amplitude
uniform bool use_ground_mark = false;
uniform sampler2D ground_mark : filter_linear, repeat_disable;
uniform vec2 map_origin;
uniform vec2 map_size = vec2(1.0);
varying float v_keep;
varying float v_kind;
varying float v_dry;
varying float v_dist;
varying float v_height;
varying float v_head;
void vertex(){
 vec3 root = MODEL_MATRIX[3].xyz;
 float dist = distance(root,MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
 float detail = smoothstep(high_begin,high_end,dist);
 // Retained quarter switches representation at the same threshold; others fade by stable rank.
 float rank = INSTANCE_CUSTOM.w;
 float selected = mod(rank*4.0,1.0);
 if(low_detail){v_keep = float(selected < detail) * float(selected >= smoothstep(low_begin,low_end,dist));}
 else {v_keep = float((rank<.25 && selected>=detail) || (rank>=.25 && rank>=detail));}
 v_kind=INSTANCE_CUSTOM.x; v_dry=INSTANCE_CUSTOM.y; v_dist=dist; v_height=VERTEX.y; v_head=COLOR.r;
 if(COLOR.r>.5 && v_kind<.5){VERTEX=vec3(0.0,.9,0.0);} // hidden grass seed topology
 float t=clamp(VERTEX.y,0.0,1.0);
 vec2 w = normalize(wind_direction+vec2(.00001));
 float wave=.45*sin(dot(root.xz,w)*.38-TIME*wind_speed)+.3*sin(dot(root.xz,vec2(.51,-.86))*.89+TIME*1.1)+.25*sin(INSTANCE_CUSTOM.z*6.283+TIME*2.0);
 vec2 push=w*wave*wind_strength;
 float press=0.0;
 for(int i=0;i<8;i++) {if(i>=stamp_count){break;}vec2 delta=root.xz-stamps[i].xy;float a=stamps[i].w*(1.0-smoothstep(0.0,max(stamps[i].z,.001),length(delta)));press=max(press,a);push+=normalize(delta+vec2(.00001))*a*.24;}
 if(use_ground_mark){vec2 uv=(root.xz-map_origin)/max(map_size,vec2(.001));if(all(greaterThanEqual(uv,vec2(0.0)))&&all(lessThanEqual(uv,vec2(1.0)))){press=max(press,textureLod(ground_mark,uv,0.0).r);}}
 vec3 direction = vec3(push.x,0.0,push.y)*t*t;
 vec3 xbasis=MODEL_MATRIX[0].xyz, zbasis=MODEL_MATRIX[2].xyz;
 VERTEX.x+=dot(direction,xbasis)/max(dot(xbasis,xbasis),1e-8);
 VERTEX.z+=dot(direction,zbasis)/max(dot(zbasis,zbasis),1e-8);
 VERTEX.y*=1.0-.72*press*t;
}
void fragment(){
 if(v_keep<.5){discard;}
 vec3 col=mix(green_color,dry_color,v_dry);
 col*=mix(.65,1.18,smoothstep(0.0,1.0,v_height));
 if(v_head>.5){col=v_kind>1.5?vec3(.91,.68,.13):vec3(.63,.48,.23);}
 col=mix(col,ground_color,smoothstep(low_begin*.9,low_end,v_dist));
 ALBEDO=col;ROUGHNESS=.87;
}
