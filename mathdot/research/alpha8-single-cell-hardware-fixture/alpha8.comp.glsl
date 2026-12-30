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
layout(constant_id=0) const uint MODE=0u; // 0=compact direct8, 1=shared first four + compact tail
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
void main(){
  uint i=gl_GlobalInvocationID.x;if(i>=P.count)return;Query v=I.q[i];
  uint cov=v.ctrl.x&255u,todo=cov,answer=0u,fetches=0u,interp=0u;
  vec2 lo=vec2(0),hi=vec2(0);bool selected=MODE==1u&&get_box(v,cov,lo,hi);
  bool uniformCell=false;
  vec4 corners=vec4(0);
  if(MODE==1u){
    // One shared static texture-call site per iteration. Both populations schedule four possible requests.
    for(int k=0;k<4;k++){
      bool doFetch=selected||todo!=0u;
      if(doFetch){
        int s=-1;
        vec2 q;
        if(selected){q=vec2((k&1)!=0?hi.x:lo.x,(k&2)!=0?hi.y:lo.y);}
        else{s=findLSB(todo);q=uv_at(v,s);}
        float a=alpha_at(v,q);fetches++;
        if(selected)corners[k]=a;
        else{uint bit=1u<<uint(s);todo&=~bit;if(a>=v.lod.y)answer|=bit;}
      }
    }
    if(selected){
      float amin=min(min(corners.x,corners.y),min(corners.z,corners.w));
      float amax=max(max(corners.x,corners.y),max(corners.z,corners.w));
      if(amin>v.lod.y+v.lod.w||amax<v.lod.y-v.lod.w){
        answer=amin>v.lod.y+v.lod.w?cov:0u;todo=0u;uniformCell=true;
      }else{
        vec2 inv=1.0/(hi-lo); // dyadic width, exact ideal
        for(int s=0;s<8;s++)if((cov&(1u<<uint(s)))!=0u){
          vec2 t=(uv_at(v,s)-lo)*inv;interp++;
          if(any(lessThan(t,vec2(0)))||any(greaterThan(t,vec2(1))))continue; // direct tail
          float a=mix(mix(corners.x,corners.y,t.x),mix(corners.z,corners.w,t.x),t.y);
          if(abs(a-v.lod.y)>v.lod.w){uint bit=1u<<uint(s);todo&=~bit;if(a>=v.lod.y)answer|=bit;}
        }
      }
    }
  }
  uint tailCount=uint(bitCount(todo));
  // Same compact unresolved-tail texture site for both candidate and noncandidate lanes.
  // MODE=0 does only this direct loop.
  while(todo!=0u){int s=findLSB(todo);uint bit=1u<<uint(s);float a=alpha_at(v,uv_at(v,s));fetches++;todo&=~bit;if(a>=v.lod.y)answer|=bit;}
  O.r[i]=uvec4(answer,fetches,(selected?1u:0u)|(uniformCell?2u:0u),tailCount|(interp<<8u));
}
