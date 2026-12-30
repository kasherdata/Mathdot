#[compute]
#version 450

// Research-only isolated test. No renderer hooks.
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0) uniform sampler2D dust_atlas;
layout(set=0,binding=1,std430) readonly buffer Inputs { vec4 q[]; } inp;
layout(set=0,binding=2,std430) readonly buffer Profiles { vec4 p[]; } profiles;
layout(set=0,binding=3,std430) writeonly buffer Results { vec4 v[]; } outp;
const float PI=3.14159265358979323846;
const int N=16;
bool bad(vec4 x) { return any(isnan(x)) || any(isinf(x)); }

// These are independently expressed scalar models. Native-shaped is a proxy, not the native shader.
float base_brdf(float mi,float mo,float phi,float a,float kd,float ks,int kind) {
    // Construct sum of outward directions directly: avoid cancellation of 1+dot near grazing.
    float si=sqrt(max(0.0,1.0-mi*mi)),so=sqrt(max(0.0,1.0-mo*mo));
    float hx=si+so*cos(phi),hy=so*sin(phi),hz=mi+mo;
    float ht2=hx*hx+hy*hy,hz2=hz*hz,h2=ht2+hz2;
    float a2=a*a;
    float den=(ht2+a2*hz2)/max(h2,1e-30);
    float D=a2/(PI*den*den);
    if (kind==0) {
        float gi=2.0*mi/(mi+sqrt(a2+(1.0-a2)*mi*mi));
        float go=2.0*mo/(mo+sqrt(a2+(1.0-a2)*mo*mo));
        return kd/PI+ks*D*gi*go/(4.0*mi*mo);
    }
    float vis=0.5/mix(2.0*mi*mo,mi+mo,a);
    float vh=clamp(0.5*sqrt(h2),0.0,1.0);
    float r=1.0-vh;float r2=r*r;
    float f=ks+(clamp(16.5*ks,0.0,1.0)-ks)*r2*r2*r;
    return kd/PI+D*vis*f;
}
float node(int i) { return 0.035+0.96*(1.0-cos(float(i)*PI/float(N-1)))*0.5; }
vec2 index_fraction(float mu) {
    float index=acos(clamp(1.0-2.0*(mu-0.035)/0.96,-1.0,1.0))*float(N-1)/PI;
    int i=clamp(int(floor(index)),0,N-2);
    float f=clamp((mu-node(i))/(node(i+1)-node(i)),0.0,1.0);
    return vec2(float(i),f);
}

void main() {
    uint j=gl_GlobalInvocationID.x;
    if (j>=uint(inp.q.length()/2)) return;
    vec4 q=inp.q[2*j]; vec4 meta=inp.q[2*j+1];
    int nprof=profiles.p.length()/9;
    // Provenance admission: authorized joint class / isotropic phase / exact bounded angles.
    if (bad(q)||bad(meta)||q.w<0.0||q.w>=float(nprof)||q.w!=floor(q.w)||q.x<0.04||q.x>0.99||q.y<0.04||q.y>0.99||meta.x!=0.0||meta.y!=1.0||meta.z!=1.0) {
        outp.v[2*j]=vec4(-1.0);outp.v[2*j+1]=vec4(-1.0,-1.0,-1.0,0.0);return;
    }
    int profile_id=int(q.w);
    float mi=q.x,mo=q.y,phi=q.z;
    int offset=9*profile_id;
    float B=0.0;
    for(int k=0;k<4;++k) {
        vec4 p=profiles.p[offset+2*k],a=profiles.p[offset+2*k+1];
        if (a.x!=0.0) B+=a.x*base_brdf(mi,mo,phi,p.y,p.z,p.w,int(a.y))*exp(-p.x*(1.0/mi+1.0/mo));
    }
    vec4 fit=profiles.p[offset+8];
    float fitted=base_brdf(mi,mo,phi,fit.x,fit.y,fit.z,int(fit.w));
    vec2 ix=index_fraction(mi),iy=index_fraction(mo);
    ivec2 ij=ivec2(int(ix.x),profile_id*N+int(iy.x));
    vec2 z00=texelFetch(dust_atlas,ij,0).rg;
    vec2 z10=texelFetch(dust_atlas,ij+ivec2(1,0),0).rg;
    vec2 z01=texelFetch(dust_atlas,ij+ivec2(0,1),0).rg;
    vec2 z11=texelFetch(dust_atlas,ij+ivec2(1,1),0).rg;
    // Previous research packs K then logs each fetched texel. New layout packs log K directly in R.
    vec2 a00=vec2(z00.x,log(max(z00.y,1e-30)));
    vec2 a10=vec2(z10.x,log(max(z10.y,1e-30)));
    vec2 a01=vec2(z01.x,log(max(z01.y,1e-30)));
    vec2 a11=vec2(z11.x,log(max(z11.y,1e-30)));
    vec2 manual=exp(mix(mix(a00,a10,ix.y),mix(a01,a11,ix.y),iy.y));
    // Include half-texel center and profile-row offset, no across-profile interpolation.
    vec2 uv=(vec2(ij)+vec2(ix.y,iy.y)+0.5)/vec2(textureSize(dust_atlas,0));
    float hardware=exp(textureLod(dust_atlas,uv,0).r);
    outp.v[2*j]=vec4(B+manual.y,B+hardware,fitted,B+manual.x);
    outp.v[2*j+1]=vec4(manual.y,hardware,manual.x,1.0);
}
