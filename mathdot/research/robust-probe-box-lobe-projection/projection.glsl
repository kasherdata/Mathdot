#version 450
layout(local_size_x=64) in;
struct Case{vec4 p;vec4 e;vec4 d;vec4 o;};
layout(std430,set=0,binding=0) readonly buffer Input{Case cases[];};
layout(std430,set=0,binding=1) writeonly buffer Output{vec4 result[];};
const float U=5.9604644775390625e-8;
const float tiny=1.1754943508222875e-38;
bool finite3(vec3 v){return !any(isnan(v))&&!any(isinf(v));}
float maxabs(vec3 v){v=abs(v);return max(v.x,max(v.y,v.z));}
bool normal_or_zero(vec3 v){return !any(bvec3(v.x!=0.0&&abs(v.x)<tiny,v.y!=0.0&&abs(v.y)<tiny,v.z!=0.0&&abs(v.z)<tiny));}
vec3 base(vec3 p,vec3 e,vec3 d,vec3 o){vec3 w=normalize(d);vec3 hi=(e-p)/w;vec3 lo=(-e-p)/w;vec3 t=mix(lo,hi,greaterThan(w,vec3(0)));return p+w*min(t.x,min(t.y,t.z))-o;}
bool safe_ratio(vec3 p,vec3 e,vec3 d,vec3 o,out vec3 q){
 q=d;
 if(!finite3(p)||!finite3(e)||!finite3(d)||!finite3(o)||any(lessThanEqual(e,vec3(0)))||any(greaterThan(abs(p),e))||maxabs(d)==0.0||!normal_or_zero(p)||!normal_or_zero(e)||!normal_or_zero(d)||!normal_or_zero(o))return false;
 vec3 w=d/maxabs(d);if(!normal_or_zero(w)||any(bvec3(d.x!=0.0&&w.x==0.0,d.y!=0.0&&w.y==0.0,d.z!=0.0&&w.z==0.0)))return false;
 vec3 s=mix(vec3(-1),vec3(1),greaterThan(w,vec3(0))),qv=e-s*p;
 float t=3.402823466e38;int k=-1;
 for(int i=0;i<3;i++){if(w[i]==0.0)continue;if(isnan(qv[i])||isinf(qv[i])||qv[i]<0.0||(qv[i]==0.0&&e[i]!=s[i]*p[i])||(qv[i]!=0.0&&qv[i]<tiny))return false;float a=qv[i]/abs(w[i]);if(a<t){k=i;t=a;}}
 if(k<0||isnan(t)||isinf(t)||t<0.0||(t!=0.0&&t<tiny))return false;
 vec3 delta=w*t;if(!finite3(delta)||!normal_or_zero(delta)||any(bvec3(w.x!=0.0&&t!=0.0&&delta.x==0.0,w.y!=0.0&&t!=0.0&&delta.y==0.0,w.z!=0.0&&t!=0.0&&delta.z==0.0)))return false;
 vec3 h=p+delta;h[k]=s[k]*e[k];vec3 Q=h-o;
 if(!finite3(Q)||!normal_or_zero(Q)||maxabs(Q)==0.0)return false;
 vec3 error=32.0*U*max(e,max(abs(p),abs(o)))+16.0*tiny;float M=maxabs(Q);
 if(length(error/M)*2.0>1e-4*length(Q/M))return false;
 q=Q/M;return true;
}
bool homogeneous(vec3 p,vec3 e,vec3 d,vec3 o,out vec3 q){
 q=d;
 if(!finite3(p)||!finite3(e)||!finite3(d)||!finite3(o)||any(lessThanEqual(e,vec3(0)))||any(greaterThan(abs(p),e))||maxabs(d)==0.0||!normal_or_zero(p)||!normal_or_zero(e)||!normal_or_zero(d)||!normal_or_zero(o))return false;
 float m=maxabs(d),scale=max(maxabs(e),max(maxabs(p),maxabs(o)));
 vec3 w=d/m,s=mix(vec3(-1),vec3(1),greaterThan(w,vec3(0))),rawq=e-s*p,rawb=p-o,dist=rawq/scale,b=rawb/scale;
 if(!finite3(rawb)||!normal_or_zero(rawb)||any(bvec3(rawb.x!=0.0&&b.x==0.0,rawb.y!=0.0&&b.y==0.0,rawb.z!=0.0&&b.z==0.0)))return false;
 if(!finite3(w)||!finite3(dist)||!finite3(b)||!normal_or_zero(w)||!normal_or_zero(dist)||!normal_or_zero(b))return false;
 if(any(bvec3(d.x!=0.0&&w.x==0.0,d.y!=0.0&&w.y==0.0,d.z!=0.0&&w.z==0.0)))return false;
 for(int i=0;i<3;i++)if(w[i]!=0.0&&(dist[i]<0.0||(dist[i]==0.0&&e[i]!=s[i]*p[i])))return false;
 int k=-1;
 for(int i=0;i<3;i++){if(w[i]==0.0)continue;if(k<0){k=i;continue;}float L=dist[i]*abs(w[k]),R=dist[k]*abs(w[i]);if((L==0.0&&dist[i]!=0.0)||(R==0.0&&dist[k]!=0.0)||(L!=0.0&&L<tiny)||(R!=0.0&&R<tiny)||abs(L-R)<=16.0*U*(abs(L)+abs(R)))return false;if(L<R)k=i;}
 if(k<0)return false;
 vec3 z=dist[k]*w+b*abs(w[k]),error=32.0*U*(abs(dist[k]*w)+abs(b*abs(w[k])))+32.0*tiny;
 float M=maxabs(z);if(M==0.0||!finite3(z)||length(error/M)*2.0>1e-4*length(z/M))return false;
 q=z/M;return true;
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=cases.length())return;Case c=cases[i];vec3 q;bool ok=true;
#ifdef BASELINE
 q=base(c.p.xyz,c.e.xyz,c.d.xyz,c.o.xyz);
#elif defined(HOMOGENEOUS)
 ok=homogeneous(c.p.xyz,c.e.xyz,c.d.xyz,c.o.xyz,q);
 if(!ok)ok=safe_ratio(c.p.xyz,c.e.xyz,c.d.xyz,c.o.xyz,q);
#else
 ok=safe_ratio(c.p.xyz,c.e.xyz,c.d.xyz,c.o.xyz,q);
#endif
 result[i]=vec4(q,ok?1.0:0.0);
}
