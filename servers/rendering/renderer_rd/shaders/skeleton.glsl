#[compute]

#version 450

#VERSION_DEFINES

layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;

layout(set = 0, binding = 1, std430) buffer restrict writeonly DstVertexData {
	uint data[];
}
dst_vertices;

layout(set = 0, binding = 2, std430) buffer restrict readonly BlendShapeWeights {
	float data[];
}
blend_shape_weights;

layout(set = 1, binding = 0, std430) buffer restrict readonly SrcVertexData {
	uint data[];
}
src_vertices;

layout(set = 1, binding = 1, std430) buffer restrict readonly BoneWeightData {
	uint data[];
}
src_bone_weights;

layout(set = 1, binding = 2, std430) buffer restrict readonly BlendShapeData {
	uint data[];
}
src_blend_shapes;

layout(set = 2, binding = 0, std430) buffer restrict readonly SkeletonData {
	vec4 data[];
}
bone_transforms;

#ifdef MODE_FLESH
// Flesh hangs on the bones in a cage, whose points have moved in the space of the figure at rest. Each point of the skin follows those around it.
layout(set = 3, binding = 0, std430) buffer restrict readonly FleshData {
	uint vertex_count;
	float slope_scale;
	float to_mesh; // Units of the mesh in one unit of the skeleton.
	uint muscles; // Where the muscles start in data, or 0.
	vec4 turn[3]; // Rows of the turn from the mesh to the skeleton at rest. In w: nothing, then how large the packed numbers of the muscles are.
	uint data[]; // Where the entries of each point start (and end), then the entries.
}
flesh;

layout(set = 3, binding = 1, std430) buffer restrict readonly FleshCage {
	vec4 data[];
}
flesh_cage;
#endif

layout(push_constant, std430) uniform Params {
	bool has_normal;
	bool has_tangent;
	bool has_skeleton;
	bool has_blend_shape;

	uint vertex_count;
	uint vertex_stride;
	uint skin_stride;
	uint skin_weight_offset;

	uint blend_shape_count;
	bool normalized_blend_shapes;
	uint normal_tangent_stride;
	bool keep_volume;

	vec2 skeleton_transform_x;
	vec2 skeleton_transform_y;

	vec2 skeleton_transform_offset;
	vec2 inverse_transform_x;

	vec2 inverse_transform_y;
	vec2 inverse_transform_offset;
}
params;

vec2 uint_to_vec2(uint base) {
	uvec2 decode = (uvec2(base) >> uvec2(0, 16)) & uvec2(0xFFFF, 0xFFFF);
	return vec2(decode) / vec2(65535.0, 65535.0) * 2.0 - 1.0;
}

vec3 oct_to_vec3(vec2 oct) {
	vec3 v = vec3(oct.xy, 1.0 - abs(oct.x) - abs(oct.y));
	float t = max(-v.z, 0.0);
	v.xy += t * -sign(v.xy);
	return normalize(v);
}

vec3 decode_uint_oct_to_norm(uint base) {
	return oct_to_vec3(uint_to_vec2(base));
}

vec4 decode_uint_oct_to_tang(uint base) {
	vec2 oct_sign_encoded = uint_to_vec2(base);
	// Binormal sign encoded in y component
	vec2 oct = vec2(oct_sign_encoded.x, abs(oct_sign_encoded.y) * 2.0 - 1.0);
	return vec4(oct_to_vec3(oct), sign(oct_sign_encoded.y));
}

vec2 signNotZero(vec2 v) {
	return mix(vec2(-1.0), vec2(1.0), greaterThanEqual(v.xy, vec2(0.0)));
}

uint vec2_to_uint(vec2 base) {
	uvec2 enc = uvec2(clamp(ivec2(base * vec2(65535, 65535)), ivec2(0), ivec2(0xFFFF, 0xFFFF))) << uvec2(0, 16);
	return enc.x | enc.y;
}

vec2 vec3_to_oct(vec3 e) {
	e /= abs(e.x) + abs(e.y) + abs(e.z);
	vec2 oct = e.z >= 0.0f ? e.xy : (vec2(1.0f) - abs(e.yx)) * signNotZero(e.xy);
	return oct * 0.5f + 0.5f;
}

uint encode_norm_to_uint_oct(vec3 base) {
	return vec2_to_uint(vec3_to_oct(base));
}

