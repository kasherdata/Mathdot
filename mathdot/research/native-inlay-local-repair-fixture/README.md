# Native author/import acceptance fixture: repaired engraved inlay

**Decision:** actual standalone Godot authoring/resource acceptance PASS for exact uncompressed repaired meshes (both original and heldout motif). Compressed attributes retain valid projected disk and shared fine/repaired border in the two cases but change authored positions, so strict source-exact chart contract REFUSES compression. Device rendering untested. No engine defaults, importer patch, game changes or owner PC.

## Source and actual native evidence
Exact prior research review/feature-aligned-inlay-triangulation final ef89c88400b0ade046a673713895eac0d4675f88, source author_v3.py blob4c0a8caf2fae1732834ed3e7918a5bf36edd227c and original wrapper a68611bc72c512cc42b6cf9ab8d52629bf9d2955 copied byte-exact. Actual raw and locally repaired source index hashes regenerated and match all four prior SHA256 (manifest). Public MIT meshoptimizer1.3 exact Mathdot vendored thirdparty files at bf6c9467a24c384a09d6a12cf8eea650d17ce5eb: header ff69785b52cc5ee481315925787546d9deeb30d8, simplifier85c502524f439be82198dc451caba27a62b720de, allocator058fbf3129cae10f91df463789e5b295e5fac093, LICENSE468827f4b86ef754465396a9e163db25af406626. Exact source hash verified prior build and compiled -O3. Board before work main bf6c9467…, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM166528b06d233a172ccf77c65566c048a87c9843, Cloud8e893943355f27f1f5bf3eff9774ba147cc3e65f. No overlap with reserved source.

Actual native **Godot 4.8.stable.official.6b1d9928d** full6b1d9928daae3867beddb1110a99468b4b09cf34, isolated cloud headless:
- 20 actual ArrayMesh resources saved/reloaded ignoring cache, 5 modes ×2 motifs ×uncompressed/native compressed attributes. All source index arrays exact after reversing native clockwise winding; all native save/reload positions exact; uncompressed source position and UV arrays exact. Native compression changes represented positions.
- 14 actual PackedScene resources saved/reloaded/instantiated: fine, raw native, repaired, near-equal ordinary uniform, macro with fine normal, macro with native32–64-layer ordinary deep POM at two scales .65 and1.30. 11 poses each =154 actual camera/light node transforms. Native build failures0. Initial reflection enum parser failure preserved, corrected and final parser passes. No graphical frame generated headless; capture deliberately refuses exit2.
- Actual standalone native editor import imported10 authored1024² PNGs; independent ResourceLoader loads all10 CompressedTexture2D exact dimensions, failures0. Device fixture material explicitly constructs ImageTexture from original PNG + mipmaps to avoid import settings variation. Import witness separate from material sampling.
- Additional20 actual native attribute checks zero failures/nonfinite/handedness errors, uncompressed UV exact, tangent max angle discrepancy .028° (acos precision), normal similar, normal-tangent dot max ~1.44e−4 uncompressed/~1.5e−7 compressed.

## Actual mesh bytes and native exact chart gate
| Motif | Variant | Vertices | Real triangles | Native .res disk bytes |
|---|---|---:|---:|---:|
|0/1|fine uncompressed|259,749|519,396|13,506,368 each|
|0|raw or repaired uncompressed|32,620|65,138|1,304,832 each|
|1|raw or repaired uncompressed|31,257|62,412|1,250,312 each|
|0/1|fine compressed|259,749|519,396|10,389,380 each|
|0|repair compressed|32,620|65,138|913,392|
|1|repair compressed|31,257|62,412|875,228|

Uncompressed repaired triangle count −87.46%/−87.98%, actual native mesh .res disk bytes **−90.34%/−90.74%** (index packing contributes). Not VRAM/FPS/runtime frame cost. Actual packed .scn files geometry variants ~6,998,460B each because mesh externally referenced + common embedded PBR maps; normal ~11,193,059B; POM ~12,591,557B. Exact resource, PNG and scene bytes recorded. No binary assets in branch, regenerate from code.

Independent audit consumes **actual native readback data**. All index arrays equal source after swap back to mathematical author CCW. Both repaired native uncompressed meshes connected orientable disk χ1, no internal directed edge errors, valid vertex links, exact one directed CCW boundary and strictly positive exact XY integer cross each triangle. Float32 XY roundtrip integer2^24, exact int64 cross. Both boundaries all9,800 strict supporting halfplanes, minimum2,277,956,175 and signed double area2,237,797,683,976,760 (peer Tao independently verified original represented border). Raw native retains1 negative+63 zero /0 negative+73 zero. Repair both0 negative/zero. Degree-one PL disk + simple convex CCW boundary + orientation-preserving nondegenerate triangles gives no overlapping interiors and exact single-valued chart under these hypotheses. No arbitrary topology, hidden detail, transforms/collision or shader proof.

