# Mathdot level bridge — supported static path validated, real-source comparison pending

## Existing baseline checked first
Mathdot base a3d52a8b already has native `GLTFDocument.append_from_file()` / `generate_scene()` and `MultiMesh.set_instance_transform()`. The existing review-only Mathdot MetaHuman transfer module handles selected character assets and has its own mock exporter/importer. It is not a full level adapter. This work uses the documented public Unreal editor Python API, and extends ordinary glTF import instead of copying either engine's internals. No changes to engine code or reserved files.

Stage 1 is a local, read-only editor export adapter and loss inventory, tested with synthetic objects. **No real Unreal instance or real exported Unreal GLB has been run.** Not done when the Python mocks pass. Stage 2 now adds opt-in bake requests and bounded texture receipts (see [STAGE2.md](STAGE2.md)), tested with synthetic inputs only. Stage 3 now has a native adapter and actual stock headless synthetic import reference (see [STAGE3.md](STAGE3.md)); linked native and Forward+ pictures now pass; tracked reimport synthetic native tests and pictures pass as well. Realistic shared showcase and real-source Stage 5 comparison remain open.

## Stage 1 use (on an authorized copy of a level only)
1. In Unreal Editor, enable the Python Editor Script Plugin and glTF Exporter plugins (if not already active), restart if required, load the intended level and all its intended world partition cells/sublevels.
2. Obtain the current module from this review branch in a disposable local project. Open Unreal's Python console; point `sys.path` at the local **export/** directory and call:
```python
import sys
sys.path.insert(0, r"C:\your-local-copy\modules\mathdot_unreal_bridge\export")
from export_level import export_level
export_level(r"C:\your-local-destination\bridge_inventory_new")
```
The output path must not already exist. Nothing is uploaded, no source assets are modified, and no binary assets are exported by default. Inspect `manifest.json` locally; actor/object names can contain private project details, so don't publish it.

3. For a *separate new output directory*, supply an explicit mapping of content package paths to source/rights information, including every dependency you are authorizing. For example, **synthetic example only**:
```python
approved = {
 "/Game/Original/Stone": {"origin":"original","license":"CC0","transfer_allowed":True,"evidence":"your own confirmed source or license"},
 "/Game/Original/Slates": {"origin":"original","license":"CC0","transfer_allowed":True,"evidence":"your own confirmed source or license"},
}
export_level(r"C:\your-local-destination\bridge_export_new", approved, export_binaries=True)
```
An unknown/engine/Epic-marked content package is not silently exported. Registry hard/soft package dependency closure is bounded, cycles handled, unknown dependency data fails closed. Script-class package references are informational only. Names alone do not prove origin or license; packages under Game may contain restricted assets too. This is a conservative owner-controlled gate, not legal verification or a guarantee that the asset registry reports every possible material dependency. Do not include assets whose license permits Unreal-only use. No engine asset extraction or automatic inclusion of purchased content. No binary transfers by this author.

4. For explicitly authorized static mesh assets, request each declared LOD separately using public `GLTFExportOptions.default_level_of_detail` with scale 0.01, no material input bake by default (stage 2 offers an explicit option). Export each supported mesh/animation to self-contained GLB; record warnings, size and SHA-256, verify header/version/chunk boundaries and refuse external URIs. An LOD is a **requested** LOD; asset defaults can override it, so its geometry is explicitly marked unverified. Validate actual LOD triangles/identity later; mock GLB does not prove actual geometry export. Skeletal LOD enumeration, collision shapes, material overrides and texture semantics need later stage tests; do not assume glTF preserves them.

## Data and losses
The versioned UTF-8 manifest has stable SHA-256 IDs derived from Unreal object paths (renames or instance reordering are not matched yet), sorted actor/component/asset inventory, world-space translation in cm, unit scale axes and quaternion xyzw. Source transforms are preserved, not converted in the exporter. A Godot character-frame convention candidate maps UE +X forward to Godot −Z, +Y right to +X, +Z up to +Y; e.g. (100,200,300) cm maps to (2,3,−1) m. The actual Epic glTF exporter basis must be verified with an asymmetric coordinate fixture before importer implementation; the GLB has already been exported in glTF space and must not be blindly converted twice. Light intensities, raw colors, light unit enum, camera/FOV and fog fields retain source values, not a claimed conversion.

Instanced static mesh instances use the world transform API (not multiplied by component again). Component material slots and basic collision profile metadata are recorded. All component records have a kind or named omission; unsupported Blueprint behavior, dynamic material inputs, unloaded partition cells, skeletal animation graph/sequencer, per-instance material data, collision geometry, postprocessing, and unsupported properties are not silently treated as transferred. Custom classes can inherit recognizable visual components, but their gameplay logic is not exported. Stage 2 supports opted-in asset-level material bake requests and ordinary packed texture receipts; actual material graph equivalence and height remain unverified. Empty or inaccessible instances are individually named. Output should never be read as a complete gameplay import.

## Actual tests
`python3 tests/test_export.py` ran 10 cases with zero failures. Synthetic fixture: 1,800 individual static mesh actors plus 2 instance groups of 100, 2,000 represented placements, plus camera/lamp/fog/unsupported actor; 1,806 actors total; same shared asset identity and deterministic byte-identical manifest when actor enumeration reversed. Mock authorized GLB requests three LODs, no actual mesh bytes. Metadata-only exports zero binary files. Missing license, restricted engine dependency, missing registry result, malformed GLB, external URI, duplicate actor, invalid transform, missing instance and existing output are independently checked. Test logs in tests/stage1-test.log. No native rendering or real Epic output verified.

## Public API references (documentation only)
- [Epic editor Python scripting](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python)
- [EditorActorSubsystem loaded actor list](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/EditorActorSubsystem?application_version=5.7)
- [SceneComponent world transform](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SceneComponent?application_version=5.7)
- [StaticMeshEditorSubsystem LOD API](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/StaticMeshEditorSubsystem?application_version=5.7)
- [InstancedStaticMeshComponent](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/InstancedStaticMeshComponent?application_version=5.7)
- [glTF exporter](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GLTFExporter?application_version=5.7), [options](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GLTFExportOptions?application_version=5.7), [known content limitations](https://dev.epicgames.com/documentation/en-us/unreal-engine/how-the-gltf-exporter-handles-unreal-engine-content)
- [AssetRegistry](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetRegistry?application_version=5.7), [dependency options](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetRegistryDependencyOptions?application_version=5.7)
- [Godot GLTFDocument](https://docs.godotengine.org/en/stable/classes/class_gltfdocument.html)

Only original code and generated synthetic fixtures. No third-party source or content bundled.

### Stage 4: tracked source updates

Use [STAGE4.md](STAGE4.md) for safe preview/apply reimports of explicitly tracked source placements. Local authored nodes and edited source leaves are retained; changed protected groups are refused and named, not guessed. Stage4 linked native and Forward+ acceptance now passes (53 headless, 52 native graphical checks, zero failures); six genuine reimport pictures inspected. Stage3 actual native evidence is in [STAGE3.md](STAGE3.md).

### Stage 5: matched-view comparison

[STAGE5.md](STAGE5.md) provides actual synthetic renderer artifact evidence, the original-scene calibration/acceptance steps and the explicit loss inventory. The real Unreal run is not performed. The supported static path passes the 2,000-placement criterion; the broader feature list and cross-engine visual parity are not complete.
