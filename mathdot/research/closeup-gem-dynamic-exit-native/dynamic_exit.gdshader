shader_type spatial;
render_mode unshaded, cull_back;
uniform sampler2D exit_meta : filter_nearest, repeat_disable;
uniform sampler2D env_map : filter_linear, repeat_enable;
uniform vec3 env_mean = vec3(0.2480034874,0.2937503633,0.3493969776);
uniform vec3 anchor_r = vec3(0.7032794192,0.7109135380,0.0);
uniform vec3 anchor_u = vec3(-0.6305766988,0.6238052741,0.4617791755);
uniform vec3 anchor_cam = vec3(0.3282850675,-0.3247597904,0.8869949228);
uniform vec3 current_cam = vec3(0.3282850675,-0.3247597904,0.8869949228);
varying vec3 local_p;
varying flat vec3 local_n;
void vertex(){
  local_p=VERTEX;
  local_n=NORMAL;
}
vec3 oct_dir(float packed){
  uint k=uint(packed+0.5);
  vec2 q=vec2(float(k&255u),float((k>>8u)&255u))/255.0*2.0-1.0;
  vec3 d=vec3(q,1.0-abs(q.x)-abs(q.y));
  if(d.z<0.0){
    d.xy=(vec2(1.0)-abs(q.yx))*vec2(q.x>=0.0?1.0:-1.0,q.y>=0.0?1.0:-1.0);
  }
  return normalize(d);
}
// Panorama generated in exactly this object-local direction convention.
vec3 env_read(vec3 d){
  vec2 uv=vec2(mod(atan(d.x,-d.z)+2.0*PI,2.0*PI)/(2.0*PI),clamp(acos(clamp(d.y,-1.0,1.0))/PI,0.5/512.0,1.0-0.5/512.0));
  return textureLod(env_map,uv,0.0).rgb;
}
float entry_fresnel(float c){
  float eta=2.42;
  float ct=sqrt(max(0.0,1.0-(1.0-c*c)/(eta*eta)));
  float rs=(c-eta*ct)/max(c+eta*ct,1e-6);
  float rp=(ct-eta*c)/max(ct+eta*c,1e-6);
  return .5*(rs*rs+rp*rp);
}
void fragment(){
  vec3 n=normalize(local_n);
  vec3 v=normalize(current_cam);
  float F=entry_fresnel(clamp(dot(n,v),0.0,1.0));
  vec3 coat=env_read(reflect(-v,n))*F;
  vec3 interior=env_mean;
  vec2 uv=vec2(dot(local_p,anchor_r)/2.6+0.5,0.5-dot(local_p,anchor_u)/2.6);
  if(dot(n,anchor_cam)>1e-5 && all(greaterThanEqual(uv,vec2(0.0))) && all(lessThan(uv,vec2(1.0)))){
    vec4 m=textureLod(exit_meta,uv,0.0);
    if(m.x>=0.0){
      float w1=clamp(m.y,0.0,1.0);
      float w2=clamp(m.w,0.0,1.0-w1);
      interior=(1.0-w1-w2)*env_mean;
      if(w1>0.0) interior+=w1*env_read(oct_dir(m.x));
      if(w2>0.0) interior+=w2*env_read(oct_dir(m.z));
    }
  }
  ALBEDO=coat+(1.0-F)*interior;
}
