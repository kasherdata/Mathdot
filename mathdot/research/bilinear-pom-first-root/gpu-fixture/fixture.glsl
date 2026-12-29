#version 450
layout(local_size_x=64) in;
struct Input { vec4 ray; vec4 params; };
layout(set=0,binding=0,std430) readonly buffer Inputs { Input rows[]; };
struct Output { vec4 hit; vec4 diagnostics; vec4 selected; };
layout(set=0,binding=1,std430) writeonly buffer Outputs { Output results[]; };
layout(set=0,binding=2) uniform sampler2DArray height_tex;
layout(set=0,binding=3) uniform sampler2DArray min_tex;
layout(push_constant,std430) uniform Params { uint count; uint size; uint z0; uint z1; } pc;
const float INF=3.402823466e38;
ivec2 wrap(ivec2 p,int n){return ((p%n)+n)%n;}
float get_h(ivec2 p,int l){return texelFetch(height_tex,ivec3(wrap(p,int(pc.size)),l),0).r;}
float meta_h(ivec2 p,int l){return texelFetch(min_tex,ivec3(wrap(p,int(pc.size)/4),l),0).r;}
float hardware(vec2 p,int l){return textureLod(height_tex,vec3((p+0.5)/float(pc.size),float(l)),0.0).r;}
float manual_h(vec2 p,int l){
 ivec2 i=ivec2(floor(p));vec2 w=fract(p);
 return mix(mix(get_h(i,l),get_h(i+ivec2(1,0),l),w.x),mix(get_h(i+ivec2(0,1),l),get_h(i+ivec2(1,1),l),w.x),w.y);
}
float march(vec4 r,int l,float layers,out int reads){
 float step=1.0/layers,t=0.0;vec2 p=r.xy,dp=r.zw*step;
 float a=hardware(p,l);reads=1;
 for(int i=0;i<66;i++){
  if(t>=a){float prev=hardware(p-dp,l)-t+step,after=a-t;reads++;return after==prev?t:t-step*after/(after-prev);}
  p+=dp;t+=step;a=hardware(p,l);reads++;
 }
 return -1.0;
}
int outgoing(float x,float d){int i=int(floor(x));return d<0.0&&x==float(i)?i-1:i;}
float boundary(int i,float x,float d,int stride){if(d==0.0)return INF;return (float((d>0.0?i+1:i)*stride)-x)/d;}
vec3 coeff(vec4 r,ivec2 i,int layer,float t,float te,out bool gather_ok){
 float dt=te-t;precise vec2 p=fma(r.zw,vec2(t),r.xy-vec2(i)),d=r.zw*dt;
 // Actual fixed single-level gather from between four texel centers.
 vec4 g=textureGather(height_tex,vec3((vec2(i)+1.0)/float(pc.size),float(layer)),0);
 vec4 vals=g.wzxy; // Khronos order i0j1,i1j1,i1j0,i0j0
 vec4 direct=vec4(get_h(i,layer),get_h(i+ivec2(1,0),layer),get_h(i+ivec2(0,1),layer),get_h(i+ivec2(1,1),layer));
 gather_ok=all(equal(vals,direct));
 float a=vals.x,b=vals.y-a,c=vals.z-a,e=vals.w-a-b-c;
 return vec3(a+b*p.x+c*p.y+e*p.x*p.y-t,b*d.x+c*d.y+e*(p.x*d.y+p.y*d.x)-dt,e*d.x*d.y);
}
float eval(vec3 c,float s){return fma(fma(c.z,s,c.y),s,c.x);}
int root_interval(vec3 c,float tol,bool initial,out float root){
 float C=c.x,B=c.y,A=c.z,end=C+B+A;root=0;
 if(C<=tol){if(initial&&C==0.0)return 1;return -1;}
 if(min(min(C,C+B*.5),end)>tol)return 0;
 float hi=1.0;
 if(A>0.0){float s=-B/(2.0*A);if(s>0.0&&s<1.0)hi=s;}
 float v=eval(c,hi);
 if(v>tol)return 0;
 if(v>=-tol)return -1;
 float candidate=-1.0;
 if(A==0.0){if(B!=0.0)candidate=-C/B;}
 else{
  float disc=fma(B,B,-4.0*A*C);
  if(disc>=0.0){float q=-.5*(B+(B>=0.0?1.0:-1.0)*sqrt(disc));float s0=q/A,s1=q!=0.0?C/q:-1.0;
   if(s0>=0.0&&s0<=hi)candidate=s0;if(s1>=0.0&&s1<=hi&&(candidate<0.0||s1<candidate))candidate=s1;}
 }
 if(candidate<0.0||candidate>hi||abs(eval(c,candidate))>8.0*1.1920929e-7*(1.0+abs(C)+abs(B)+abs(A))){
  float lo=0.0;for(int k=0;k<32;k++){float s=(lo+hi)*.5;if(eval(c,s)>0.0)lo=s;else hi=s;}candidate=(lo+hi)*.5;
 }
 if(abs(eval(c,candidate))>tol)return -1;
 root=candidate;return 1;
}
vec4 solve(vec4 r,int l,bool use_h,bool legal){
 if(!legal)return vec4(-1,2,0,0);
 float t=0.0,tol=32.0*1.1920929e-7*(2.0+abs(r.z)+abs(r.w));
 ivec2 i=ivec2(outgoing(r.x,r.z),outgoing(r.y,r.w)),lastblock=ivec2(999999);
 int cells=0,meta=0;
 for(int iter=0;iter<256;iter++){
  if(use_h){
   ivec2 b=ivec2(floor(vec2(i)/4.0));bool fresh=any(notEqual(b,lastblock));
   if(fresh){
    lastblock=b;meta++;
    float tx=boundary(b.x,r.x,r.z,4),ty=boundary(b.y,r.y,r.w,4),te=min(min(tx,ty),1.0);
    if(te>t&&meta_h(b,l)>te+tol){
     if(te>=1.0)return vec4(1,1,float(cells),float(meta));
     if(tx<INF&&ty<INF&&abs(tx-ty)<16.0*1.1920929e-7)return vec4(-1,0,float(cells),float(meta));
     if(tx==te)i.x=r.z>0.0?(b.x+1)*4:b.x*4-1;
     else i.x=outgoing(fma(r.z,te,r.x),r.z);
     if(ty==te)i.y=r.w>0.0?(b.y+1)*4:b.y*4-1;
     else i.y=outgoing(fma(r.w,te,r.y),r.w);
     t=te;continue;
    }
   }
  }
  float tx=boundary(i.x,r.x,r.z,1),ty=boundary(i.y,r.y,r.w,1),te=min(min(tx,ty),1.0);
  if(tx<INF&&ty<INF&&abs(tx-ty)<16.0*1.1920929e-7&&te<1.0)return vec4(-1,0,float(cells),float(meta));
  if(!(te>t))return vec4(-1,0,float(cells),float(meta));
  bool gather_ok;vec3 c=coeff(r,i,l,t,te,gather_ok);cells++;if(!gather_ok)return vec4(-1,4,float(cells),float(meta));float s;int code=root_interval(c,tol,t==0.0,s);
  if(code==1)return vec4(t+(te-t)*s,1,float(cells),float(meta));
  if(code<0)return vec4(-1,0,float(cells),float(meta));
  if(te>=1.0)return vec4(1,1,float(cells),float(meta));
  if(tx==te)i.x+=r.z>0.0?1:-1;if(ty==te)i.y+=r.w>0.0?1:-1;t=te;
 }
 return vec4(-1,3,float(cells),float(meta));
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input q=rows[i];int l=int(q.params.x);bool legal=q.params.w==1.0;
 vec4 h=solve(q.ray,l,q.params.z==1.0,legal);
 int reads;float t0=legal?march(q.ray,l,q.params.y,reads):-1.0;
 if(!legal)reads=0;
 float res=-1.0,hw=-1.0;if(h.y==1.0){vec2 p=fma(q.ray.zw,vec2(h.x),q.ray.xy);res=manual_h(p,l)-h.x;hw=hardware(p,l)-h.x;}
 results[i].hit=h;results[i].diagnostics=vec4(t0,float(reads),res,hw);results[i].selected=vec4(h.y==1.0?h.x:legal?t0:-1.0,h.y==1.0?1.0:legal?2.0:0.0,0,0);
}
