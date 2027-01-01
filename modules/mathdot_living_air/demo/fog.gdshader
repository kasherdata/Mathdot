shader_type fog;
uniform sampler2D density_map : filter_linear, repeat_disable;
uniform sampler2D solid_map : filter_nearest, repeat_disable;
uniform sampler2D ground_map : filter_linear, repeat_disable;
uniform vec3 mist_color : source_color=vec3(.78,.83,.82);
uniform float layer_height=2.2;
uniform float depth_scale=.42;
uniform float optical_scale=.34;
void fog(){
 vec2 uv=UVW.xz;
 float solid=texture(solid_map,uv).r;
 float d=max(0.0,texture(density_map,uv).r);
 float floor_y=texture(ground_map,uv).r;
 float y=UVW.y*layer_height-floor_y;
 float height_gate=smoothstep(-.03,.04,y)*exp(-max(0.,y)/max(.05,depth_scale));
 float rim=smoothstep(0.0,.09,min(min(uv.x,1.0-uv.x),min(uv.y,1.0-uv.y)));
 float top=1.0-smoothstep(.75,1.0,UVW.y);
 float clouds=.78+.13*sin(WORLD_POSITION.x*.87+WORLD_POSITION.z*.36+TIME*.31)+.09*sin(WORLD_POSITION.z*1.31-WORLD_POSITION.x*.29-TIME*.43);
 DENSITY=solid>.5?0.0:clamp(d,0.,4.)*height_gate*rim*top*clouds*optical_scale;
 ALBEDO=mist_color;
}
