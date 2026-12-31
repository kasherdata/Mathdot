# Spatial pages for static opaque MultiMeshes (experimental)

An opt-in, application-layer helper, not a renderer modification or a default
setting. A conventional uniform grid groups instance origins into cells and
splits each cell into chunks with bounded population. Each chunk is one ordinary
MultiMeshInstance3D with a conservative custom AABB. Godot performs normal
object culling. No per-frame script, no instance dropping.

## Usage

Copy the helper script into the application, and preload it:

```gdscript
const Pages = preload("res://spatial_pages.gd")

func add_rocks(mesh: Mesh, ids: PackedInt64Array, transforms: Array[Transform3D]):
    var result = Pages.plan(mesh.get_aabb(), ids, transforms, 64.0, 0.5, 256, true, true)
    if not result.ok:
        push_warning(result.error)
        return # Keep the original batch instead; no partial result.
    var page_root = Pages.instantiate(mesh, result)
    if page_root != null:
        add_child(page_root)
```

Argument order: mesh AABB, unique caller-owned signed 64-bit logical IDs, 3D
transforms, positive cell side length, nonnegative maximum displacement, page
population cap, caller static assertion, caller opaque assertion.
A page root is detached until the caller adds it to the scene. All child page
nodes are at identity relative to this root; the shader displacement bound is
in that common coordinate space, not after parent/world transformation.
Remove the original unsplit batch only after successful construction.
For a valid empty set, the plan and container are empty.

For every ID, result.locations[id] = Vector2i(page_index, instance_index).
Sort order is lexicographic signed cell coordinates, then ascending logical
ID in the cell. Reordering input records cannot alter the layout. Membership
changes can alter page or slot indices; the stable identity is the logical ID,
not the renderer slot or INSTANCE_ID. Input arrays are not modified.

## Bounds

For each output axis, an affine transform maps the box's independent intervals
to the interval equal to origin plus the sum of each term's min/max. This
works for rotations, signed scales, nonuniform scales and shear, including
singular transforms. Transform coefficients are quantized to the same float32
format as the MultiMesh buffer before bounds are calculated. Scalar interval
accumulation is double precision; a magnitude-scaled guard plus a nonzero
absolute slack account for float32 arithmetic and union reconstruction in the
supported coordinate range. The AABB is expanded in every axis by the
caller-declared displacement, so it also covers displacement of Euclidean
length no greater than that value. The page AABB is the union of its
transformed bounds, with additional union slack. It is never a fixed cell box.

Supported mesh position/size, affine coefficients, origin and displacement
magnitudes are bounded by 1e12; cell side from 0.0001 to 1e12, absolute cell
index at most 1e8, and population cap 1–65536. Reject non-finite or out-of-range
input and duplicate IDs before constructing any page resources. The helper
does not promise precise rendering at immense coordinates; world-space
floating-point behavior remains Godot's responsibility.

## When NOT to use it

- Dynamic/teleporting/moving instances, or shader displacement not bounded by
  the caller. Rebuild explicitly if membership or geometry changes; never move
  an instance outside its planned bounds. The static flag is caller-provided;
  this helper cannot inspect arbitrary application state.
- Transparency, order-sensitive effects, shaders depending on INSTANCE_ID or
  single-batch custom data, per-instance color/custom data (not supported by
  this first helper), or objects relying on the original batch's lighting
  semantics. The opaque flag is a caller assertion; no shader classifier.
- A huge mesh spanning many cells, huge displacement, close-up views covering
  most of the batch, or sparse cells. The page population cap does not cap
  physical extent. Neighboring pages may overlap.
- A large number of tiny pages, especially one instance per page, can lose
  instancing benefits. Retain the original MultiMesh if measured frame time
  regresses. Godot's separate per-object light limits, shadow/pass selection,
  visibility, LOD, GI and occlusion may change with regrouping. Validate actual
  game settings before adoption.

This is a candidate for terrain clutter, rocks and opaque static foliage where
large batches span independently visible regions, not a general replacement
for existing batching. Visible-page count is a proxy for batch submissions,
not hardware draw calls; individual surfaces/passes can generate additional
calls. No GPU speed claim.

References (public Godot MIT source and conventional geometry):
- [Godot MultiMesh docs](https://docs.godotengine.org/en/stable/classes/class_multimesh.html)
- [Godot MultiMesh optimization](https://docs.godotengine.org/en/stable/tutorials/performance/using_multimesh.html)
- [Godot Camera3D get_frustum](https://docs.godotengine.org/en/stable/classes/class_camera3d.html#class-camera3d-method-get-frustum)
- [Godot Transform3D AABB transform implementation](https://github.com/godotengine/godot/blob/master/core/math/transform_3d.h)
- Arvo, Transforming Axis-Aligned Bounding Boxes, Graphics Gems (1990).
