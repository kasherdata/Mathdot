# Closed-triangle incidence reference: shared vertex/edge misses (HOLD)

An offline numerical research fixture, not a replacement ray, picker, collision or engine API. Primary literature: [Woop, Benthin & Wald, 2013](https://jcgt.org/published/0002/01/05/) (watertight ray/triangle intersection); [Shewchuk, 1997](https://www.cs.cmu.edu/~quake/robust.html) (adaptive robust predicates). The shearing baseline in this experiment is a naive double implementation, not a faithful implementation of the paper.

`core/math/geometry_3d.h` in Mathdot 7b3003cc, lines 44–85, uses ordinary floating-point Möller–Trumbore with barycentric divisions and a near-parallel test. The exact reference evaluates signed integer plane/halfspace incidences for closed triangles, forward ray parameter > 1e-5, and exact represented integer coordinates; it does not reproduce every engine near-parallel threshold or return-point rounding detail. A common dyadic scaling 2^-20 puts the corpus in ordinary scene-sized coordinates while preserving exact representability and t. Directions are not normalized; this matches the function arithmetic but normalized-direction edge cases need separate evaluation.

Commands (Node.js and Godot 4.8, in this disposable research project):
```
node exact-integer-reference.js
node exact-integer-reference.js --cases > cases.json
godot --headless --path . --script witness.gd
godot --headless --path . --script native_corpus.gd
```
`witness.gd` reports native outputs on two independently exact t=2 shared-vertex pairs, not a passing correctness test for the current engine.

Actual native results on official Godot 4.8 stable 6b1d9928d, Mathdot stable 89525fc and review alpha/quaternion single-precision candidate (engine version 82bad602 plus exact ten candidate source paths): all three returned null for both triangles of both explicit witnesses. Exact determinant normalized magnitudes 0.20439 and 0.25388, nowhere near parallel. Independent exact integer oracle on 45,000 queries; native 18,000 true shared-boundary intersections missed 8,638, and 2,525 of 9,000 adjacent pairs both missed; perturbed set 50 false misses/181 false hits (18,000, 4,519 positives), ordinary set no discrepancies (9,000, 1,072 positives). Identical native results in all three binaries.

Standalone arithmetic models independently rerun: float32 identical to native, ordinary double still 6,505 missing boundary intersections and 1,644 paired misses; naive double shearing 3,732 and 811. Filtered scalar triple product with exact integer fallback matched all 45,000 oracle classifications, with 27,004 fallbacks across the corpus. This is a deliberately adversarial integer corpus, not incidence frequency in ordinary games. Candidate only boolean result; no arbitrary fractional exact dyadic representation, return-point tolerance compatibility, rigorous floating-point filter proof, native performance, or real game/visual integration yet. HOLD replacement. Explore opt-in offline/editor mesh inspection with adaptive exact dyadic predicates if the remaining gates are satisfied; retain old API semantics. No engine source changed.
