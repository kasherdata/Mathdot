# Mathdot character import — Part 1 (export)
Isolated editor transfer adapter, disabled unless explicitly invoked. **No real MetaHuman or Unreal editor run; no native graphics tests.** All test payloads are synthetic, and the mock exporter is not an FBX encoder. Real character transfer must be verified on the user's authorized PC later.

Run Unreal Editor's Python scripting plugin, import `export/export_character.py` from an approved local copy, call `export_character(config, new_output_directory)`. The config requires explicit head/body/clothes/card mesh paths, texture paths and semantics, material records and the source DNA/Alembic sidecars (local paths selected by the user). Each role can be a list or single selected path. Use `not_present` for genuinely absent optional roles. Face hair can use purpose hair/brows/lashes/beard/fuzz. The adapter exports FBX including LOD/morph flags, PNG textures tagged with UE's observed color-space flag, reports material slots and counts of available LODs, and copies explicitly provided DNA/Alembic alongside a deterministic manifest with payload hashes. It refuses reuse of output directory. A report entry is not evidence that FBX weights/LOD/morphs round-trip; destination checks remain. No cooked asset reconstruction, source extraction, UE source code, or proprietary sample files. No automatic scan of a private project.

Manual gaps: material graphs, texture precision, externally produced hair strands, DNA exports must use supported artist pipelines; unsupported public API calls yield a manifest entry. Verify all material inputs and source alternatives with the export manifest. The initial manifest deliberately says complete:false until actual destination acceptance. No license conclusions based on synthetic sample: use only authorized character exports.

Primary public API documentation:
- [FBX export options](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/FbxExportOption)
- [Asset exporter task invocation](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Exporter)
- [Texture PNG export](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureExporterPNG?application_version=5.6)
- [Skeletal Mesh Editor Subsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SkeletalMeshEditorSubsystem)
- [Groom exporter documentation](https://dev.epicgames.com/documentation/en-us/metahuman/groom-exporter)

`python3 tests/test_export.py` executes fake public adapter tests; no Unreal modules required. Parts 2–6 are now staged in this branch, but full real-character acceptance remains open.

Part 2: [skeleton merge and weight projection](PART2.md).
Part 3: [optional DNA bake and explicit face application](PART3.md).
Part 4: [hair cards and attachment](PART4.md).
Part 5: [material adapters](PART5.md).
Part 6: [report, assembly, reimport and visual diagnostics](PART6.md).