uint encode_tang_to_uint_oct(vec4 base) {
	vec2 oct = vec3_to_oct(base.xyz);
	// Encode binormal sign in y component
	oct.y = oct.y * 0.5f + 0.5f;
	oct.y = base.w >= 0.0f ? oct.y : 1 - oct.y;

	if (oct.x == 0.0 && oct.y == 1.0) {
		// (1, 1) and (0, 1) decode to the same value, but (0, 1) messes with our compression detection.
		// So we sanitize here.
		oct.x = 1.0;
	}

	return vec2_to_uint(oct);
}

// Bones that are stretched unevenly tilt a surface, so its normal needs the cofactor matrix instead of the matrix itself.
// The rows of the skinning matrix are in the columns of m.
vec3 skin_normal(vec3 normal, mat3 m) {
	vec3 a = cross(m[1], m[2]);
	vec3 result = vec3(dot(a, normal), dot(cross(m[2], m[0]), normal), dot(cross(m[0], m[1]), normal));
	// Mirrored bones turn the cofactor matrix around.
	result *= dot(m[0], a) < 0.0 ? -1.0 : 1.0;
	float len = length(result);
	return len > 1e-15 ? result / len : normalize(normal * m);
}

// Blends the rotations of the bones instead of their matrices, so that a limb keeps its thickness where it twists.
// Each bone is split into a rotation with a translation, blended as dual quaternions, and what is left: scale and shear.
vec4 blend_real = vec4(0.0);
vec4 blend_dual = vec4(0.0);
mat3 blend_scale = mat3(0.0);

void blend_bone(vec4 row_x, vec4 row_y, vec4 row_z, float weight) {
	if (weight <= 0.0) {
		return;
	}
	mat3 bone = transpose(mat3(row_x.xyz, row_y.xyz, row_z.xyz));
	float length_x = length(bone[0]);
	vec3 x = length_x > 1e-12 ? bone[0] / length_x : vec3(1.0, 0.0, 0.0);
	vec3 y = bone[1] - x * dot(x, bone[1]);
	float length_y = length(y);
	y = length_y > 1e-12 ? y / length_y : normalize(abs(x.x) < 0.9 ? cross(x, vec3(1.0, 0.0, 0.0)) : cross(x, vec3(0.0, 1.0, 0.0)));
	vec3 z = cross(x, y);

	vec4 q;
	float trace = x.x + y.y + z.z;
	if (trace > 0.0) {
		q = vec4(y.z - z.y, z.x - x.z, x.y - y.x, 1.0 + trace);
	} else if (x.x > y.y && x.x > z.z) {
		q = vec4(1.0 + x.x - y.y - z.z, x.y + y.x, z.x + x.z, y.z - z.y);
	} else if (y.y > z.z) {
		q = vec4(x.y + y.x, 1.0 + y.y - x.x - z.z, y.z + z.y, z.x - x.z);
	} else {
		q = vec4(z.x + x.z, y.z + z.y, 1.0 + z.z - x.x - y.y, x.y - y.x);
	}
	q = normalize(q);
	if (dot(q, blend_real) < 0.0) {
		q = -q; // The same rotation, but the shorter way.
	}

	vec3 t = vec3(row_x.w, row_y.w, row_z.w);
	blend_real += q * weight;
	blend_dual += 0.5 * vec4(t * q.w + cross(t, q.xyz), -dot(t, q.xyz)) * weight;
	blend_scale += transpose(mat3(x, y, z)) * bone * weight;
}

// The blended bone, with its rows in the columns, like the bones themselves.
mat4 get_blended_bone() {
	float len = length(blend_real);
	if (len < 1e-8) {
		return mat4(vec4(0.0), vec4(0.0), vec4(0.0), vec4(0.0, 0.0, 0.0, 1.0));
	}
	vec4 q = blend_real / len;
	vec4 d = blend_dual / len;
	vec3 t = 2.0 * (q.w * d.xyz - d.w * q.xyz + cross(q.xyz, d.xyz));
	mat3 rotation = mat3(
			1.0 - 2.0 * (q.y * q.y + q.z * q.z), 2.0 * (q.x * q.y + q.w * q.z), 2.0 * (q.x * q.z - q.w * q.y),
			2.0 * (q.x * q.y - q.w * q.z), 1.0 - 2.0 * (q.x * q.x + q.z * q.z), 2.0 * (q.y * q.z + q.w * q.x),
			2.0 * (q.x * q.z + q.w * q.y), 2.0 * (q.y * q.z - q.w * q.x), 1.0 - 2.0 * (q.x * q.x + q.y * q.y));
	mat3 rows = transpose(rotation * blend_scale);
	return mat4(vec4(rows[0], t.x), vec4(rows[1], t.y), vec4(rows[2], t.z), vec4(0.0, 0.0, 0.0, 1.0));
}