Native attribute compression actually changes reconstructed source positions: repaired max4.1307e−5/4.1395e−5 world, UV ~2.0652e−5/2.0694e−5. Both compressed repaired boundaries remain convex (9,800 positive min integer2,154,603,004), all triangles positive, and match quantized fine boundary here, but not authored source border XY/XYZ. Hence strict authored boundary gate REFUSES both compressed repaired meshes despite topology validity. Raw compressed15 negative+39 zero/14 negative+44 zero. Alternate tolerated-border mode would need explicit contract, native visual/contact/seams and neighboring AABB compatibility; no default.

## Native PBR and device acceptance
Same original analytic author relief, material thresholds and deterministic noise, 1K albedo linear→sRGB PNG, rough/metal maps, normal sampled at prior2/512 spacing projected into analytic macro tangent basis; native UV increments with PNG row and tangent handedness+. StandardMaterial3D PBR lighting with two moving directional lights/shadows and simple procedural reflection sky. Two native conventional deep POM scales bracket authored depth based on docs, not calibrated exact world depth. Native lighting not peer CPU shader numerically identical. Peer 214 actual CPU images and 22 gate-passing repaired views separate from this native authoring validation. Capture and separate unshaded white-on-black geometric mask final parser verified, but no GPU render, image, timing or actual frame-settle test. No Xvfb available. No owner PC accessed.

## Reproduce in standalone fixture folder, not game project
Dependencies in scene-bytes.json. Actual compiler Linux:
```sh
cd mathdot/research/native-inlay-local-repair-fixture
mo=../../../thirdparty/meshoptimizer
g++ -O3 -std=c++17 -shared -fPIC -I"$mo" meshopt_wrapper.cpp "$mo/simplifier.cpp" "$mo/allocator.cpp" -o meshopt.so
OPENBLAS_NUM_THREADS=1 python generate.py generated "$PWD/meshopt.so"
godot --headless --path . --script res://fixture.gd -- build
python audit.py .
godot --headless --editor --path . --import
godot --headless --path . --script res://import_verify.gd
godot --headless --path . --script res://attribute_verify.gd
```
Path mo from this directory to repository-root thirdparty. On Windows equivalent MSVC Developer PowerShell compile using exported meshopt_wrapper_windows.cpp, cl /LD /O2 /std:c++17 /I PATH_TO_THIRDPARTY meshopt_wrapper_windows.cpp PATH_TO_THIRDPARTY/simplifier.cpp PATH_TO_THIRDPARTY/allocator.cpp /Fe:meshopt.dll; then python generate.py generated (Resolve-Path meshopt.dll), same Godot commands with intended executable. Windows wrapper provided, MSVC build not executed. Source raw/repaired index hash gate intentionally refuses if dependency/tie behavior changes output; do not bypass. Target engine should build and rerun actual native audit itself.

Device-only, after successful build/audit, example PowerShell when owner PC available, chosen executable and new empty output directory:
```powershell
$exe = "C:\Path\To\Mathdot.exe"
$out = Join-Path (Get-Location) "capture-d3d12"
New-Item -ItemType Directory -Force $out | Out-Null
foreach ($m in 0,1) {
  foreach ($mode in "fine","raw","repair","uniform","normal","pom65","pom130") {
    & $exe --path . --rendering-method forward_plus --rendering-driver d3d12 --resolution 256x256 --script res://fixture.gd -- capture $m $mode $out
    if ($LASTEXITCODE -ne 0) { throw "capture failed" }
    & $exe --path . --rendering-method forward_plus --rendering-driver d3d12 --resolution 256x256 --script res://fixture.gd -- mask $m $mode $out
    if ($LASTEXITCODE -ne 0) { throw "mask failed" }
  }
}
python compare_captures.py $out
```
Repeat with vulkan and separate output dir on supported target. Each mode3 close+8 ordered motion frames plus geometric mask passes. Comparator (Python syntax checked only) calculates actual device display RMS/p99, bright subset, coverage proxy and adjacent error-delta RMS vs same target fine reference; suggested prior strict gates not claim native pass. Check normal tangent handedness, POM scales, culling, materials/gamma, native sky and shadows, upscalers/AA and crowded ornament cases. Actual GPU profiler and matched quality before any FPS claim. No GPU timing collected. No owner action now.

Generated binary meshes/textures/native resources excluded from review branch; exact generator source, source manifest and actual native logs/readback/audits durable.
