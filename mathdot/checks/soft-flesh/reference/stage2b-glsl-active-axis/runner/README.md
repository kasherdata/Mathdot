# Separate actual Vulkan runner — active-axis A-metric diagnostic

**Local status: actual Godot parser/schema controls passed; zero GPU executions.** This is a distinct standalone runner, not an engine integration, shared renderer change, actual native cell-force calculation, contact physics validation, or whole soft-body proof. Inactive runner/source remains unchanged. The active GLSL is an algorithmic A-metric position + friction-zero velocity QP reference, not a validated physical instantaneous mass-metric impulse. See parent README and component source.

## Actual run (supported Vulkan device and display mandatory)

Use the already-built Godot/Mathdot 4.8 candidate on an authorized system with Vulkan and X11. For installed software Vulkan/lavapipe, explicitly choose the actual machine's lavapipe ICD and use Xvfb; do not use --headless for compute.

    cd mathdot/checks/soft-flesh/reference/stage2b-glsl-active-axis
    GODOT=/path/to/linked/mathdot-or-godot
    export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
    test -r "$VK_ICD_FILENAMES"
    xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp' "$GODOT" \
      --path "$PWD/runner" --display-driver x11 --rendering-driver vulkan \
      --rendering-method forward_plus --audio-driver Dummy \
      --script res://run_fixture.gd -- --out="$PWD/active-actual-result.json"
    python3 runner/audit_actual_raw.py active-actual-result.json --require-software \
      > active-raw-audit.json

ICD filename is distribution-specific. Omit software requirement only for an authorized actual hardware Vulkan diagnostic. Supported actual run is a future deliberate step, not performed locally or on a user's PC. Exit0 from both phases required; no schema substitute. Runner actual-mode source and fixture SHA pins match component_active_axis.comp.glsl b2d58245ecfb4badce14be105af0ee73b45c4950219dd61585810674313c9bf6 and fixtures.json 22b83fccc5bee9ba0ae632e55af96e87923e35860479759c108a1be82b7a4acb. 51 actual dispatches, 34 numeric accepts, 17 exact refusals; five reference-positive cases have nonzero CPU active count (another positive is an exact initial boundary with active count zero). Extra refusal codes8/9 supported. Never count CPU active cases as verified GPU cases before actual dispatch.

Run via actual RDShaderSource + RenderingDevice.shader_compile_spirv_from_source (cache off), shader creation, actual compute pipeline, four separate std430 storage buffer bindings, one workgroup, explicit barrier, local submit/sync and actual status/output readback once per fixture. Synchronous whole-device readback is diagnostic-only; not a realtime integration pattern. Report actual Godot SPIR-V SHA, real Vulkan adapter/display/driver, exact statuses, raw output hex, numeric comparison and counts. Physical gate is strict exact axis displacement bounds for the admitted binary lattice, no inward velocity at any reached bound, hard base z/v=0, exact expected CPU contact coordinates, correct padding/reaction, actual finite holder projection and travel, no active oblique claim. Upper nodes checked against independent scalar interval optimum (correct here because upper metric is diagonal). The two coupled base tangent blocks are compared against CPU oracle, not independently clipped. Absolute numerical tolerances position2e-6 m, velocity2e-4 m/s, reaction5e-7 Ns do not relax actual geometric constraints. Unsupported axis/nonbinary/travel/oblique/invalid fixtures must preserve prior output bytes exactly.

Raw audit independently verifies report identity/mode, 51 real dispatch rows, pins, status words and generations, all 17 raw refusal sentinels, finite raw positives and exact padding/normal, CPU tolerance, exact Fraction-based represented physical wall and holder/travel constraints, nonpenetrating velocity at reached interval bounds, exact CPU contact coordinates, and independent upper ordinary scalar interval optimum. It refuses schema-only JSON. Actual results are future artifacts; no fabricated example/pass included.

## Local evidence and reproducible non-GPU controls

Installed official Godot4.8-stable parser and schema-only runner pass all51 fixture records (34 planned accepts/17 planned refusals), zero actual/verified GPU counts. Five malformed manifest controls fail exit1: duplicate generation, malformed hex, weakened tolerance, missing CPU expected and missing CPU active count. Explicit actual-mode headless guard fails exit2 before creating any local RD. The independent actual raw audit refuses schema-only output exit1. Parent compile probe reports actual local Vulkan instance creation -9 (VK_ERROR_INCOMPATIBLE_DRIVER). No active shader GPU comparison or scene result locally.

    python3 runner/schema_controls.py --godot godot

This uses temporary schema-only fixtures/cache, no GPU, no repo edits. Direct parser command: godot --headless --path runner --script res://run_fixture.gd --check-only. Schema-only and backend-refusal receipts have dispatches=0. Scratch paths sanitized in text logs. Actual output/audit files must be captured separately from these parser/schema receipts. For parent workflow preserve read-only source pins, use candidate executable before legacy rebuild, and run active diagnostic only after existing inactive actual run has completed. Do not trigger a new CI job solely because this reference package exists.