#ifdef MATHDOT_RD_AFFINE_TANGENT_FRAME
// Fixed narrow research alternative: no scaling or change to normal/tangent XYZ.
bool mathdot_affine_frame_sign(vec3 n, vec3 t, mat3 m, float w, out float corrected_w) {
	corrected_w = w;
	if (any(isnan(n)) || any(isinf(n)) || any(isnan(t)) || any(isinf(t)) ||
			abs(length(n) - 1.0) > 0.001 || abs(length(t) - 1.0) > 0.001 ||
			abs(dot(n, t)) > 0.001 || abs(w) != 1.0) {
		return false;
	}
	float M = 0.0;
	for (int i = 0; i < 3; i++) {
		if (any(isnan(m[i])) || any(isinf(m[i]))) {
			return false;
		}
		M = max(M, max(abs(m[i].x), max(abs(m[i].y), abs(m[i].z))));
	}
	if (M < 0.0009765625 || M > 1024.0) {
		return false;
	}
	float det = dot(m[0], cross(m[1], m[2]));
	float margin = 0.0000152587890625 * M * M * M;
	if (isnan(det) || isinf(det) || abs(det) <= margin) {
		return false;
	}
	if (det < 0.0) {
		corrected_w = -w;
	}
	return true;
}

uint mathdot_encode_tang_to_uint_oct(vec4 base) {
	vec2 oct = vec3_to_oct(base.xyz);
	// Match the CPU Vector3::octahedron_tangent_encode seam protection.
	oct.y = max(oct.y, 1.0 / 32767.0);
	oct.y = oct.y * 0.5f + 0.5f;
	oct.y = base.w >= 0.0f ? oct.y : 1 - oct.y;
	if (oct.x == 0.0 && oct.y == 1.0) {
		oct.x = 1.0;
	}
	return vec2_to_uint(oct);
}

