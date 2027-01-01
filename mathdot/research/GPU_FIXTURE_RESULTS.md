# Results of the graphics card fixtures

Run on 2026-12-29 on Windows with an AMD Radeon RX 9060 XT, Vulkan 1.4.367, Mobile renderer, engine at be48cb01. Every fixture ran once, one after another, on a copy of its folder:

```
godot --path <copy> --rendering-method mobile --rendering-driver vulkan --script res://run.gd
```

These are experiments on their own. None of them is part of the engine, so a failure here says nothing about Mathdot itself.

| Fixture | Result |
| --- | --- |
| affine-chart-skinning-differential | pass, 1,662 checks. Run `build_fixture.py` first, its input file isn't in the repository |
| authored-angular-critical-fresnel | pass |
| authored-slab-internal-reflection | pass |
| best-fit-normal-filtering | pass |
| focus-centered-physical-dof | pass |
| ltc-raw-spherical-edge | pass |
| reflection-probe-box-exit | pass |
| squared-distance-variance-guard | pass, also the 4-bit guard |
| ssr-cone-nested-mip | pass |
| offline-gpu-math-workshop/periodic-edt-voronoi | pass, also 512x8192 and 8192x512 |
| anisotropic-ggx-half-product | **fail**. All rescued rows are right (largest error 4.7e-7), but 49 of 121 ordinary rows are infinite in half precision on this card, where the CPU model expected finite numbers |
| bilinear-pom-first-root | **fail**. 110 first roots and the count of solved rays (213 instead of 216, and 210 instead of 213) differ from the CPU reference |
| stable-hg-sky-phase | **fail**. 37 lookups in the half-float table miss by up to a factor of 1.86, and 25 point rows differ from the reference |

The three that fail stay on hold. [FAILED_RESULTS.md](FAILED_RESULTS.md) says what went wrong in each. `bc5-joint-normal-quality` needs its own preparation and was not run.
