# Combined linked-editor acceptance
Run from a disposable checkout of this branch, with a linked tests-enabled Linux Mathdot editor:
```
python3 mathdot/checks/dots-all/run.py --engine /absolute/path/to/editor --output /tmp/new-results-folder
```
The output directory must be empty. Imports write normal project caches. Each command has a log and a result in results.json including its arguments, exit status, and reason when blocked. Default deadlines: 600 s/command and 5400 s/run; both adjustable. A timeout, missing completion marker, failed import, script error, missing ClassDB entry or unrun test makes the suite exit nonzero. No reference-mode fallback. Preserve logs even on failure; inspect warnings separately. Do not interpret a missing/failed run as a passed test.

The exact per-module inventory, registered class names and completion markers are the SPEC table in run.py. Seventeen modules register 19 native classes; inspect matching class XML alongside the ClassDB check. The importer's six script fixtures exercise adapters, not real proprietary characters; the probe separately invokes native weight projection. Four modules intentionally have no new native class: masonry and natural ground bake assets; physical bodies drives native Jolt via script; hair motion currently has a script solver. Their project scripts still execute on the same combined editor. No private assets, GPU visuals, runtime FPS claims or Windows/D3D12 validation. Static documentation XML checks do not prove editor UI help renders correctly.

Runner regression only: python3 mathdot/checks/dots-all/test_runner.py. This deliberately fails simulated editor calls to check truthful reporting; it is not an engine acceptance result.
