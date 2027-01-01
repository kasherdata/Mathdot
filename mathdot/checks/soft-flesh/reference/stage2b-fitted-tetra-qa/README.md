# Ordinary fitted P1 tetrahedral mesh, neutral pad: negative static control

**REJECT this one deterministic meshing candidate; HOLD curved native work.** No native solver, dynamics, collision, visual, timestep, GPU timing, PC, repository changes or CI. Not a rejection of all tetra meshing. No iterative tuning or re-mesh.

## One predeclared geometry setup

Source: corrected native GitHub Actions artifact18416441059 candidate standing-1 manifest, extracted actual neutral probe arrays in sibling `stage2b-q2-boundary-fit-qa/source-probes.json` (or archived folder `stage2b-q2-boundary-fit`), SHA2560971d6a2c47b707ad9180ac9b7b9ac6fee574c3411efa8ee5fa4f759d1e5bd9a. Original left dome 769 vertices, full probe cap center769,1536 triangles, actual 48-segment equator, radius=.065m. Actual source `soft_body_stage1_native.gd` blob894515daeea52221b58a5ab963828a6ffd8a0507 lines71–119. Body and rear cylinder originally merged; exact probe base polygon is not an independently proven real rigid collider.

Ordinary SciPy Delaunay, no joggled geometry, options Qbb Qc Qz Q12. A single predetermined sample: all48 original equator vertices + apex, greedily choose farthest existing source vertex (maximin Euclidean squared distance, lowest source index tie) until145 surface vertices. Add regular R/2 lattice points x,y∈[-R/2,0,R/2], z∈[0,R/2] with distance≤R−R/8, 18 points. No specialized quality mesher installed; Delaunay not guaranteed quality. Check actual determinants including zero tets, cap/rim topology, original triangle convexity limits, positive lumped mass, shape quality mean-ratio and minimum face altitude, actual surface position residual via closest triangle exact plane/edge projection and barycentric weights. All CPU float64 calculations; no interval geometry claim.

## Result and rejection

| Gate | Calculated result |
|---|---|
| Elements | 387 tetra/pad (774 for two), >606 cap |
| Volume | .9729674422 analytic (<.985), .97810663× exact original probe |
| Actual min tetra | 8 zero-volume tets; min shape quality/altitude zero |
| Min positive tetra | 1.71752e-13m³; shape quality3.76758e-5; altitude3.21302e-9m; max rest-Jacobian condition1.50085e7 |
| Other quality | p05 quality.41628, median .65428; p05 altitude5.8296mm, median10.0604mm |
| Mass | positive nodal lumped min.00017421kg, total.559624851kg; no artificial mass floor |
| Topology | 163 nodes, no unused/duplicate tets, bad face incidence0; max incident tets/node62 (legacy8 octant gather incompatible) |
| Actual support polygon | 64 planar base triangles, exact48 original rim edges, area.01323535448125374m² exact source polygon, no nonmanifold base edges |
| Original rest surface fit | max1.325377mm/RMS.613269mm, 18 vertices >1mm; equator nearest0 exactly |
| Affine P1 test | gradient max9.408e-11 on positive tets (sliver conditioning); ordinary embedded original-rest affine displacement error max.263055mm, residual transport4.93e-18m |
| Physical hull | sum tetra volume matches candidate convex hull to1.94e-16 rel. Candidate vertices within source convex hull numerical ~1.39e-17m; actual original mesh halfspaces max+13.36nm vs source hull (float faceting). No claim exact arbitrary original mesh containment. |

The 8 zero elements and positive near-slivers are a hard blocker; deleting zero elements alone does not fix condition/stability. Two zero tets lie entirely on base. Quality control intentionally reports candidate before any repair. Full-volume physical mass of the fitted smaller domain is not missing mass compensation; volume fails. Original rest source vertices are not overwritten; barycentric interpolation is nonnegative/unit-sum on each mapped triangle, but affine residual transport extrapolates and does not by itself guarantee contact or smooth visual normals. Finite holder for actual P1 base triangles: with actual physical node positions constrained inside convex polygon and hard z=0, interpolation nonnegative so face coverage follows at each endpoint (unlike signed Q2); continuous time only fixed holder/planes and linear path, not general collisions. Real separate holder and full dynamic constraints still necessary.

## Ordinary alternatives / cost

- Prior exact original radial fan: 1536 tetra/pad,3072 for two, volume .99474589 analytic, min quality.05063. Preserves original curved polyhedron but high elements, thin fan, and no timestep/collision benefit demonstrated.
- This ordinary fitted candidate: 774×4=3096 direct node-element terms for two pads vs legacy404×8=3232, superficially similar term count but >606 **element-step** budget at equal steps and severe numerical slivers; direct arithmetic, memory, adjacency and actual timestep differ. No performance claim.
- Prior rest-safe n4 ordinary fitted Q2 geometry: 80 elements823 nodes/pad, volume .998905235 analytic, original closest proximity max .186971mm. Good undeformed geometry but signed support interpolation can exceed holder during deformation, expensive full-face guard and direct 27×27 integration; no dynamic/native acceptance. P1 fitted tet avoids this specific signed interpolation but this meshing candidate fails accuracy, positivity, count and condition before simulation.
- Proper constrained quality tetra meshing / fitted polyhedron could be investigated separately only if warranted and with actual rest geometry/cost requirements; this controlled result does not establish impossible. Do not substitute a box or relax existing curved-pad gates.

## Reproduce

`OPENBLAS_NUM_THREADS=1 python tetra.py > result.json` (single deterministic mesh). `python quality_audit.py > quality-audit.json` only postprocesses saved output, no second meshing run. Source, results and per-vertex/element receipts in exact SHA256 manifest. Earlier curved studies are dependency only. No repository writes.
