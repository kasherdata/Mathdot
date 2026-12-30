# TextMesh missing-glyph fallback UV bounds

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual official headless Godot 4.8.stable.official.6b1d9928d default engine fallback font explicitly assigned, actual TextServer glyph receipt, native TextMesh arrays, and native ArrayMesh UV-normalization candidate. No actual rendered text/material frame, GPU, matched Mathdot executable, PC, font asset redistribution or production edits. Synthetic valid Unicode strings, no project text.

## Direct source mismatch

TextMesh docs (doc/classes/TextMesh.xml `79c09eb65f33112f1f50642a51158578915ca57b`, lines7–10, depth member) define textured 3D text with four horizontal UV strips: front [0,.4], back [.4,.8], outer/inner sides [.8,.9]/[.9,1]; depth0 front uses full texture. Unsupported glyph fallback is deliberately a flat quad in the source; this work does not change its geometry/extrude it.

Pinned `scene/resources/3d/primitive_meshes.cpp` current blob `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, upstream `37e424e4e294432c097eb4733cea41f558759c3d`:
- 3341–3407 bounds prepass, byte-identical upstream3338 onward. Starts min_p=(+INF,+INF), max_p=(−INF,−INF) (3341–3342). Valid glyph outlines update these UV bounds during each repeat (3391–3397). But **missing-glyph fallback** (nonzero glyph index, null RID) else3400–3403 only counts 4 vertices/6 indices and advances text offset, no UV bound inclusion.
- Second pass 3451–3489 (same upstream3448 onward) maps valid front/back glyph vertices against declared bounds using inverted-Y convention.
- 3554–3590 (same upstream3551 onward) constructs a visible fallback quad from current offset to offset+hex box size (font_size/index), then remaps both its coordinates using that incomplete range at 3567–3570. All-missing input (with actual visible placeholder quads) leaves infinite bounds; mixed known/missing input excludes placeholder extents. Missing placeholders can escape intended front material strip, including beyond [0,1].
- 3594–3606 intentionally emits single degenerate triangle for truly empty text, separate no-visible-geometry case. Some unsupported/unassigned scalar codepoints appear as glyph index0 and are skipped; not every unsupported codepoint produces a placeholder.

## Actual native evidence and controls

Synthetic valid Unicode PUA codepoints U+F0000, U+10FFFD, repeated both, ordinary Abg, spaces, combined leading/trailing/middle/both missing, and mixed newline. U+0378 unassigned codepoint control. Native font is ThemeDB.fallback_font explicitly assigned to TextMesh and to separate TextServer glyph shaping report. Raw glyph receipt includes font RID validity, nonzero index, glyph repeat, advances, positions. TextLine shaping across newline may differ from TextMesh line splitting; actual native output arrays are the direct geometry evidence. Two font sizes16,64 and depths0,.05, 52 cases total.

| Group | Native cases | Nondegenerate geometry | Result |
|---|---:|---:|---|
| Supported ordinary and ordinary+spaces |8|8|0 invalid/out-of-strip UV vertices |
| Missing-only visible fallback glyphs |12|12|64 vertices nonfinite UV |
| Mixed supported+missing fallback |20|20|72 vertices outside documented front UV strip |
| Empty, whitespace, unassigned index0 |12|0|deliberate zero-area output, **excluded from visible defect** |

Actual all-missing native PUA case at font16/depth0 has four vertices/two triangles, area .024 world², all four vertices have nonfinite UVs (nonfinite vertex count4). Depth.05 placeholder still z0, two nondegenerate triangles, same UV issue. Combined missing pair actual glyph font RID invalid but nonzero indices, true fallback path. Mixed nondegenerate all20 fail while known font controls pass. Native right-missing at size16 depth0 produces U up to2.512555 and V below0; mixed both-missing depth.05 gives U−1.513673..2.507021 and negative V; across mixed/all-missing finite U min−1.513674,max2.512556; for depth0 V max2.555556; depth.05 front V max1.022223 despite documented max .4, even into/above other strips. The renderer's texture handling and actual appearance not tested.

The zero-area controls emit documented fallback degenerate triangle (or skip zero-index glyph); any strip classification anomaly there is irrelevant to visible text and not counted. `native-summary.json` retains all cases including those controls. Aggregate separates 32 nondegenerate failing cases.

## Native candidate and narrow correction direction

Candidate diagnostic uses actual native mesh positions, determines front/back vertices by normal, computes finite XY union bounds across front/back including placeholder vertices, remaps just front/back UV strips to documented ranges; side UV remains untouched. Native ArrayMesh re-packing of candidate:
- all 32 nondegenerate failing cases now zero nonfinite/out-of-strip vertices;
- original geometry and complete index arrays unchanged exactly, triangle area unchanged; native normal/tangent unpack/re-pack component shifts ≤8.41e−5/4.32e−5 (no intended normal or tangent changes);
- 8 supported-only controls unchanged UV within1.20e−7, no errors, no side UV changes. In mixed text, valid glyph front/back UVs may rescale together to include placeholders, expected global strip mapping. This is restoration of documented strip containment and not a claim identical visual material sampling on mixed text.

Future actual source fix should be smaller than candidate:
1. In the existing first-pass null-font fallback branch, use exact same hex box size and offset/repeat geometry as second pass. For each repeat compute x bounds [offset.x,offset.x+sz.x] and **inverted-Y** bound range [−offset.y−sz.y,−offset.y], then advance exactly as existing second pass. Do not include missing index0 glyphs that are skipped, or invisible whitespace as drawable geometry. This keeps geometry and side UV generation intact, requires no second geometry pass and matches current supported-only bounds. Preserve existing valid font outline behavior.
2. Require finite positive UV extent when remapping nondegenerate drawable front/back; use explicit deterministic fallback only for genuine degenerate dimensions, no divide by INF or zero. Do not change deliberate zero-area/no-visible-text behavior merely to improve irrelevant UV stats.
3. Test actual native source with repeated missing glyphs/RTL, several actual authorized fonts with known missing glyphs, mixed line wrapping/justification and alignment, sizes/depths, font changes; actual render textured text and verify placeholder remains inside intended front material strip. No change to extrusion policy, glyph contour triangulation, tangent semantics, or text shaping. No need to add distributed font assets; fixture uses built-in engine fallback font.

## Reproduce

Run `godot --headless --path . --script qa.gd > run.log` in disposable cloud project, then `python3 analyze.py run.log`. Native glyph metadata and per-case array-derived metrics included; representative raw arrays only for missing-only **synthetic fallback rectangles** (not actual font glyph outlines or font file). All larger native arrays can be regenerated from built-in font locally. No PC or production edits.
