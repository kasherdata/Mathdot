shader_type spatial;
render_mode unshaded,cull_back;
uniform sampler2D env_map : filter_linear,repeat_enable;
// Same calibrated ordinary reflected-environment fit from the independent CPU study.
void fragment(){
 vec3 d=normalize((INV_VIEW_MATRIX*vec4(reflect(-normalize(VIEW),normalize(NORMAL)),0.0)).xyz);
 vec2 uv=vec2(mod(atan(d.x,-d.z)+2.0*PI,2.0*PI)/(2.0*PI),clamp(acos(clamp(d.y,-1.0,1.0))/PI,0.5/512.0,1.0-0.5/512.0));
 vec3 env_rgb=textureLod(env_map,uv,0.0).rgb;
 ALBEDO=env_rgb*vec3(.23632061754316766,.2469904674754035,.2527323318887808)+vec3(.22174264856792011,.2430653945217484,.26946908731619457);
}
