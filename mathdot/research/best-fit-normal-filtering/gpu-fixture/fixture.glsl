#version 450
layout(local_size_x=64) in;
struct Row { vec4 a,b,c; };
layout(set=0,binding=0,std430) readonly buffer Inputs { Row q[]; };
struct Output { vec4 a,b,c,d; };
layout(set=0,binding=1,std430) writeonly buffer Results { Output o[]; };
layout(set=0,binding=2) uniform sampler2D lut_tex;
layout(set=0,binding=3) uniform sampler2DArray normal_tex;
layout(set=0,binding=4,std430) readonly buffer Labels { int labels[]; };
layout(rgba8,set=0,binding=5) writeonly uniform image2D quantized;
layout(push_constant,std430) uniform Params { uint count; uint size_x; uint size_y; uint cardinal_count; } pc;
const ivec2 offsets[5]=ivec2[5](ivec2(0,0),ivec2(-1,0),ivec2(1,0),ivec2(0,-1),ivec2(0,1));
vec2 chart(vec3 v,out float m){
 vec3 n=abs(v);m=max(n.z,max(n.x,n.y));
 vec2 a=n.z<m?(n.y<m?n.yz:n.xz):n.xy;
 a/=m;return a.x<a.y?a.yx:a.xy;
}
vec3 source_encode(vec3 v,vec2 uv,float m){uv.y/=uv.x;return v/m*textureLod(lut_tex,uv,0.0).r;}
vec3 guarded_encode(vec3 v,vec2 uv,float m){if(m>0.0&&uv.x==0.0)return v/m;return source_encode(v,uv,m);}
ivec2 clampi(ivec2 p){return clamp(p,ivec2(0),ivec2(pc.size_x,pc.size_y)-1);}
vec3 safe_unit(vec3 n){float l=length(n);return l>1e-8?n/l:vec3(0);}
vec3 fetch_normal(ivec2 p,int layer){return safe_unit(texelFetch(normal_tex,ivec3(clampi(p),layer),0).xyz*2.0-1.0);}
int get_label(ivec2 p,int layer){
 ivec2 i=clampi(p);return labels[(layer*int(pc.size_y)+i.y)*int(pc.size_x)+i.x];
}
float score(vec3 query,vec3 n){float l=length(n);return l>=.05?dot(query,n)/l:-2.0;}
vec3 blend4(vec3 a,vec3 b,vec3 c,vec3 d,vec2 w){return mix(mix(a,b,w.x),mix(c,d,w.x),w.y);}
bool is_coherent(vec3 p[4],int ids[4]){
 for(int a=0;a<4;a++)for(int b=a+1;b<4;b++)if(ids[a]!=ids[b]||dot(p[a],p[b])<.5)return false;
 return true;
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Row r=q[i];Output outv;
 if(i<pc.cardinal_count){
  vec3 v=r.a.xyz;float m;vec2 uv=chart(v,m);bool axis=m>0.0&&uv.x==0.0;
  vec2 unguarded_uv=vec2(uv.x,uv.y/uv.x);
  bool old_uv_finite=!any(isnan(unguarded_uv))&&!any(isinf(unguarded_uv));
  vec3 old=axis?vec3(-1):source_encode(v,uv,m),cand=guarded_encode(v,uv,m);
  imageStore(quantized,ivec2(0,int(i)),vec4(old*.5+.5,1));
  imageStore(quantized,ivec2(1,int(i)),vec4(cand*.5+.5,1));
  outv.a=vec4(cand,axis?1:0);outv.b=vec4(old,old_uv_finite?1:0);outv.c=vec4(0);outv.d=vec4(0);
 }else{
  vec2 uv=r.a.xy,step=r.a.zw;vec3 query=r.b.xyz;int l=int(r.b.w);
  vec2 size=vec2(pc.size_x,pc.size_y);precise vec2 basepix=uv*size-.5;
  ivec2 base=ivec2(floor(basepix));vec2 frac=fract(basepix);
  float tol=4.0*1.1920929e-7*max(size.x,size.y);
  bool guard=all(lessThanEqual(abs(step*size-1.0),vec2(2.0*1.1920929e-7)))&&all(greaterThan(frac,vec2(tol)))&&all(lessThan(frac,vec2(1.0-tol)));
  vec2 w[5];ivec2 cell[5];float raw[5];vec3 independent[5];bool independent_ok[5];
  for(int k=0;k<5;k++){
   precise vec2 u=uv+vec2(offsets[k])*step;precise vec2 pixel=u*size-.5;
   cell[k]=ivec2(floor(pixel));w[k]=fract(pixel);guard=guard&&all(equal(cell[k],base+offsets[k]));
   raw[k]=score(query,textureLod(normal_tex,vec3(u,float(l)),0.0).xyz*2.0-1.0);
   vec3 p[4];int ids[4];for(int d=0;d<4;d++){ivec2 o=ivec2(d&1,d>>1);p[d]=fetch_normal(cell[k]+o,l);ids[d]=get_label(cell[k]+o,l);}
   independent[k]=blend4(p[0],p[1],p[2],p[3],w[k]);independent_ok[k]=is_coherent(p,ids)&&length(independent[k])>=.05;
  }
  vec3 decoded[16];int ids[16];bool done[16];for(int a=0;a<16;a++)done[a]=false;
  if(guard){
   for(int k=0;k<5;k++)for(int d=0;d<4;d++){
    ivec2 p=ivec2(1)+offsets[k]+ivec2(d&1,d>>1);int h=p.y*4+p.x;
    if(!done[h]){done[h]=true;decoded[h]=fetch_normal(base+p-1,l);ids[h]=get_label(base+p-1,l);}
   }
  }
  float chosen[5],ind[5];int bestRaw=0,bestChosen=0,bestInd=0,accepted=0,expectedAccepted=0,rawInvalid=0;float maxdiff=0;bool fallbackParity=true;
  for(int k=0;k<5;k++){
   chosen[k]=raw[k];ind[k]=guard&&independent_ok[k]?score(query,independent[k]):raw[k];
   expectedAccepted+=guard&&independent_ok[k]?1:0;rawInvalid+=raw[k]<-1.5?1:0;
   if(guard){
    vec3 p[4];int lab[4];for(int d=0;d<4;d++){ivec2 j=ivec2(1)+offsets[k]+ivec2(d&1,d>>1);int h=j.y*4+j.x;p[d]=decoded[h];lab[d]=ids[h];}
    vec3 a=blend4(p[0],p[1],p[2],p[3],w[k]);
    if(is_coherent(p,lab)&&length(a)>=.05){chosen[k]=score(query,a);accepted++;maxdiff=max(maxdiff,length(a-independent[k]));}
    else fallbackParity=fallbackParity&&floatBitsToUint(chosen[k])==floatBitsToUint(raw[k]);
   }else fallbackParity=fallbackParity&&floatBitsToUint(chosen[k])==floatBitsToUint(raw[k]);
   if(raw[k]>raw[bestRaw])bestRaw=k;if(chosen[k]>chosen[bestChosen])bestChosen=k;if(ind[k]>ind[bestInd])bestInd=k;
  }
  int unique=0;for(int a=0;a<16;a++)unique+=done[a]?1:0;
  outv.a=vec4(raw[0],raw[1],raw[2],raw[3]);
  outv.b=vec4(raw[4],float(bestRaw),float(bestChosen),float(bestInd));
  outv.c=vec4(maxdiff,guard?1:0,float(accepted),float(expectedAccepted));
  outv.d=vec4(float(unique),fallbackParity?1:0,float(rawInvalid),0);
 }
 o[i]=outv;
}
