// The last bit of adding up.
layout(local_size_x = 1, local_size_y = 1, local_size_z = 1) in;
layout(set = 0, binding = 1, std430) restrict buffer Sums {
	vec4 sums[];
};

void main() {
	ivec3 groups = (p.grid.xyz + 7) / 8;
	int count = groups.x * groups.y * groups.z;
	vec4 sum = vec4(0.0);
	for (int i = 0; i < count; i++) {
		sum += sums[1 + i];
	}
	float h = p.box_min.w;
	sums[0] = vec4(sum.xyz / max(sum.w, 1e-4), sum.w * h * h * h);
}
