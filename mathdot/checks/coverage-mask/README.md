# MathdotCoverageMask — isolated opt-in native API candidate

Base: 7df6d469a98356061a34e3b6bce1555cc23f42b9. Existing texture import, general mip generation, engine defaults and shaders are unchanged. The new static class prepares an authored 0/255 binary material mask as a linear RH Image with exact base counts and one nearest-even binary16 conversion per texel/mip. Rectangular positive PO2 dimensions (each <=4096, total <=16,777,216), including 1×N and 1×1. No recursive half rounding. Invalid input returns null.

Algorithm: validate all input bytes; base samples store 0 or 1 exactly; first reduced level counts unique base pixels; subsequent levels reduce uint32 integer counts in-place row-major. Denominator exponent increases only on axes that halve. Every dyadic mean has denominator <=2^24; conversion uses integer significand/remainder/tie parity and direct subnormal encoding. Peak counts buffer is only first reduced mip (max 4,194,304 uint32 entries for full square) and output is full RH chain. Native Image RH uses native uint16 storage; write via memcpy. CPU V8 reproduction of integer rounding and count reduction: 262,160 independent half-code binary-search reference comparisons, 192 masks and 261,900 hierarchy values, zero mismatches. This does **not** substitute for compiling/testing actual C++.

Optional shader include is pure authored PO2 repeat texelFetch helper with explicit LOD, highp intermediates, bitmask wrapping and float interpolation. It assumes valid complete RH texture, finite UV/LOD, no sRGB hint. No arbitrary shader execution, no general texture modification. Derived exact mip count assumes complete chain. Caller decides material class shading and LOD; no anisotropic/automatic material integration. Godot shader parsing/hardware still requires actual native validation of returned snippet.

## Native/GDScript tests

Build engine with Mathdot module enabled; use `--test --test-case="*[CoverageMask]*"` (or native runner's appropriate filter). New module test header is auto-discovered via modules/SCsub. Headless API:

```sh
godot --headless --path mathdot/checks/coverage-mask -s test_coverage_mask.gd
godot --headless --path mathdot/checks/coverage-mask -s test_coverage_mask.gd -- --large
```

Expected invalid-input errors are intentional. GDScript checks ClassDB, metadata, all mip bits against independent binary-search half oracle using exact units of 2^-24, rectangular dimensions, 1×4096/4096×1, random masks and tie values. Optional --large checks max-size sparse minimum subnormal at coarsest mip. API/build/actual shader tests have **not** run on this branch by the author lane (no PC/environment access).

## Prior evidence and limits

Preserve prior research under joint-material-mip-moments / frontier-mip-joint-material. The original GPU mask probe had an intentional wrong-sRGB negative-control gate failure at border center (.001464 vs .001 threshold); do not alter that threshold or claim it passed. Native Image R8 recursive rounding can drift (speckle .002612 coverage; direct radiance proxy max .00993); RH exact for 32² tested dyadic masks, but fixed-function interpolation max ~.00216 and stripe proxy .00431. Native standalone precise RH helper 4096 cases:1476 better/2620 equal/0 worse, modulo max5.04e-7, PO2 bitmask max6.62e-7. Timings for 262144 queries hardware .086ms vs modulo .124ms vs PO2 .0885ms submit/sync, not frame timing. Larger RH mips may quantize; exact mean rounded once, not universal exact representability. Material mixture scope: common normal/visibility, explicit two authored material classes, linear mask, no source_color, no arbitrary nonlinear parameters. Common roughness can use exact joint moments; separate roughness needs independent lobes/radiance. This API only returns coverage Image and helper string.

HOLD until actual engine build, native and API tests, returned shader code actual Vulkan validation, and short real game smoke. No main/default changes.
