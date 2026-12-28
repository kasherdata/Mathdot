# Actual native Jacobian IK scale witness

2026-12-28 UTC, exact Windows candidate engine SHA256 `629772FB512CA8C6A3945F1D24A078A7AC3A02653009DF0CEABA65BF8A6F5B43` (fractional coverage candidate; native Jacobian IK untouched). Synthetic 5 bones with four equal segments, target (0.7,0.2,0) or straight-inward (0.7,0,0) scaled by chain length. Deterministic true, angular_delta_limit=.2, max_iterations30, min_distance L*1e-8. Manual Skeleton3D advance and actual modification_processed signal captures before pose restore; all 12 cases signal fired, 1 or 2 signals including initial processing.

| Chain length | Off-axis normalized residual | Inward normalized residual |
|---:|---:|---:|
| .001 | .36055516 | .30000001 |
| .01 | .36055513 | .30000000 |
| .1 | .36055513 | .30000001 |
| 1 | .01061212 | .30000001 |
| 10 | .000113594 | .30000000 |
| 100 | .000000629 | .30000000 |

Small rigs did not move at all; uniform geometric scaling changes solver response despite normalized tolerance. Exact collinear inward target stalled at all scales. Source `scene/3d/jacobian_ik_3d.cpp:40–57` absolute solver length/axis squared epsilon and denominator floor, as earlier synthetic research predicts. These are synthetic native witnesses, not proof all real IK or autorig failures stem from this cause. No constraints enabled, no pole or solver changes. Parent research 720 heldout cases had 36 hybrid regressions without dual-path residual gating; no global implementation. Continue narrower optional scale normalization research; straight-chain escape requires authored bend-plane policy. Run `godot --headless --path . --script res://probe.gd --quit-after 200`. 
