#version 460
#extension GL_EXT_ray_query : require
// Mirror reflections with ray queries. One ray per mirror pixel, one more toward the sun from what it hits.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

struct Thing {
	vec4 row0; // Rotation and scale, by rows. w: unused.
	vec4 row1;
	vec4 row2;
	vec4 color;
	uvec4 where; // First index, first vertex.
};

layout(set = 0, binding = 0) uniform accelerationStructureEXT world;
layout(set = 0, binding = 1, rgba16f) uniform image2D color_image;
layout(set = 0, binding = 2) uniform sampler2D depth_tex;
layout(set = 0, binding = 3) uniform sampler2D normal_tex;
layout(set = 0, binding = 4, std140) uniform Params {
	mat4 inv_projection;
	mat4 camera;
	vec4 sun; // Direction toward the sun, energy.
	vec4 ambient;
	vec4 background;
	vec4 options; // x: 1 traces from every surface, y: 1 shadow rays, z: strength.
} p;
layout(set = 0, binding = 5, std430) readonly buffer Things { Thing things[]; };
layout(set = 0, binding = 6, std430) readonly buffer Normals { vec4 normals[]; };
layout(set = 0, binding = 7, std430) readonly buffer Indices { uint indices[]; };

void main() {
	ivec2 size = imageSize(color_image);
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, size))) {
		return;
	}
	float depth = texelFetch(depth_tex, at, 0).r;
	if (depth <= 0.0) {
		return; // Sky.
	}
	vec4 nr = texelFetch(normal_tex, at, 0);
	float rough = (nr.a > 0.5 ? 1.0 - nr.a : nr.a) / (127.0 / 255.0);
	if (p.options.x < 0.5 && rough > 0.1) {
		return;
	}
	vec2 uv = (vec2(at) + 0.5) / vec2(size);
	vec4 v = p.inv_projection * vec4(uv * 2.0 - 1.0, depth, 1.0); // The camera's projection already has the flipped y and the reversed depth in it.
	vec3 view = v.xyz / v.w;
	vec3 n = normalize(mat3(p.camera) * normalize(nr.xyz * 2.0 - 1.0));
	vec3 pos = (p.camera * vec4(view, 1.0)).xyz;
	vec3 dir = reflect(normalize(mat3(p.camera) * view), n);

	vec3 light = p.background.rgb;
	rayQueryEXT q;
	rayQueryInitializeEXT(q, world, gl_RayFlagsOpaqueEXT, 0xFF, pos + n * 0.002, 0.0, dir, 1000.0);
	while (rayQueryProceedEXT(q)) {
	}
	if (rayQueryGetIntersectionTypeEXT(q, true) == gl_RayQueryCommittedIntersectionTriangleEXT) {
		Thing t = things[rayQueryGetIntersectionInstanceCustomIndexEXT(q, true)];
#ifdef FLAT
		light = t.color.rgb; // The safest version: one ray, one color per object, no light worked out.
#else
		uint tri = t.where.x + 3u * uint(rayQueryGetIntersectionPrimitiveIndexEXT(q, true));
		vec2 b = rayQueryGetIntersectionBarycentricsEXT(q, true);
		vec3 m = normals[t.where.y + indices[tri]].xyz * (1.0 - b.x - b.y) + normals[t.where.y + indices[tri + 1u]].xyz * b.x + normals[t.where.y + indices[tri + 2u]].xyz * b.y;
		m = normalize(vec3(dot(t.row0.xyz, m), dot(t.row1.xyz, m), dot(t.row2.xyz, m)));
		vec3 hit = pos + n * 0.002 + dir * rayQueryGetIntersectionTEXT(q, true);
		float sun = max(dot(m, p.sun.xyz), 0.0);
		if (sun > 0.0 && p.options.y > 0.5) {
			rayQueryEXT s;
			rayQueryInitializeEXT(s, world, gl_RayFlagsOpaqueEXT | gl_RayFlagsTerminateOnFirstHitEXT, 0xFF, hit + m * 0.01, 0.0, p.sun.xyz, 1000.0);
			while (rayQueryProceedEXT(s)) {
			}
			if (rayQueryGetIntersectionTypeEXT(s, true) != gl_RayQueryCommittedIntersectionNoneEXT) {
				sun = 0.0;
			}
		}
		light = t.color.rgb * (p.ambient.rgb + sun * p.sun.w);
#endif
	}
	vec4 old = imageLoad(color_image, at);
	imageStore(color_image, at, vec4(mix(old.rgb, light, p.options.z), old.a));
}
