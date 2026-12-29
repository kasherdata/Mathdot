# Agent workflow: repair an authored Curve3D as a new ordinary resource
The source-only utility at exact review commit 4cdba22ff8076e4554a4700cf070e5cd9ef4d840 creates a new ordinary Curve3D. The coordinating native lane reported all 5,863 acceptance checks passing: source/copy direct shape deviation <1e-6; prior close-endpoint path .015625 baked length recovered to 10.980616569, and coincident-endpoint path 0 to 10.306716919. Native PathFollow, resource serialization, source nonmutation and refusal checks passed. This summary records that run, not a second independent native execution by the documentation lane. Keep the direct engine quality-bake/editor proposal on HOLD. No editor or engine changes are needed for this workflow.

## When to use
An agent diagnoses a path whose legacy baked points omit a substantial curved section, camera path or movement-rail authored curve. Keep the original resource and any existing scene intact. Use a separate authorized project copy or deliberate new resource path. Do not bulk-convert every curve, retime existing animations, or silently assign the new curve to a follower; externally stored distances/point indices may be incompatible. There is no guarantee of a performance improvement; this is an explicit correctness/authoring repair.

## Example (GDScript within an isolated agent-owned project)
Copy only `fixture/curve_copy.gd` to the authorized project tools directory if desired. Example references placeholder paths; supply verified project paths, never use the user's original as a destination.

```gdscript
const CurveCopy = preload("res://tools/curve_copy.gd")

func preview_curve_repair(source: Curve3D) -> Dictionary:
    var result: Dictionary = CurveCopy.create_copy(source, 0.001, 16384, 0.0001)
    if not result.ok:
        push_warning("Curve repair refused: " + str(result.reason))
        return result
    print("New authored points: ", result.authored_points,
          ", baked length: ", result.length,
          ", original cubic interval mapping: ", result.parameter_map.size())
    # Do not mutate source or assign result.curve here.
    # Inspect the returned candidate and choose its destination explicitly.
    return result
```

A source reference may be a verified Curve3D resource loaded from disk or `Path3D.curve` in an agent-owned scene copy. Perform this synchronously on the editor/game main thread or on an independently owned resource, not shared with concurrent mutation. The utility itself does no file writes.

After acceptance, explicitly save a new resource, no overwrite:

```gdscript
func save_verified_new_copy(result: Dictionary, destination: String) -> Error:
    if not result.get("ok", false) or not (result.get("curve") is Curve3D):
        return ERR_INVALID_PARAMETER
    # Caller additionally verifies destination is in the intended isolated project,
    # exists in an allowed directory, and is not the original resource.
    if not destination.begins_with("res://") or not destination.ends_with(".tres"):
        return ERR_INVALID_PARAMETER
    if FileAccess.file_exists(destination) or ResourceLoader.exists(destination):
        return ERR_ALREADY_EXISTS
    return ResourceSaver.save(result.curve, destination)
```

Use a fixed agent-selected new path in a checked isolated project; this illustrative helper does not canonicalize paths or protect against a concurrent writer. After saving, reload with ResourceLoader.CACHE_MODE_IGNORE, compare point controls/tilts, closed/up-vector settings, baked length and expected points. Keep the `parameter_map` separately as an authoring record if existing scripts depend on old point indices, because ordinary Curve3D serialization does not store that map. Assign the new curve to a Path3D only in the authorized test copy after actual follower checks. Review retiming when progress percentages/distance semantics matter.

## Acceptance checks
Run the original source witness and the exact ordinary-copy fixture:
```
godot --headless --path <fixture> --script res://probe.gd
godot --headless --path <fixture> --script res://probe_copy.gd
```
Require native fixture PASS, source unchanged, copy independently stored and reloadable, direct original-vs-copy sampled shape and tangent control, finite PathFollow transform at intended offsets, loop wrapping, and explicit refusals on malformed/overbudget inputs. For production authored paths, add project-specific checks for exact waypoint events, timing, orientation, camera occlusion and collision before replacing any references. The default ordinary engine remains unchanged.
