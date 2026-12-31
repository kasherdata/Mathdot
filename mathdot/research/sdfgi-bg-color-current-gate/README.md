# Current-base independent SDFGI BG_COLOR regression — test-only review

Base b12e263964488771882c1e6f0c2a857d3883a2e7 **already includes** 68ee47db1b0f65fdb3976325bd9ecd94d83c6469 (ancestor; base 77 commits ahead, none behind). No engine delta needed, none in this branch. Exact base four files: gi.cpp 0d8e95b7583f78bc8059b131aacffdd9d7fac4cd (L1351–53 conditional, L3519 startup setting), gi.h 24e63f33305a33cd093465f91e34e76f5a8e4bd6 (L708 false), rendering_server.cpp 285f4c2fab7da20e1290ed632a2b08b1cabe8a02 (L3825 restart-required false), ProjectSettings.xml efce88bda4dce51eeeb4a446ac7c8919449525c2 (L3156 docs). No #138/#141/#137 changes or settings. Source route applies only when SDFGI reads sky, environment valid and background is BG_COLOR; existing BG_CLEAR_COLOR branch uses linear conversion unconditionally. SKY path remains separate.

## Prior complete native gate

See ../sdfgi-linear-bg-color/README.md (be07bf87...) and main RESEARCH_LEDGER.md L498 (blob 160d6212). Actual exact isolated review binary SHA4790C96E9F2636AB84DA722E5DCE375FDFB6B3978068BC0B9930240A96BFC00F passed 16 native tests, all 16 PNG hashes exact to the corresponding exploratory #138-off results, zero diagnostics, white/black/ambient/clear controls and dynamic color. Independent recalculation of the exact 16 records in isolated-results.json e13a5d55... reproduced white-calibrated legacy→fixed mean absolute linear spectral errors .04550074→.00032295 (#4d80cc), .04437019→.00009954 (#804d33), .02092568→.00026534 (#202020), max output code errors 47→1, 44→0, 44→1. Prior real-game default-off gate four launches/1440 measured frames passed (palace + town), with preexisting SSR warning and normal stochastic scene variation. This feature is not waiting for promotion. The additional current-binary check below avoids repeating old source integration or misrepresenting existing results as new.

## Fresh independent held-out fixed test

Reuse exact ../sdfgi-linear-bg-color/probe_color_test.gd (blob 8ff081cf7cf93dd712b51948ddb84e8c7db8747f), not the combined #138 test/project. The three project.*.godot variants here have identical settings except the color option absent/false/true. No #138 directional setting exists in any. Real Vulkan Forward+ required, no headless renderer, 960x540, 240 rendered frames per launch, fixed camera/panels, no TAA/MSAA/debanding. Use fresh processes one at a time (GPU performance/diagnostic accuracy; not concurrent render). Disposable project directory only, copy existing probe_color_test.gd into it. For example PowerShell, trusted explicit engine binary and fresh disposable project/results paths:

```powershell
$matrix = @()
foreach ($f in @("off","on")) {
  foreach ($c in @("ffffff","000000","336699","b04070")) { $matrix += ,@($f,"uniform",$c) }
  foreach ($m in @("ambient","clear","dark")) { $matrix += ,@($f,$m,"336699") }
}
$matrix += ,@("default","uniform","336699")
foreach ($t in $matrix) {
  $f,$m,$c = $t; $tag = "$f-$m-$c"
  Copy-Item (Join-Path $fixture "project.$f.godot") (Join-Path $project "project.godot")
  & $engine --path $project --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 --audio-driver Dummy --script res://probe_color_test.gd -- $m 2 0 (Join-Path $out $tag) $c 2>&1 | Tee-Object (Join-Path $out "$tag.log")
  if ($LASTEXITCODE -ne 0) { throw "native test failed: $tag" }
}
python (Join-Path $fixture "analyze_holdout.py") $out
```

Set $fixture to this review directory, $project to the disposable project containing the exact probe script, $engine to chosen current native editor, $out to a fresh output folder created in advance. 15 runs / 3600 rendered frames. Record engine SHA and GPU/driver version outside script. New RGB colors 336699 and b04070 held out from earlier three. Analyzer checks mode/flag values, adapter, frame sequence, convergence, logs, exact PNG parity of absent=false, white/black, ambient, clear, dark controls; black/read-sky disabled panels zero. For each held-out color, decode measured white output to linear, multiply by analytic sRGB decode of the colored input, and encode predicted codes. Legacy must visibly miss (max >=10 code) and opt-in must match within 2 output codes and reduce mean linear spectral error at least 80%. Two-code gate allows quantization of white calibration; prior exact independent gate was 0–1. No claim about uncorrected absolute normalization. Analyzer reports explicit error/timing but no GPU speed claim. This is a fresh protocol, not yet run by this lane.

## Short actual game check

Reuse previously authorized isolated game clone and paused palace/town camera harness, never real saves or private asset publication. In each candidate record actual runtime Environment.background_mode, sdfgi_enabled, sdfgi_read_sky_light, bg color/energy, render method, driver, frame/camera workload; startup flag confirmed. If real scene uses BG_SKY/disabled/read-sky false, the option intentionally has NO effect: use A/A (same-binary repeat) and A/B absent/default-off vs true as negative control, compare 360 measured frames and medians/p95, camera exact and logs, scene stochastic variation within A/A. If actual scene is BG_COLOR, enabled/read-sky true and nonwhite color, same-binary off/on is a positive route. Use deterministic paused state, fixed camera/quality and fresh processes; compare screenshot regions and frame distributions, not exact whole-game pixels. If no eligible scene, OPTIONAL positive stress in disposable harness only: duplicate Environment resource locally at runtime before render, set BG_COLOR 336699 and retain matching SDFGI/read-sky settings; fixed lighting, no auto-exposure, identical tone mapping/geometry in both processes, preserve original game and saves. This is a stress scene, not default game fidelity. For photometric evidence use synthetic fixture, or separately add black/white/color controls and neutral diffuse witness panels to derive linear contribution after subtracting black/direct baseline; no claim from arbitrary lit screenshots. No time or VRAM inference from synthetic timing.

**HOLD SKY cache**: prior renderer path scales SKY approximately E² and can retain stale baked brightness (zero→positive remained black); cache invalidation/exposure/shared sky details unresolved. This color-only flag does not touch SKY or #138 normalization. No changes to #138, #141 or #137. No main push or shared PC/build access by this lane.
