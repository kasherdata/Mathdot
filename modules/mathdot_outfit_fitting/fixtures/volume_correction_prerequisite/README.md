# Constrained volume prerequisite: no accepted mesh yet

Actual five original opaque mannequin rest JSONs from the existing Stage2A generator, same 3,618 vertices and 7,232 clockwise triangles per mesh. NumPy 2.3.5 / SciPy 1.17.0. Unconstrained ordinary Delaunay is not a valid volume mesh of the body: original boundary facets lost and convex-hull volume greatly exceeds original signed volume.

| Body | Tetrahedra | Original boundary triangles retained/7232 | Hull volume/original | Zero determinant tets |
|---|---:|---:|---:|---:|
| A | 23626 | 243 | 3.5500 | 3 |
| B | 24129 | 221 | 3.6697 | 3 |
| C | 24032 | 271 | 3.5245 | 5 |
| D | 23719 | 254 | 3.4166 | 2 |
| E | 23926 | 232 | 3.6048 | 3 |

All 315 semantic bone centerline samples (21 named bones × 3 samples t=.25,.5,.75 × five bodies) independently lie strictly inside the original closed surface; signed solid-angle winding −1. Minimum true surface distances A–E 11.410/11.507/11.735/11.453/11.398mm. This is an inside-anchor feasibility check, not yet an embedding certificate.

Installed libgmsh.so.4.13 using documented Gmsh 4.13.1 C API discrete surface→volume, original tags and clockwise-to-CCW input, MeshOnlyEmpty. A_base actual Gmsh outcome `No elements in volume 1`, ierr1, zero output. Subsequent B/C/D/E library busy refusals with zero output are NOT independent meshing failures. Stop, no retuning or boundary remesh. No new deformation, no heldout tuning, no PC.

Exact reproduction scripts: Delaunay/anchors blob14fa5516a3103264b9592d56900543ff3efe45df SHA256 9bd4396b156ec7861b145eac8dd8ff191b6a931abcc537e22a814724ce403473; Gmsh attempt blob8075147dd3a2268beec86bf28c28f81a25eddc54 SHA256 be71b3a6d5d4338960a1289ae4500bce35417a0ef8a021ceaaddff59d68932d8. Both fetched byte-exact.

Next legitimate constrained mesher (not installed here) TetGen documented [Y boundary preservation](https://www.wias-berlin.de/software/tetgen/switches.Y.html) and [switches](https://www.wias-berlin.de/software/tetgen/1.5/doc/manual/manual005.html), candidate -pYMz exact discrete surface, strict original boundary order/coordinates/faces, positive determinants, volume and anchor embedding verification, refuse bad shape quality. Do not discard hull cells by centroid to fake a constrained mesh. Ordinary published physically based rigging and IPC contact-aware rest-to-target correction are separate future stages. Existing 42/50 exact posed body clears unchanged; all five deep crouches fail.
