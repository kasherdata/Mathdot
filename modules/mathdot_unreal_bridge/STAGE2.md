# Stage 2: ordinary PBR bake and texture receipt — IN PROGRESS

Optional on the existing explicit license-gated binary export:
```python
export_level(r"C:\your-local-destination\bridge_bake_new", approved,
             export_binaries=True, bake_materials=True)
```
No bake otherwise: the API keeps `GLTFMaterialBakeMode.DISABLED` by default. The opt-in asks Epic's public glTF exporter for USE_MESH_DATA (mesh-specific inputs), disables importer material remapping so the requested bake is not bypassed, and asks its normal map convention conversion. The same per-package authorization and dependency refusal gate applies **before** any binary export.

On a successful GLB, the adapter reads the actual glTF material records and copies ordinary embedded PNG/JPEG bytes unchanged to a local hash-named textures directory. The per-LOD receipt stores slot index/name, base and emissive factors, alpha mode/cutoff, double-sided flag, texture index/UV set, KHR_texture_transform, sampler/filter/wrap, normal scale and AO strength. Color/emission use sRGB RGB (alpha remains linear), roughness G and metal B are linear, AO R linear, normals are tangent-space linear RGB +Y. Packed textures stay packed rather than duplicating their bytes. Duplicate payloads share one file. Image bounds are checked against the declared BIN buffer length; external/URI images are refused by the receipt extractor and named; malformed offsets, index and unsupported texture extensions are not silently mapped. PNG dimensions/signature and JPEG envelope are checked; no complete image decoder or independent validation of image fidelity.

**Explicit losses / limits:** no universal material bake or imported matching picture yet. Only asset-level GLB bake is requested, not per-component dynamic material overrides, animated or view/world/time-dependent graphs; all overrides/graph equivalence remain unverified. Standard glTF has no displacement/height texture semantics, so height is explicitly named as not present and needs separately authorized authored height data. Unknown material/texture extensions are listed; they remain in the original GLB, not claimed by this ordinary PBR receipt. Texture names from source do not create filesystem paths. Size limits: 32 MiB JSON, 64 MiB per image, 1 GiB examined per GLB, 10,000 images; each map source must be inside its one declared GLB binary buffer. No external network, content or private assets.

## What ran
- Re-ran stage1 actual Python mock 10/10 passing with opt-in code added.
- 6/6 stage2 tests passed with valid one-pixel synthetic RGBA PNG embedded in a GLB: exact image hash/bytes, deduplicated 1 image for six role bindings across three LOD requests, packed channel labels, UV/sampler/factors/normal/AO, named height absence, unknown extensions, missing index and bounds violations, external URI refusal, and default/no-approval gates.
- Synthetic API returns original generated test GLB only. It is **not** a substitute for Unreal's exporter or Mathdot Forward+ validation. Actual engine material baking, asset graphs, geometry, images and per-instance overrides unverified; the following import stage requires real renderer evidence and shared realistic scene.

References (public documentation, no engine code copied):
- [Epic GLTFMaterialBakeMode](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GLTFMaterialBakeMode?application_version=5.6), [GLTFExportOptions](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GLTFExportOptions?application_version=5.7), [known content limits](https://dev.epicgames.com/documentation/en-us/unreal-engine/how-the-gltf-exporter-handles-unreal-engine-content)
- [Khronos glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
