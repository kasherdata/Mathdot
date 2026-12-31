#[compute]
#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0,std430) readonly buffer In { vec4 q[]; };
layout(set=0,binding=1,std430) writeonly buffer Out { vec4 outv[]; };
const int STRIDE=11;
float sq(float x){return x*x;}
float h(float t,float l,float r){
 t=fract(t);float d=r-l;
 return .5*(sq(max(t-l,0.))-sq(max(t-r,0.))-d*t*t-t*(sq(1.-l)-sq(1.-r)-d));
}
float f(float t,float l,float r){
 t=fract(t);return max(t-l,0.)-max(t-r,0.)-(r-l)*t;
}
float cdf(float x,float a,float b){
 // a >= b, centered sum of two independent uniforms
 if(b<1e-8) return clamp(x/a+.5,0.,1.);
 float t=x+.5*(a+b);
 if(t<=0.)return 0.;
 if(t>=a+b)return 1.;
 if(t<b)return t*t/(2.*a*b);
 if(t<a)return (t-.5*b)/a;
 return 1.-sq(a+b-t)/(2.*a*b);
}
float weight(float l,float r,float c,float a,float b,int kind){
 if(kind==0) return float(c>=l && c<r);
 if(kind==1){
  float v=0.;for(int k=-2;k<=2;k++)
   v+=cdf(r+float(k)-c,a,b)-cdf(l+float(k)-c,a,b);
  return clamp(v,0.,1.);
 }
 if(kind==2){
  return clamp((r-l)+(f(c+.5*a,l,r)-f(c-.5*a,l,r))/a,0.,1.);
 }
 float x=.5*a,y=.5*b;
 return clamp((r-l)+(h(c+x+y,l,r)-h(c+x-y,l,r)-h(c-x+y,l,r)+h(c-x-y,l,r))/(a*b),0.,1.);
}
void main(){
 uint id=gl_GlobalInvocationID.x;
 if(id>=uint(q.length()/STRIDE))return;
 int ix=int(id)*STRIDE, ox=int(id)*3;
 vec4 geom=q[ix],base=q[ix+1],avg=q[ix+2];
 float c=fract(geom.x),a=max(abs(geom.y),abs(geom.z)),b=min(abs(geom.y),abs(geom.z)),w=geom.w;
 float gate=min(w/(2.*max(a,1e-20)),w*w/(2.*max(a*b,1e-20)));
 int kind=a<1e-8?0:(a*b>=.02?3:(a+b<=3.?1:2));
 bool valid=avg.w>.5 && base.w>=2. && base.w<=8. && w>0. && w<1.;
 if(!valid){outv[ox]=vec4(base.rgb,-1.);outv[ox+1]=vec4(base.rgb,-1.);outv[ox+2]=vec4(base.rgb,-1.);return;}
 if(kind==2 && b/(4.*a)>.0006){outv[ox]=vec4(base.rgb,-2.);outv[ox+1]=vec4(base.rgb,-2.);outv[ox+2]=vec4(base.rgb,-2.);return;}
 float cover=weight(.5-.5*w,.5+.5*w,c,a,b,kind);
 vec3 whole=mix(base.rgb,avg.rgb,cover);
 // Diagnostic exact branch always evaluated here. Production gate would skip it entirely.
 vec3 sum=vec3(0.);float sumw=0.,l=0.;
 for(int i=0;i<int(base.w);i++){
   vec4 row=q[ix+3+i];float wt=weight(l,row.x,c,a,b,kind);sum+=row.yzw*wt;sumw+=wt;l=row.x;
 }
 vec3 exact=sum/max(sumw,1e-20);
 outv[ox]=vec4(exact,float(kind));
 outv[ox+1]=vec4(whole,gate);
 outv[ox+2]=vec4(gate<=.001?whole:exact,gate<=.001?1.:0.);
}
