shader_type spatial;
render_mode cull_disabled;
uniform sampler2D conditions : filter_nearest, repeat_disable;
uniform sampler2D previous_depth : filter_nearest, repeat_disable;
uniform sampler2D next_depth : filter_nearest, repeat_disable;
uniform float interpolation : hint_range(0.0,1.0)=1.0;
uniform float spacing=0.25;
uniform vec4 material_tint : source_color = vec4(0.91,0.95,0.98,1.0);
uniform int material_kind=0;
uniform float roughness_value : hint_range(0.0,1.0)=0.88;
varying float thickness;
varying vec3 local_point;
float corner_height(ivec2 vertex_id,ivec2 cell_id) {
	ivec2 sz=textureSize(conditions,0);
	float base=texelFetch(conditions,cell_id,0).r;
	float total=0.0, count=0.0;
	for(int z=-1;z<=0;z++) {
		for(int x=-1;x<=0;x++) {
			ivec2 ij=vertex_id+ivec2(x,z);
			if(ij.x>=0&&ij.y>=0&&ij.x<sz.x&&ij.y<sz.y) {
				vec4 c=texelFetch(conditions,ij,0);
				if(c.b>.5 && c.g<.5 && abs(c.r-base)<.002) return 0.0;
				if(c.g>.5 && abs(c.r-base)<.002) {
					total+=mix(texelFetch(previous_depth,ij,0).r,texelFetch(next_depth,ij,0).r,interpolation);
					count+=1.0;
				}
			}
		}
	}
	return count>0.0?total/count:0.0;
}
void vertex() {
	ivec2 sz=textureSize(conditions,0);
	ivec2 cid=clamp(ivec2(floor(UV*vec2(sz))),ivec2(0),sz-1);
	ivec2 vid=ivec2(round(UV2*vec2(sz)));
	thickness=corner_height(vid,cid);
	VERTEX.y+=thickness*COLOR.r;
	if (COLOR.r>.5 && NORMAL.y>.5) {
		// The actual corner height is authoritative; one-sided neighbors
		// from the same level are used for a modest smooth shading normal.
		float lx=corner_height(vid-ivec2(1,0),cid);
		float rx=corner_height(vid+ivec2(1,0),cid);
		float lz=corner_height(vid-ivec2(0,1),cid);
		float rz=corner_height(vid+ivec2(0,1),cid);
		NORMAL=normalize(vec3(lx-rx,2.0*spacing,lz-rz));
	}
	local_point=VERTEX;
}
void fragment() {
	if(thickness<0.0008) discard;
	float grain=sin(local_point.x*157.0)*sin(local_point.z*173.0);
	if(material_kind==1) grain=.7*sin(local_point.x*31.0+2.0*sin(local_point.z*5.5))+.3*grain;
	if(material_kind==2) grain=sin(local_point.x*51.0)*sin(local_point.z*43.0);
	if(material_kind==3) grain=sin(local_point.x*16.0+local_point.z*11.0)*sin(local_point.z*26.0);
	float strength=(material_kind==3?0.16:(material_kind==0?0.025:0.07))*(1.0-smoothstep(8.0,20.0,length(VERTEX)));
	ALBEDO=material_tint.rgb*(1.0+strength*grain);
	ROUGHNESS=roughness_value;
}
