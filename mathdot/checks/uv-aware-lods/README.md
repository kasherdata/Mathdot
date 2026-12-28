# Explicit UV-weighted ImporterMesh LOD generation — review / HOLD

Base d867903a0197699fd03167294920397d8cf4e476. New method only; default importer, old generate_lods API and render path not changed.

```gdscript
# Explicit authoring operation, not a default importer setting.
var err = importer_mesh.generate_lods_with_uv_weights(60.0, [], 1.0, 0.0)
```

`generate_lods_with_uv_weights(normal_merge_angle, bone_transform_array, uv_weight, uv2_weight=0.0)` returns Error. Caller chooses finite weights from 0 to 64, degrees 0–180. Zero weight omits channel; both zero call existing generate_lods. Missing requested channel is omitted per surface; if no requested present stays ordinary. Skinned/blend-shape surfaces stay ordinary (no pose-aware quality claim). Positive-weight calls validate indexed arrays before changing LOD lists; weighted surfaces require matching explicit normals, finite attributes within conservative numerical limits documented in class XML. Invalid weighted input is rejected before LOD clearing. Call before creating shadow mesh; nonzero-weight success invalidates cached ArrayMesh for next get_mesh(). Original method/cache behavior unchanged.

## Why this scope

Prior source audit (scene/resources/3d/importer_mesh.cpp:725–755 at base) confirmed existing six attributes are normal and RGB only; UV/UV2 proximity used for vertex merge and geometric borders locked, but no interior UV interpolation metric. Actual native *synthetic* baseline in parent validation: all five planar 33² variants (affine/localized/smooth/high-frequency/diagonal UV) yielded identical index hashes and sizes across four LODs, 1024/512/256/128 triangles from 2048. Exact overlay audit valid tilings all 20 LODs, affine numerical zero, localized max7.33/21.65/34.62/63.01 texels, smooth2.64/5.17/10.07/53.05, highfreq17.56/26.55/32.78/28.54, diagonal1.155/3.069/6.207/39.707. First diagonal vertex-only bound .866 incorrectly passes 1 texel while overlay1.155. These are synthetic UV deviations at 1024², not native rendered visual quality or real game result.

The variant uses established Meshoptimizer attribute metric, not a claimed novel QEM. For static surfaces with weighted channel present, adds UV0.xy and UV2.xy after six original channels (10 floats stride) and passes user weights; absent/zero weight channels zero. Original vertex inverse remap obtains UV values. Coincident vertices preserve exact distinct UVs of weighted channel (not approximate merge); unweighted channels keep original merge predicate, material subset locks and topology options unchanged (no permissive flag). Existing six-channel layout/weights retained exactly for unweighted surfaces.

Weights are relative Meshoptimizer attribute priorities against normalized mesh geometry, normal and color. **Not texel units and not a maximum-error bound.** Existing step error and LOD distance now reflect changed attribute metric on opt-in path, so actual selected counts and switching distances can differ (may generate fewer/no levels). See planar UV certificate research branch and Garland/Heckbert 1998, DOI 10.1109/VISUAL.1998.745312; Cohen/Olano/Manocha 1998, DOI 10.1145/280814.280832. No automatic mapping from image resolution to a weight. UV2 may represent lightmap charts; use explicitly and carefully.

## Actual engine validation pending

Run with built engine:
```sh
godot --headless --path mathdot/checks/uv-aware-lods -s test_uv_lods.gd -- /absolute/disposable/weighted-dump.json
node /path/to/planar-uv-lod-certificate/audit_native.mjs /absolute/disposable/weighted-dump.json > weighted-audit.json
```

The GDScript fixture checks default old method vs zero-weight snapshot parity and missing channel/skinned fallback parity; multiple materials, exact distinction of tiny near-seam UVs, invalid UV sizes/NaN/range/normals/indices/weights leave pre-seeded LOD intact. Sweeps weights [.01,.1,1,4,16] on five synthetic 33² static plane families plus UV2-only [.1,1,4]. Outputs per-family candidate native index arrays and LOD size for independent planar overlay. A legitimate no-LOD result is reported, not made up; guard invalid candidates. Compare *matched actual triangle counts* where possible and report LOD size/count tradeoffs when not; inspect max and RMS UV error and actual quality in appropriate author-authored asset. Validate compile, zero-weight/default parity, weighted UV seam behavior, native errors and real rendering before considering promotion.

**HOLD:** candidate source/test files prepared, actual C++ compile/native candidate execution not yet performed by this lane. No import defaults or main branch changes; no PC or private asset access.

## Hardened explicit path

Positive calls now refuse an existing shadow mesh, nonfinite transforms, unsafe transformed coordinates or initial referenced float32 extent <1e-15 before any LOD clearing. All indexed surfaces including unweighted fallback require explicit normals and bounded finite attributes. Each later sparse subset is checked before simplification; unsafe extent or nonfinite step errors stop producing further levels (not transactional). Zero route remains unchanged. Added multi-surface refusal, nonvacuous seam charts, morph/8-weight exact fallback, both UVs, cached mesh and tiny/invalid pose checks. Shadow mesh guard needs C++-level test because create_shadow_mesh is not script-bound. No compile claim.
