#version 450
#ifndef RANK
#define RANK 1
#endif
#ifndef BITS
#define BITS 4
#endif
#define K ((1<<(BITS-1))-1)
#define HW ((7*(RANK+1)+3)/4)
layout(set=0,binding=0,std430) readonly buffer Data {uint words[];} buf;
layout(push_constant,std430) uniform Params {uint level_base; uint dim; uint tile_size; uint tile_stride;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 rgba;
layout(location=1) out vec4 other;
struct Header {uint w[HW];};
struct Address {uint base; uint pixel;};
Address address(ivec2 pos) {
    uint s=pc.tile_size;
    uvec2 q=uvec2((pos%int(pc.dim)+int(pc.dim))%int(pc.dim));
    uvec2 tile=q/s, t=q%s;
    return Address(pc.level_base+(tile.y*(pc.dim/s)+tile.x)*pc.tile_stride,t.y*s+t.x);
}
Header header(uint base){
    Header h; for(int i=0;i<HW;++i)h.w[i]=buf.words[base+uint(i)];
    return h;
}
uint byte_at(Header h,int b){return (h.w[b/4]>>(8*(b%4)))&255u;}
vec2 latent(Address a){
    vec2 z=vec2(0);
    for(int r=0;r<RANK;++r){
        uint bit=(a.pixel*uint(RANK)+uint(r))*uint(BITS);
        uint o=a.base+uint(HW)+bit/32u,shift=bit%32u;
        uint q=buf.words[o]>>shift;
        if(shift+uint(BITS)>32u)q|=buf.words[o+1u]<<(32u-shift);
        z[r]=float(int(q&uint((1<<BITS)-1))-K)/float(K);
    } return z;
}
struct Material {vec4 rgba; vec3 nxyrough;};
Material decode(Header h, vec2 z){
    float a[7];
    for(int c=0;c<7;++c){
        float v=float(byte_at(h,c))*(1.0/255.0);
        for(int r=0;r<RANK;++r){
            int s=int(byte_at(h,7*(r+1)+c));
            if(s>=128)s-=256;
            v+=float(s)*(1.0/127.0)*z[r];
        }
        a[c]=clamp(v,0.0,1.0);
    }
    return Material(vec4(a[0],a[1],a[2],a[6]),vec3(a[3],a[4],a[5]));
}
Material mix_m(Material a,Material b,float t){return Material(mix(a.rgba,b.rgba,t),mix(a.nxyrough,b.nxyrough,t));}
Material point_decode(Address a){return decode(header(a.base),latent(a));}
void main(){
    vec2 p=uv*float(pc.dim)-0.5;ivec2 i=ivec2(floor(p));vec2 f=fract(p);
    Address a=address(i),b=address(i+ivec2(1,0)),c=address(i+ivec2(0,1)),d=address(i+ivec2(1,1));
    Material m;
#ifdef POINT_ONLY
    m=point_decode(a);
#else
#ifdef GUARD_FAST
    Header ha=header(a.base);
    if(a.base==b.base && a.base==c.base && a.base==d.base && byte_at(ha,7*(RANK+1))==1u){
        vec2 z=mix(mix(latent(a),latent(b),f.x),mix(latent(c),latent(d),f.x),f.y);
        m=decode(ha,z);
    }else{
        m=mix_m(mix_m(decode(ha,latent(a)),point_decode(b),f.x),mix_m(point_decode(c),point_decode(d),f.x),f.y);
    }
#else
    m=mix_m(mix_m(point_decode(a),point_decode(b),f.x),mix_m(point_decode(c),point_decode(d),f.x),f.y);
#endif
#endif
    rgba=m.rgba;other=vec4(m.nxyrough,1);
}
