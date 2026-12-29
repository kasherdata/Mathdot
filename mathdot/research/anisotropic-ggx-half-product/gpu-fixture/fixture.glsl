#version 450
#extension GL_EXT_shader_explicit_arithmetic_types_float16 : require
#extension GL_EXT_shader_16bit_storage : require
layout(local_size_x=64) in;
#define half float16_t
#define hvec3 f16vec3
#define PI 3.14159265359
#define saturateHalf(x) min(float16_t(x),float16_t(65504.0))
struct Input { vec4 material; vec4 H; vec4 V; vec4 L; vec4 factors; vec4 misc; };
layout(set=0,binding=0,std430) readonly buffer Inputs { Input rows[]; };
struct Output { vec4 raw; vec4 candidate; vec4 telemetry; };
layout(set=0,binding=1,std430) writeonly buffer Outputs { Output out_rows[]; };
layout(push_constant,std430) uniform Params { uint count; uint p0; uint p1; uint p2; } pc;
half source_D(half NoH,half ax,half ay,half X,half Y){
 half alpha2=ax*ay;
 vec3 v=vec3(ay*X,ax*Y,alpha2*NoH);
 float v2=dot(v,v);
 half w2=half(float(alpha2)/v2);
 return alpha2*w2*w2*half(1.0/PI);
}
half source_G(half ax,half ay,half Xv,half Xl,half Yv,half Yl,half Nv,half Nl){
 half lv=Nl*length(hvec3(ax*Xv,ay*Yv,Nv));
 half ll=Nv*length(hvec3(ax*Xl,ay*Yl,Nl));
 half v=half(.5)/(lv+ll);
 return saturateHalf(v);
}
float stable_D(float r,float a,vec3 H){
 float alpha=r*r;float aspect=sqrt(1.0-a*.9);
 float ax=alpha/aspect,ay=alpha*aspect;
 vec3 v=vec3(H.x/ax,H.y/ay,H.z);
 float q=1.0/dot(v,v);
 return q*q/(PI*ax*ay);
}
float wide_G(float r,float a,vec3 V,vec3 L,float Nv,float Nl){
 float alpha=r*r;float aspect=sqrt(1.0-a*.9);
 float ax=alpha/aspect,ay=alpha*aspect;
 float lv=Nl*length(vec3(ax*V.x,ay*V.y,Nv));
 float ll=Nv*length(vec3(ax*L.x,ay*L.y,Nl));
 return .5/(lv+ll);
}
bool finite1(float v){return !isnan(v)&&!isinf(v);}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input q=rows[i];
 half r=half(q.material.x),a=half(q.material.y),F=half(q.material.z),energy=half(q.material.w);
 hvec3 H=hvec3(q.H.xyz),V=hvec3(q.V.xyz),L=hvec3(q.L.xyz);
 half Nl=L.z,Nv=max(V.z,half(.0001));
 half light=half(q.factors.x),atten=half(q.factors.y),coat=half(q.factors.z),spec=half(q.factors.w),acc=half(q.misc.x);
 half ar=r*r,aspect=sqrt(half(1)-a*half(.9)),ax=ar/aspect,ay=ar*aspect;
 half d=source_D(H.z,ax,ay,H.x,H.y),g=source_G(ax,ay,V.x,L.x,V.y,L.y,Nv,Nl);
 // The current source checks positive roughness at caller; sentinel when skipped; raw D telemetry still records isolated stage.
 half brdf=energy*Nl*d*F*g;
 half raw=acc+brdf*light*atten*coat*spec;
 if(r<=half(0))raw=acc;
 float status=0.0,outv=-1.0,wide=-1.0;
 bool converted=(float(r)==q.material.x&&float(a)==q.material.y&&float(F)==q.material.z&&float(energy)==q.material.w&&
 all(equal(vec3(H),q.H.xyz))&&all(equal(vec3(V),q.V.xyz))&&all(equal(vec3(L),q.L.xyz))&&
 float(light)==q.factors.x&&float(atten)==q.factors.y&&float(coat)==q.factors.z&&float(spec)==q.factors.w&&float(acc)==q.misc.x);
 bool domain=float(r)>0.0&&float(r)<=1.0&&abs(float(a))<=1.0&&float(Nl)>0.0&&float(V.z)>0.0&&dot(vec3(H),vec3(H))>0.5;
 if(!converted){status=4.0;}
 else if(!domain){status=0.0;}
 else{
  float W=stable_D(float(r),float(a),vec3(H)),G=wide_G(float(r),float(a),vec3(V),vec3(L),float(Nv),float(Nl));
  wide=float(acc)+float(energy)*float(Nl)*W*float(F)*G*float(light)*float(atten)*float(coat)*float(spec);
  if(!finite1(wide)||wide>65504.0||wide<0.0){status=3.0;}
  else if(r>=half(.125)){status=2.0;outv=float(raw);}
  else{status=1.0;outv=float(half(wide));}
 }
 out_rows[i].raw=vec4(float(d),float(g),float(brdf),float(raw));
 out_rows[i].candidate=vec4(outv,status,wide,float(r));
 out_rows[i].telemetry=vec4(float(ar),float(ax),float(ay),float(H.x));
}
