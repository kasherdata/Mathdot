#version 450
layout(set=0,binding=0,std430) readonly buffer Descriptors {uint d[];} desc;
layout(set=0,binding=1,std430) readonly buffer Payload {uint p[];} data;
layout(set=0,binding=2) uniform sampler2D atlas4_color;
layout(set=0,binding=3) uniform sampler2D atlas4_normal;
layout(set=0,binding=4) uniform sampler2D atlas4_orm;
layout(set=0,binding=5) uniform sampler2D atlas8_color;
layout(set=0,binding=6) uniform sampler2D atlas8_normal;
layout(set=0,binding=7) uniform sampler2D atlas8_orm;
layout(push_constant,std430) uniform Params {
    uint dim; uint tile_size; uint descriptor_base; uint active_mask;
    uint active_count; uint opaque; uvec3 constant_bytes;
} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 color_alpha;
layout(location=1) out vec4 normal_rough_metal;
layout(location=2) out vec4 ao_out;
struct Material {float v[9];};
struct Address {uint tile; uint mode; uint base; uint pix; uvec2 local;};
uint byte_at(uint base,uint i){return (data.p[base+i/4u]>>(8u*(i%4u)))&255u;}
uint constant_at(uint c){return (pc.constant_bytes[c/4u]>>(8u*(c%4u)))&255u;}
uint bits_at(uint base,uint bit,uint b){
    uint p=base+bit/32u,shift=bit%32u;uint q=data.p[p]>>shift;
    if(shift+b>32u)q|=data.p[p+1u]<<(32u-shift);
    return q&((1u<<b)-1u);
}
Address address(ivec2 coord){
    uint s=pc.tile_size;int n=int(pc.dim);
    uvec2 q=uvec2((coord%n+n)%n);uvec2 t=q/s,loc=q%s;
    uint tile=pc.descriptor_base+t.y*(pc.dim/s)+t.x;
    uint d=desc.d[tile];
    return Address(tile,d>>28u,d&0x0fffffffu,loc.y*s+loc.x,loc);
}
bool affine(uint mode){return mode<=6u;}
uint rankof(uint mode){return (mode==0u)?0u:((mode<=2u)?1u:2u);}
uint bitsof(uint mode){return (mode==2u||mode==4u||mode==6u)?4u:3u;}
uint header_words(uint mode){return (pc.active_count*(rankof(mode)+1u)+4u)/4u;}
vec2 latent(Address a){
    uint mode=a.mode,b=bitsof(mode),r=rankof(mode),k=(1u<<(b-1u))-1u;
    vec2 z=vec2(0);if(r==0u)return z;
    uint base=a.base+header_words(mode);
    if(mode<=4u){
        for(uint j=0u;j<r;++j)z[j]=float(int(bits_at(base,(a.pix*r+j)*b,b))-int(k))/float(k);
    }else{
        z.x=float(int(bits_at(base,a.pix*b,b))-int(k))/float(k);
        uint s=pc.tile_size,ss=min(4u,s),groups=max(1u,s/4u);
        uint outer_at=base+(s*s*b+31u)/32u,outer=data.p[outer_at];
        uint g=(a.local.y/ss)*groups+a.local.x/ss;
        uint i=(a.local.y%ss)*ss+a.local.x%ss;
        uint gm=1u<<g;
        if((outer&gm)!=0u){
            uint group_rank=uint(bitCount(outer&(gm-1u)));
            uint rec=data.p[outer_at+1u+group_rank],mask=rec&65535u,pm=1u<<i;
            if((mask&pm)!=0u){
                uint prefix=rec>>16u,rank=prefix+uint(bitCount(mask&(pm-1u)));
                uint stream=outer_at+1u+uint(bitCount(outer));
                z.y=float(int(bits_at(stream,rank*b,b))-int(k))/float(k);
            }
        }
    }
    return z;
}
Material decode_affine(Address a,vec2 z){
    Material m;uint index=0u,r=rankof(a.mode),D=pc.active_count;
    for(uint c=0u;c<9u;++c){
        float v=float(constant_at(c))*(1.0/255.0);
        if((pc.active_mask&(1u<<c))!=0u){
            v=float(byte_at(a.base,index))*(1.0/255.0);
            for(uint j=0u;j<r;++j){
                int q=int(byte_at(a.base,D*(1u+j)+index));if(q>=128)q-=256;
                v+=float(q)*(1.0/127.0)*z[j];
            }++index;
        }m.v[c]=clamp(v,0.0,1.0);
    }return m;
}
Material decode_raw(Address a){
    Material m;uint index=0u;
    for(uint c=0u;c<9u;++c){
        float v=float(constant_at(c))*(1.0/255.0);
        if((pc.active_mask&(1u<<c))!=0u){v=float(byte_at(a.base,a.pix*pc.active_count+index))*(1.0/255.0);++index;}
        m.v[c]=v;
    }return m;
}
Material decode_astc(Address a){
    uint s=max(pc.tile_size,a.mode==7u?4u:8u);
    ivec2 q=ivec2(a.base*s+a.local.x,a.local.y);
    vec4 c,n,o=vec4(0.0);
    if(a.mode==7u){c=texelFetch(atlas4_color,q,0);n=texelFetch(atlas4_normal,q,0);if(pc.opaque==0u)o=texelFetch(atlas4_orm,q,0);}
    else {c=texelFetch(atlas8_color,q,0);n=texelFetch(atlas8_normal,q,0);if(pc.opaque==0u)o=texelFetch(atlas8_orm,q,0);}
    Material m; m.v[0]=c.r;m.v[1]=c.g;m.v[2]=c.b;m.v[3]=n.r;m.v[4]=n.g;
    if(pc.opaque!=0u){m.v[5]=n.b;m.v[6]=n.a;m.v[7]=c.a;m.v[8]=1.0;}
    else {m.v[5]=o.g;m.v[6]=o.b;m.v[7]=o.r;m.v[8]=c.a;}
    return m; // color atlas bound as sRGB, material texels already linear.
}
Material decode_astc_filter(Address a,vec2 f){
    uint s=max(pc.tile_size,a.mode==7u?4u:8u);
    vec2 q=vec2(a.base*s+a.local.x,a.local.y)+vec2(0.5)+f;
    vec4 c,n,o=vec4(0.0);
    // All four taps proven contiguous within this atlas tile; explicit level 0.
    // Samplers must be native linear, clamp, no mip or anisotropic filtering.
    if(a.mode==7u){
        vec2 u=q/vec2(textureSize(atlas4_color,0));
        c=textureLod(atlas4_color,u,0.0);n=textureLod(atlas4_normal,u,0.0);if(pc.opaque==0u)o=textureLod(atlas4_orm,u,0.0);
    }else{
        vec2 u=q/vec2(textureSize(atlas8_color,0));
        c=textureLod(atlas8_color,u,0.0);n=textureLod(atlas8_normal,u,0.0);if(pc.opaque==0u)o=textureLod(atlas8_orm,u,0.0);
    }
    Material m;m.v[0]=c.r;m.v[1]=c.g;m.v[2]=c.b;m.v[3]=n.r;m.v[4]=n.g;
    if(pc.opaque!=0u){m.v[5]=n.b;m.v[6]=n.a;m.v[7]=c.a;m.v[8]=1.0;}
    else{m.v[5]=o.g;m.v[6]=o.b;m.v[7]=o.r;m.v[8]=c.a;}
    return m;
}
Material point_decode(Address a){
    if(affine(a.mode))return decode_affine(a,latent(a));
    if(a.mode==9u)return decode_raw(a);
    return decode_astc(a);
}
Material blend(Material a,Material b,float f){Material m;for(uint c=0u;c<9u;++c)m.v[c]=mix(a.v[c],b.v[c],f);return m;}
void main(){
    vec2 p=uv*float(pc.dim)-0.5;ivec2 i=ivec2(floor(p));vec2 f=fract(p);
    Address a=address(i);Material m;
#ifdef POINT_ONLY
    m=point_decode(a);
#else
    Address b=address(i+ivec2(1,0)),c=address(i+ivec2(0,1)),d=address(i+ivec2(1,1));
#ifdef FAST_GUARD
    bool same=(a.tile==b.tile&&a.tile==c.tile&&a.tile==d.tile);
    bool contiguous=all(equal(b.local,a.local+uvec2(1,0)))&&all(equal(c.local,a.local+uvec2(0,1)))&&all(equal(d.local,a.local+uvec2(1,1)));
    if(same&&contiguous&&(a.mode==7u||a.mode==8u))m=decode_astc_filter(a,f);
    else if(same&&affine(a.mode)&&byte_at(a.base,pc.active_count*(rankof(a.mode)+1u))==1u){
        vec2 z=mix(mix(latent(a),latent(b),f.x),mix(latent(c),latent(d),f.x),f.y);
        m=decode_affine(a,z);
    }else
#endif
    {m=blend(blend(point_decode(a),point_decode(b),f.x),blend(point_decode(c),point_decode(d),f.x),f.y);}
#endif
    color_alpha=vec4(m.v[0],m.v[1],m.v[2],m.v[8]);normal_rough_metal=vec4(m.v[3],m.v[4],m.v[5],m.v[6]);ao_out=vec4(m.v[7],0,0,0);
}
