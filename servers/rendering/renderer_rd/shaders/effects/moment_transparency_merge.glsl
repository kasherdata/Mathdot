#[vertex]

#version 450

#VERSION_DEFINES

void main() {
	vec2 base_arr[3] = vec2[](vec2(-1.0, -1.0), vec2(-1.0, 3.0), vec2(3.0, -1.0));
	gl_Position = vec4(base_arr[gl_VertexIndex], 0.0, 1.0);
}

#[fragment]

#version 450

#VERSION_DEFINES

layout(set = 0, binding = 0) uniform sampler2D absorbance_buffer;
layout(set = 1, binding = 0) uniform sampler2D color_buffer;

layout(location = 0) out vec4 frag_color;

void main() {
	ivec2 pos = ivec2(gl_FragCoord.xy);
	float absorbance = texelFetch(absorbance_buffer, pos, 0).r;
	vec4 color = texelFetch(color_buffer, pos, 0);
	if (absorbance < 1e-6 || color.a < 1e-6) {
		discard;
	}

	// The part of the background that is covered by all layers together. Their mean color fills it.
	float coverage = 1.0 - exp(-absorbance);
	frag_color = vec4(color.rgb * (coverage / color.a), coverage);
}
