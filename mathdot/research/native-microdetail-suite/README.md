# Fixed synthetic microdetail QA suite

This is a local-only regression runner for eight previously published Mathdot experiments. It does not modify engine source, set renderer options, launch a service, or accept arbitrary scripts. It copies known source files into fresh isolated temporary working directories and compares the fresh results to the checked-in deterministic reference reports. Node and Godot executables must be chosen by a trusted local operator. Run only from a trusted checkout.

## Run

With Python 3.11+, Node and a local Godot/Mathdot editor binary:

```sh
# From mathdot/research/native-microdetail-suite:
python3 run.py --godot /path/to/trusted/godot --node node
```

The runner resolves the known research sibling directories relative to its own path. A development staging layout with adjacent `mathdot-main-research/mathdot/research` is also supported. It never runs an arbitrary caller-selected project, script, or case. All eight cases execute sequentially; each has a 120-second limit. Temporary results are retained at the printed output path; each case has stdout/stderr logs, structured results, source file hashes, and its own private HOME/XDG/TMP directories. `summary.json` contains executable SHA256s, each case's status and runtime, and aggregate outcome. A failed required case yields nonzero exit. Timing fields are sanity-checked, not compared as deterministic numbers.

| Group | Scientific check |
|---|---|
| Phase footprint | 2,400 seeded phase samples; exact affine result, reference agreement and zero bound violations |
| Slope covariance | 9 groups × 16,000 trials; positive semidefinite covariance and Monte Carlo relative agreement |
| Spectral mip LOD | 4,950,099 grid points; covariance identities, Jensen consistency and exact interpolation endpoints |
| Joint material mip | 6 held-out material families; positive/finite valid sample rates, deterministic comparative RMS/temporal/peak results |
| Tiny filter | 2,880 tiny-footprint samples; point-limit guard, finite values, demonstrated collapsed-footprint cases |
| Bounded hybrid | 1,200 phase samples; route coverage and certificate checks, including fallback at high curvature |
| Native reference | 81 Godot checks, shader resource/scene loading and reflected uniforms, analytic-vs-dense-reference math |
| Native capped hybrid | 189 Godot checks, shader resource reflection, accepted/declined paths and dense reference math |

Independent gate predicates are evaluated as well as complete reference JSON comparison (strict shape and exact integer outcomes; floating tolerance of 1e-6 relative or 2e-11 absolute). Each run includes negative controls that perturb the deterministic result shape and scientific invariant for every case, and reject missing/duplicate native output. They are validator tests, not additional rendering experiments. Do not regenerate golden reports to make a failure pass; investigate first.

## Scope

CPU synthetic experiments and *native shader resource loading/reflection and GDScript arithmetic only*. Neither headless fixture renders a frame or executes a driver shader; this suite cannot verify actual visual output, GPU timing, precision, temporal stability in production scenes, or universal image improvements. Real-GPU visual validation remains separately documented in each fixture's README. The CPU benchmark results demonstrate only their stated authored distributions. No new performance or fidelity claims arise from a replay passing.

## Matched binary replay

Two fresh isolated runs using local Mathdot SHA256 `97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881` passed all 8 required groups. First run: 21.955 s (20 initial negative controls). Final runner: 21.836 s, 36 negative controls, including separate rejection of scientifically invalid data in each gate; native 81 + 189 checks, zero errors. See `results-matched-summary.json` for the final runtime, executable and source hashes. These timings are local wall-clock measurements and not GPU performance measurements.
