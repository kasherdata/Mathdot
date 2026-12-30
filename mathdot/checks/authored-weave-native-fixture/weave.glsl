#[compute]
#version 450
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0) uniform sampler2DArray coarse_weave;
layout(set=0,binding=1) uniform sampler2DArray dense_mass;
layout(set=0,binding=2,std430) readonly buffer Inputs {vec4 q[];} inp;
layout(set=0,binding=3,std430) writeonly buffer Results {vec4 v[];} outp;
const float PI=3.14159265358979323846;
const float NU=0.12;
bool bad(vec4 a){return any(isnan(a))||any(isinf(a));}
void refuse(uint j){outp.v[3*j]=vec4(-1.0,-1.0,-1.0,0.0);outp.v[3*j+1]=vec4(-1.0);outp.v[3*j+2]=vec4(-1.0);}
float wrap(float p,float period){return p-floor(p/period)*period;}

void main(){
    uint j=gl_GlobalInvocationID.x;if(j>=uint(inp.q.length()/3))return;
    vec4 q=inp.q[3*j],r=inp.q[3*j+1],meta=inp.q[3*j+2];
    // Exact author-declared periodic geometry, flat/resolved macro and far-field phase average.
    if(bad(q)||bad(r)||bad(meta)||q.w<0.0||q.w>=3.0||floor(q.w)!=q.w||
        meta.x!=1.0||meta.y!=1.0||meta.z!=1.0||
        abs(dot(q.xyz,q.xyz)-1.0)>1e-4||abs(dot(r.xyz,r.xyz)-1.0)>1e-4){refuse(j);return;}
    int id=int(q.w);
    float spec=(id==0?0.075:(id==1?0.045:0.03));
    if(abs(r.w-spec)>1e-6){refuse(j);return;}
    vec3 v=normalize(q.xyz),l=normalize(r.xyz);
    if(min(v.z,l.z)<0.25){refuse(j);return;}
    vec3 h=normalize(v+l);
    float rad=length(h.xy);
    float ha=atan(rad,h.z);
    float hp=(rad>1e-8?wrap(atan(h.y,h.x),2.0*PI):0.0);
    vec3 T=vec3(cos(ha)*cos(hp),cos(ha)*sin(hp),-sin(ha));
    vec3 B=vec3(-sin(hp),cos(hp),0.0);
    vec2 dif=vec2(dot(v,T),dot(v,B));float dr=length(dif);
    float vz=clamp(dot(v,h),0.0,1.0);
    float theta=atan(dr,vz),phi=(dr>1e-7?wrap(atan(dif.y,dif.x),PI):0.0);
    float a=cos(ha),b=sin(ha)*abs(cos(phi));
    float rho=length(vec2(a,b));
    float maxd=max(0.0,acos(clamp(NU/max(rho,1e-20),0.0,1.0))-atan(b,a));
    float umax=acos(NU);
    if(ha>umax||maxd<1e-7||theta>maxd+1e-6){refuse(j);return;}
    float u=clamp(theta/maxd,0.0,1.0)*3.0,p=phi/PI*6.0;
    int du0=clamp(int(floor(u)),0,2),du1=du0+1;
    float fu=clamp(u-float(du0),0.0,1.0);
    int dp0=int(floor(p))%6,dp1=(dp0+1)%6;float fp=p-floor(p);
    // Actual retained nonuniform Htheta axis [0,15,30,45,60,75,acos(.12)].
    float deg=ha*(180.0/PI);float hi=deg<=75.0?deg/15.0:5.0+(ha-75.0*PI/180.0)/(umax-75.0*PI/180.0);
    vec2 uv=vec2(hp/(2.0*PI)+0.5/12.0,(hi+0.5)/7.0);
    int base=id*24;
    vec4 q00=textureLod(coarse_weave,vec3(uv,float(base+du0*6+dp0)),0.0);
    vec4 q01=textureLod(coarse_weave,vec3(uv,float(base+du0*6+dp1)),0.0);
    vec4 q10=textureLod(coarse_weave,vec3(uv,float(base+du1*6+dp0)),0.0);
    vec4 q11=textureLod(coarse_weave,vec3(uv,float(base+du1*6+dp1)),0.0);
    vec4 lookup=mix(mix(q00,q01,fp),mix(q10,q11,fp),fu);
    vec2 m_uv=vec2(hp/(2.0*PI)+0.5/90.0,(deg/2.0+0.5)/46.0);
    float mass=textureLod(dense_mass,vec3(m_uv,float(id)),0.0).r;
    float s=1.0-vz,s2=s*s;float F=spec+(1.0-spec)*s2*s2*s;
    float residual=clamp(lookup.x,0.0,1.0);vec3 rest=max(vec3(0.0),lookup.yzw);
    vec3 rgb=vec3(F*mass*residual/(4.0*v.z))+rest*l.z;
    outp.v[3*j]=vec4(rgb,1.0);
    outp.v[3*j+1]=vec4(mass,residual,rest.rg);
    outp.v[3*j+2]=vec4(rest.b,0.0,0.0,0.0);
}
