# Static compressed-position seam receipt and integer-lattice alternatives (HOLD production)

Actual cloud upstream Godot 4.8 packed-position reproduction plus current Mathdot source and public raw glTF numerical model. No engine/main/board/ledger/PC edits. Distinct from UV quantization, tangent frames, LOD deformation seams and triangle raycast cracks. CPU geometry mismatch, not observed GPU crack pixels.

## Source and mathematical technique

Fresh Mathdot rendering_server.cpp current blob 39fcb95bacd14b47c6214f93ac1649346d545b6e changed elsewhere since review base 2d19cc1ad9dba91e749861890afaf864251eeff7 (b4f610c7f3c4cb4a9f05a2ae2c21e8e59ae39d79), but exact relevant blocks lines354–367 AABB compute,462–478 position-only compressed,517–526 vertex+frame compressed,1448–1457 CPU decode byte-identical to both review base and upstream official Godot source commit 6b1d9928daae3867beddb1110a99468b4b09cf34 (upstream rendering_server.cpp 9883103dfdb91a976acadb3ffbe04eb85d592e40). Per surface compute origin=min, size=max-min clamped to SMALL_VEC3 (native flat-axis observed1e−5), pack q=trunc(clamp((x−origin)/size×65535,0,65535)), uncompress x'=origin+size×q/65535. Same authored seam vertex can land on different lattices in neighboring surfaces. Pre-compression F32 input losses cannot be recovered.

Current forward_clustered/render_forward_clustered.cpp c81df527047daf392f6e786eddb7ea2c8e8ea76e lines989–1005 supplies per-surface compressed AABB; scene_forward_clustered.glsl d001bd4c55423da97066524ae892c890f3f6e7e7 line739 reconstructs vertex with same affine expression. CPU decode tested, actual GPU FMA/UNORM/raster not. Mesh.xml 93201ce2e13d27368fd8b473a0f9e84e9a9f9c68 compression flag bundles pos/norm/tangent/UV. modules/gltf/gltf_document.cpp 43b67c65b9a012782096439007d79837a35645c7 lines1549–1551 initially marks each primitive compressed; 1919–1931 disables forced-off/2D/missing POSITION or NORMAL/morph/skin,1933–1961 indices/generates tangents and disables invalid orthogonality. Raw glTF numerical model is not proof native importer will actually compress an asset.

Source-only proof-technique context: public [constantterm/gln Surface/FillingIncidence.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Surface/FillingIncidence.lean) blob 8e31b7ea690d3688dba70fc63196778e3c36d035, lines81–101 integer position/quotient/remainder and injection; prior Compression/Diagonal integer residual agreement is modulo, which is NOT geometric equality. This motivates exact integer representation/quotient conditions instead of float guessing. Elementary Diophantine lattice intersection independently derived; no novel CRT claim, no Lean execution or proof verification.

## Actual native cloud upstream fixture

Run godot --headless --path . --script seam.gd using included project.godot. Installed official Godot4.8 hash above, actual ArrayMesh.add_surface_from_arrays and surface_get_arrays CPU decode; raw packed bytes and AABB in native-results.json. Nine adjacent triangulated curved strips (pairs) with six exact shared source vertices. Vary scale, origin and valid distant same-surface triangles; explicit position-only compression, no artist assets. Three modes: full F32, independent native surface compression, common AABB experimentally forced by adding two unreferenced group-extreme vertices to each surface. Latter is control only, not production proposal. Source model reproduces all 702 source vertex decoded positions across 27 actual cases exactly with reported bounds. Gap proxy: stable right−left endpoint differences averaged and projected perpendicular to source seam segment, not exact rasterized visibility.

| scenario | native max seam | transverse midpoint | geometry impact | common range |
|---|---:|---:|---|---|
| ordinary 1m strip |15.20µm|8.27µm|no collapse|exact seam |
| +20m distant triangle |.319mm|.225mm|no collapse|exact seam |
| +100m distant triangle |1.550mm|.995mm|no collapse|exact seam |
| .05m strip +1km triangle |14.999mm|8.544mm|max area change35.6%|exact seam, area39.0% |
| .005m strip +1km triangle |2.400mm|1.510mm|all10 right strip triangles collapse|exact seam, both20 collapse |
| 10km local origin +100m outlier |1.953mm|1.371mm|no collapse|exact seam |
| 1e6m local origin |0|0|no extra collapse|represented source F32 only |

F32 exact represented seams and area in all cases. Tiny/outlier geometry intentionally adversarial; not production frequency. No actual current Mathdot executable or GPU. Physics may use other geometry; no collision claim.

## Mathematical alternatives and strong ordinary comparators

Detect suspected authored seams from exact same endpoint positions on oppositely directed paired boundary edges across surfaces; preserve UV, normals, indices and materials. Ambiguous >2/same-directed edges refused. Coincident unrelated shells/overlaps can still match, so require explicit authored seam provenance. Different transforms, skin/morph/LOD or changing positions refuse static assumptions.

