# Quantitative paired real GPU microdetail fixture

Local fixed experiments; tested on AMD Radeon RX 9060 XT Vulkan 1.4.367 Forward+, native editor Windows SHA 74658cd7925cbb0f5ed38fe40aca701550cf2e45ba40654b6f925186f08132c0 (d58d013 plus tested LTC2 includes). Run from trusted checkout:

```powershell
python mathdot/research/native-gpu-paired-fixtures/run.py --godot D:/Projects/Mathdot/bin/godot.windows.editor.x86_64.console.exe
```

Two known, hash-pinned original fixture sources staged in isolated fresh temporary directories. Only deterministic phase in place of TIME, forced mode branch, and a calibration ramp are inserted in copied shaders. Left/right duplicated UV mapping and derivative scaling remain unchanged. Captures of three deterministic phases per three cases (18 paired images plus two calibration images), actual GPU adapter/driver, compare 72 corresponding locations per frame against independent composite four-point Gauss reference (8/16 subdivisions micro; 20/32 capped). RGB color conversion calibrated in the actual render pipeline against palette ramp, not claiming exact linear radiance. Report root result file preserves all raw per-frame summaries. No arbitrary user projects or scripts. Fixed frame cap and subprocess timeout. Output if successful means rendered; review numerical and timing flags independently.

| Case | Baseline raw RGB RMS | Variant raw RGB RMS | Baseline temporal residual RMS | Variant temporal residual RMS |
|---|---:|---:|---:|---:|
| Micro point curved | .152931 | .000559 | .128533 | .000782 |
| Micro 16 midpoint affine | .003177 | .000605 | .003093 | .000805 |
| Micro 16 midpoint curved | .003391 | .000559 | .003270 | .000782 |
| Capped flat | .000849 | .000849 | .001017 | .001017 |
| Capped moderate | .001715 | .001015 | .001959 | .001283 |
| Capped high curvature | .003653 | .003549 | .003430 | .003304 |

Aggregate sqrt(mean per-frame squared RMS), 72 positions ×9 frames each. Temporal numbers only two specified phase increments per case, not a production temporal anti-alias benchmark. All sampled shader color predictions within three 8-bit levels (max .00381); no observed accepted raw red envelope flags (includes 3/255 color slack, not a FP32 formal proof). Capped accepts 216/216 flat,204/216 moderate,75/216 high; fallback handles remaining. High-curvature dense references differ by up to 4.04e-5; no unsupported strict convergence guarantee.

Actual viewport-wide GPU timestamp medians from forced baseline/variant A/B/A/B, 60 warmup +120 positive samples/block; no readbacks within measured intervals. Micro approximately 30–32µs/viewport for 16-sample curved vs four local averages; comparable at coarse timer resolution, not a proven speed gain. Capped moderate baseline first ~80µs and second ~49µs vs variant ~60/61µs; clock/workload variation makes performance ambiguous. **HOLD** default/throughput claims. More repeated random-order paired runs/resolution scales, idle device monitoring, full-scene material visual tests, and independent physical reference needed. Broad quality or game frame-time improvement is not established.

`results-windows.json` is the actual run. All logs were clean. This is a synthetic authored phase scalar/filtering test, not reconstruction of arbitrary texture detail; headless tests alone are insufficient.