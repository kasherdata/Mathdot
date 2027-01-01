# Dots fifth list: combined acceptance baseline

**Not production-accepted; do not merge into mathdot-4.8.** Base: `a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c`. This review-only snapshot includes exactly the twenty prototype directories and locomotion. Each directory tree matches its own branch byte for byte; future repairs go to the named individual branch first and are then carried into this review baseline. No existing engine source, global defaults, third-party shared shader paths, or GitHub workflow files were copied or changed.

| Module | Individual branch commit | Exact module tree | Status |
|---|---|---|---|
| mathdot_metahuman | `c986165034167f20bcb2df2d3d96060871e13934` | `2c8d443390bb5b9e5abf58a85729a7e2861a3151` | Native C++ module; linked acceptance pending |
| mathdot_living_faces | `ae1bb21acfc6f1fa5a7d2e087af00b89d8c7388d` | `432af7d8a393b2f1b72e6836a49509629339945c` | Native C++ module; linked acceptance pending |
| mathdot_crowds | `70089e7f3d9c719dcd812f1fdbaab4e5fd44901e` | `08a18ef46312430d705cf441a2407f707f0acea4` | Native C++ module; linked acceptance pending |
| mathdot_physical_bodies | `2583bfae7d4108e69295a00b40561d1d258c1a62` | `c731695ab33aefa404c1d1457e32e6b9cdf423a7` | GDScript addon; see decision below |
| mathdot_hands | `bd6c7fd2e32db8cb752756cc355b172cdf17af28` | `2f39c0f36daf1a31171911face3b82bed887c87b` | Native C++ module; linked acceptance pending |
| mathdot_hair_motion | `f3cbc85d908ece8b31455b0cc8a280fab9f014aa` | `8bc920aa8af09cc1a5ff825c615e7ade2d00cf4d` | GDScript addon; see decision below |
| mathdot_masonry | `06d5f4f6d8a753cadf405e2fe155c33733eee25d` | `7405396fdc077757565061551d7d9924c24e0cba` | GDScript addon; see decision below |
| mathdot_set_dressing | `a1639f8f08ae78e14e3c7f94ea02e7edc5e38205` | `989900e69766668fd9be5927c381b86d51e9dfde` | Native C++ module; linked acceptance pending |
| mathdot_meadows | `86fbca637e4de3c315b1af7e12ade93ec0cae490` | `161b82292a13ef05ca91d4628d5aab9ff4c1e141` | Native C++ module; linked acceptance pending |
| mathdot_forests | `0dd2c8d40723a48ffbbdc8f954f1fff77642f38b` | `57f63b75b47742fae5855c5714ee28dc5413c871` | Native C++ module; linked acceptance pending |
| mathdot_natural_ground | `01edbb9d8eb35193a68602bd39a6665ac311ece7` | `1b6ba85b562a77352f4bb56463a424773880d5ca` | GDScript addon; see decision below |
| mathdot_drifts | `2289fa5070ec79ff9187d65c61dbf31f164ad706` | `1cc86f997e13857d3834e9e994c44d95dafbbb7c` | Native C++ module; linked acceptance pending |
| mathdot_living_air | `84dbc737ff7e09177cbd485f18f0bb25b04aee99` | `4461689ec3a1fc9cdd4e958136fbf0bc7d4acfa6` | Native C++ module; linked acceptance pending |
| mathdot_small_life | `b0558abe8332253e3687cbdb506e3a2821e65f07` | `008650864e023e58239c30484bb120041c514251` | Native C++ module; linked acceptance pending |
| mathdot_spells | `9f3ecf151a93ccf5df2e9d19d9c0efbe826604a5` | `d7ddfcc51989b85af463c62cdb9c2004c8245083` | Native C++ module; linked acceptance pending |
| mathdot_impacts | `c0f1ab507dc3c4eef35d289aae6b252ad992a957` | `c6475bbdb96d4f60a1f3e0e6915510ffb8870918` | Native C++ module; linked acceptance pending |
| mathdot_surface_liquids | `dc6ba7fd01577fe1ecfe8e2a5e768e74d795ea3e` | `63cafffb0419ade76b78a27568152ed8741b4ea0` | Native C++ module; linked acceptance pending |
| mathdot_destruction | `683f80ebed91907f0ea5477ac6918b47318b72a1` | `9497a9e446e5f93760b39958ca2c3c1c6e725439` | Native C++ module; linked acceptance pending |
| mathdot_cinematics | `d50069b47850701a873d2845bef3768456306c6a` | `9f2198f3cee6e5c0bc41007634bf2fa6f44a3f7d` | Native C++ module; linked acceptance pending |
| mathdot_windows | `fd1d12ec7e451498d12dc82b4197c20c0b9b8e28` | `153b9528fcd1f94fe4c212a46569e98e14836a2b` | Native C++ module; linked acceptance pending |
| mathdot_locomotion | `897589a68efa275537faa3b7bb55bf9e95e51910` | `cac363a61749dbc4af807ad0862b56b62a7a71a2` | Native C++ module; linked acceptance pending |

## Which addons really need C++?
- **Masonry and natural ground:** static editor baking/authoring, not runtime per-frame work. Keep the GDScript tools unless measured editor usability or scale justifies native kernels; no native class is necessary merely to render their baked Mesh resources. Validate actual editor save/reload/undo and Forward+ scene rendering.
- **Physical bodies:** current script configures native Jolt collision and native skeleton simulation. Keep editor rig setup and game-authored animation orchestration as script unless profiling identifies a real bottleneck; consider native only for costly repeated per-bone runtime work. No global physics setting change.
- **Hair motion:** fixed-step solver currently runs while playing; 50 accent strands took 13.35 ms per tick in measured script solver-only test. Native batched solver/worker or compute path required before larger grooms. Target 200 representative guides under 0.5 ms CPU, must measure actual runtime and collision limits; no claim yet.
- The other sixteen fourth-list modules have native C++ registration and build files; locomotion is also native. None is marked linked or production-ready here.

## Acceptance sequence

1. Build the actual combined native editor, run engine tests and per-module native paths (no `--reference` fallback). Record warnings, failures, ClassDB registration and editor documentation. Compare the same empty scene with an unchanged main editor.
2. Run the same real Forward+ renderer for the paired views at 14 m, close up and in motion; software Vulkan provides image evidence, not GPU speed.
3. Follow the individual repair order and shared showcase licensing and size requirements. Record actual failures and residual faults. Windows D3D12/Vulkan hardware validation remains separate.

At this checkpoint, only the directory provenance check has been run. Individual source/core/headless results remain as documented on each original branch; combined build and native acceptance are OPEN.

## Hosted native acceptance: passed on 2027-01-01

Exact combined commit 0251ca65ed9d22751b36e8f7abb61cafc7266ef4, [run 53112532877](https://github.com/kasherdata/Mathdot/actions/runs/53112532877), verified artifact 18392620599 SHA256 078fb978d651f48aba3abc553c61ef2b1c064544607c3ba4447be5ff417bd028. All 72 planned steps PASS; all19 native ClassDB gates and 4 script-only fixture paths verified without reference fallback. Full engine doctest1703 passed/0 fail/3 skipped, 2,746,320 assertions passed; native crowd12165 checks/0fail async start40 end51 pending=false dropped=0. Earlier failures were test-fixture invocation and async wall wait, corrected independently. No individual module visual quality, empty-scene A/B cost or hardware speed claim. Job3 ordinary public showcase added under modules/mathdot_dots_showcase/demo; next run captures actual ordinary baseline before feature repairs. Empty scene and Windows/D3D12 validation remain open.
