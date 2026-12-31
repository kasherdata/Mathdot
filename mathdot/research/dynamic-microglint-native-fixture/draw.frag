#version 450
layout(set=0,binding=0) uniform sampler2D cache_texture;
layout(push_constant,std430) uniform Params { vec4 footprint; } p; // source width, t, cache resolution, unused
layout(location=0) out vec4 color;
void main(){
 vec2 uv=(gl_FragCoord.xy*p.footprint.x+vec2(.43,.31)*p.footprint.y+vec2(.29,.61))/512.0;
 float lod=log2(p.footprint.x*p.footprint.z/512.0);
 if(p.footprint.w>0.5){ float N=p.footprint.z;float W=p.footprint.x*N/512.0;vec2 a=(uv*N-.5*W+.5)/N;color=vec4(textureLod(cache_texture,a,0.0).rgb,1.0); } else color=vec4(textureLod(cache_texture,uv,lod).rgb,1.0);
}
