# Actual native fractional alpha mip workload — RESEARCH only

Run date: 2026-12-28 UTC. Native Windows editor executable SHA256 `117A70138ABE788EC09711670046F0A026786432806276E01980355C8373864D` (disposable combined coverage/triangle test build, expected original image path; not a clean main rebuild or GPU render). Same engine Image code `core/io/image.cpp:2034–2104` and `:4901–4903` recursively averages R8; RH conversion and generation were measured through actual `Image.convert(FORMAT_RH)` and `generate_mipmaps()`. Candidate is a separate CPU oracle, not native code.

## Eligibility negative
Read-only scan of anonymous private test game **loose image files**: 353 material/texture files, 305 eligible power-of-two shapes, zero mixed strict 0/255 bands. Four VFX files eligible shapes, zero strict binary bands. 77 UI images, 14 eligible shapes, 11 with 33 strict binary RGB bands but fractional alpha; these are grayscale UI artwork, NOT verified authored binary material-coverage masks. No embedded model textures or engine-generated resources scanned. Thus full Forward+ binary-material hook remains HOLD, not an appropriate automatic change to the game. See [design](../joint-material-mip-moments/FORWARD_PLUS_HOOK_DESIGN.md).

## Fractional scalar alpha results
The 11 eligible anonymous RGBA icons/links yielded 595,968 base alpha bytes and 198,653 reduced mip texels. We compare direct exact integer sum/(255 * number of source texels) rounded once to nearest-even binary16 against actual native R8 and recursively generated RH. All candidates and comparisons checked via exact integer distances to adjacent half codes, and R8 compared at exact normalized byte values.

| Scope | direct RH RMSE | native recursive RH RMSE | native recursive R8 RMSE |
|---|---:|---:|---:|
| Base | 0.000011888 | 0.000025915 | 0 (exact byte) |
| Reduced levels | 0.000022874 | 0.000063896 | 0.000309167 |

Reduced level max errors .000243183 / .000968903 / .003979013 respectively. Direct half vs native RH: 7,170 better / 191,483 equal / 0 worse on reduced levels; 4,037 better / 591,931 equal / 0 worse base. All 11 inputs lower reduced-level RMSE than recursive RH. R8 remains genuinely better on 2,381 reduced texels (direct RH wins 8,252, equals 188,020) and exact at base; RH doubles R8 storage. No general performance/visual quality claim, no automatic UI material replacement. Alpha scalar reconstruction does not implement premultiplied RGB/alpha or alpha-test topology semantics. No renderer, engine, or game code modified.

## Reproduction
For a caller-owned set of RGBA images, create a disposable output directory containing the included `project.godot` and `probe.gd`. Run `python audit.py <image root> <output dir> prepare` (requires Pillow); then `godot --headless --path <output dir> --script res://probe.gd`; then `python audit.py <image root> <output dir> analyze`. The input selection is explicitly all RGB channels binary with non-binary alpha and eligible PO2 dimensions. `inventory.py` reports generic aggregate counts for one or more caller-chosen local asset roots. The preparation writes private raw alpha and generated mip bytes to that **local disposable directory** — **never commit those raw bytes or manifest**. Only anonymous aggregate outputs belong in this public research repo. `anonymous_results.json` has aggregate metrics without filenames, images, paths, or assets. Different image sets naturally give different values.
