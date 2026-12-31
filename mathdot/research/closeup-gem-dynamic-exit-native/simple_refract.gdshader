shader_type spatial;
render_mode unshaded, cull_back;
uniform sampler2D screen_tex : hint_screen_texture,filter_linear_mipmap,repeat_disable;
uniform sampler2D env_map : filter_linear,repeat_enable;
void fragment(){
 vec3 n=normalize(NORMAL);
 vec3 v=normalize(VIEW);
 vec3 r=reflect(-v,n);
 vec3 t=refract(-v,n,1.0/2.42);
 float F=.1723949+.8276051*pow(1.0-clamp(dot(n,v),0.0,1.0),5.0);
 vec3 d=normalize((INV_VIEW_MATRIX*vec4(r,0.0)).xyz);
 vec2 uv=vec2(mod(atan(d.x,-d.z)+2.0*PI,2.0*PI)/(2.0*PI),clamp(acos(clamp(d.y,-1.0,1.0))/PI,0.5/512.0,1.0-0.5/512.0));
 vec3 inner=textureLod(screen_tex,clamp(SCREEN_UV+t.xy/max(abs(t.z),.3)*.016,vec2(0.0),vec2(1.0)),0.0).rgb;
 ALBEDO=mix(inner,textureLod(env_map,uv,0.0).rgb,F);
}
