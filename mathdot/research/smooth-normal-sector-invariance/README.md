# Smooth-normal tessellation invariance and strictly planar sector-aware Max

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual official upstream Godot 4.8.stable.official.6b1d9928d SurfaceTool.generate_normals() array receipt; **official upstream is equal face-weighted, not current Mathdot Max**. Same native GDScript call additionally evaluates current-source Max arithmetic and alternative angle model using actual native Plane/Vector3 functions on identical represented vertices. Independent CPU-double and exact-dyadic sector models. No matched Mathdot binary or lit frames, GPU, PC, asset changes, production source edits, or general default recommendation.

## Exact source and prior art

Pinned current `scene/resources/surface_tool.cpp` blob `95b9b84add3ca6eec7de531ccfc4a4c2d8f51d8e`, lines1161–1219. At1185–1190 current computes weight from cross magnitude / (squared edge lengths product), i.e. sin(corner_angle)/(product of edge lengths). Comment states tessellation does not matter and sphere normals are exact. The first claim, interpreted for arbitrary planar interior subdivisions, is false. The sphere claim is valid in mathematical setting, confirmed strongly here. Upstream official source blob `609cac4fa41483076ff85cc2b329a470d2b1f68f`, lines1158–1210, simply sums unit face normals at each corner (equal weight). Current Mathdot source differs; do not attribute Max output to actual official native SurfaceTool. Both source methods group exact positions and smoothing group, not UV seams; current docs `doc/classes/SurfaceTool.xml` `ead5653e906f057fc7550140e56fd39488264c64`, 138–144, specify generate_normals with smoothing groups but no guaranteed particular estimator or planar retriangulation invariance. This is a quality tradeoff/source-comment correction, not a documented universal API defect.

