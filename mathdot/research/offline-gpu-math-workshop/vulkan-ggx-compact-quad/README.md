# Compact quadrature plan: actual Vulkan validation

**Passed numerical gate, proposed optional compact offline bake mode.** No engine runtime settings changed. Expanded [original verified quadrature](../vulkan-ggx-transformed-quad/README.md) remains the high-accuracy reference and can be preferable for heavily reused resident inputs.

The previous plan stored all 235,213 outer nodes in CPU64-prepared FP32 buffers (7,565,160 input bytes). New CPU64 plan stores 12,020 panel bounds and 133 shared GL records (233,856 bytes; 96.91% smaller, 32.35x less), then evaluates outer nodes on GPU. Each panel stores lo, highGap=π/2−hi, delta=hi−lo, zero. Gauss record stores t,w,z=sin²(πt/2), zbar=cos²(πt/2), outerWeight=wπ/2 sin(πt), padding. Reconstruct y=lo+delta*z and gap=highGap+delta*zbar separately via FMA; evaluate sin/cos using the smaller angle. This avoids cancellation/incorrect sign near π/2. Example true cos(y)=2.5e-10; rounded absolute y gives −4.371e-8; stable gap computes +2.5e-10. Integrated naive control also has valid error but skips260 nodes versus19; do not overstate global accuracy improvement.

## Reproduction

Copy prepared unchanged finite_ref64.bin and converged_ref64.bin from the original project (SHA256 456D75F4F1CAF4A1E1BD516FF67D7AEDABDB45A407A773D8891F2C1E61CC1369 and 764BCCC563D6E58E95B5AC22B25C915A8154A02A4CB1A0635277C120A9493506). Or regenerate with the exact original scripts. Use this folder as a fresh Godot project, run `python prepare_compact.py <folder>`, `node emulate_compact.mjs <folder>`; fixed input count, range, contiguous panel and reused GL table validation, endpoint controls. Then:
```
godot --path <folder> --rendering-method forward_plus --rendering-driver vulkan --resolution 320x180 --audio-driver Dummy --script res://pilot.gd
```
The fixed 1165 workgroups produce one FP32 pair per case. Both modes use the same 4,624,601 geometric evaluation cap, same original verified 1024 grid +24+117 stress, same converged oracle. Compare with previous script after copying output to ggx-quad-run3.bin. See results.json for complete records and actual compact output base64.

The first shortened JS verifier incorrectly used d>0 with fractional division in its host-side binary tree, yielding NaN results disguised as JSON null; excluded and fixed to d>=1 plus explicit finite checks (GPU shader integer loop was unaffected). Native run and fixed emulator both pass. This is why independent reference and strict finite checks matter.

## Actual GPU and timings

Radeon RX9060XT Vulkan 1.4.367, same engine 74658CD7..., 3 paired A/B launches, four exact repeats per mode each, both exit0 no diagnostics; outputs by mode byte-identical across launches. Compact hash 40C4F0282EFF0C3B46648475E89216BD417CD9610D00C1EC3B8AC2B83FCD8180. Root's fixed binary emulator true max2.8584e-7, actual GPU max3.6095e-7 and max finite3.6099e-7. Original actual max true3.4578e-7. Compact mean true per-case8.405e-8 vs original3.624e-8; still all <1e-6. Compact beats old compensated 32768 1019/1024 grid entries; five exceptions at very small errors, unlike expanded 1024/1024. All 1024 beat old compensated 2048/8192. **Accuracy tradeoff, not an absolute universal winner.** Keep both methods.

| metric | expanded | compact |
|---|---:|---:|
| input buffer bytes | 7,565,160 | 233,856 |
| CPU plan prep (previous same PC, excl CPU reference) | 365.87ms | 11.82ms |
| paired validation median | 77.98ms | 6.07ms |
| paired device setup median (incl validation/upload) | 197.87ms | 113.57ms |
| paired full process wall median (already prepared) | 1090.44ms | 1011.94ms |
| paired warm dispatch+readback median | .205ms | .212ms |

Plan file write ~1.96ms vs previous7.24ms. Native per-mode GPU timing wall only, not FPS or GPU event. Full process includes engine startup; true cold engine still dominates once plan is cheap. Warm cost is close/slightly slower, full cold pipeline improved substantially. CPU64 native 4-thread previously ~12.75ms from prepared data, so one-off CPU remains better if only the numbers are needed and no engine opened. For repeated bakes on resident GPU or larger tables, measure variants, target vendor parity, quantization/texture formats and actual material rendering before production asset change. Research tool only, no arbitrary GPU execution.
