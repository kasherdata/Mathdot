#version 450
// Isolated compute fixture only. One invocation per supplied pixel, 8 actual declared sample IDs.
// Not engine shader, not raster/sample-mask output. Host must set sampler texture LOD/bias/address/format and actual positions.
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2D alpha_tex;
struct Query {
  vec4 uvJ0; // u,v (base texel coordinates), J00,J01
  vec4 J1g;  // J10,J11,g0,g1
  vec4 lod;  // fixed lod, alpha threshold, coord pad (base texels), qualified alpha margin
  uvec4 ctrl; // actual geometric mask low8, 0=alpha 1=red, opt-in bit, reserved
};
layout(std430,set=0,binding=1) readonly buffer Inputs { Query q[]; } I;
layout(std430,set=0,binding=2) writeonly buffer Results { uvec4 r[]; } O;
layout(push_constant) uniform Params { uint count; uint maxMip; uint powerOfTwoValid; uint reserved; } P;
layout(constant_id=0) const uint MODE=0u; // 0=compact direct8, 1=six actual samples then two bounded predictions
const vec2 samples8[8]=vec2[8](vec2(1,-3),vec2(-1,3),vec2(5,1),vec2(-3,-5),vec2(-5,5),vec2(-7,-1),vec2(3,7),vec2(7,-7));
bool finite2(vec2 a){return !any(isnan(a))&&!any(isinf(a));}
vec2 uv_at(Query v,int k){
  vec2 s=samples8[k]*(1.0/16.0);
  precise float d=1.0+v.J1g.z*s.x+v.J1g.w*s.y;
  precise vec2 n=vec2(v.uvJ0.z*s.x+v.uvJ0.w*s.y,v.J1g.x*s.x+v.J1g.y*s.y);
  return v.uvJ0.xy+n/d;
}
float alpha_at(Query v,vec2 x){
  vec4 a=textureLod(alpha_tex,x/vec2(textureSize(alpha_tex,0)),v.lod.x);
  return v.ctrl.y==1u?a.r:a.a;
}
bool get_box(Query v,uint cov,out vec2 lo,out vec2 hi){
  if(P.powerOfTwoValid==0u||v.ctrl.z==0u||bitCount(cov)<=4||!finite2(v.uvJ0.xy)||!finite2(v.uvJ0.zw)||!finite2(v.J1g.xy)||!finite2(v.J1g.zw)
     ||!finite2(v.lod.xy)||!finite2(v.lod.zw)||v.lod.x<0.0||v.lod.x>float(P.maxMip)||v.lod.z<0.0||v.lod.w<0.0
     ||any(greaterThanEqual(abs(v.uvJ0.xy),vec2(4096.0))))return false;
  float d=1.0-(7.0/16.0)*(abs(v.J1g.z)+abs(v.J1g.w));
  if(d<0.15)return false;
  vec2 rad=(7.0/16.0)*vec2(abs(v.uvJ0.z)+abs(v.uvJ0.w),abs(v.J1g.x)+abs(v.J1g.y))/d+vec2(v.lod.z);
  int l0=int(floor(v.lod.x)),l1=min(int(P.maxMip),l0+1);
  float scale0=exp2(float(l0));
  lo=(floor(v.uvJ0.xy/scale0-vec2(.5))+vec2(.5))*scale0;
  hi=lo+vec2(scale0);
  if(l1!=l0&&v.lod.x>float(l0)){
    float scale1=scale0*2.0;
    vec2 a=(floor(v.uvJ0.xy/scale1-vec2(.5))+vec2(.5))*scale1;
    lo=max(lo,a);hi=min(hi,a+vec2(scale1));
  }
  return all(greaterThanEqual(v.uvJ0.xy-rad,lo))&&all(lessThan(v.uvJ0.xy+rad,hi))&&all(greaterThan(hi,lo));
}

// Integer weights for exact bivariate degree<=2 on standard MSAA8.
// Source IDs 2..7, missing target IDs 0,1. Denominators 96,864 respectively.
const int W0[6]=int[6](72,85,45,-57,-40,-9);
const int W1[6]=int[6](600,451,683,-447,-184,-239);
float d2(Query v,int i){vec2 s=samples8[i]*(1.0/16.0);precise float d=1.0+v.J1g.z*s.x+v.J1g.w*s.y;return d*d;}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=P.count)return;Query v=I.q[i];
 uint cov=v.ctrl.x&255u,answer=0u,fetches=0u,tail=0u,pred=0u;
 vec2 lo=vec2(0),hi=vec2(0);
 // Full actual geometrical coverage only: do not sample invisible source positions.
 bool selected=MODE==1u&&cov==255u&&get_box(v,cov,lo,hi);
 if(MODE==0u){
  uint todo=cov;while(todo!=0u){int s=findLSB(todo);uint bit=1u<<uint(s);float a=alpha_at(v,uv_at(v,s));fetches++;todo&=~bit;if(a>=v.lod.y)answer|=bit;}
 }else{
  float a6[6];
  for(int j=0;j<6;j++){int s=j+2;uint bit=1u<<uint(s);a6[j]=0.0;if((cov&bit)!=0u){float a=alpha_at(v,uv_at(v,s));fetches++;a6[j]=a-v.lod.y;if(a>=v.lod.y)answer|=bit;}}
  float rr0=0.0,rr1=0.0,amp0=0.0,amp1=0.0;
  if(selected){
   // No division. Sum centered samples times represented projective denominator squared.
   // v.lod.w is device-qualified per-actual-sample absolute alpha error bound, not pair difference.
   for(int j=0;j<6;j++){float d=d2(v,j+2),w0=float(W0[j]),w1=float(W1[j]);rr0+=w0*a6[j]*d;rr1+=w1*a6[j]*d;amp0+=abs(w0)*d;amp1+=abs(w1)*d;}
   amp0+=96.0*d2(v,0);amp1+=864.0*d2(v,1);
   amp0=v.lod.w*amp0+0.002; // additional test arithmetic reserve: calibrate/refuse actual device
   amp1=v.lod.w*amp1+0.018;
  }
  for(int s=0;s<2;s++)if((cov&(1u<<uint(s)))!=0u){float rr=s==0?rr0:rr1,amp=s==0?amp0:amp1;uint bit=1u<<uint(s);if(selected&&abs(rr)>amp){pred++;if(rr>0.0)answer|=bit;}else{float a=alpha_at(v,uv_at(v,s));fetches++;tail++;if(a>=v.lod.y)answer|=bit;}}
 }
 O.r[i]=uvec4(answer,fetches,selected?1u:0u,tail|(pred<<8u));
}
