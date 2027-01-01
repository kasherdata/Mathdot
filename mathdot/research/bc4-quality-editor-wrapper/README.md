# BC4 quality editor wrapper (unregistered source review)

Parent kernel cfc33d78dd2af16df379d1df3067f9b8508ca9fa. These dedicated files are deliberately **not registered** in ClassDB yet. No shared registration edit, no core/default/import/profile change, no PC/GPU. Editor-only class and implementation guarded by TOOLS_ENABLED. Coordinator must register only at MODULE_INITIALIZATION_LEVEL_EDITOR and only under TOOLS_ENABLED after independent review; do not add scene-level/player registration.

Explicit static API `MathdotBC4Quality.compress_r8(source: Image, quality_mode: int, exact_node_budget: int=8000000) -> Dictionary`. Mode QUALITY_LOCAL=0 or QUALITY_EXACT=1. Source strictly nonempty FORMAT_R8, no mipmaps, width/height divisible by4, each ≤4096 and pixels≤1,048,576. Reject other formats/unaligned dimensions/invalid budgets, no implicit conversion. Native standard Image.compress(S3TC, GENERIC, AUTOMATIC) on independent copy first; if native backend unavailable or returns unexpected format/data, refuse without modifying original. Otherwise preserve native 8-byte blocks unless candidate strictly improves at least one SSE without worsening either ideal rational SSE/max or Godot floor CPU decode SSE/max. Exact compared against already accepted local by kernel. Each exact search max4096 nodes, plus total caller budget ≤8,000,000; exhausted search returns local/native rather than labeling incomplete exact. Zero-cap exact is local fallback. Output creation failure returns native baseline. Source is never mutated; caller must not concurrently mutate the same resource while operation runs. Returns compressed RGTC_R Image with same dimensions and no mips, native/changed/local/exact/capped block counts, exact nodes and metric summaries. Output may be native baseline for all blocks. This class is only an explicit offline authoring helper; never enable it automatically or expose in player. No actual-driver, fractional LOD, material perceptual or alpha/normal semantics guarantee.

## Verification so far

- Existing pure kernel previously compiled and passed actual cloud native etcpak scalar/SSE and 384-block CPU decoder tests (see parent evidence).
- New wrapper no-TOOLS_ENABLED translation unit compiled standalone in cloud g++17, `nm no_tools.o` empty (zero symbols). This does not replace a packaged game export.
- New GDScript fixture syntax checked under official Godot4.8 using inert local class stub substituting for unregistered native class; parser exit0. This is not actual wrapper execution.
- Tools-enabled wrapper compile attempted in cloud existing checkout (Image core header exact blob 7a756dd0e96c8eacbe8a2ceb3873ce1d29c29c5f), blocked by missing generated core/extension/gdextension_interface.gen.h; no matching native editor in cloud and no SCons. No claim of native wrapper build or runtime acceptance. No shared source mutated on cloud.

## Future exact native acceptance after coordinator registers class

From repository root, candidate editor executable (Windows PowerShell example):
```powershell
$p = "mathdot/research/bc4-quality-editor-wrapper/editor_fixture"
$heldout = (Resolve-Path "mathdot/research/bc4-quality-native-kernel/evidence/native_sse.json").Path
& $editor --headless --path $p --script res://editor_probe.gd -- $heldout
```
This creates a non-square 96×64 image with 384 heldout material-like blocks (not real private assets), gets actual new editor native baseline, calls LOCAL, EXACT, exact budget0 and exact budget17. Independent GDScript ideal palette and floor metric computation, actual native Image.decompress for all outputs, per-block no-regression and byte-preserving fallback, exact vs local comparison, source unchanged, counters/metrics, positive nontrivial improvements. Where all native bytes match previously captured SSE, check exact prior aggregate local/exact results; otherwise enforce actual native baseline constraints and report mismatch honestly. Negative R8 mip, RGB8, null/empty, odd dimensions, overcap, compressed source, mode/budget, uniform exact no-op. Any failure prevents promotion. Do not edit expected values after capture without independent diagnosis.

Separate actual packaged-game export absence fixture:
```powershell
$e = "mathdot/research/bc4-quality-editor-wrapper/export_fixture"
& $editor --headless --path $e --editor --quit
& $editor --headless --path $e --export-pack "Windows Desktop" "<absolute-output>/bc4-export.pck"
& $noToolsTemplate --headless --main-pack "<absolute-output>/bc4-export.pck"
```
Expected printed `editor=false candidate=false Image=true RefCounted=true`, exit0; this must actually use matching no-tools export binary, not merely editor --main-pack. Export fixture contains only ordinary script testing class absence without referencing unregistered symbol. No need to build or export actual ARPG.

Actual GPU decode and real texture acceptance still separate before any production recommendation: freeze selected raw and quality block bytes, nearest actual R8 normalized center reference, RGTC_R textureLod/linear and block boundaries/fractional mips on actual GPU, per-block SSE/max compare, hold any driver-induced regressions. This wrapper only guarantees specified CPU metrics.
