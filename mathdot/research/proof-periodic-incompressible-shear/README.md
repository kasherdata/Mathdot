# Volume-preserving periodic shear advection (HOLD general; authored visual specialist)

Source inspiration: OpenAI Math family 376, [official selected Lean scope](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/376.md), selected [BalancedBoxRouting.lean lines 65–92](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/BalancedBoxRouting.lean#L65-L92), challenge contains sorry. This statement concerns smooth compactly supported divergence-free flow routing finite disjoint rational boxes by positive diagonal determinant-one affine maps, not the other finite-computation claims. A prescribed exact map and incompressibility are useful motifs; no theorem proof verification and no use of its construction. The independent algorithm here is established splitting integration, not original proof mathematics. Fourth order uses Yoshida's symmetric composition (1990).

## Model and work

Author chooses an autonomous periodic velocity field on the 3-torus: u=(a sin(y+φ₁), b sin(z+φ₂), c sin(x+φ₃)). Each one-coordinate shear has simple exact time map: x←x+h a sin(y+φ₁), and cyclic counterparts. Each has triangular Jacobian and determinant one for any real h, so any composition is exactly volume-preserving in exact arithmetic. Strang symmetric x-half,y-half,z-full,y-half,x-half is second order, reversible. Yoshida fourth order composes such steps with coefficients w,1−2w,w, w=1/(2−∛2), including negative intermediate time. Adjacent x shears merge when other coordinates and coefficients remain unchanged, resulting in 4n+1 and 12n+1 sine evaluations across n complete autonomous steps; if exposing each frame or adding time-dependent fields, do not assume cross-frame fusion. No collision, forces, velocity norm clamp, changing profile or source/sink, gravity, drag, arbitrary turbulent flow, calibrated fluid or atmosphere. A volume-preserved wrong trajectory is still wrong; exact determinant not an accuracy guarantee.

Source anchor: current Mathdot `scene/resources/particle_process_material.cpp` blob 39f0a6833f31c7fc8fcd45577d8e3c8e4d1a3ff9 lines 1202–1240 does velocity mixing with normalized noise, optional velocity limit, and position addition using final velocity. That has very different semantics. This is NOT a replacement for that material or a Godot default optimization. Candidate is a separately authored custom visual particle field where a designer explicitly values incompressible reversible motion; no physics or engine behavior changed.

## Reproduce

`node probe.mjs 12345 > seed-a.json` and `node probe.mjs 81859 > seed-b.json`. Two seeds, 6 families including one exact shear, 64 positions each, 3 budgets (60,120,240 sines), 4 baselines/options plus fourth-order composition, 11520 final trajectories, 2880 central-difference local Jacobian determinant checks. Reference RK4 2048 and 4096 steps agree within 1e-7 per fixture (not a certified integral, finite floating-point reference). Compare Euler, midpoint RK2, RK4 at same upper sine budget. Sine counts are not GPU clock timing. All methods run same T=1, unwrapped internal positions, wrapped output distance; reversibility checked by backward integration with same method. Det approximation finite differences h=1e-5 can itself lose accuracy in strongly stretched regimes; exact-real determinant proof is separate.

At budget120 across two seeds, RMS position:
|field|split2 (117 calls)|midpoint (120)|split4 (109)|RK4 (120)|
|---|---:|---:|---:|---:|
|mild|2.81e−5|6.46e−5|7.02e−7|4.70e−8|
|balanced|7.90e−4|2.08e−3|1.79e−4|1.35e−5|
|anisotropic|1.47e−4|3.19e−4|2.64e−6|8.33e−7|
|rapid|.1618|.6404|.8235|.0407|
|opposing|.00259|.00629|.00115|.0000954|

Split2/4 volume finite differences are approx 1e−10 to 1e−9 in ordinary cases, rapid 1.53e−6 / 2.48e−6; midpoint rapid .234, RK4 rapid .0132. Forward-reverse split max ~2.5e−13 on rapid controls; RK4 ~.133. Strong RK4 wins **all nontrivial position RMS** at this budget; rapid fourth-order split actually worsens split2 (large negative composition substeps), despite exact-real conservation. No broad win and no practical finite accuracy/adaptive guard established. Single shear all methods agree to reference. Retain only if user explicitly wants exact-real volume preservation/rewind of a periodic authored model at sufficient integration rate; no implementation recommendation before GPU timing/finite-precision & frame-level semantics. 
