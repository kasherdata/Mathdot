
# Homogeneous near-plane adjustment without reconstructing far distance (review only)

Actual Mathdot `core/math/projection.cpp` blob8f68d3bf6e18c2534cab6c92b85634064cd92ef2, L96–103 adjust_perspective_znear calls get_z_far (L516–521), then -(far+near)/(far-near) and -2 near far/(far-near). Standard perspective constructor L364–389 and off-axis frustum L476–506 store canonical negative-z-forward projection, clip NDC depth -1 near/+1 far before depth correction. Renderer call-site `servers/rendering/renderer_rd/cluster_builder_rd.cpp` blob1df4b6054d56cc5267340dcb636586ffd548d963 L415–429 sets near=.0001 for perspective cluster build prior to depth correction. Important: builder separately stores z_far and passes inv_z_far and z_far (L455,L562); adjusting finite matrix alone **does not establish clustered renderer correctness with represented infinite far**. No cluster behavior/rendering tested.

Source documentation Projection.perspective_znear_adjusted requires perspective projection. For ordinary valid F32 inputs with very large finite requested far/near ratio, rounded A=-1 means original stored matrix actually represents infinite far. get_z_far returns infinity, legacy adjustment produces NaN coefficients although a finite adjusted represented infinite-far matrix exists. It cannot recover original intended finite far from information no longer stored.

## Math
For standard perspective with z-face coeff A=col2.z≤-1, B=col3.z<0, col2.w=-1, col3.w=0, depth d=-camera_z gives clip z/w=-A+B/d. Thus far is B/(A+1) if k=A+1≠0, infinite if k=0. New near n>0 before depth correction; after eliminating far:
D=B-n*k,
A' = -(B+n*k)/D,
B' = -2*n*B/D.
For k=0 gives -1 and -2*n. Strong equivalent reciprocal-far ratio r=n*k/B, A'=-(1+r)/(1-r), B'=-2*n/(1-r); strong direct F64 far extraction with explicit infinite-far branch also works. This is simple projective algebra, not new theorem.

Additional actual primary FLT screen [Y-chart dehomogenization](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_WeierstrassProjModel_exists_yChartAway_equiv_coordinateRing.lean#L849-L883): commutative ring projective Weierstrass homogeneous localization at Y identifies affine polynomial quotient and maps each degree homogeneous class by eval(X,1,Z); exact chart/denominator selection idea, no numerical implication. Recent FLT45 selected actual modules, not proof verification. Prior Z-chart source already reviewed; not counted again.

Narrow candidate (standalone GDScript wrapper actual native old Projection path first): if old output z/w columns finite, preserve **all bits**. If nonfinite, only accept canonical standard perspective with finite stored fields, x/y axis projection positive and no skew in z-facing planes, off-axis x/y offsets allowed, -2^25≤A≤-1, B<0, exact new n positive and D<0 (represented far greater than new near). A bound derives conventional positive distinct F32 near/far construction ratio, ensures k has at most26 bits and n*k fits exact F64 product; no arbitrary world cutoff. Compute widened alternative, require finite packed result; otherwise preserve original legacy bits (not reinterpret invalid input). No reverse-Z, orthographic, arbitrary skew, unsupported nonfinite input or F64 build change. This candidate is explicitly F32; do not infer F64 exponent range proof from F32. Strong always-widen methods included as controls, but changing finite ordinary results would break desired compatibility. No absolute precision threshold dispatch.

## Actual headless validation
```sh
python3 generate.py
godot --headless --path . -s run.gd
python3 analyze.py > results.json
python3 timing_input.py
g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math timing.cpp -o timing
./timing
```
Actual official Godot4.8 6b1d9928daae3867beddb1110a99468b4b09cf34 and existing cloud Mathdot edf98d6e890c844dd0e39c70e69ca526d1ce80a8 returned identical receipts row-for-row. Candidate is GDScript scalar-F64 wrapper around native Projection property assignments, not patched engine. 2,114 cases (ordinary, long/cluster range, close planes, huge/tiny, manual, invalid/reversed/ortho/skew), 1,898 eligible,216 refused preserving legacy (including equal/past far, zero/negative/nonfinite new near, invalid matrix). Independent Python exact Fraction on stored F32 A,B,n and nearest-even output coefficients. Eligible 746 nonfinite old adjustments corrected, incl 702 represented infinite far and44 finite represented far overflow; all remaining1,152 preserved legacy ordinary bits. Always homogeneous/direct/reciprocal methods each zero observed exact coefficient disagreements over1,898. Guarded retains500 finite legacy bit discrepancies vs exact (intentional parity). No other matrix component changed in eligible paths. Actual cluster-like input A=-1,B=-.062648788, n=.0001: legacy both NaN, recovered A=-1,B≈-.0002, but original requested finite far unrecoverable and separate cluster z_far still infinite. Invalid/unsupported legacy result may remain nonfinite; that is preservation by design, not robustness guarantee.

Cases hash55a99502a2ab015c1c840bc03944408e0895570dfbfb1319ddc2abd049b5fb11; full official receipt SHA256462eac5c96f438df28f819ffea2e05cb58f8321511c57dfd66ff5c25e9a9d6ac, Mathdot287ac1dca25584feabaed046fb11e0c24274fb9908f002a46030eef64c3e4f7f. Generator/native fixture and independent summary supplied; receipts regenerated rather than committing 1.4MB each. 

Isolated C++ arithmetic benchmark 1.5M ordinary calls×7 rotating repeats; optimistic scalar-only narrow fallback check (full matrix checks only on fallback not measured). Medians legacy22.4ms,narrow34.6ms,homogeneous22.8ms,direct23.4ms,reciprocal24.1ms. Candidate narrow check overhead ~8ns/call here, not a speed improvement or whole-renderer benchmark; full matrix fallback and actual call frequency not measured. A cheaper prospective source path might repair k=0 at existing far extraction (702/746), but would not catch remaining finite overflow. No runtime implementation.
**Decision:** narrow F32 represented-matrix correctness candidate for matched engine review only; strong conventional alternatives equal accuracy. Preserve existing finite ordinary and invalid behavior, no broad projection change. Separate cluster z_far handling must be investigated before rendering claim. No PC, production source, or default change.
