#[compute]
#version 450
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0,std430) readonly buffer InData { vec4 inputs[]; };
layout(set=0,binding=1,std430) writeonly buffer OutData { vec4 outputs[]; };
layout(push_constant,std430) uniform Control { uint mode; uint n; uint unused0; uint unused1; } ctl;
const float nodes[8] = float[8](-2.930637420257244,-1.981656756695843,-1.157193712446780,-.381186990207322,.381186990207322,1.157193712446780,1.981656756695843,2.930637420257244);
const float weights[8] = float[8](.0001126145383753679,.009635220120788267,.117239907661759, .373012257679077, .373012257679077,.117239907661759,.009635220120788267,.0001126145383753679);
vec2 cmul(vec2 z,vec2 w) { return vec2(z.x*w.x-z.y*w.y,z.x*w.y+z.y*w.x); }
vec2 cpow(vec2 z,int m) {vec2 r=vec2(1,0);for(int j=0;j<m;j++)r=cmul(r,z);return r;}
float peak(int m) { if(m==0)return 1.;return exp(.5*float(m)*(log(float(m))-1.)); }
vec2 stamp(vec2 x,int m,float invpeak){return cpow(x,m)*(exp(-.5*dot(x,x))*invpeak);}
vec2 recurrence(vec2 mu,vec2 k,int m,float scale){
 vec2 u=vec2(1,0),v=mu;if(m==0)return u*scale;
 for(int j=2;j<=m;j++){vec2 t=cmul(mu,v)+float(j-1)*cmul(k,u);u=v;v=t;}return v*scale;
}
vec2 conditioned(vec2 mu,vec3 V,int m,float scale){
 float l=sqrt(max(0.,V.x)),k=l>0.?V.y/l:0.,p=sqrt(max(0.,V.z-k*k));
 vec2 q=vec2(0);
 for(int i=0;i<8;i++)for(int j=0;j<8;j++){
   vec2 z=mu+sqrt(2.)*vec2(l*nodes[i], k*nodes[i]+p*nodes[j]);
   q+=weights[i]*weights[j]*cpow(z,m);
 }return q*scale;
}
vec2 direct(vec2 x,vec3 L,int m,float invpeak){
 vec2 q=vec2(0);
 for(int i=0;i<8;i++)for(int j=0;j<8;j++){
   vec2 z=x+sqrt(2.)*vec2(L.x*nodes[i],L.y*nodes[i]+L.z*nodes[j]);
   q+=weights[i]*weights[j]*stamp(z,m,invpeak);
 }return q;
}
void main(){
 uint idx=gl_GlobalInvocationID.x;if(idx>=ctl.n)return;
 vec4 q=inputs[2u*idx],r=inputs[2u*idx+1u]; vec2 x=q.xy;vec3 L=r.xyz;
 bool admissible=!(any(isnan(q))||any(isinf(q))||any(isnan(r))||any(isinf(r)))&&
    all(lessThanEqual(abs(x),vec2(20)))&&q.z>=0.&&q.z<=12.&&q.z==floor(q.z)&&q.w==0.&&r.w==0.&&
    L.x>=0.&&L.z>=0.&&all(lessThanEqual(abs(L),vec3(32)));
 if(!admissible){outputs[2u*idx]=vec4(0);outputs[2u*idx+1u]=vec4(0);return;}
 int m=int(q.z);
 float a=L.x*L.x,b=L.x*L.y,c=L.y*L.y+L.z*L.z;
 float dS=(L.x*L.z)*(L.x*L.z),d=1.+a+c+dS;
 vec2 mu=vec2((1.+c)*x.x-b*x.y,(1.+a)*x.y-b*x.x)/d;
 vec3 V=vec3(a+dS,b,c+dS)/d;
 float amp=exp(-.5*dot(x,mu))*inversesqrt(d),invpeak=1./peak(m),scale=amp*invpeak;
 vec2 cand=vec2(0),base=vec2(0),raw=vec2(0);
 if(ctl.mode==0u||ctl.mode==1u)cand=recurrence(mu,vec2(V.x-V.z,2.*V.y),m,scale);
 if(ctl.mode==0u||ctl.mode==2u)base=conditioned(mu,V,m,scale);
 if(ctl.mode==0u||ctl.mode==3u)raw=direct(x,L,m,invpeak);
 outputs[2u*idx]=vec4(cand,base);
 outputs[2u*idx+1u]=vec4(raw,1.,0.);
}
