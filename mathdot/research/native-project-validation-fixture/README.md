# Native headless fixed-project validation report

Three tiny authored fixtures (good, warning, broken); no project paths or
commands from callers, no user data/network, no engine code changes, no actual
MCP endpoint. Native report uses a fixed SceneTree validator. Expected scene
dependencies are exactly two whitelisted resources (native
ResourceLoader.get_dependencies and exists); known GDScript is native-loaded
and can_instantiate checked, known Curve is loaded and checked for its two
endpoint values, and native InputMap verifies declared fixture_jump action,
physical spacebar binding and deadzone. Clean and warning-only projects
load/instantiate the exact PackedScene with script and Curve and free it
without attaching to the running tree. Error prerequisites suppress scene
load/instantiation. Native script parse diagnostic is intentional for the
broken fixture and explicitly checked; no arbitrary file scan or loading.

Good: exit 0, no errors/warnings, script/resource/scene/input checks pass.
Warning-only: exit 0, MISSING_INPUT_ACTION warning, script/resource/scene still
load. Broken: exit 2 with native script parse error, missing dependency and
missing required resource typed errors (same absent resource has two relevant
contract failures), missing required input action warning; failed mandatory
checks, scene load skipped. The runner validates exact report codes/severity
and fixed revision, exact native dependencies and source SHA256 unchanged
before/after. Missing dependency remains absent. Each project is copied into
its own temporary directory, with fresh editor/profile dirs.

Run: python run.py /absolute/trusted/local/godot (or PATH godot).
Actual stock Godot 4.8.stable.official.6b1d9928d and matched Mathdot review binary SHA256
97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881:
25/25 checks PASS on each. See stock-results.log and matched-results.log.
Not a general Godot static-analysis tool, recursive dependency graph walker,
resource importer, gameplay test, production input policy, native renderer
test or installed MCP client; this checks only the original fixed fixture.
Warning-vs-error policy is fixture-specific, not a universal release criterion.
