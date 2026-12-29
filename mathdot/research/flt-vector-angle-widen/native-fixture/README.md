
# Native cloud angle baseline and standalone widened candidate

Companion to review/flt-vector-angle-widen commit6bf46850e336ab95feea373ec519d395e0e92244. No engine/core change; no user PC.

Reproduce in this directory:
```sh
python3 generate.py
g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math probe.cpp -o probe
./probe > cpp.log
godot --headless --path . -s run.gd > godot.log 2>&1
```

Actual cloud official Godot 4.8 stable hash6b1d9928daae3867beddb1110a99468b4b09cf34, executable SHA256 282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a. C++ compiler GCC14.2.0 Debian; isolated C++ formula only, not matched modified Mathdot build. cases.csv reproducibly generated 14383 lines including eight unsupported controls, SHA256 b2a3bd614e146596bc665caf26a33e97593154ad0d49b08fc157fe874e835a86. Python integer reference independently decodes stored float32 values and exact cross/dot numerators, then uses double hypot/atan2 and one f32 rounding. Not certified correctly rounded transcendental. No GPU.

Native baseline: 14,375 eligible stored finite nonzero float32 vector pairs, 2,125 invalid, 5,411 further finite >2e−6 rad wrong, 7,756 finite non-bit-identical. Ordinary 1,600 cases: no threshold errors, max 2.38e−7. C++ source transcription exactly matches native per-family counts and maxima within print precision; all eight control bit patterns match. Guarded widening: zero observed oracle disagreements, NaN/nonfinite, threshold failures in eligible. Strong widened hypot equally accurate, strong F32 power-of-two scale no threshold failures but some rounding differences. Unsupported zero, signed zeros, infinity and NaN routed through legacy unchanged (including unusual finite legacy result for inf inputs and angle π for signed-zero direction; this is behavior preservation, not meaningful geometric claim). No absolute magnitude dispatch threshold. Signed angle and double-precision build untouched.

Ordinary workload median 7 rotating measurements, 1.6M calls each: legacy44.774ms, guard+widen52.124ms (+16.4% isolated latency), scaled126.491ms, widened hypot56.904ms. Shared cloud CPU scheduling variability substantial, no whole-engine performance forecast. The numerical correction is not a speed win. 

Potential future narrow source review (not a patch): in `Vector3::angle_to` only, compile-time float32 branch; check `is_finite()` and exact nonzero for both vectors, convert each component before product, evaluate double cross and double dot, call double sqrt/atan2 then cast once. Otherwise execute existing body verbatim. Double build and signed angle unchanged. Keep zero/nonfinite behavior and no arbitrary near-zero cutoff. Actual matched Mathdot build/test, native compiler flags (FTZ/DAZ, fast-math/contraction), ordinary workload impact and review required before integration. Based on correctness evidence, isolated candidate worth code review, not automatically enabled.
