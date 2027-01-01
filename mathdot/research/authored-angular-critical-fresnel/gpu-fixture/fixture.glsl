#version 450
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0,std430) readonly buffer Inputs { vec4 rows[]; } ins;
layout(set=0,binding=1,std430) writeonly buffer Outputs { vec4 rows[]; } outs;
layout(push_constant,std430) uniform Params { uint count; uint z0; uint z1; uint z2; } cfg;
const float X[8]=float[8](-0.9602898565,-0.7966664774,-0.5255324099,-0.1834346425,0.1834346425,0.5255324099,0.7966664774,0.9602898565);
const float W[8]=float[8](0.1012285363,0.2223810345,0.3137066459,0.3626837834,0.3626837834,0.3137066459,0.2223810345,0.1012285363);
bool finite4(vec4 v){return !any(isnan(v))&&!any(isinf(v));}
float delta_mu(float mu,float ch,float cl){precise float d=mu-ch;precise float q=d-cl;return q;}
vec2 transmission(float eta,float mu,float mt){float a=eta*mu,b=mt,c=mu,d=eta*mt;return vec2(4*a*b/((a+b)*(a+b)),4*c*d/((c+d)*(c+d)));}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=cfg.count)return;
 vec4 p=ins.rows[i*2u],q=ins.rows[i*2u+1u];float eta=p.x,l=p.y,h=p.z,mode=p.w,ch=q.x,cl=q.y,u=q.z;
 vec4 candidate=vec4(-1),base=vec4(-1),diag=vec4(0);
 bool legal=finite4(p)&&finite4(q)&&q.w==15.0&&eta>1.0&&eta<=4.0&&ch>0.0&&ch<1.0&&abs(cl)<=1e-7;
 // CPU-generated high/low coefficient is explicitly trusted immutable authored metadata.
 // This cheap sanity check catches gross corruption only, not arbitrary forged metadata.
 legal=legal&&abs(ch-sqrt((eta-1.0)*(eta+1.0))/eta)<=1e-6;
 if(legal&&mode==2.0&&u>=0.0&&u<=1.0){
  float d=delta_mu(u,ch,cl);float rad=eta*eta*d*((u+ch)+cl);
  float naive=1.0-eta*eta*(1.0-u*u);
  candidate=vec4(sqrt(max(rad,0.0)),rad>0.0?1.0:0.0,0.0,0.0);
  base=vec4(sqrt(max(naive,0.0)),naive>0.0?1.0:0.0,0.0,0.0);diag.x=3.0;
 }else if(legal&&mode==1.0&&l>=0.0&&h<=1.0&&h>l){
  float dl=delta_mu(l,ch,cl),dh=delta_mu(h,ch,cl),width=h-l;
  if(dh<=0.0){candidate=vec4(0);base=vec4(0);diag.x=2.0;}
  else if(eta>=uintBitsToFloat(0x3f828f5du)&&width>=0.00000095367431640625){
   float zl=sqrt(max(0.0,dl)),zh=sqrt(dh);float span=dl<=0.0?zh:width/(zh+zl);float half_span=span*0.5;
   vec4 a=vec4(0),b=vec4(0);
   float d0=max(0.0,dl),dspan=dl<=0.0?dh:width;
   for(int j=0;j<8;j++){
    float z=zl+half_span*(1.0+X[j]),mu=ch+(cl+z*z),mt=eta*z*sqrt(2.0*ch+2.0*cl+z*z);vec2 t=transmission(eta,mu,mt);
    float k=(2.0*z*half_span/width)*W[j],kf=k*(2.0*mu/(l+h));a+=vec4(t*k,t*kf);
    float d=d0+dspan*0.5*(1.0+X[j]),m=ch+(cl+d),n=eta*sqrt(d*(2.0*ch+2.0*cl+d));vec2 s=transmission(eta,m,n);
    float w=dspan*0.5/width*W[j],wf=w*2.0*m/(l+h);b+=vec4(s*w,s*wf);
   }
   if(finite4(a)&&finite4(b)){candidate=a;base=b;diag.x=1.0;}
  }
 }
 outs.rows[i*3u]=candidate;outs.rows[i*3u+1u]=base;outs.rows[i*3u+2u]=diag;
}
