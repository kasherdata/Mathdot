# Part 6 — review, assembly and re-import

**Partial acceptance:** all six staged tools now available; no real MetaHuman/UE editor run, no linked native Mathdot runtime, no native Forward+ picture, no real DNA or Alembic round-trip. The original synthetic character is a mannequin, not a real character or a guarantee of shoulder deformation quality.

## Editor workflow

Copy the module's Godot scripts and plugin into the same relative layout in a project. Enable Mathdot Character Import in editor plugins. In the dock, choose the exported manifest JSON and inspect all missing/unsupported entries, hashes and role assignments. Existing user assets are not automatically fetched or overwritten. Import the FBX files through Godot's ordinary importer and pick explicit scene paths plus their Skeleton3D paths. Example configuration JSON:

```json
{
  "parts": [
    {"id":"body","scene":"res://body.fbx","skeleton_path":"Skeleton3D"},
    {"id":"head","scene":"res://head.fbx","skeleton_path":"Skeleton3D"}
  ],
  "aliases": {},
  "output":"res://assembled_v1.tscn"
}
```

Replace the skeleton paths with actual imported node paths. For reimport provide `authored_previous_scene` pointing to your existing designer-edited PackedScene and choose a **new** output path. The import retains the previous source-id keyed mesh transforms and non-null surface overrides, including persisted author resources. It does not automatically preserve arbitrary scripts, extra children, animation tracks, renamed IDs, or all edits to mesh internal resources. Previous author scene is untouched. The editor dock reads the report and calls the assembly; actual GUI clicks need verification. Programmatic `Assembler.build` additionally accepts explicit part_to_character transforms, alias mappings and material descriptions. The common-space skeleton join rebases shared Skin binds, keeps ordinary source ArrayMesh/LOD and surface materials, preserves blend shape values and clones mesh instances. It refuses skinned meshes with their own nonaligned transforms or different skeleton references, instead of double-applying a part transform. Bake independent skinned mesh transform explicitly into selected common skeleton coordinates. The resulting BoneMap is returned for retargeting; actual importer animation retargeting and game integration are not yet automated. DNA, groom and material tools require explicit mappings and source files selected by the author; this remains **not** a single-click full MetaHuman importer.

## Actual pose diagnostics

![Actual recorded mannequin at gameplay and closer distances](visual/pose_contact_sheet.jpg)

This is a CPU painter's triangle projection of exact **actual stock Godot** evaluated skeleton poses/skin bind products, recorded from the original synthetic assembled two-part mannequin, not a screenshot of Godot rendering. 14m camera top row and 3m close bottom, 40° FOV, frames 0/20/40/60 at 60 evaluations/s. Each frame has 8 mesh surfaces and 14,622 vertices. Head shake and overhead left-arm pose come from actual native Skeleton3D; simple rigid skin weights and opaque color visualization deliberately do not represent complex corrective anatomy or hair alpha sorting.

Looking at the first test exposed a concrete failure: the newly created skeleton had nonidentity rest matrices but default uninitialized pose transforms, collapsing the body. Added `reset_bone_poses()` after assembly; actual rerun restored separate head/torso/legs in the correct frame and tests now also compare every output global pose against its rest. Hair initially sat below scalp apex in the primitive test, so moved original procedural strands to the actual head silhouette. In corrected images the hair follows the head and the arm raises with no large dislocation. The artificial capsule shoulder still looks like an intersecting simple part, and the narrow strips leave visible gaps. Compared the standing arm-abduction photos on page 6 of [Whittington Health NHS Trust's public leaflet](https://www.whittington.nhs.uk/document.ashx?id=15047) (look reference only, no copy committed): actual clavicle/shoulder rises and the upper arm blends continuously into torso. The mannequin has no genuine corrective joint blendshape or skin/wrinkle shading, so **fails real-character visual quality acceptance**. Test on a legitimate user-exported character with actual deforming shoulder and hair after installing supported tools. No user assets committed.

Reproduce original visual probe:
```
godot --headless --path modules/mathdot_metahuman --fixed-fps 60 res://demo/visual_demo.tscn -- --capture
python3 modules/mathdot_metahuman/visual/film.py <Godot user://mathdot_character_pose_demo.json> contact_sheet.jpg
```
In a permitted renderer use the same demo scene, no --capture, choose --close for the closer camera; CPU renderer uses diagnostic opaque triangles and does not model alpha, shadows, GPU skinning or shader quality. 

## Tests completed

- Standalone C++ influence projection: 9,003 assertions including 3,000 exhaustive-support checks. Linux two native translation units compiled and archived against pinned Mathdot headers, no warnings; linked engine not run. 
- Stock Godot 4.8 headless: actual Skeleton3D/Skin 13 checks (including restored rest pose); actual loaded face values 5; planar card construction/three LOD subsets and 31 head-shake transforms 182; material 9; integrated assembly, scene pack/save/load and explicit designer override reimport 24; manifest report 3. Fake public UE exporter two test cases, fake public OpenRigLogic wrapper one test case. Editor headless plugin startup no parser errors; actual UI interaction not run. 
- No source assets or third-party data in fixtures. Cloud Blender build lacks Alembic operators: attempted and failed synthetic conversion. OpenRigLogic bindings absent. All batch algorithms offline/editor or explicit caller-driven; no default scene processing from module.
- No processor or GPU game-PC cost claimed. 50-character integrated runtime, actual body/face helper correction and arbitrary rig transforms remain acceptance gates.

## What to try with a real authorized character

1. Run export adapter in UE Editor, choose actual part/slot/texture paths, supply DNA and Alembic sidecars; compare source vs destination vertex counts, surface indices, LODs, morphs, raw weights and rest orientation (both forward axes). Open manifest review for every manual entry.
2. Verify exact shared neck canonical mapping, positive scale and common-space rest binds. Import one scene with individual FX hair mesh parts; reimport a new scene after moving/decorating an authored mesh, check retained overrides and unmapped report.
3. Build/install licensed compatible OpenRigLogic externally, bake explicit 52-control map against own DNA, convert raw source conventions to actual Godot TRS and shape/animated map parameters; check neutral and 52 isolated extremes before live speech. Verify lower LODs and wrinkle color/normal data.
4. Use Alembic-enabled Blender build and validate strand groups/scalp UV/width, real cards and LOD. Test shader anisotropy direction, backface gaps and head shake, eyelash/brow facial deformation plus a head-turn/cutscene.
5. Raise an arm fully overhead on real skinned assets, ensure no doubled neck, verify helper rotation and corrective shapes against exported rig. Compare game camera and close actual Forward+ on D3D12 and Vulkan. Check 50 assembled characters with shader/time profiling. Do not treat mannequin projection as a passed visual gate.

