# Ordinary gameplay-size gemstone native baseline — STOP/HOLD extra shader

Owner requested ordinary game rendering first at actual gameplay sizes, stop if difference is invisible or cost not justified. **Decision: no additional optical shader candidate.** Actual ordinary native scene/source ready, but graphical Forward+ capture blocked by isolated cloud display socket limitation. Independent game-size CPU optical comparisons support HOLD expensive short internal paths; 8px differences tiny and 16–32 benefit not consistent for cheap one/two exits. No close-up as acceptance, no native rendered image or GPU FPS claim, no owner PC, no production engine or prior relief work.

## Actual native baseline
Original faceted prior virtual cut geometry from research 94bb5a8c8160d73ffba0482666b2709b686202b8: 76 real triangles (228 flat-normal vertices), no mesh simplification. Physical synthetic jewelry display with gold ring settings, dark coarse cloth, opaque backdrop stripes, same camera/lights/HDR panorama for all ordinary modes. Perspective 1280×720, vertical FOV55°, 3 world units from center, gem diameters nominal1.74,3.47,6.94,10.4,13.9 cm if unit=m. Typical 1–3cm jewelry at 3m is about2–7px at720p; larger pendants or closer views16–32px; 4px explicit tiny control. Godot native camera unproject of actual mesh vertices at frame0 extents:
- 4 target actual4.002×3.900 pixels
- 8 target actual7.902×7.800
- 16 target actual15.691×15.599
- 24 target actual23.366×23.399
- 32 target actual30.928×31.198
Four actual native camera/gem/light pose updates per mode, rotated cut apparent widths change (e.g. final32 target width24.659 height29.087), same geometry and poses for all. These are **native projected geometry extents, not raster pixel coverage**.

Material baselines:
1. glossy ordinary tuned dielectric (roughness .055, specular1, colored high gloss)
2. strong ordinary stylized metallic gloss (.82 metallic, .045 roughness, specular1)
3. native StandardMaterial3D screen refraction .025 strength
4. native StandardMaterial3D screen refraction .07 strength
5. simple direct screen refraction + one panorama reflection Schlick mix (ordinary explanatory baseline, not additional candidate; no internal face trace)
6. unshaded geometric mask with scene props hidden for device pixel-footprint check.

Same actual HDR panorama generated in native scene, directional lights move, background pattern and opaque setting identical. Native standard screen refraction only includes opaque backing by Godot's documented behavior. Not a calibrated gemstone shader or arbitrary transparent overlap solution. Ordinary shader mode uses trivial single screen read + environment lookup and no face loops, output needs actual native graphical evaluation; headless dummy does not verify native GPU shader compile/render. No promoted extra candidate.

All six modes actual native Godot4.8 official 6b1d9928d constructed headless exit0, parser final check succeeded, 24 native pose/geometry extent records (4 each). Reproduced after cloud scratch reconnect and logs archived. Device strings empty on headless even though method label forward_plus, no actual device. Cut JSON and Python generator both archived.

## Why stop
Prior actual high-res internal optical CPU reference and expensive path atlas negative 1f8e740e22a8f6b2694953275bf0350c828beb27 already on record. Independent Tao gameplay-size branch 4f6c7780aac30d4ef75abf987f0fb598ebfe2ff7: actual1:1 8/16/32px CPU sheet, ordinary glossy beats short internal paths frontal, one-interface worse; proxy first exits often wrong (56–85%), near-invisible at8px, dense reference sparkle not reproduced by cheap selected short exits. Independent perf CPU study reports some mounted16–32px improvement only with three internal steps + heuristic directional tail, itself approx198–246 plane interactions per fragment; two-step loses, 8px difference tiny, not cheap. No actual native unzoomed evidence of benefit, no justification to add a new candidate in this turn. Strong ordinary native baseline should be tried on target graphics first. User stop condition respected. No arbitrary triangle count, ray cost, ideal optics or CPU visual claims extrapolated to game FPS.

## Cloud actual software attempt — not a render
Current boards and owner explicit ring negative read at source receipt. Isolated cloud originally missing software Vulkan ICD/display. Verified official Debian Mesa lavapipe and Xvfb package SHA256, extracted into scratch only, no system install. Actual standalone Vulkan probe succeeded vkCreateInstance=0 and enumerated llvmpipe LLVM19.1.7 CPU device. Actual Xvfb display failed local Unix listening sockets, including normal missing-directory check; no TCP listener or sandbox workaround attempted. Stopped display setup. Prior software scratch removed on reconnect; exact observed tool output transcribed explicitly in software-attempt-receipt.md (not claimed raw log recovered). Final native headless logs independently rerun. Actual native Forward+ graphical images, GPU compilation, GPU timing remain absent. No synthetic/generated images presented as native graphics.

## Short PC Claude matrix (only when owner permits target GPU)
Directory is standalone fixture; no game project modifications. cut.json generated from source (optional python cut.py cut.json). On Windows PowerShell, set intended target Mathdot/Godot path:
```powershell
$exe = "C:\Path\To\Mathdot.exe"
$out = Join-Path (Get-Location) "native-gem-d3d12"
New-Item -ItemType Directory -Force $out | Out-Null
foreach ($mode in "glossy","metal-glossy","native-refract-low","native-refract-high","simple-refract","mask") {
  & $exe --path . --rendering-method forward_plus --rendering-driver d3d12 --resolution 1280x720 --script res://fixture.gd -- $mode $out
  if ($LASTEXITCODE -ne 0) { throw "baseline failed: $mode" }
}
python compare_baselines.py $out
```
Repeat Vulkan with different output directory if useful. Actual full1280×720 PNGs4 each mode, geometric mask identifies five actual screen footprints. Comparator (source saved; no actual native captures here) saves unscaled 1:1 pixel strips from same full frames, per-gem extents, pairwise display RMS and changed-pixel counts relative tuned metallic ordinary baseline. Pairwise differences not ground-truth quality rankings. Inspect full gameplay-sized frames first; no enlarged crop as sole acceptance. If even ordinary refraction isn't visibly useful vs tuned glossy, keep glossy. Only if a narrow situation shows clear visual benefit with inexpensive native comparable shader, measure actual GPU workload on representative many ornaments and target both chip/backend. Do not benchmark software CPU raster FPS as real GPU. No owner action now.

Source receipt includes current board and owner-provided ring simplification negative, which is explicitly not revisited. No engine/default/main change.