#endif
void main() {
	uint index = gl_GlobalInvocationID.x;
	if (index >= params.vertex_count) {
		return;
	}

	uint src_offset = index * params.vertex_stride;

#ifdef MODE_2D
	vec2 vertex = uintBitsToFloat(uvec2(src_vertices.data[src_offset + 0], src_vertices.data[src_offset + 1]));

	if (params.has_blend_shape) {
		float blend_total = 0.0;
		vec2 blend_vertex = vec2(0.0);

		for (uint i = 0; i < params.blend_shape_count; i++) {
			float w = blend_shape_weights.data[i];
			if (abs(w) > 0.0001) {
				uint base_offset = (params.vertex_count * i + index) * params.vertex_stride;

				blend_vertex += uintBitsToFloat(uvec2(src_blend_shapes.data[base_offset + 0], src_blend_shapes.data[base_offset + 1])) * w;

				base_offset += 2;

				blend_total += w;
			}
		}

		if (params.normalized_blend_shapes) {
			vertex = (1.0 - blend_total) * vertex;
		}

		vertex += blend_vertex;
	}

	if (params.has_skeleton) {
		uint skin_offset = params.skin_stride * index;

		uvec2 bones = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);
		uvec2 bones_01 = uvec2(bones.x & 0xFFFF, bones.x >> 16) * 2; //pre-add xform offset
		uvec2 bones_23 = uvec2(bones.y & 0xFFFF, bones.y >> 16) * 2;

		skin_offset += params.skin_weight_offset;

		uvec2 weights = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);

		vec2 weights_01 = unpackUnorm2x16(weights.x);
		vec2 weights_23 = unpackUnorm2x16(weights.y);

		mat4 m = mat4(bone_transforms.data[bones_01.x], bone_transforms.data[bones_01.x + 1], vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.x;
		m += mat4(bone_transforms.data[bones_01.y], bone_transforms.data[bones_01.y + 1], vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.y;
		m += mat4(bone_transforms.data[bones_23.x], bone_transforms.data[bones_23.x + 1], vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.x;
		m += mat4(bone_transforms.data[bones_23.y], bone_transforms.data[bones_23.y + 1], vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.y;

		mat4 skeleton_matrix = mat4(vec4(params.skeleton_transform_x, 0.0, 0.0), vec4(params.skeleton_transform_y, 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(params.skeleton_transform_offset, 0.0, 1.0));
		mat4 inverse_matrix = mat4(vec4(params.inverse_transform_x, 0.0, 0.0), vec4(params.inverse_transform_y, 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(params.inverse_transform_offset, 0.0, 1.0));

		m = skeleton_matrix * transpose(m) * inverse_matrix;

		vertex = (m * vec4(vertex, 0.0, 1.0)).xy;
	}

	uint dst_offset = index * params.vertex_stride;

	uvec2 uvertex = floatBitsToUint(vertex);
	dst_vertices.data[dst_offset + 0] = uvertex.x;
	dst_vertices.data[dst_offset + 1] = uvertex.y;

#else
	vec3 vertex;
	vec3 normal;
	vec4 tangent;
#ifdef MATHDOT_RD_AFFINE_TANGENT_FRAME
	bool mathdot_frame_eligible = false;
#endif

	vertex = uintBitsToFloat(uvec3(src_vertices.data[src_offset + 0], src_vertices.data[src_offset + 1], src_vertices.data[src_offset + 2]));

	uint src_normal = params.vertex_count * params.vertex_stride + index * params.normal_tangent_stride;

	if (params.has_normal) {
		normal = decode_uint_oct_to_norm(src_vertices.data[src_normal]);
		src_normal++;
	}

	if (params.has_tangent) {
		tangent = decode_uint_oct_to_tang(src_vertices.data[src_normal]);
	}

	if (params.has_blend_shape) {
		float blend_total = 0.0;
		vec3 blend_vertex = vec3(0.0);
		vec3 blend_normal = vec3(0.0);
		vec3 blend_tangent = vec3(0.0);

		for (uint i = 0; i < params.blend_shape_count; i++) {
			float w = blend_shape_weights.data[i];
			if (abs(w) > 0.0001) {
				uint base_offset = params.vertex_count * i * (params.vertex_stride + params.normal_tangent_stride) + index * params.vertex_stride;

				blend_vertex += uintBitsToFloat(uvec3(src_blend_shapes.data[base_offset + 0], src_blend_shapes.data[base_offset + 1], src_blend_shapes.data[base_offset + 2])) * w;

				uint base_normal = params.vertex_count * i * (params.vertex_stride + params.normal_tangent_stride) + params.vertex_count * params.vertex_stride + index * params.normal_tangent_stride;

				if (params.has_normal) {
					blend_normal += decode_uint_oct_to_norm(src_blend_shapes.data[base_normal]) * w;
					base_normal++;
				}

				if (params.has_tangent) {
					blend_tangent += decode_uint_oct_to_tang(src_blend_shapes.data[base_normal]).rgb * w;
				}

				blend_total += w;
			}
		}

		if (params.normalized_blend_shapes) {
			vertex = (1.0 - blend_total) * vertex;
			normal = (1.0 - blend_total) * normal;
			tangent.rgb = (1.0 - blend_total) * tangent.rgb;
		}

		vertex += blend_vertex;
		normal = normalize(normal + blend_normal);
		tangent.rgb = normalize(tangent.rgb + blend_tangent);
	}

#ifdef MODE_FLESH
	{
		if (flesh.muscles != 0) {
			// Tense muscles lift the skin above them.
			mat3 to_rest = transpose(mat3(flesh.turn[0].xyz, flesh.turn[1].xyz, flesh.turn[2].xyz));
			vec3 lift = vec3(0.0);
			vec3 slope = vec3(0.0);
			uint muscle_end = flesh.data[flesh.muscles + index + 1];
			for (uint i = flesh.data[flesh.muscles + index]; i < muscle_end; i++) {
				uint at = flesh.muscles + flesh.vertex_count + 1 + i * 3;
				float thicker = flesh_cage.data[flesh.data[at]].x;
				uint move = flesh.data[at + 1];
				uint tilt = flesh.data[at + 2];
				lift += (vec3(uvec3(move, move >> 10, move >> 20) & uvec3(1023)) / 511.0 - 1.0) * thicker;
				slope += (vec3(uvec3(tilt, tilt >> 10, tilt >> 20) & uvec3(1023)) / 511.0 - 1.0) * thicker;
			}
			vertex += ((lift * flesh.turn[1].w) * to_rest) * flesh.to_mesh;
			normal = normalize(normal - (slope * flesh.turn[2].w) * to_rest);
			tangent.xyz = normalize(tangent.xyz - normal * dot(normal, tangent.xyz) + vec3(1e-9));
		}
		vec3 flesh_move = vec3(0.0);
		vec3 slope_x = vec3(0.0); // How the movement changes along each axis.
		vec3 slope_y = vec3(0.0);
		vec3 slope_z = vec3(0.0);
		vec3 slope_sum = vec3(0.0);
		uint flesh_end = flesh.data[index + 1];
		for (uint i = flesh.data[index]; i < flesh_end; i++) {
			uint at = flesh.vertex_count + 1 + i * 2;
			uint which = flesh.data[at];
			uint packed_slope = flesh.data[at + 1];
			vec3 slope = vec3(uvec3(packed_slope, packed_slope >> 10, packed_slope >> 20) & uvec3(1023)) / 511.0 - 1.0;
			vec3 moved = flesh_cage.data[which & 0x3FFFF].xyz;
			flesh_move += moved * (float(which >> 18) / 16383.0);
			slope_x += moved * slope.x;
			slope_y += moved * slope.y;
			slope_z += moved * slope.z;
			slope_sum += slope;
		}
		if (flesh_end > flesh.data[index]) {
			// Rounding must not tilt what has only moved.
			mat3 change = mat3(1.0) + mat3(slope_x - flesh_move * slope_sum.x, slope_y - flesh_move * slope_sum.y, slope_z - flesh_move * slope_sum.z) * flesh.slope_scale;
			mat3 to_rest = transpose(mat3(flesh.turn[0].xyz, flesh.turn[1].xyz, flesh.turn[2].xyz));
			vertex += (flesh_move * to_rest) * flesh.to_mesh;
			vec3 flesh_normal = to_rest * normal;
			flesh_normal = mat3(cross(change[1], change[2]), cross(change[2], change[0]), cross(change[0], change[1])) * flesh_normal;
			vec3 flesh_tangent = change * (to_rest * tangent.xyz);
			float flesh_length = length(flesh_normal);
			normal = flesh_length > 1e-6 ? normalize(flesh_normal * to_rest) : normal;
			flesh_length = length(flesh_tangent);
			tangent.xyz = flesh_length > 1e-6 ? normalize(flesh_tangent * to_rest) : tangent.xyz;
		}
	}
#endif

	if (params.has_skeleton) {
		uint skin_offset = params.skin_stride * index;

		uvec2 bones = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);
		uvec2 bones_01 = uvec2(bones.x & 0xFFFF, bones.x >> 16) * 3; //pre-add xform offset
		uvec2 bones_23 = uvec2(bones.y & 0xFFFF, bones.y >> 16) * 3;

		skin_offset += params.skin_weight_offset;

		uvec2 weights = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);

		vec2 weights_01 = unpackUnorm2x16(weights.x);
		vec2 weights_23 = unpackUnorm2x16(weights.y);

		mat4 m = mat4(bone_transforms.data[bones_01.x], bone_transforms.data[bones_01.x + 1], bone_transforms.data[bones_01.x + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.x;
		m += mat4(bone_transforms.data[bones_01.y], bone_transforms.data[bones_01.y + 1], bone_transforms.data[bones_01.y + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.y;
		m += mat4(bone_transforms.data[bones_23.x], bone_transforms.data[bones_23.x + 1], bone_transforms.data[bones_23.x + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.x;
		m += mat4(bone_transforms.data[bones_23.y], bone_transforms.data[bones_23.y + 1], bone_transforms.data[bones_23.y + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.y;
		if (params.keep_volume) {
			blend_bone(bone_transforms.data[bones_01.x], bone_transforms.data[bones_01.x + 1], bone_transforms.data[bones_01.x + 2], weights_01.x);
			blend_bone(bone_transforms.data[bones_01.y], bone_transforms.data[bones_01.y + 1], bone_transforms.data[bones_01.y + 2], weights_01.y);
			blend_bone(bone_transforms.data[bones_23.x], bone_transforms.data[bones_23.x + 1], bone_transforms.data[bones_23.x + 2], weights_23.x);
			blend_bone(bone_transforms.data[bones_23.y], bone_transforms.data[bones_23.y + 1], bone_transforms.data[bones_23.y + 2], weights_23.y);
		}

		if (params.skin_weight_offset == 4) {
			//using 8 bones/weights
			skin_offset = params.skin_stride * index + 2;

			bones = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);
			bones_01 = uvec2(bones.x & 0xFFFF, bones.x >> 16) * 3; //pre-add xform offset
			bones_23 = uvec2(bones.y & 0xFFFF, bones.y >> 16) * 3;

			skin_offset += params.skin_weight_offset;

			weights = uvec2(src_bone_weights.data[skin_offset + 0], src_bone_weights.data[skin_offset + 1]);

			weights_01 = unpackUnorm2x16(weights.x);
			weights_23 = unpackUnorm2x16(weights.y);

			m += mat4(bone_transforms.data[bones_01.x], bone_transforms.data[bones_01.x + 1], bone_transforms.data[bones_01.x + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.x;
			m += mat4(bone_transforms.data[bones_01.y], bone_transforms.data[bones_01.y + 1], bone_transforms.data[bones_01.y + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_01.y;
			m += mat4(bone_transforms.data[bones_23.x], bone_transforms.data[bones_23.x + 1], bone_transforms.data[bones_23.x + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.x;
			m += mat4(bone_transforms.data[bones_23.y], bone_transforms.data[bones_23.y + 1], bone_transforms.data[bones_23.y + 2], vec4(0.0, 0.0, 0.0, 1.0)) * weights_23.y;
			if (params.keep_volume) {
				blend_bone(bone_transforms.data[bones_01.x], bone_transforms.data[bones_01.x + 1], bone_transforms.data[bones_01.x + 2], weights_01.x);
				blend_bone(bone_transforms.data[bones_01.y], bone_transforms.data[bones_01.y + 1], bone_transforms.data[bones_01.y + 2], weights_01.y);
				blend_bone(bone_transforms.data[bones_23.x], bone_transforms.data[bones_23.x + 1], bone_transforms.data[bones_23.x + 2], weights_23.x);
				blend_bone(bone_transforms.data[bones_23.y], bone_transforms.data[bones_23.y + 1], bone_transforms.data[bones_23.y + 2], weights_23.y);
			}
		}

		if (params.keep_volume) {
			m = get_blended_bone();
		}

#ifdef MATHDOT_RD_AFFINE_TANGENT_FRAME
		if (params.has_normal && params.has_tangent && !params.keep_volume) {
			float corrected_w;
			mathdot_frame_eligible = mathdot_affine_frame_sign(normal, tangent.xyz, mat3(m), tangent.w, corrected_w);
			if (mathdot_frame_eligible) {
				tangent.w = corrected_w;
			}
		}

#endif
		//reverse order because its transposed
		vertex = (vec4(vertex, 1.0) * m).xyz;
		normal = skin_normal(normal, mat3(m));
		tangent.xyz = normalize((vec4(tangent.xyz, 0.0) * m).xyz);
	}

	uint dst_offset = index * params.vertex_stride;

	uvec3 uvertex = floatBitsToUint(vertex);
	dst_vertices.data[dst_offset + 0] = uvertex.x;
	dst_vertices.data[dst_offset + 1] = uvertex.y;
	dst_vertices.data[dst_offset + 2] = uvertex.z;

	uint dst_normal = params.vertex_count * params.vertex_stride + index * params.normal_tangent_stride;

	if (params.has_normal) {
		dst_vertices.data[dst_normal] = encode_norm_to_uint_oct(normal);
		dst_normal++;
	}

	if (params.has_tangent) {
#ifdef MATHDOT_RD_AFFINE_TANGENT_FRAME
		dst_vertices.data[dst_normal] = mathdot_frame_eligible ? mathdot_encode_tang_to_uint_oct(tangent) : encode_tang_to_uint_oct(tangent);
#else
		dst_vertices.data[dst_normal] = encode_tang_to_uint_oct(tangent);
#endif
	}

#endif
}
