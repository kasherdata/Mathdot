# Automatic support provenance plan (read-only design)

Stage2A linked native prototype is running on exact commit9a5bc142...;
its explicit neutral plane recipe is deliberate, not an automatic game-rig
feature. The independent voxel plane gate (see STAGE1_SUPPORT_REFINEMENT_LIMITS)
refused many real planes and admitted curved supports. Don't infer exact
continuous geometry merely from finite voxel labels or near-skin distance.

Exact native source (unchanged mathdot_flesh_body.cpp blob080244b2…): L581–611
creates analytic segment primitives; L51–57 is distance to a clamped segment
(capsule), L636–697 core test currently discards provenance. L710–742 sums
core-held stiffness, L745–775 adds held stiffness/mass to cage points;
L1045–65 sorts. These are source-defined algorithmic supports, not proof of
physical anatomy. Several other predicates depend on discrete shell labels,
conditional depth or slice data. No exact plane/cylinder chart can be assumed
for those; refuse automatic glide rather than silently guess. Existing firm
predicate remains unchanged.

Possible next implementation, subject to actual Stage2A results: retain a
CPU-side `CorePrimitive` table (kind, stable owner and endpoint IDs, exact rest
front-space parameters and chart domain) and preserve unique source-derived
eligible held stiffness per coarse cell/point. Evaluate all applicable support
predicates, not just first-return winner. Mixed/unknown/firm contributions
refuse or later keep their separate restoring force; only verified structural
contribution reducible. Stable primitive keys independent of cage resolution
for exact coarse/fine agreement. No allocation/changed scalar expression for
glide0. Lateral finite-segment capsule has cylinder side with radial projection
and spherical caps; admit only compatible unique lateral domain to initial
curved chart, no axis/cap/rim. Source segment endpoints must co-move with
owner, not assume distal joint rigid. Competing exact primitives' signed
1-Lipschitz clearance over the *entire travel neighborhood* can certify
separation; unsupported voxel predicate absence is not inferred from samples.

Existing global .12m displacement cap is larger than many generated capsule
radii; previous safe chart condition L<rho0 thus refuses most ordinary cores.
Do not pretend a chord bound supplies intrinsic travel, or a half-cell rest
footprint margin supplies safe long planar slide. Need a separate physical
support domain and joint constraints before general admission. Estimate local
normal thickness from actual oriented closed rest triangles (unique ray hit,
ordinary BVH/triangle intersection, retain face+barycentric witness; reject
open, multi-hit or grazing ambiguity), not nearest skin alone or heuristic
sampled depth. One ray is local, not whole-neighborhood certified thickness.
No additional user control beyond the existing glide property; explicit
neutral metadata remains temporary diagnostic authoring. General support,
curved chart and exact interface constraints still future and test-gated.
