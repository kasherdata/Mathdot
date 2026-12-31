# Windows native validation: MathdotLocalDiffusion (explicit opt-in class)

Review source exact commit e9d22abdfc28f21a4a4ffdf0d1d40a70fa23cbb2. Eight local files (engine code, docs/test header and GDScript fixture) verified Git blob hash before native build; no unrelated source or user game modifications. Build Windows x86_64 editor SCons MSVC14.5, 28.89s incremental, executable SHA256 20886d61aa428da5183b92f39e4bdfc67ce3fea247b6d10e6e8e28e204b0772d (hex capitalization immaterial). This compiled ordinary editor does not enable native doctest runner; the C++ header tests are provided but not run in this exact build. Actual headless ClassDB GDScript fixture: **688 checks, zero failures**. Includes local point/cluster, forced global PCG, dense, dispersed, high degree budget, stiff, zero-weight bridge, zero RHS, malformed and invalid reconfigure, strict failure; returns no partial solution. No renderer/physics/scene changes.

## Actual API topology tests

Independently exercised configured ClassDB API on the same 15 graph shapes as [standalone C++ benchmark](../native-local-diffusion-benchmark). Exact same squared graph structure, new six seeded RHS cases per family, seven families, four alternating timed pairs; 2,520 pairs pass. Each successful solve independently checked fresh residual in GDScript, difference to tighter native forced PCG (tolerance 1e-9), reported conservative bound<=1e-4. Configure separately, timings include GDScript/native packing/conversion, allocations, support checking, repeated residual audit and fallback. Twelve anonymized actual prop/creature topology components (196..6451 vertices) and three synthetic grids to65536, synthetic scalar RHS and weights; no raw private geometry or identifiers.

| family | local accepted | p50 speed ratio min/median/max |
|---|---:|---:|
| point | 90/90 | 1.67 / 1.94 / 2.50 |
| cluster | 90/90 | 1.63 / 2.35 / 3.52 |
| distributed | 0/90 | .90 / 1.00 / 1.02 |
| dense | 0/90 | .98 / 1.00 / 1.06 |
| stiff | 0/90 | .95 / .99 / 1.00 |
| cluster12 | 0/90 | .98 / 1.00 / 1.02 |
| sparse8 | 1/90 | .95 / .97 / 1.00 |

Sparse8 accepted one localized-by-hop case with valid bound; not a general performance advantage, slight fallback overhead. No regression to existing solver behavior because class is never called implicitly. Worst actual point/cluster error .00009412/.00009174 vs .0001 requested. No universal timing guarantee. Native API speed includes packing and more conservative error audit, so smaller gains than standalone 2–7×; do not conflate.

## Independent exact-rational oracle

160 new small positive symmetric synthetic systems: Python Fraction Gaussian elimination of exact binary64 input values, actual ClassDB solution written with full precision JSON, compare exact rational maximum error against returned binary64 bound, verify no success outside tolerance. 101/128 PCG cases accepted (moderate/wide-shared-scale/mixed-sign 96/96, extreme 5/32); 27 unsupported/uncertain extreme cases explicitly refused without partial solution; no exact bound violations. 32 fresh sparse point/cluster accepted local and matched exact rational bound (worst error .00008512/.00008699 and reported max bound .00009427/.00009412). All 133 successful results satisfied exact bound; no guarantee outside documented magnitude/arithmetic/graph domain. Source and aggregate tests included. Finite rounding assumptions type IEEE binary64, nearest rounding, no unsafe fast math; reject unsupported or unresolved.

## Real-game smoke

Four actual Windows Vulkan game launches: previous warped-DGF engine baseline vs new opt-in class build, default settings, two isolated scenes, 360 measured frames each = 1,440 frames. All completed, no errors, same pre-existing SSR deprecation warning. High-load scene phase medians previous6.71/7.38/7.32ms vs new6.69/7.38/7.31ms; town3.37/3.35/3.32 vs3.37/3.35/3.32, no performance regression claim beyond smoke. Original user game untouched; temporary configuration restored byte-exact. No private raw images included. 

Recommendation: explicit configured class is a useful optional local scalar attribute smoothing tool and no existing default is changed. Do not automatically route arbitrary mesh/rig/physics data; validate input positive graph, invoke explicitly, handle refusal and return quality. Runtime operation does not guarantee speed on larger or scattered edit and does not establish rig accuracy alone. Keep previous renderer settings unchanged (warped opt-in, F82 opt-in); no MMCP or external control expansion.
