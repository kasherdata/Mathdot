#version 450
layout(local_size_x=64) in;
struct Input { vec4 p[4]; };
layout(set=0,binding=0,std430) readonly buffer In { Input rows[]; };
struct Output { vec4 oldv; vec4 candidate; vec4 exactv; vec4 uv; vec4 clip; };
layout(set=0,binding=1,std430) writeonly buffer Out { Output result[]; };
layout(push_constant,std430) uniform Params { uint count; uint pad0; uint pad1; uint pad2; } pc;
const float M_PI=3.14159265359;
bool finite3(vec3 x){return !any(isnan(x))&&!any(isinf(x));}
float approx(float x){float y=abs(x);return (5.42031+(3.12829+.0902326*y)*y)/(3.45068+(4.18814+y)*y);}
vec3 hill(vec3 a,vec3 b){float x=dot(a,b),t=approx(x);if(x<0.0)t=M_PI*inversesqrt(1.0-x*x)-t;return t*cross(a,b);}
float dop(float a,float b,float c,float d){
 precise float cd=c*d;
 precise float error=fma(-c,d,cd);
 precise float p=fma(a,b,-cd);
 precise float s=p+error;
 return s;
}
vec3 ccross(vec3 a,vec3 b){return vec3(dop(a.y,b.z,a.z,b.y),dop(a.z,b.x,a.x,b.z),dop(a.x,b.y,a.y,b.x));}
float maxabs(vec3 a){return max(max(abs(a.x),abs(a.y)),abs(a.z));}
float safe_len(vec3 a){float m=maxabs(a);return m==0.0?0.0:m*length(a/m);}
bool eligible(vec3 a,vec3 b){return finite3(a)&&finite3(b)&&maxabs(a)>=1e-8&&maxabs(b)>=1e-8&&max(maxabs(a),maxabs(b))<=1048576.0;}
vec4 exact_raw(vec3 a,vec3 b){
 if(!eligible(a,b))return vec4(0);
 vec3 c=ccross(a,b);float s=safe_len(c),x=dot(a,b);
 if(s==0.0&&x>0.0)return vec4(vec3(0),1);
 if(s<1e-30||isnan(s)||isinf(s))return vec4(0);
 return vec4((c/s)*atan(s,x),1);
}
vec4 hybrid(vec3 a,vec3 b){
 if(!eligible(a,b))return vec4(0);
 vec3 u=normalize(a),v=normalize(b);float p=dot(u,v);
 if(p>=-.99)return vec4(hill(u,v),2);
 vec3 c=ccross(a,b);float s=safe_len(c),x=dot(a,b);
 if(s==0.0&&x>0.0)return vec4(vec3(0),1);
 if(s<1e-30||isnan(s)||isinf(s))return vec4(0);
 float z=s/(length(a)*length(b));
 return vec4((c/s)*(M_PI-z*approx(clamp(p,-1.0,1.0))),1);
}
vec4 report(vec3 x){return finite3(x)?vec4(x,1):vec4(0);}
vec2 tex_uv(vec3 F,vec3 p[4],out bool ok){
 if(!finite3(F)){ok=false;return vec2(0);}
 if(dot(F,F)<1e-16){ok=true;return vec2(.5);}
 vec3 lx=p[1]-p[0],ly=p[3]-p[0],ln=cross(lx,ly);
 float d=dot(p[0],ln)/dot(F,ln);vec3 li=d*F-p[0];
 float xy=dot(lx,ly),inv=1.0/dot(lx,lx);
 vec3 ly_=ly-lx*xy*inv;
 float y=dot(li,ly_)/dot(ly_,ly_),x=dot(li,lx)*inv-xy*inv*y;
 vec2 uv=vec2(1)-vec2(x,y);ok=!any(isnan(uv))&&!any(isinf(uv));
 return ok?uv:vec2(0);
}
vec3 cut(vec3 a,vec3 b){return -b.y*a+a.y*b;}
// Exact topology of source table, not a new clipping algorithm.
int clip_quad(inout vec3 L[5]){
 int c=0;for(int i=0;i<4;i++)if(L[i].y>0.0)c|=1<<i;int n=0;
 switch(c){
 case 1:n=3;L[1]=cut(L[0],L[1]);L[2]=cut(L[0],L[3]);break;
 case 2:n=3;L[0]=cut(L[1],L[0]);L[2]=cut(L[1],L[2]);break;
 case 3:n=4;L[2]=cut(L[1],L[2]);L[3]=cut(L[0],L[3]);break;
 case 4:n=3;L[0]=cut(L[2],L[3]);L[1]=cut(L[2],L[1]);break;
 case 6:n=4;L[0]=cut(L[1],L[0]);L[3]=cut(L[2],L[3]);break;
 case 7:n=5;L[4]=cut(L[0],L[3]);L[3]=cut(L[2],L[3]);break;
 case 8:n=3;L[0]=cut(L[3],L[0]);L[1]=cut(L[3],L[2]);L[2]=L[3];break;
 case 9:n=4;L[1]=cut(L[0],L[1]);L[2]=cut(L[3],L[2]);break;
 case 11:n=5;L[4]=L[3];L[3]=cut(L[3],L[2]);L[2]=cut(L[1],L[2]);break;
 case 12:n=4;L[1]=cut(L[2],L[1]);L[0]=cut(L[3],L[0]);break;
 case 13:n=5;L[4]=L[3];L[3]=L[2];L[2]=cut(L[2],L[1]);L[1]=cut(L[0],L[1]);break;
 case 14:n=5;L[4]=cut(L[3],L[0]);L[0]=cut(L[1],L[0]);break;
 case 15:n=4;break;
 }
 return n;
}
float split_old(vec3 a,vec3 b){vec3 u=normalize(a),v=normalize(b);if(dot(u,v)<-1.0+1e-5){vec3 h=normalize(a+normalize(b-a)*dot(a,normalize(a-b)));return hill(u,h).y+hill(h,v).y;}return hill(u,v).y;}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input q=rows[i];vec4 o,c,e,uv,cl;
 if(q.p[0].w==0.0){
  vec3 a=q.p[0].xyz,b=q.p[1].xyz;
  o=report(hill(normalize(a),normalize(b)));c=hybrid(a,b);e=exact_raw(a,b);uv=vec4(0);cl=vec4(0);
 }else{
  vec3 p[4];for(int k=0;k<4;k++)p[k]=q.p[k].xyz;
  vec3 a=vec3(0),b=vec3(0),d=vec3(0);bool bok=true,dok=true;int special=0;
  for(int k=0;k<4;k++){
   int j=(k+1)%4;a+=hill(normalize(p[k]),normalize(p[j]));
   vec4 h=hybrid(p[k],p[j]),x=exact_raw(p[k],p[j]);b+=h.xyz;d+=x.xyz;bok=bok&&(h.w>0.0);dok=dok&&(x.w>0.0);special+=h.w==1.0?1:0;
  }
  o=report(a);c=bok?vec4(b,float(special+1)):vec4(0);e=dok?vec4(d,1):vec4(0);
  bool ao,bo;vec2 u0=tex_uv(a,p,ao),u1=tex_uv(b,p,bo);
  uv=vec4(ao?u0:vec2(-999),bok&&bo?u1:vec2(-999));
  vec3 L[5];for(int k=0;k<4;k++)L[k]=p[k];int n=clip_quad(L);
  // Diagnostic geometric integral only: actual caller pnorm guard remains separate.
  float so=0.0,se=0.0;bool allok=true;
  for(int k=0;k<n;k++){int j=(k+1)%n;so+=split_old(L[k],L[j]);vec4 x=exact_raw(L[k],L[j]);allok=allok&&(x.w>0.0);se+=x.y;}
  cl=vec4(isnan(so)||isinf(so)?-1.0:abs(so)/(2.0*M_PI),allok?abs(se)/(2.0*M_PI):-1.0,float(n),0);
 }
 result[i].oldv=o;result[i].candidate=c;result[i].exactv=e;result[i].uv=uv;result[i].clip=cl;
}
