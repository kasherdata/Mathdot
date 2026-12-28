shader_type canvas_item;
render_mode unshaded;

// Single common analytically known affine footprint per panel.
uniform int method = 0; // 0 point; 1 numeric 8x8 integral; 2 fixed sidebands; 3 mipmap
uniform vec2 extent = vec2(1.0);
uniform vec2 offset = vec2(0.0);
uniform vec2 footprint_u;
uniform vec2 footprint_v;
uniform vec4 sidebands[64]; // f_x, f_y, phase, prefiltered amplitude
uniform sampler2D mip_texture : filter_linear_mipmap, repeat_enable;

float vein(vec2 p) {
	return 0.5 + 0.5*cos(dot(vec2(31.41592654,43.98229715),p)
		+2.7*sin(dot(vec2(12.56637061,18.84955592),p)+0.8)
		+1.8*sin(dot(vec2(18.84955592,-12.56637061),p)+1.3));
}

void fragment() {
	vec2 p = (UV-vec2(0.5))*extent + offset;
	float density=0.0;
	if(method==0) {
		density=vein(p);
	} else if(method==1) {
		for(int i=0;i<8;i++) for(int j=0;j<8;j++){
			density+=vein(p+footprint_u*((float(i)+0.5)/8.0-0.5)
				+footprint_v*((float(j)+0.5)/8.0-0.5));
		}
		density/=64.0;
	} else if(method==2){
		float sum=0.0;
		for(int i=0;i<64;i++){
			vec4 t=sidebands[i];
			sum+=t.w*cos(dot(t.xy,p)+t.z);
		}
		density=0.5+0.5*sum;
	} else {
		density=texture(mip_texture,p).r;
	}
	// Same linear pigment colors for all four modes; clipping for display only.
	vec3 dark=vec3(0.08,0.11,0.14), light=vec3(0.86,0.79,0.65);
	COLOR=vec4(mix(dark,light,clamp(density,0.0,1.0)),1.0);
}
