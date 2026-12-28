# Character Focus: bounded actual-GPU acceptance

Research only. Original Character Focus laboratory pinned at cf87cc5e430ed753b7dd57c3cb75e9f2fb7304c2, path ../character-focus, controller blob 3794a363e84c7f2e60bb459ec459742703c8bcb3 copied exactly; the old seven native CPU tests and 3×3600 simulated frames did not measure a real GPU. This sibling adds an automated fixture without changing the engine or original demo.

Run with a real GPU (not --headless), from the checkout root:

    godot --path mathdot/research/frontier-rendering-labs/character-focus-gpu-acceptance --rendering-method forward_plus --rendering-driver vulkan --script res://test.gd > focus_gpu.log 2>&1

Use a pinned Mathdot executable and record its exact commit/hash, driver/GPU, display size/scaling, OS, and any validation errors. The script sets 544×224 window, uncapped FPS and requests disabled vsync; do not run concurrently with other GPU workload for the timing comparison. Run three independent repetitions. The fixture contains no downloaded/game assets, network calls, game saves, editor imports, or engine settings changes.

## Visual gate

Fixed 256×192 output, 1× and 2× native bilinear 3D scaling; static same-camera reference rendered at actual 1024×768, native 1× (not unsupported 4× scaling). 8 camera x offsets, same scene per pair. CPU 4×4 box average after screenshot RGB sRGB-to-linear conversion; screenshots are post-render/display, so this is an independent supersampled **display-space proxy** rather than exact engine pre-tonemap radiance. Comparison uses interior ROIs only. Orthographic camera, no TAA/MSAA/screen AA. Procedural panel is an intentionally aliasing sinusoidal positive control; other panel is real authored RGB tangent-space normal texture with generated normal mipmaps, proper StandardMaterial3D lighting and no specular. Normal-map disabled control verifies lighting is actually altered, not just flat colour.

Locked checks: reference RMS contrast >.025 procedural/>.005 normal; actual normal map on/off RMS >.005; 2× procedural linear screenshot RMSE ≤85% of 1×, normal-map error ≤110% of baseline; procedural phase-to-phase residual versus reference also emitted (diagnostic, not a hard gate). If normal-map improvement is not present, report the actual ratio and do not claim improvement. No threshold tuning to convert failure into success. If a renderer color-space or reference issue is demonstrated, revise the fixture independently and preserve original failure.

Internal depth: a red opaque quad in front of overlapping green opaque quad, reverse submission order. Every phase and fixed scale must show red at overlapping center and exposed green above it. Root window displays the viewport at exact 1:1 opaque size; root screenshot sample lattice must match portrait screenshot to 3/255 per channel. This verifies separate opaque UI panel composition only, **not** world-space compositing, screen-space depth transfer, translucency, hair, reactive masks, motion vector/history or shadows across separate worlds.

## GPU and adaptive gate

Fixed comparison, two background mesh loads (80 / 320 shadowed spheres), alternating order 1×, 2×, 2×, 1×. Each stage 36 settled frames and 60 measured frames; report per-viewport GPU timestamps separately, sum, median/p95/max, over 16.667ms count. Actual native per-viewport GPU timing only; missing/nonfinite/zero records are refused, no wall/CPU fallback. A sum of timestamped per-view durations is a **controller cost proxy**, not a frame-present or wall GPU critical-path duration; no graphics-device profiling trace or power measurement. GPU results can be stale/delayed; adaptive measurements are deliberately fed to original budget in observed order. Do not infer pipeline latency from them. Compare repeated medians and quantify range; don't claim speedup from pixel counts alone.

Original controller, same 240-frame 80→320→80 load and camera jump, OFF vs forced2× vs AUTO, record levels and costs; AUTO must reset to 1× at cut; invalid timing fails the fixture and controller resets. It is possible that all loads fit in budget or that no enhancement fits; report that honestly, do not assert dynamic headroom/timing benefit without actual timings. This scene only exercises a bounded separate viewport; not photorealism, learned super-resolution, synthesized anatomy or production integration.

Machine-readable lines: FOCUS_VISUAL with all 16 pairs (eight phases each baseline and enhanced), aggregate error ratios and motion residual; FOCUS_FIXED_GPU 8 rows; FOCUS_ADAPTIVE_GPU 3 rows; FOCUS_RESULT with failure strings and missing count; exit 0 only if all explicit gates pass. No actual GPU execution has been performed by the fixture author.

Source/API references at pinned base: doc/classes/Viewport.xml (bilinear scaling >1 is supersampling), servers/rendering/renderer_viewport.cpp (internal size multiply lines 249–250; scale clamped .1–2 lines1119–1123; timestamp capture344,775), doc/classes/RenderingServer.xml (GPU time per viewport). The original laboratory README provides literature references and limitations.
