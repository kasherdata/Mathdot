# Mathdot PC test projects

Pull the ordinary `mathdot-4.8` branch to get all four standalone rendering experiments. No special engine build required for these four tests. Open the listed `project.godot` in Godot 4.8 or Mathdot and run it. The demos intentionally do not change any production renderer defaults or game assets.

| Project | Path under mathdot/research | What it compares |
|---|---|---|
| Character Focus | frontier-rendering-labs/character-focus/project.godot | Adaptive isolated portrait supersampling, background workload and optional VRS |
| Procedural Veins | frontier-rendering-labs/procedural-veins/project.godot | Point, sampled, analytical and mipmapped procedural material |
| Reciprocal Cavity | frontier-rendering-labs/reflection-cavity/project.godot | Scalar reflection approximation, numerical reference and interval |
| Angular Glint | frontier-rendering-followup/angular-glint-lab/project.godot | Fourier4, rational AR4, explicit material tag and direct reference; highlight-width slider |

Each folder contains its documented controls or test scripts. The CPU research scripts and reproducible numerical results are also included. Headless startup/parser checks passed, but actual graphics-driver compilation, visual comparison and GPU performance are still required. The scalar cavity and glint experiments are not physical directional reflection or complete hair rendering.

Engine-level experimental features remain on explicitly named review branches until their validation gates are satisfied. Test projects requiring candidate engine APIs must use the matching review-branch engine. This index will be maintained as new standalone projects are added.

## Agent-operated tests (no editor interaction)

From the repository root:

    python mathdot/research/run_pc_tests.py --engine /path/to/godot-or-mathdot

On Windows use your installed executable path (quote spaces). The runner copies only the four standalone projects to disposable profiles, checks startup and selected CPU tests, writes JSON and logs to a new result directory, and exits nonzero on failures. It passed all eight checks on official Godot 4.8 and stable Mathdot89525fc. It does not render or benchmark a GPU; automated offscreen visual test capture is the next stage. No game project files changed.

