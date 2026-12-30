#[compute]
#version 450
layout(local_size_x=32,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0) uniform sampler2DArray optical_atlas;
layout(set=0,binding=1) uniform sampler2D i0e_table;
layout(set=0,binding=2,std430) readonly buffer Params {vec4 maximum[];} params;
layout(set=0,binding=3,std430) readonly buffer Inputs {vec4 q[];} inp;
layout(set=0,binding=4,std430) writeonly buffer Results {vec4 v[];} outp;
const float PI=3.14159265358979323846;
const float HI=0.999;
const float OMIT=1e-5;
const vec3 Z=vec3(0.0,0.0,1.0);
struct Value {vec3 rgb; bool valid; int reads; int skips;};
Value invalid_value(){return Value(vec3(-1.0),false,0,0);}
bool bad(vec4 x){return any(isnan(x))||any(isinf(x));}
float node_x(int i,int count){
    const float x3[3]=float[3](-1.2247448714,0.0,1.2247448714);
    const float x5[5]=float[5](-2.0201828705,-0.9585724646,0.0,0.9585724646,2.0201828705);
    return count==3?x3[i]:x5[i];
}
float node_w(int i,int count){
    const float w3[3]=float[3](0.2954089752,1.1816359006,0.2954089752);
    const float w5[5]=float[5](0.0199532421,0.3936193232,0.9453087205,0.3936193232,0.0199532421);
    return count==3?w3[i]:w5[i];
}
float i0e(float K,out int reads){
    if(K>=8.0){
        reads=0;float t=1.0/K;
        return (1.0+t/8.0+9.0*t*t/128.0+225.0*t*t*t/3072.0)/sqrt(2.0*PI*K);
    }
    reads=1;
    return textureLod(i0e_table,vec2((K/8.0*128.0+0.5)/129.0,0.5),0.0).r;
}
Value node(vec3 D,vec3 N,float r,float k,int palette,int count,bool chord){
    // Coarea circle q dot T=0, source-centered chord cancels radial 1/r only for integrated footprint.
    vec3 P=Z-N*N.z;
    float a=clamp(length(P),0.0,1.0),K=k*a;
    vec3 E1=a>1e-10?P/a:normalize(cross(N,vec3(1.0,0.0,0.0)));
    vec3 E2=cross(N,E1);
    float scale=k*exp(k*(a-1.0))/(1.0-exp(-2.0*k));
    if(!chord)scale/=r;
    if(scale*params.maximum[palette].w<=OMIT)return Value(vec3(0.0),true,0,1);
    vec2 uv[5];float ss[5],w[5],sumw=0.0;
    bool gh=K>5.0;
    for(int i=0;i<count;++i){
        float c,s,weight;
        if(gh){
            float t=node_x(i,count)/sqrt(2.0*K);
            float j=sqrt(max(0.0,1.0-t*t));
            c=1.0-2.0*t*t;s=2.0*t*j;
            weight=node_w(i,count)/j;
        }else{
            float p=(float(i)+0.5)*2.0*PI/float(count)-PI;
            c=cos(p);s=sin(p);weight=exp(K*(c-1.0));
        }
        vec3 T=c*E1+s*E2;
        float mu=abs(dot(T,D));
        if(mu>HI)return invalid_value();
        ss[i]=sqrt(max(0.0,1.0-mu*mu));
        if(ss[i]<1e-10)return invalid_value();
        float phi=2.0*acos(clamp(r/(2.0*ss[i]),0.0,1.0));
        uv[i]=vec2((phi/PI*64.0+0.5)/65.0,(asin(mu)/asin(HI)*16.0+0.5)/17.0);
        w[i]=weight;sumw+=weight;
    }
    int reads;float norm=i0e(K,reads);vec3 sum=vec3(0.0);
    for(int i=0;i<count;++i)sum+=w[i]/sumw*ss[i]*textureLod(optical_atlas,vec3(uv[i],float(palette)),0.0).rgb;
    return Value(scale*norm*sum,true,count+reads,0);
}
Value sector(vec3 D,float k,int palette,int count,vec4 b){
    const float x[3]=float[3](-0.77459666924,0.0,0.77459666924);
    const float w[3]=float[3](0.55555555556,0.88888888889,0.55555555556);
    vec3 U=normalize(Z-D*D.z),W=cross(D,U);
    vec3 outv=vec3(0.0);int nr=0,skips=0;bool ok=true;
    for(int i=0;i<3;++i){
        float r=mix(b.x,b.y,(x[i]+1.0)*0.5);
        float rt=sqrt(max(0.0,1.0-r*r*0.25));
        for(int j=0;j<3;++j){
            float p=mix(b.z,b.w,(x[j]+1.0)*0.5);
            vec3 radial=cos(p)*U+sin(p)*W;
            // Exact normalized q/r from analytic chord chart, no subtraction of near equal D,V.
            vec3 N=normalize(r*0.5*D-rt*radial);
            Value q=node(D,N,r,k,palette,count,true);
            ok=ok&&q.valid;nr+=q.reads;skips+=q.skips;
            if(q.valid)outv+=q.rgb*w[i]*w[j]*(b.y-b.x)*(b.w-b.z)*0.25;
        }
    }
    return Value(ok?outv:vec3(-1.0),ok,nr,skips);
}
void refuse(uint i){outp.v[3*i]=vec4(-1.0,-1.0,-1.0,0.0);outp.v[3*i+1]=vec4(-1.0,-1.0,-1.0,0.0);outp.v[3*i+2]=vec4(0.0);}
void main(){
    uint i=gl_GlobalInvocationID.x;if(i>=uint(inp.q.length()/4))return;
    vec4 d=inp.q[4*i],v=inp.q[4*i+1],m=inp.q[4*i+2],b=inp.q[4*i+3];
    if(bad(d)||bad(v)||bad(m)||bad(b)||d.w<30.0||d.w>300.0||v.w<0.0||v.w>=5.0||floor(v.w)!=v.w||
        (m.x!=0.0&&m.x!=1.0)||m.y!=1.0||m.z!=1.0||m.w!=1.0||abs(dot(d.xyz,d.xyz)-1.0)>1e-4||abs(dot(v.xyz,v.xyz)-1.0)>1e-4){
        refuse(i);return;
    }
    vec3 D=normalize(d.xyz),V=normalize(v.xyz);
    if(abs(D.z)>0.92){refuse(i);return;}
    int id=int(v.w);Value q3,q5;
    if(m.x==0.0){
        vec3 q=D-V;float r=length(q);
        if(r<=0.20){refuse(i);return;}
        vec3 N=q/r;
        q3=node(D,N,r,d.w,id,3,false);
        q5=node(D,N,r,d.w,id,5,false);
    }else{
        // A small explicit angular sector with a finite integral; not an arbitrary broad cap.
        if(b.x<0.0||b.y<=b.x||b.y>0.200001||b.w<=b.z||b.w-b.z>0.35||max(abs(b.w),abs(b.z))>2.0*PI+1.0){refuse(i);return;}
        q3=sector(D,d.w,id,3,b);q5=sector(D,d.w,id,5,b);
    }
    outp.v[3*i]=vec4(q3.rgb,q3.valid?1.0:0.0);
    outp.v[3*i+1]=vec4(q5.rgb,q5.valid?1.0:0.0);
    outp.v[3*i+2]=vec4(float(q3.reads),float(q5.reads),float(q3.skips),float(q5.skips));
}
