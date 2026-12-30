# SphereMesh hemisphere hard-rim normal split

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual official Godot 4.8.stable.official.6b1d9928d native procedural mesh arrays plus native ArrayMesh roundtrip of a narrow candidate on synthetic geometry. No matched Mathdot executable, rendered lit frame, GPU, game assets or production change.

## Direct source problem and controls

SphereMesh `is_hemisphere` documented as a hemisphere rather than full sphere; radius=height for regular hemisphere (`doc/classes/SphereMesh.xml`, blob `df8a69fbad1aec97821f9abf1563960188147f46`, 15–17). The hemispherical part curves down to a planar closure disc. Normals at this sharp rim cannot serve both the curved face (horizontal radial at the rim) and planar cap (straight down).

Pin `scene/resources/3d/primitive_meshes.cpp` current blob `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, upstream blob `37e424e4e294432c097eb4733cea41f558759c3d`: entire SphereMesh::create_mesh_array lines1988–2093 byte-identical through upstream/current. At 2028–2060 full-sphere latitude rows are generated. In hemisphere mode, negative y rows are clamped to y=0 and normal set (0,−1,0); others use smooth ellipsoid normals. Lines2070–2077 join all neighboring rows without a separate cap rim. Thus:
- if rings+1 is even (odd rings), the equator row retains radial horizontal normal, but is shared by planar cap triangles;
- if rings+1 is odd (even rings), first negative y row forms cap rim with downward normal, shared by the side transition triangles. No exact equator sample; largest radius contracts as part of tessellation (e.g. .866025r at rings=2). This geometric contraction is separate from the normal problem; full sphere with same latitude count also samples maximum .866025r, and no arbitrary silhouette gain is claimed here.
- The exact sign of floating cosine at nominal equator need not be relied on by a fix.

Control CylinderMesh::create_mesh_array lines1075–1210 same source in current/upstream; side vertices generated separately from cap vertices, with appropriate distinct normals. Full SphereMesh control uses analytic ellipsoid normals. No hard-edge problem there.

## Native procedural mesh array screen

72 hemispheres (rings1,2,3,4,5,6,7,8,15,16,31,32 × radial8,24 × heights .25,1,3 at radius1), 18 full-ellipsoid controls and 2 tapered-cylinder controls. Native readback surface arrays (including packed-normal decode). Analysis discards numerically degenerate triangles (cross area≤1e−10), separates planar cap triangles (all y approximately zero for hemisphere), and compares:
- cap normal against exact planar (0,−1,0);
- side against analytic ellipsoid gradient proportional to (x/r², y/h², z/r²), including horizontal normal at represented y≈0 boundary; this is a smooth intended reference for curved surface, not exact face-plane normal;
- normalized arithmetic mean of 3 vertex normals (barycentric centroid), not a rendered screen pixel. No claim actual shader samples exactly that barycentric point or that all materials use vertex normals.

| Native family | Cases | Cap centroid error >15° | Curved centroid error >15° | Worst centroid angle cap/curved |
|---|---:|---:|---:|---:|
| odd hemisphere rings |36|1056/5952|0/5952|63.2377° / .006428°|
| even hemisphere rings |36|0/5952|1088/7104|.000875° / 93.2499°|
| full ellipsoids |18|n/a|0/1968|n/a / .005799°|
| tapered cylinder |2|0/64|0/192|.000875° / .005143°|

All 72 hemispheres have shared hard rim indices; 612 shared vertices in odd set, 612 even set. 576 cap and 576 side centroid errors >45°, respectively. The large errors are not normal quantization noise, which the strong controls show at ~.006°. No observed centroid opposed its own oriented geometric face normal (not a winding/face inversion claim); the discrepancy is wrong smooth interpolated shading, most clearly on the perfectly flat cap. The curved side reference can exceed 90° on some extreme aspect-ratio rows because native interpolation contains opposing down normals; actual facet geometry differs from smooth ideal. At ordinary radius=height=1 even rings2 side max71.6767°, odd rings1 cap max61.5781°, and at rings31/32 radial24 the narrow rim still max63.2377° /63.9325° in affected domains.

## Narrow, geometry-preserving candidate verified through actual native ArrayMesh

Split only shared cap/side rim vertex IDs. Keep every triangle, position, UV1, UV2, tangent and winding by duplicating each shared vertex and redirecting only cap indices. Assign side copy horizontal radial smooth normal, cap copy −Y. Native candidate fixture uses classification by near-zero y **only for tested dimensions**; a production generator should instead classify by known latitude row/primitive construction, with explicit transition index, so zero height/very small heights or cosine rounding don't misclassify. This is not an engine patch.

24 native base/candidate pairs (rings1,2,15,16 × radial8,24 × heights .25,1,3), UV2 enabled in both. Candidate reconstructed with native ArrayMesh and read back through actual packing/decoding.
- Base 288 cap and352 side triangles >15°; corrected **zero** in both.
- Corrected max centroid angle cap .00087428°, side .006235° (normal quantization range).
- All corresponding per-index **positions, UV1, UV2 exactly equal**; triangle index count unchanged and geometry/orientation preserved because only vertex IDs substituted at same positions. Added 9 or25 vertices (radial+1, including U seam copy); no shared cap/side vertices remain. Tangent re-pack max component delta 4.4197e-5; source-level direct duplicate before normal/tangent packing could avoid the extra roundtrip quantization. Candidate normals remain orthogonal to analytic angular tangent up to decoded tangent noise (~6.5e-5 dot across original screen). Did not independently validate normal-map handedness shader; keep tangent sign and run future normal map test.
- Existing layout and artist UV charts do not change. At low rings relative vertex count increases; at high rings percentage overhead decreases. No GPU performance claim.

A geometry-correct exact hemisphere variant could insert an explicit equator row for even tessellation counts, using latitude v=.5 and UV2 corresponding formula; this would change topology/shape, and is **not** included in the verified split. Keep actual legacy tessellation for narrow normal correction, or explicitly version/opt-in the geometric enhancement after authored compatibility checks. Existing non-hemisphere and custom imported meshes unaffected in proposal.

## Reproducibility and future acceptance

`qa.gd` native procedural arrays (92 cases). `split.gd` native corrected roundtrip 24 pairs. Run both in disposable cloud project:
- godot --headless --path . --script qa.gd > original.log
- godot --headless --path . --script split.gd > split.log
- python3 analyze.py original.log
- python3 analyze-roundtrip.py split.log

All-case native-derived metrics in native-summary.json and roundtrip-summary.json; native representative raw arrays include small odd/even and controls plus corresponding roundtrip. Entire raw arrays can be regenerated from fixture (synthetic only). Future matched native source implementation should rerun same tests and extreme dimensions, all regular ring counts, both UV2 modes and actual lit captures around dome/base seam with flat and normal-mapped materials. Include tangent sign/normal mapping, asset import/bake, UV seam, front/back face culling, geometry count/winding, existing artist-authored assets. No universal assertion about actual photorealism or default recommendation before review.
