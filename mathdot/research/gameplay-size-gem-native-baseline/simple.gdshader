shader_type spatial;
render_mode unshaded, cull_back;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D env_map : filter_linear_mipmap, repeat_enable;
uniform float env_rotation = 0.0;
vec2 panorama(vec3 d) {
  float a=env_rotation;
  d=vec3(cos(a)*d.x+sin(a)*d.z,d.y,-sin(a)*d.x+cos(a)*d.z);
  return vec2(atan(d.x,d.z)/(2.0*PI)+0.5,acos(clamp(d.y,-1.0,1.0))/PI);
}
void fragment(){
  vec3 n=normalize(NORMAL);
  vec3 v=normalize(-VERTEX);
  vec3 r=reflect(-v,n);
  vec3 t=refract(-v,n,1.0/2.42);
  float f=0.1723949+0.8276051*pow(1.0-clamp(dot(v,n),0.0,1.0),5.0);
  vec3 world_r=normalize((INV_VIEW_MATRIX*vec4(r,0.0)).xyz);
  vec2 offs=t.xy/max(abs(t.z),0.3)*0.016;
  vec3 trans=textureLod(screen_tex,clamp(SCREEN_UV+offs,vec2(0.0),vec2(1.0)),0.0).rgb;
  vec3 refl=textureLod(env_map,panorama(world_r),0.0).rgb;
  ALBEDO=mix(trans*vec3(.90,.96,1.0),refl,f);
}