Exact ideal per-axis two-domain equality:
s_A i − s_B j = 65535(o_B−o_A).
Represent finite F32 origin,size,coordinate exactly as integers in units2^-149. Extended gcd gives rational coincidence iff gcd(s_A,s_B) divides RHS; all solutions parameterized by shifts (i+s_B/g·t,j+s_A/g·t), constrain both 0..65535, choose nearest to original exact coordinate. More than two domains not CRT-solved. Actual F32 decode rounds independently: ideal match alone insufficient, ideal absence can still have matching rounded outputs. Strong direct search ±128 codes around nearest per surface, intersect actual modeled decoded pairs (separate-rounded F32 mul+add and alternate one-rounded multiply-add), require both variants coincide within per-axis budgets .0001/.001/.01 local units. Bounded search can refuse feasible solutions outside cap, never claim impossibility beyond exact rational subset. Require all seam vertices align and full triangles remain proper: no collapse/source-relative cross reversal, max relative area distortion≤5%, max displacement≤sqrt(3)×budget. These are F64 numerical geometry screens, not exact arbitrary triangle predicates. Conventional nearest UNORM reduces but does not remove seams; full F32 exact strongest fallback.

Axiswise domain union: start each surface's own AABB, for each axis merge groups only at identified mismatching seam coordinates, recompute axis extent then recheck all seams until no mismatch. Each merge strictly reduces number of connected groups, at most3(S−1) merges; this preserves exact seams under the modeled arithmetic when domains/code identical or outputs happen to coincide. Not a proof globally minimal range or actual hardware. Full shared range negative above; axiswise union still inflates extents up to172,416× synthetic and collapses all20 thin control triangles. Current AABB metadata used for decode/bounds; changing it can bloat culling. Separate tight bounds/new decoder domain would require ABI/design, not proposed without evidence. 

Practical receipt: where authored seam and geometry fail a chosen world-space quality budget, prefer existing full-precision mode for affected connected surface component (one compressed neighbor can still crack). Preserve untouched surfaces and ordinary assets. No vertex welding/snapping needed. Current bundled compression flag means disabling affects UV/tangent too: position-only8→12B; typical pos+TBN12→20B, each UV4→8B, ~12B/vertex extra with one UV before other attrs/alignment. Isolated small component may be worth cost; actual GPU/VRAM unmeasured. 

## Public reality check and limitations

Khronos VirtualCity raw glTF f22bcd136646433d8ab49555770c58b9fb6cc2c0, BIN a4b159ddde26c19b4a0f61faa7a7254066968f08. [3DRT special testing license](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/LICENSES/LicenseRef-3DRT-Testing.txt) permits glTF loader/import testing only and forbids model/texture redistribution or commercial deployment without license. No asset data/coordinates in repo; aggregate findings, hashes and local regeneration code only. Raw model 135 meshes,115 single,20 multi-primitive,17 static multi with 729 exact opposite shared boundary edges/727 endpoint groups. Three multi no exact pairs;22 ambiguous edges not admitted. Largest local mismatch .04983 **not meters**: apply actual public node linear transforms, most modeled world gaps3.4–14.5µm, one eight-surface104-vertex mesh index6 reaches1.055mm (local .002742 × scale≈.385). Shared full/axis union for mesh6 increases max local displacement .00404→.00753 (world approx1.55→2.90mm) despite seam equality. 2,181 axes: exact two-domain CRT candidates802 (others include unsupported multi-domain), both decode checks and local±.001 tolerance96; direct bounded search145 axes, only12/727 full vertices, **no complete seam group**. Local±.0001 direct65 axes, zero whole vertices. Axiswise union all detected pairs equal in model but max extent inflation12.66× public. Raw local budgets not meters. MorphStressTest two primitives explicit deform refusal. 
Public actual loader minimal subset with original raw positions/normals/UV/indices and distinct placeholder materials was prepared for testing, but cloud scratch approval/run pending then canceled without bypass, no files written. Therefore no claim native loader compresses raw public mesh6. Future loader script unexecuted, only optional authorized source input, no asset distributed. Original material textures omitted; actual importer tangent validity/compression flags must be verified. 

Disposition HOLD production: concrete static ArrayMesh packed-position discrepancy reproduced actual upstream native, source equivalence verified. Prefer explicit asset diagnostics and selective F32 if matched native and real scenes show visible gap; common range and CRT/local snapping not universal winners. No blanket compression replacement, source edits, or actual GPU/collision claim. 

Reproduction:
- godot --headless --path . --script seam.gd
- node lattice-model.cjs native-results.json
- node public-check.cjs /local/original/VirtualCity.gltf /local/original/MorphStressTest.gltf
- Future unexecuted loader validation only with authorized originals: node make-public-fixture.cjs /local/original/VirtualCity.gltf 6 > public_subset.gltf; godot --headless --path . --script public-loader.gd.
Scripts read local originals only, no network fetch.