Primary literature: Nelson Max, [Weights for Computing Vertex Normals from Facet Normals](https://escholarship.org/uc/item/7657d8h3), JGT 1999, derives this estimator for sphere-inscribed polygons and discusses angle weighting's intended subdivision consistency. Grit Thürmer and Charles Wüthrich, [Computing Vertex Normals from Polygonal Facets](https://doi.org/10.1080/10867651.1998.10487487), JGT 1998, proposes corner-angle weighting. No novelty claimed for those known algorithms.

## Synthetic geometry-identical wedge counterexample

Two planar triangles OAB and OCA meet along unchanged OA. O=0,A=(s,0,0),B=(0,s,0),C=(0,s cosφ,s sinφ), φ=60/90/120°. One face OAB subdivided into OAP,ABP,BOP with strictly interior P=(ts,ts,0), t∈{.25,.1,.01,.001,.00001}; same union and boundary, no T-junction or surface shape change, all triangles consistently oriented. Angle at O in each original face exactly 90°. For smooth group common, both original normals contribute equally regardless triangulation. Subdivide only one face. Native 216 wedge cases (3 angles×3 scales .1,1,10×6 t including original0×indexed/unindexed×common/separate smooth groups). Actual triangle area sum unchanged relative to s² within2.99e−8 from native representation. Separate groups are hard-boundary controls, not merged across.

For φ90, s=1: original smooth normal points halfway between −Y and −Z. Two new O-corner triangles on XY face contribute twice its unit normal in official equal weighting, versus once XZ; native origin (0,−.44721359,−.89442718), 18.435° drift independent of t. Current Max source arithmetic instead weights total refined face ∝1/t, vs unchanged face1. At t=.001, current source model near face XY normal (~44.943° drift). Across all wedge angles/conditions:
- Actual official native equal face weighting, worst planar smooth normal drift30.000003°.
- Current Mathdot Max native-arithmetic **model** worst59.99951°.
- Corner-angle native arithmetic model **zero angular drift**. Angles of interior partition add to original corner angle, so weighting by sector angle exactly invariant on fixed planar geometry under valid nonoverlapping partition.
- Hard separate-smoothing-group controls retain their individual face normal; current Max vs angle on these controls ≤.000003°.

Independent alternatives include equal, area and angle weights; area weights sum only *incident* subtriangle area and thus can bias away from refined face (central triangle ABP no longer incident to O). No mathematical smoothing method is universally correct at a deliberate sharp edge; author would normally use separate smooth groups there. Here single group intentionally models smooth averaged normal, and same geometry should not rotate that chosen shading direction solely from triangulation if that is the desired property.

## Current Mathdot Max is strong on genuine curved surfaces

Four regular/irregular closed sphere tessellations (vary latitude and longitude spacing), each indexed and unindexed, native 8 actual SurfaceTool cases, same native represented circular/spherical geometry fed to formula models. 86 unique vertices per sphere, known smooth normal = unit position.

Across controls:
- Official native equal worst angular error10.097632° (exactly reproduced by native GDScript equal model, zero match angle across all224 cases).
- Current Mathdot Max same native arithmetic model worst .000075227°, independent CPU double worst .000077859°.
- Angle weighting worst9.648727°, equal/angle/area comparators in full summary.
- Current source Max arithmetic model in same native call uses actual Plane, Vector3 edge lengths/cross/normalization; against independent double formula discrepancy≤1.02e−5° over all cases. This is not a compiled Mathdot engine or verified GPU outcome. This is strong evidence for **retaining Max for suitable curved meshes**, not default replacing it with angle.

## Mathematical connection: inversion explains the limited invariant case

Max corner vector (consistent orientation) is (a×b)/(||a||²||b||²)=u_a×u_b, where u_q=q/||q||². If all incident planar endpoints lie on a circle through vertex O (translated origin), circle center c implies ||q||²=2c·q, hence c·u_q=1/2. Inversion maps that circle to an affine line in the facet plane. Along affine collinear points, ∑ u_i×u_{i+1}=u_first×u_last by telescoping (write u_i=u0+t_i d): each cross = (t_{i+1}−t_i) u0×d. This explains invariance of cyclic planar subdivisions and sphere-inscribed coplanar facets, but arbitrary inserted interior P need not lie on that circle. Source comment should be restricted, not extrapolated to all polygon triangulations.

## Conditional experimental hybrid: collapse only strictly certified planar sectors

For each exact vertex position and smooth group, form incident triangle fan; group only edge-connected, consistently oriented triangles with **exact dyadic coplanarity** in represented native float coordinates (Fraction arithmetic of float32 inputs, exact triple products; no approximate angular epsilon masks almost-curved faces). Adjacent triangles share one actual radial endpoint. For each connected planar sector:
- Require a valid simple nonoverlapping manifold local fan as authored/tested, a connected path of radial edges, exactly two uncanceled boundary endpoint rays, no edge used >2, edge count=radial endpoint count−1, positive summed corner angle strictly below π (implemented with1e−9 numeric margin). Same smooth group. Do not merge across incompatible author-defined seams/material chart boundaries in a future production feature; core original generates across equal position/smooth group regardless UV, candidate here models only existing keys, no UV/material per-corner restrictions tested.
- Replace the sum of individual Max sector contributions by a single Max vector using its two unchanged boundary rays, choose orientation consistent with source face. For singleton keep normal Max. If closed fan, concave/π sector, ambiguous/nonmanifold path, invalid support or numerical uncertainty, fall back to unchanged Max. Model checks path and angle, but assumes valid geometric manifold with no self-overlap; actual production must certify that geometry/provenance too. This only promises invariance to interior triangulation with same boundary rays, not added/changed boundary vertices or changed sector boundaries. Arbitrary polygon subdivision generally requires explicit angle weighting rather than this hybrid.
- Exact cyclic sector inversion identity above explains why collapsing genuinely inscribed planar sector leaves Max unchanged. Exact sphere facets that are not coplanar stay singleton Max. This is a conditional synthesis, not claim first discovery or global best estimator.

Independent CPU model on all 224 native-input fixtures: wedge origin **zero drift** for same-boundary interior split; 540 sector edge collapses across wedge fixtures, 180 unsupported/closed sectors refused to ordinary Max. Sphere128 collapses on exact coplanar sectors, none refused, worst .000077859° unchanged relative to independent raw Max. Separate hard groups respected. No actual engine implementation, no native hybrid execution, no measured speed or real-asset eligibility. Prototype pairwise exact rational adjacency expensive; practical design should hash actual radial adjacency, verify only neighbors using bounded exact orientation predicates and authored topology, and compare preprocessing overhead. An explicit angle weighting mode is simpler and stronger for generic planar polygon retriangulation; conditional sector-aware Max only if this limited geometry invariance is valuable while preserving current Max on curves.

## Reproduce and limitations

Native `qa.gd` produces actual upstream SurfaceTool arrays and same-call native arithmetic formula models (no output JSON roundtrip before computation). `analyze.py` independent CPU model and native comparison, `hybrid.py` exact dyadic sector prototype. Run:
- godot --headless --path . --script qa.gd > run.log
- python3 analyze.py run.log
- python3 hybrid.py run.log

Native-derived summaries/aggregates and selected synthetic representative arrays included. All data regenerated without external assets. Future matched Mathdot build should verify exact current Max native behavior first, compare explicit weighting options on authored meshes, tessellation, UV/smoothing/material boundaries, normals/tangents and actual lit normal-map materials; determine correctness expectations and cost. Do not silently change the current Max default or existing imports. Source comment correction and optional authored weighting/sector specialization are the supported conclusions.