Native MCP engine-level fixture branches: [scene snapshot](https://github.com/kasherdata/Mathdot/tree/review/native-editor-snapshot), [run observer](https://github.com/kasherdata/Mathdot/tree/review/native-editor-run-snapshot). These require matching review-branch engine builds, and the ordinary main engine remains unchanged. See [agent editor roadmap](AGENT_EDITOR_ROADMAP.md).
Integrated native read-only MCP review candidate: [review/local-readonly-mcp](https://github.com/kasherdata/Mathdot/tree/review/local-readonly-mcp), includes native structural/run observers, editor lifecycle/preview candidates, and local protocol integration fixtures. Build that review branch for engine-level tests; its README documents the headless invocation. Do not enable fixture-driving plugins in a real game.

Agent playtesting candidate [review/native-agent-playtest](https://github.com/kasherdata/Mathdot/tree/review/native-agent-playtest) contains actual headless game replay, typed fixture edit/restart and optional viewport screenshot facility. Requires the matching native review-branch editor. Test fixture only; the standalone graphics test runner on mathdot-4.8 remains independent.

Concurrency: [native model import/read/play fixture](https://github.com/kasherdata/Mathdot/tree/review/native-import-concurrency) requires its matching review engine. The [standalone resource scheduling model](agent-scheduler-model/README.md) comes with a normal Mathdot 4.8 pull and runs using Node.js; it is model-only.

Persistent game interaction: [live fixture sessions](https://github.com/kasherdata/Mathdot/tree/review/native-live-playtest) add native per-action play/observe/capture/stop, 10 native checks and 21 two-client MCP checks; dummy capture refuses images. [Editor job queue](https://github.com/kasherdata/Mathdot/tree/review/native-editor-job-queue) adds 26 native and 15 MCP checks of actual import-gated typed writes. Both require matching review engine; not production general-purpose MCP. Real GPU/Windows/client integrations remain pending.

## Stable headless editor regressions

Run `python mathdot/research/headless-editor-tests/run.py --engine /path/to/Mathdot` against the built engine. It launches two disposable headless editor fixtures in fresh profiles: preview callback/resource release and explicit scene save without dummy texture readback. Linux clean-build gate: 515/515 callbacks, no retained resources, 4/4 native save checks; selected native 89/89 and existing standalone PC labs 8/8. No actual GPU or graphical editor validation.

## Additional CPU mathematics and native game fixtures

- `node mathdot/research/frontier-layered-optics/benchmark.js` — synthetic positive two-flux layered optical surrogate and authored routing, 28,000 frames.
- `node mathdot/research/frontier-integral-textures/benchmark.js` — compressed separable integral textures, storage-equivalent CPU comparison with held-out offline selection.
- `node mathdot/research/frontier-sg-cap/benchmark.js` — normalized spherical Gaussian cap integral, 23,584 cases and float32-input limitation.
- `godot --headless --path mathdot/research/agent-rig-validation --script validate.gd` — eight fixed rig-readiness fixtures. Fresh profile recommended.
- `python mathdot/research/native-game-diagnostics/run_tests.py --godot /path/to/Mathdot` — eight fixed launch cases, five comparisons. No real GPU in cloud.
- [Native structural scene edit](https://github.com/kasherdata/Mathdot/tree/review/native-structural-scene-edit) requires matching experimental review engine; 31 native checks twice. This experimental class is not in default.

## One-command research regression suite

`python mathdot/research/run_research_suite.py --engine /path/to/godot --output /new/results/directory` runs six fixed CPU mathematical experiments, eight existing standalone PC startup/logic checks, rig readiness, game diagnostics and synthetic native asset import. Node.js required. Add `--headless-editor` with current Mathdot to include the two stable headless editor regressions. Outputs are saved to a new directory; no real game, no network, no editor UI. Actual stock Godot 4.8 run: all ten groups passed (not GPU tests). The optional headless-editor group expects Mathdot's stable fixes; stock Godot may fail. New CPU experiments are documented in the respective `frontier-volume-lod`, `frontier-shutter-coverage`, `frontier-swept-skinning` folders. [Capability schema review](https://github.com/kasherdata/Mathdot/tree/review/native-capability-schema) validates proposals only, no mutation dispatch.

The unified suite also passed **11/11 groups** with `--headless-editor` on the matched native material review build SHA-256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881. See `research-suite-native-results.json`. All groups are headless CPU/logic/import checks, not real GPU visuals. [Material edit review](https://github.com/kasherdata/Mathdot/tree/review/native-material-edit) requires its matching native engine for the separate 28-check fixture.

## Further native fixture and CPU checks

The unified runner now includes four more CPU research groups: projected circular disk visibility, synthetic sphere-box sweep, authored two-slope normal moments and occupancy packing. Also three fixed native fixtures: animation keyframe editing (20 checks), heightfield editing (26 checks), and actual manual animation preview/pose (54 checks). See their respective directories. [Native material MCP](https://github.com/kasherdata/Mathdot/tree/review/native-material-mcp-fixture) and [two-client same-editor proof](https://github.com/kasherdata/Mathdot/tree/review/native-material-mcp-two-client) require matching review engine; 21 and 27 checks respectively. No production project or GPU features tested.

The expanded unified suite ran 18/18 groups successfully on the matched native review binary, including the optional headless editor tests; see `research-suite-expanded-native-results.json`. No GPU or third-party installed client testing.

Further standalone CPU follow-ups (not yet in 18-group runner): `node mathdot/research/frontier-weighted-disk/benchmark.js` and `node mathdot/research/frontier-crossed-ridge-modes/benchmark.js`. [Native import-barrier, animation and terrain MCP review](https://github.com/kasherdata/Mathdot/tree/review/native-mcp-import-animation-terrain) combines three fixture-specific adapters requiring matched engine or documented stock compatibility; 34/55/21 actual checks, no general write server.

The expanded unified native CPU/headless suite now passes **26/26 groups** with `--headless-editor` on the matched material-review engine. See `research-suite-full-26-native-results.json`. Includes additional weighted/ridge/barycentric/alpha/positive-profile tests, sphere precision, animation regression and release pack. Standalone follow-ups not yet in runner: `frontier-chain-constraint/benchmark.js`, `frontier-hdr-exposure-consensus/benchmark.js`, native animation inventory and project-validation fixtures. [Unified studio MCP](https://github.com/kasherdata/Mathdot/tree/review/native-unified-fixture-studio) and [trusted material launch profiles](https://github.com/kasherdata/Mathdot/tree/review/native-material-profile-studio) require matched engine; actual 33 and 28 native checks respectively. No GPU tests.
