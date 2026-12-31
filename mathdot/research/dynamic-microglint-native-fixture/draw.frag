#version 450
layout(set=0,binding=0) uniform sampler2D cache_texture;
layout(push_constant,std430) uniform Params { vec4 footprint; } p; // source width, t, cache resolution, unused
layout(location=0) out vec4 color;
void main(){
 vec2 uv=(gl_FragCoord.xy*p.footprint.x+vec2(.43,.31)*p.footprint.y+vec2(.29,.61))/512.0;
 float lod=log2(p.footprint.x*p.footprint.z/512.0);
 color=vec4(textureLod(cache_texture,uv,lod).rgb,1.0);
}
